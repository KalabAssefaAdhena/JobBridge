from django.forms import ModelForm
from .models import JobAdvert, JobApplication, Proposal, Milestone, Message, Review
from django import forms


class JobAdvertForm(ModelForm):
    class Meta:
        model = JobAdvert
        fields = [
            'title', 
            'company_name', 
            'employment_type', 
            'experience_level', 
            'description', 
            'job_type', 
            'location', 
            'skills',
            'is_published',
            'deadline', 
        ]
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Job Title', 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'placeholder': 'Job Description', 'class': 'form-control'}),
            'company_name': forms.TextInput(attrs={'placeholder': 'Company Name', 'class': 'form-control'}),
            'employment_type': forms.Select(attrs={'class': 'form-control'}),
            'experience_level': forms.Select(attrs={'class': 'form-control'}),
            'job_type': forms.Select(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'placeholder': 'Optional', 'class': 'form-control'}),
            'skills': forms.Textarea(attrs={'placeholder': 'Comma separated skills', 'class': 'form-control'}),
            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'deadline': forms.DateInput(attrs={'type': 'date'}),
        }


class JobApplicationForm(ModelForm):
    class Meta:
        model = JobApplication
        fields = [
            'name',
            'email',
            'portfolio_url',
            'cv'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Your Name', 'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'placeholder': 'Your Email', 'class': 'form-control'}),
            'portfolio_url': forms.URLInput(attrs={'placeholder': 'Portfolio URL', 'class': 'form-control'}),
            'cv': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.doc,.docx'}),
        }


class ProposalForm(ModelForm):
    class Meta:
        model = Proposal
        fields = [
            'cover_letter',
            'bid_amount',
            'estimated_duration_weeks',
        ]
        widgets = {
            'cover_letter': forms.Textarea(attrs={'placeholder': 'Explain why you are a fit for this job', 'class': 'form-control'}),
            'bid_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '1'}),
            'estimated_duration_weeks': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }


class MilestoneForm(ModelForm):
    class Meta:
        model = Milestone
        fields = [
            'title',
            'description',
            'amount',
            'due_date',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Milestone title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Describe expected deliverable'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '1'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class MessageForm(ModelForm):
    class Meta:
        model = Message
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Write a message...'}),
        }


class ReviewForm(ModelForm):
    class Meta:
        model = Review
        fields = [
            'rating',
            'comment',
        ]
        widgets = {
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '5'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Share your feedback'}),
        }