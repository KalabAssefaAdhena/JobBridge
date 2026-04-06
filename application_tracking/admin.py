from django.contrib import admin
from .models import (
	JobAdvert,
	JobApplication,
	Proposal,
	Contract,
	Milestone,
	Conversation,
	Message,
	Review,
)

admin.site.register(JobAdvert)
admin.site.register(JobApplication)
admin.site.register(Proposal)
admin.site.register(Contract)
admin.site.register(Milestone)
admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(Review)
