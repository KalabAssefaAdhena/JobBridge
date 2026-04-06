from django.urls import reverse
from django.test.client import Client
from accounts.models import *
from django.contrib.auth.hashers import check_password
from django.contrib.messages import get_messages
import pytest
from django.contrib.auth import get_user

pytestmark = pytest.mark.django_db

def test_register_user(client: Client):
    url = reverse('register')
    request_data = {
        'email': 'abc@gmail.com',
        'password': '1234',
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 200
    pending_user = PendingUser.objects.filter(email=request_data['email']).first()
    assert pending_user is not None
    assert check_password(request_data['password'], pending_user.password)

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"
    assert "Verification code sent to" in str(messages[0])

def test_register_user_duplicate_email(client: Client, user_instance):
    url = reverse('register')
    request_data = {
        'email': user_instance.email,
        'password': 'test',
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('register')

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "error"
    assert "Email exists on the platform" in str(messages[0])

def test_verify_account_valid_code(client: Client):
    pending_user = PendingUser.objects.create(
        email='abc@gmail.com',
        password='1234',
        verification_code='validcode'
    )
    url = reverse('verify_account')
    request_data = {
        'email': pending_user.email,
        'code': pending_user.verification_code
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('home')

    user = get_user(response.wsgi_request)
    assert user.is_authenticated

def test_verify_account_invalid_code(client: Client):
    pending_user = PendingUser.objects.create(
        email='abc@gmail.com',
        password='1234',
        verification_code='validcode'
    )
    url = reverse('verify_account')
    request_data = {
        'email': pending_user.email,
        'code': 'invalidcode'
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 400
    assert User.objects.count() == 0

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "error"
    

def test_login_valid_credentials(client: Client, user_instance, auth_user_password):
    url = reverse('login')
    request_data = {
        'email': user_instance.email,
        'password': auth_user_password
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('home')

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"

def test_login_invalid_credentials(client: Client, user_instance, auth_user_password):
    url = reverse('login')
    request_data = {
        'email': user_instance.email,
        'password': 'wrongpassword'
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('login')

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "error"
    assert 'Invalid email or password.' in str(messages[0])


def test_initiate_password_reset_using_registered_email(client: Client, user_instance):
    url = reverse('reset_password_via_email')
    request_data = {
        'email': user_instance.email,
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert Token.objects.get(
        user__email=request_data['email'],
        token_type=TokenType.PASSWORD_RESET
    )

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"
    assert "Password reset link sent to your email." in str(messages[0])

def test_initiate_password_reset_using_unregistered_email(client: Client):
    url = reverse('reset_password_via_email')
    request_data = {
        'email': 'notregistered@gmail.com',
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert not Token.objects.filter(
        user__email=request_data['email'],
        token_type=TokenType.PASSWORD_RESET
    ).exists()

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "error"
    assert str(messages[0]) == 'Email not found.'


def test_set_new_password_using_valid_reset_token(client: Client, user_instance):
    reset_token = Token.objects.create(
        user=user_instance,
        token_type=TokenType.PASSWORD_RESET,
        token='validtoken',
        created_at=datetime.now(timezone.utc)
    )
    url = reverse('set_new_password')
    request_data = {
        'password1': '12345',
        'password2': '12345',
        'email': user_instance.email,
        'token': reset_token.token
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('login')
    assert Token.objects.count() == 0
    user_instance.refresh_from_db()
    assert user_instance.check_password(request_data['password1'])

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"
    assert 'Password reset successfully.' in str(messages[0])


def test_set_new_password_using_invalid_reset_token(client: Client, user_instance):
    reset_token = Token.objects.create(
        user=user_instance,
        token_type=TokenType.PASSWORD_RESET,
        token='validtoken',
        created_at=datetime.now(timezone.utc)
    )
    url = reverse('set_new_password')
    request_data = {
        'password1': '12345',
        'password2': '12345',
        'email': user_instance.email,
        'token': 'invalidtoken'
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('reset_password_via_email')
    assert Token.objects.count() == 1

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "error"
    assert 'Invalid or expired password reset link.' in str(messages[0])
