from django.db.models import Q

from .models import Message


def unread_contract_messages_count(request):
    if not request.user.is_authenticated:
        return {'unread_contract_messages_count': 0}

    unread_count = Message.objects.filter(
        Q(conversation__contract__client=request.user) | Q(conversation__contract__freelancer=request.user),
        is_read=False,
    ).exclude(sender=request.user).count()

    return {'unread_contract_messages_count': unread_count}
