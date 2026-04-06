from datetime import datetime, timezone
import uuid

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from .manager import CustomUserManager

from accounts.common.models import BaseModel


class UserRole(models.TextChoices):
    CLIENT = ('client', 'Client')
    FREELANCER = ('freelancer', 'Freelancer')

class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.FREELANCER)
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = CustomUserManager()

    @property
    def is_client(self) -> bool:
        return self.role == UserRole.CLIENT

    @property
    def is_freelancer(self) -> bool:
        return self.role == UserRole.FREELANCER

class PendingUser(BaseModel):
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.FREELANCER)
    verification_code = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self) -> bool:
        lifespan_in_seconds = 20 * 60
        now = datetime.now(timezone.utc)

        timediff = now - self.created_at
        timediff = timediff.total_seconds()
        if timediff > lifespan_in_seconds:
            return False
        return True


class TokenType(models.TextChoices):
    PASSWORD_RESET = ('password_reset', 'Password Reset')
    EMAIL_VERIFICATION = ('email_verification', 'Email Verification')
    OTHER = ('other', 'Other')

class Token(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    token = models.CharField(max_length=255)
    token_type = models.CharField(max_length=150, choices=TokenType.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user}  {self.token}'
    

    def is_valid(self) -> bool:
        lifespan_in_seconds = 20 * 60
        now = datetime.now(timezone.utc)

        timediff = now - self.created_at
        timediff = timediff.total_seconds()
        if timediff > lifespan_in_seconds:
            return False
        return True
    
    def reset_user_password(self, raw_password: str):
        self.user: User
        self.user.set_password(raw_password)
        self.user.save()


class ClientProfile(BaseModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='client_profile')
    company_name = models.CharField(max_length=255, blank=True)
    website = models.URLField(blank=True, null=True)
    bio = models.TextField(blank=True)

    def __str__(self):
        return f'ClientProfile<{self.user.email}>'

    @property
    def completion_percentage(self) -> int:
        fields = [self.company_name, self.website, self.bio]
        filled_fields = sum(1 for value in fields if bool(value))
        return int((filled_fields / len(fields)) * 100)


class FreelancerProfile(BaseModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='freelancer_profile')
    title = models.CharField(max_length=255, blank=True)
    bio = models.TextField(blank=True)
    skills = models.CharField(max_length=255, blank=True)
    location = models.CharField(max_length=255, blank=True)
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    total_reviews = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f'FreelancerProfile<{self.user.email}>'

    @property
    def completion_percentage(self) -> int:
        fields = [self.title, self.bio, self.skills, self.location, self.hourly_rate]
        filled_fields = sum(1 for value in fields if value is not None and value != '')
        return int((filled_fields / len(fields)) * 100)

    @property
    def completed_jobs_count(self) -> int:
        return self.user.freelancer_contracts.filter(status='completed').count()
    