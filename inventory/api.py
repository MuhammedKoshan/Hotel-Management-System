from django.db.models import Count
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from accounts.models import Role
from .models import Room


@never_cache
@require_GET
def room_summary(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Sign in required"}, status=401)
    if request.user.role.name not in (Role.Name.ADMIN, Role.Name.DESK):
        return JsonResponse({"error": "Access denied"}, status=403)

    counts = dict(Room.objects.values_list("status").annotate(total=Count("pk")))
    return JsonResponse({status: counts.get(status, 0) for status in Room.Status.values})
