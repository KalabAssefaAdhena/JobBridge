from django.contrib import admin
from .models import User, PendingUser, Token, ClientProfile, FreelancerProfile

admin.site.register(User)
admin.site.register(PendingUser)
admin.site.register(Token)
admin.site.register(ClientProfile)
admin.site.register(FreelancerProfile)
