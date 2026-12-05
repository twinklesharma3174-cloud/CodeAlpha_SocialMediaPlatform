from .models import Notification, Message, FollowRequest


def counts(request):
    if request.user.is_authenticated:
        return {
            'unread_notifications': Notification.objects.filter(recipient=request.user, is_read=False).count(),
            'unread_messages': Message.objects.filter(recipient=request.user, is_read=False).count(),
            'pending_requests': FollowRequest.objects.filter(target=request.user).count(),
        }
    return {}