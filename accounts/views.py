from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from .models import Role

from django.utils import timezone
from stays.models import Reservation
from housekeeping.models import CleaningTask

AREAS = {
    Role.Name.ADMIN: ("administration", "Administration"),
    Role.Name.DESK: ("reception", "Front desk"),
    Role.Name.CLEANER: ("housekeeping", "Housekeeping"),
}


@login_required
def home(request):
    return redirect("workspace", area=AREAS[request.user.role.name][0])


@login_required
def workspace(request, area):
    role = request.user.role.name
    allowed, title = AREAS[role]
    if area != allowed:
        raise PermissionDenied
    today = timezone.localdate()
    context = dict(title=title, today=today, admin=role == Role.Name.ADMIN, desk=role == Role.Name.DESK)
    tasks = CleaningTask.objects.filter(completed_at=None)
    if role == Role.Name.CLEANER:
        tasks = tasks.filter(assignee=request.user)
    else:
        stays = Reservation.objects.select_related("guest", "room")
        context.update(arrivals=stays.filter(status="Confirmed", arrival__lte=today,
                                             departure__gt=today).order_by("arrival"),
                       staying=stays.filter(status="Checked-in").order_by("departure"))
    context["pending"] = tasks.count()
    return render(request, "workspace.html", context)
