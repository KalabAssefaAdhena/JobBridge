from django.contrib import messages, auth

from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpRequest
from django.contrib.auth.decorators import login_required
from .models import *
from django.utils.crypto import get_random_string
from django.contrib.auth.hashers import make_password
from django.contrib.auth import get_user_model
from datetime import datetime, timezone

from .common.tasks import send_email
from .models import UserRole, ClientProfile, FreelancerProfile
from .forms import ClientProfileForm, FreelancerProfileForm

from .decorators import redirect_authenticated_user

def home(request: HttpRequest):
    return render(request, 'home.html')

@redirect_authenticated_user
def login(request: HttpRequest):
    if request.method == 'POST':
        email: str = request.POST.get('email')
        password: str = request.POST.get('password')
        user = auth.authenticate(request, email=email, password=password)
        if user is not None:
            auth.login(request, user)
            messages.success(request,'Logged in successfully!')
            return redirect('home')
        else:
            messages.error(request,'Invalid email or password.')
            return redirect('login')
    else:
        return render(request, 'login.html')
def logout(request: HttpRequest):
    auth.logout(request)
    messages.success(request, 'You are now logged out.')
    return redirect('home')


def register(request: HttpRequest):
    if request.method == 'POST':
        email: str = request.POST.get('email')
        password: str = request.POST.get('password')
        role: str = request.POST.get('role', UserRole.FREELANCER)

        if role not in UserRole.values:
            role = UserRole.FREELANCER

        cleaned_email = email.lower()

        if User.objects.filter(email=cleaned_email).exists():
            messages.error(request,'Email exists on the platform')
            return redirect('register')
        else:
            verification_code = get_random_string(10)
            PendingUser.objects.update_or_create(
                email=cleaned_email,
                defaults={
                    'password':make_password(password),
                    'role': role,
                    'verification_code': verification_code,
                    'created_at': datetime.now(timezone.utc)
                }
            )
            # send email
            send_email(
                subject='Verify your account',
                email_to=[cleaned_email],
                html_template='emails/email_verification_template.html',
                context={'code': verification_code}
            )
            messages.success(request,f'Verification code sent to { cleaned_email }')
            return render(request, 'verify_account.html', context={'email':cleaned_email})
        

    else:
        return render(request, 'register.html')
    
def verify_account(request: HttpRequest):
    if request.method == 'POST':
        email: str = request.POST.get('email')
        code: str = request.POST.get('code')
        pending_user = PendingUser.objects.filter(
            verification_code=code,
            email=email.lower()
        ).first()
        if pending_user and pending_user.is_valid():
            user = User.objects.create(
                email=pending_user.email,
                password=pending_user.password,
                role=pending_user.role,
            )

            if user.is_client:
                ClientProfile.objects.get_or_create(user=user)
            else:
                FreelancerProfile.objects.get_or_create(user=user)

            pending_user.delete()
            auth.login(request, user)
            messages.success(request,'Account verified and logged in successfully!')
            return redirect('home')
        else:
            messages.error(request,'Invalid or expired verification code.')
            return render(request, 'verify_account.html',{'email':email}, status=400)

def send_password_reset_link(request: HttpRequest):
    if request.method == 'POST':
        email: str = request.POST.get('email', '')
        user = get_user_model().objects.filter(email=email.lower()).first()
        if user:
            token, _ = Token.objects.update_or_create(
                user=user,
                token_type=TokenType.PASSWORD_RESET,
                defaults={
                    'token': get_random_string(20),
                    'created_at': datetime.now(timezone.utc)
                }
            )
            # send email
            email_data = {
                'email': email.lower(),
                'token': token.token
            }
            send_email(
                subject='Reset your password',
                email_to=[email],
                html_template='emails/password_reset_template.html',
                context=email_data
            )
            messages.success(request,'Password reset link sent to your email.')
            return redirect('reset_password_via_email')
        else:
            messages.error(request,'Email not found.')
            return redirect('reset_password_via_email')
    return render(request, 'forgot_password.html')

def verify_password_reset_link(request: HttpRequest):
    email = request.GET.get('email', '')
    reset_token = request.GET.get('token', '')

    token = Token.objects.filter(
        user__email=email.lower(),
        token=reset_token,
        token_type=TokenType.PASSWORD_RESET
    ).first()

    if not token or not token.is_valid():
        messages.error(request,'Invalid or expired password reset link.')
        return redirect('reset_password_via_email')
    return render(request, 'set_new_password_using_reset_token.html', context={'email': email, 'token': reset_token})

def set_new_password_using_reset_link(request: HttpRequest):
    """Set a new password using the given token sent to the user email"""
    if request.method == 'POST':
        password1: str = request.POST.get('password1', '')
        password2: str = request.POST.get('password2', '')
        email: str = request.POST.get('email', '')
        reset_token = request.POST.get('token', '')

        if password1 != password2:
            messages.error(request,'Passwords do not match.')
            return render(request, 'set_new_password_using_reset_token.html', context={'email': email, 'token': reset_token})
        token: Token = Token.objects.filter(
            user__email=email.lower(),
            token=reset_token,
            token_type=TokenType.PASSWORD_RESET
        ).first()

        if not token or not token.is_valid():
            messages.error(request,'Invalid or expired password reset link.')
            return redirect('reset_password_via_email')
        token.reset_user_password(password1)
        token.delete()
        messages.success(request,'Password reset successfully. You can now login with your new password.')
        return redirect('login')


@login_required
def edit_profile(request: HttpRequest):
    if request.user.is_client:
        profile, _ = ClientProfile.objects.get_or_create(user=request.user)
        form_class = ClientProfileForm
        completion_percentage = profile.completion_percentage
    else:
        profile, _ = FreelancerProfile.objects.get_or_create(user=request.user)
        form_class = FreelancerProfileForm
        completion_percentage = profile.completion_percentage

    form = form_class(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated successfully.')
        return redirect('edit_profile')

    return render(
        request,
        'edit_profile.html',
        {
            'profile_form': form,
            'completion_percentage': completion_percentage,
        },
    )


def public_profile(request: HttpRequest, user_id):
    user = get_object_or_404(User, id=user_id)

    if user.is_client:
        from application_tracking.models import JobAdvert

        profile, _ = ClientProfile.objects.get_or_create(user=user)
        context = {
            'profile_user': user,
            'profile': profile,
            'profile_type': 'client',
            'total_jobs_posted': JobAdvert.objects.filter(created_by=user).count(),
            'total_active_contracts': user.client_contracts.filter(status='active').count(),
        }
    else:
        profile, _ = FreelancerProfile.objects.get_or_create(user=user)
        context = {
            'profile_user': user,
            'profile': profile,
            'profile_type': 'freelancer',
        }

    return render(request, 'public_profile.html', context)


def freelancer_profile(request: HttpRequest, user_id):
    return public_profile(request, user_id)