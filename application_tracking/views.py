from datetime import datetime

from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpRequest, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.db import IntegrityError
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import User
from accounts.decorators import client_required, freelancer_required
from accounts.common.tasks import send_email
from application_tracking.enums import ApplicationStatus

from .forms import (
    JobAdvertForm,
    JobApplicationForm,
    ProposalForm,
    MilestoneForm,
    MessageForm,
    ReviewForm,
)
from .models import (
    JobAdvert,
    JobApplication,
    Proposal,
    ProposalStatus,
    Contract,
    ContractStatus,
    Milestone,
    Conversation,
    Message,
    Review,
)

@client_required
def create_advert(request: HttpRequest):
    form = JobAdvertForm(request.POST or None)
    if form.is_valid():
        instance: JobAdvert = form.save(commit=False)
        instance.created_by = request.user
        instance.save()

        messages.success(request, 'Advert created. You can now receive applications!')
        return redirect(instance.get_absolute_url())
    
    context = {
        'job_advert_form': form,
        'title': 'Create a new advert',
        'btn_text': 'Create Advert'
    }
    return render(request, 'create_advert.html', context)


def list_adverts(request: HttpRequest):
    active_jobs = JobAdvert.objects.active()
    paginator = Paginator(active_jobs, 10)  
    requested_page = request.GET.get('page')
    page_obj = paginator.get_page(requested_page)
    context = {
        'job_adverts': page_obj,
        'selected_experience_level': '',
        'selected_employment_type': '',
    }
    return render(request, 'home.html', context)


def get_advert(request: HttpRequest, advert_id):
    form = JobApplicationForm()
    proposal_form = ProposalForm()
    job_advert = get_object_or_404(JobAdvert, id=advert_id, is_published=True)
    has_proposed = False
    if request.user.is_authenticated and request.user.is_freelancer:
        has_proposed = Proposal.objects.filter(job_advert=job_advert, freelancer=request.user).exists()
    context = {
        'job_advert': job_advert,
        'application_form': form,
        'proposal_form': proposal_form,
        'has_proposed': has_proposed,
    }
    return render(request, 'advert.html', context)
    
@client_required
def update_advert(request: HttpRequest, advert_id):
    advert: JobAdvert = get_object_or_404(JobAdvert, id=advert_id)
    if request.user != advert.created_by:
        return HttpResponseForbidden('You are not allowed to edit this advert')
    form = JobAdvertForm(request.POST or None, instance=advert)
    if form.is_valid():
        instance: JobAdvert = form.save(commit=False)
        instance.save()
        messages.success(request, 'Advert updated successfully!')
        return redirect(instance.get_absolute_url())
    context = {
        'job_advert_form': form,
        'btn_text': 'Update Advert',
    }
    return render(request, 'create_advert.html', context)

@client_required
def delete_advert(request: HttpRequest, advert_id):
    advert: JobAdvert = get_object_or_404(JobAdvert, id=advert_id)
    if request.user != advert.created_by:
        return HttpResponseForbidden('You are not allowed to delete this advert')
    advert.delete()
    messages.success(request, 'Advert deleted successfully!')
    return redirect('my_jobs')

def apply_to_advert(request: HttpRequest, advert_id):
    advert = get_object_or_404(JobAdvert, id=advert_id, is_published=True)
    if request.method == 'POST':
        form = JobApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            #Prevent duplicate applicatons for the same email
            email = form.cleaned_data['email']
            if advert.applications.filter(email__iexact=email).exists():
                messages.error(request, 'You have already applied to this job')
                return redirect('job_advert', advert_id=advert_id)
            # save the new application
            application = form.save(commit=False)
            application.job_advert = advert
            application.save()
            messages.success(request, 'Application submitted successfully!')
            return redirect('job_advert', advert_id=advert_id)
    else:
        form = JobApplicationForm()
        context = {
            'job_advert': advert,
            'application_form': form,
            'proposal_form': ProposalForm(),
            'has_proposed': request.user.is_authenticated and request.user.is_freelancer and Proposal.objects.filter(job_advert=advert, freelancer=request.user).exists(),
        }
        return render(request, 'advert.html', context)


@freelancer_required
def submit_proposal(request: HttpRequest, advert_id):
    advert = get_object_or_404(JobAdvert, id=advert_id, is_published=True)

    if request.method != 'POST':
        return redirect('job_advert', advert_id=advert.id)

    form = ProposalForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Please provide valid proposal details.')
        return redirect('job_advert', advert_id=advert.id)

    proposal = form.save(commit=False)
    proposal.freelancer = request.user
    proposal.job_advert = advert
    try:
        proposal.save()
    except IntegrityError:
        messages.error(request, 'You already submitted a proposal for this advert.')
        return redirect('job_advert', advert_id=advert.id)

    messages.success(request, 'Proposal submitted successfully!')
    return redirect('job_advert', advert_id=advert.id)
@login_required
def my_applications(request: HttpRequest):
    user: User = request.user
    applications = JobApplication.objects.filter(email=user.email)
    
    paginatory = Paginator(applications, 10)
    requested_page = request.GET.get('page')
    page_obj = paginatory.get_page(requested_page)
    context = {
        'my_applications': page_obj
    }
    return render(request, 'my_applications.html', context)


@client_required
def my_jobs(request: HttpRequest):
    user: User = request.user
    jobs = JobAdvert.objects.filter(created_by=user)
    paginatory = Paginator(jobs, 10)
    requested_page = request.GET.get('page')
    page_obj = paginatory.get_page(requested_page)

    context = {
        'my_jobs': page_obj,
        'current_date': datetime.now().date()
    }
    return render(request, 'my_jobs.html', context)


@freelancer_required
def my_proposals(request: HttpRequest):
    proposals = Proposal.objects.filter(freelancer=request.user).select_related('job_advert')
    paginator = Paginator(proposals, 10)
    requested_page = request.GET.get('page')
    page_obj = paginator.get_page(requested_page)
    return render(request, 'my_proposals.html', {'my_proposals': page_obj})


@client_required
def advert_proposals(request: HttpRequest, advert_id):
    advert = get_object_or_404(JobAdvert, id=advert_id)
    if request.user != advert.created_by:
        return HttpResponseForbidden('You are not allowed to view proposals for this advert.')
    proposals = Proposal.objects.filter(job_advert=advert).select_related('freelancer__freelancer_profile')
    paginator = Paginator(proposals, 10)
    requested_page = request.GET.get('page')
    page_obj = paginator.get_page(requested_page)
    return render(request, 'advert_proposals.html', {'advert': advert, 'proposals': page_obj})


@client_required
def decide_proposal(request: HttpRequest, proposal_id):
    proposal = get_object_or_404(Proposal, id=proposal_id)
    advert = proposal.job_advert
    if request.user != advert.created_by:
        return HttpResponseForbidden('You are not allowed to decide on this proposal.')

    if request.method == 'POST':
        status = request.POST.get('status', ProposalStatus.SUBMITTED)
        try:
            proposal.transition_to(status)
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
            return redirect('advert_proposals', advert_id=advert.id)

        if status == ProposalStatus.ACCEPTED:
            Contract.objects.get_or_create(
                proposal=proposal,
                defaults={
                    'client': advert.created_by,
                    'freelancer': proposal.freelancer,
                    'job_advert': advert,
                    'status': ContractStatus.ACTIVE,
                },
            )
        messages.success(request, f'Proposal updated to {status}.')
    return redirect('advert_proposals', advert_id=advert.id)


@login_required
def my_contracts(request: HttpRequest):
    contracts = Contract.objects.filter(Q(client=request.user) | Q(freelancer=request.user)).select_related(
        'client', 'freelancer', 'job_advert'
    )
    paginator = Paginator(contracts, 10)
    requested_page = request.GET.get('page')
    page_obj = paginator.get_page(requested_page)
    return render(request, 'my_contracts.html', {'contracts': page_obj})


@login_required
def contract_detail(request: HttpRequest, contract_id):
    contract = get_object_or_404(Contract, id=contract_id)
    if request.user not in [contract.client, contract.freelancer]:
        return HttpResponseForbidden('You are not allowed to view this contract.')

    conversation, _ = Conversation.objects.get_or_create(contract=contract)
    unread_messages_in_contract = conversation.messages.filter(is_read=False).exclude(sender=request.user).count()
    conversation.messages.filter(is_read=False).exclude(sender=request.user).update(
        is_read=True,
        read_at=timezone.now(),
    )
    context = {
        'contract': contract,
        'milestones': contract.milestones.all(),
        'conversation': conversation,
        'messages_list': conversation.messages.select_related('sender'),
        'unread_messages_in_contract': unread_messages_in_contract,
        'message_form': MessageForm(),
        'milestone_form': MilestoneForm(),
        'review_form': ReviewForm(),
    }
    return render(request, 'contract_detail.html', context)


@client_required
def add_milestone(request: HttpRequest, contract_id):
    contract = get_object_or_404(Contract, id=contract_id)
    if request.user != contract.client:
        return HttpResponseForbidden('Only the client can add milestones.')

    if request.method == 'POST':
        form = MilestoneForm(request.POST)
        if form.is_valid():
            milestone = form.save(commit=False)
            milestone.contract = contract
            try:
                milestone.save()
                messages.success(request, 'Milestone added successfully.')
            except ValidationError as exc:
                messages.error(request, exc.messages[0])
        else:
            messages.error(request, 'Please provide valid milestone details.')
    return redirect('contract_detail', contract_id=contract.id)


@login_required
def send_contract_message(request: HttpRequest, contract_id):
    contract = get_object_or_404(Contract, id=contract_id)
    if request.user not in [contract.client, contract.freelancer]:
        return HttpResponseForbidden('You are not allowed to send messages in this contract.')

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            conversation, _ = Conversation.objects.get_or_create(contract=contract)
            message = form.save(commit=False)
            message.conversation = conversation
            message.sender = request.user
            message.save()
            messages.success(request, 'Message sent.')
        else:
            messages.error(request, 'Message cannot be empty.')
    return redirect('contract_detail', contract_id=contract.id)


@login_required
def complete_contract(request: HttpRequest, contract_id):
    contract = get_object_or_404(Contract, id=contract_id)
    if request.user not in [contract.client, contract.freelancer]:
        return HttpResponseForbidden('You are not allowed to update this contract.')

    if request.method == 'POST':
        try:
            contract.transition_to(ContractStatus.COMPLETED)
            messages.success(request, 'Contract marked as completed.')
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
    return redirect('contract_detail', contract_id=contract.id)


@login_required
def submit_review(request: HttpRequest, contract_id):
    contract = get_object_or_404(Contract, id=contract_id)
    if request.user not in [contract.client, contract.freelancer]:
        return HttpResponseForbidden('You are not allowed to review this contract.')

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if not form.is_valid():
            messages.error(request, 'Please provide a valid rating between 1 and 5.')
            return redirect('contract_detail', contract_id=contract.id)

        reviewee = contract.freelancer if request.user == contract.client else contract.client
        review, created = Review.objects.update_or_create(
            contract=contract,
            reviewer=request.user,
            defaults={
                'reviewee': reviewee,
                'rating': form.cleaned_data['rating'],
                'comment': form.cleaned_data['comment'],
            },
        )
        action_message = 'submitted' if created else 'updated'
        messages.success(request, f'Review {action_message} successfully.')

    return redirect('contract_detail', contract_id=contract.id)


@client_required
def advert_applications(request: HttpRequest, advert_id):
    advert = get_object_or_404(JobAdvert, id=advert_id)
    if request.user != advert.created_by:
        return HttpResponseForbidden('You are not allowed to view applications for this advert')
    applications = JobApplication.objects.filter(job_advert=advert)
    paginator = Paginator(applications, 10)
    requested_page = request.GET.get('page')
    page_obj = paginator.get_page(requested_page)
    context = {
        'applications': page_obj,
        'advert': advert
    }
    return render(request, 'advert_applications.html', context)

@client_required
def decide(request: HttpRequest, job_application_id):
    job_application = get_object_or_404(JobApplication, id=job_application_id)
    advert = job_application.job_advert
    if request.user != advert.created_by:
        return HttpResponseForbidden('You are not allowed to make decisions for this application')
    if request.method == 'POST':
        status = request.POST.get('status')

        job_application.status = status
        job_application.save(update_fields=['status'])
        messages.success(request, f'Application status updated to {status}')

        if status == ApplicationStatus.REJECTED:
            context = {
                'applicant_name': job_application.name,
                'job_title': advert.title,
                'company_name': advert.company_name
            }
            send_email(
                f'Your application for {advert.title} has been {status.lower()}',
                [job_application.email],
                'emails/job_application_update.html',
                context
            )
        return redirect('advert_applications', advert_id=advert.id)

    return redirect('advert_applications', advert_id=advert.id)



def search(request: HttpRequest):
    keyword = request.GET.get('keyword', '')
    location = request.GET.get('location', '')
    experience_level = request.GET.get('experience_level', '')
    employment_type = request.GET.get('employment_type', '')

    # query = Q()

    # if keyword:
    #     query &= Q(title__icontains=keyword) | Q(description__icontains=keyword) | Q(company_name__icontains=keyword) | Q(skills__icontains=keyword)

    # if location:
    #     query &= Q(location__icontains=location)

    # active_jobs = JobAdvert.objects.active()

    result = JobAdvert.objects.search(
        keyword=keyword,
        location=location,
        experience_level=experience_level,
        employment_type=employment_type,
    )
    paginator = Paginator(result, 10)
    requested_page = request.GET.get('page')
    page_obj = paginator.get_page(requested_page)

    context = {
        'job_adverts': page_obj,
        'selected_experience_level': experience_level,
        'selected_employment_type': employment_type,
    }

    return render(request, 'home.html', context)
    