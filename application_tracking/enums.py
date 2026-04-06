from django.db import models

EmploymenType = [
    ('full_time', 'Full Time'),
    ('part_time', 'Part Time'), 
    ('contract', 'Contract'),
    ('internship', 'Internship')
]

ExperienceLevel = [
    ('entry', 'Entry Level'),
    ('mid', 'Mid Level'),
    ('senior', 'Senior Level'),
    ('lead', 'Lead Level')
]

LocationType = [
    ('Onsite', 'Onsite'),
    ('Remote', 'Remote'),
    ('Hybrid', 'Hybrid')
]

class ApplicationStatus(models.TextChoices):
    APPLIED  = ('applied', 'Applied')
    REJECTED = ('rejected', 'Rejected')
    INTERVIEW = ('interview', 'Interview')
    