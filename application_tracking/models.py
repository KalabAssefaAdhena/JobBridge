from datetime import datetime

from django.db import models
from django.db.models import Q, Value, IntegerField, Case, When, Avg, Count
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from accounts.common.models import BaseModel
from accounts.models import User
from .enums import EmploymenType, ExperienceLevel, LocationType, ApplicationStatus


class JobAdvertQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_published=True, deadline__gte=datetime.now().date())
    def search(self, keyword=None, location=None, experience_level=None, employment_type=None):
        query = Q()
        queryset = self.active()

        if keyword:
            tokens = [token.strip() for token in keyword.split() if token.strip()]
            keyword_query = Q()
            score = Value(0, output_field=IntegerField())

            for token in tokens:
                keyword_query |= (
                    Q(title__icontains=token)
                    | Q(description__icontains=token)
                    | Q(company_name__icontains=token)
                    | Q(skills__icontains=token)
                )
                score = score + Case(
                    When(title__icontains=token, then=Value(4)),
                    When(skills__icontains=token, then=Value(3)),
                    When(company_name__icontains=token, then=Value(2)),
                    When(description__icontains=token, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField(),
                )

            query &= keyword_query
            queryset = queryset.annotate(search_score=score)

        if location:
            query &= Q(location__icontains=location)

        if experience_level:
            query &= Q(experience_level=experience_level)

        if employment_type:
            query &= Q(employment_type=employment_type)
        
        queryset = queryset.filter(query)
        if keyword:
            return queryset.order_by('-search_score', '-created_at')
        return queryset.order_by('-created_at')

class JobAdvert(BaseModel):
    title = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255)
    employment_type = models.CharField(max_length=50, choices=EmploymenType)
    experience_level = models.CharField(max_length=50, choices=ExperienceLevel)
    description = models.TextField()
    job_type = models.CharField(max_length=50, choices=LocationType)
    location = models.CharField(max_length=255, null=True, blank=True)
    is_published = models.BooleanField(default=True)
    deadline = models.DateField()
    skills = models.CharField(max_length=255)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE) 

    objects = JobAdvertQuerySet.as_manager()


    class Meta:
        ordering = ['-created_at']

    def publish_advert(self) -> None:
        self.is_published = True
        self.save(update_fields=['is_published'])
    @property
    def total_applicants(self) -> int:
        return self.applications.count()
    
    def get_absolute_url(self):
        return reverse('job_advert', kwargs={'advert_id': self.id})

class JobApplication(BaseModel):
    name = models.CharField(max_length=50)
    email = models.EmailField()
    portfolio_url = models.URLField(null=True, blank=True)
    cv = models.FileField(upload_to='cvs/')
    status = models.CharField(max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.APPLIED)
    job_advert = models.ForeignKey(JobAdvert, on_delete=models.CASCADE, related_name='applications')


class ProposalStatus(models.TextChoices):
    SUBMITTED = ('submitted', 'Submitted')
    SHORTLISTED = ('shortlisted', 'Shortlisted')
    ACCEPTED = ('accepted', 'Accepted')
    REJECTED = ('rejected', 'Rejected')


class ContractStatus(models.TextChoices):
    ACTIVE = ('active', 'Active')
    COMPLETED = ('completed', 'Completed')
    CANCELLED = ('cancelled', 'Cancelled')


class MilestoneStatus(models.TextChoices):
    PENDING = ('pending', 'Pending')
    SUBMITTED = ('submitted', 'Submitted')
    APPROVED = ('approved', 'Approved')


class Proposal(BaseModel):
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='proposals')
    job_advert = models.ForeignKey(JobAdvert, on_delete=models.CASCADE, related_name='proposals')
    cover_letter = models.TextField()
    bid_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    estimated_duration_weeks = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(max_length=20, choices=ProposalStatus.choices, default=ProposalStatus.SUBMITTED)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['freelancer', 'job_advert'], name='unique_freelancer_proposal_per_job'),
        ]

    ALLOWED_STATUS_TRANSITIONS = {
        ProposalStatus.SUBMITTED: {ProposalStatus.SHORTLISTED, ProposalStatus.ACCEPTED, ProposalStatus.REJECTED},
        ProposalStatus.SHORTLISTED: {ProposalStatus.ACCEPTED, ProposalStatus.REJECTED},
        ProposalStatus.ACCEPTED: set(),
        ProposalStatus.REJECTED: set(),
    }

    def can_transition_to(self, new_status: str) -> bool:
        if new_status == self.status:
            return True
        return new_status in self.ALLOWED_STATUS_TRANSITIONS.get(self.status, set())

    def transition_to(self, new_status: str) -> None:
        if new_status not in ProposalStatus.values:
            raise ValidationError('Invalid proposal status selected.')
        if not self.can_transition_to(new_status):
            raise ValidationError(f'Cannot transition proposal from {self.status} to {new_status}.')
        self.status = new_status
        self.save(update_fields=['status'])


class Contract(BaseModel):
    proposal = models.OneToOneField(Proposal, on_delete=models.CASCADE, related_name='contract')
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='client_contracts')
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='freelancer_contracts')
    job_advert = models.ForeignKey(JobAdvert, on_delete=models.CASCADE, related_name='contracts')
    status = models.CharField(max_length=20, choices=ContractStatus.choices, default=ContractStatus.ACTIVE)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    ALLOWED_STATUS_TRANSITIONS = {
        ContractStatus.ACTIVE: {ContractStatus.COMPLETED, ContractStatus.CANCELLED},
        ContractStatus.COMPLETED: set(),
        ContractStatus.CANCELLED: set(),
    }

    def can_transition_to(self, new_status: str) -> bool:
        if new_status == self.status:
            return True
        return new_status in self.ALLOWED_STATUS_TRANSITIONS.get(self.status, set())

    def transition_to(self, new_status: str) -> None:
        if new_status not in ContractStatus.values:
            raise ValidationError('Invalid contract status selected.')
        if not self.can_transition_to(new_status):
            raise ValidationError(f'Cannot transition contract from {self.status} to {new_status}.')

        self.status = new_status
        if new_status == ContractStatus.COMPLETED:
            self.completed_at = timezone.now()
        elif new_status == ContractStatus.ACTIVE:
            self.completed_at = None
        self.save(update_fields=['status', 'completed_at'])


class Milestone(BaseModel):
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name='milestones')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=MilestoneStatus.choices, default=MilestoneStatus.PENDING)

    class Meta:
        ordering = ['due_date', 'created_at']

    def clean(self):
        if self.contract_id and self.contract.status != ContractStatus.ACTIVE:
            raise ValidationError('Milestones cannot be created or edited unless the contract is active.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Conversation(BaseModel):
    contract = models.OneToOneField(Contract, on_delete=models.CASCADE, related_name='conversation')


class Message(BaseModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['created_at']

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class Review(BaseModel):
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='written_reviews')
    reviewee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_reviews')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['contract', 'reviewer'], name='unique_review_per_reviewer_per_contract'),
        ]

    def clean(self):
        if not self.contract_id:
            return
        try:
            contract = self.contract
        except Contract.DoesNotExist:
            return
        
        participants = {self.contract.client_id, self.contract.freelancer_id}
        if self.reviewer_id == self.reviewee_id:
            raise ValidationError('Reviewer and reviewee cannot be the same user.')
        if self.reviewer_id not in participants or self.reviewee_id not in participants:
            raise ValidationError('Review users must be participants in the contract.')

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if hasattr(self.reviewee, 'freelancer_profile'):
            rating_stats = Review.objects.filter(reviewee=self.reviewee).aggregate(
                average=Avg('rating'),
                total=Count('id'),
            )
            self.reviewee.freelancer_profile.average_rating = rating_stats['average'] or 0
            self.reviewee.freelancer_profile.total_reviews = rating_stats['total'] or 0
            self.reviewee.freelancer_profile.save(update_fields=['average_rating', 'total_reviews'])

