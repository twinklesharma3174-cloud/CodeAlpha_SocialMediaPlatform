from datetime import timedelta
from django.utils import timezone


class LastSeenMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            from .models import Profile
            now = timezone.now()
            p = user.profile
            if not p.last_seen or now - p.last_seen > timedelta(seconds=60):
                Profile.objects.filter(pk=p.pk).update(last_seen=now)
        return response