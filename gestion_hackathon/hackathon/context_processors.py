from .models import Notification, Profile


def hackathon_context(request):
    ctx = {
        "user_profile": None,
        "unread_notifications_count": 0,
        "recent_notifications": [],
        "demo_users": Profile.objects.select_related("user")
        .filter(user__username__in=["tojo", "lauren", "kanto", "ryan"])
        .order_by("role", "user__first_name"),
    }
    if request.user.is_authenticated:
        profile, _ = Profile.objects.get_or_create(
            user=request.user,
            defaults={"role": "organizer" if request.user.is_superuser else "student"},
        )
        ctx["user_profile"] = profile
        notifs = Notification.objects.filter(destinataire=request.user)
        ctx["unread_notifications_count"] = notifs.filter(lue=False).count()
        ctx["recent_notifications"] = notifs[:5]
    return ctx
