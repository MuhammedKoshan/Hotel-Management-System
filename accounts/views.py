from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from .models import Role

AREAS = {
    Role.Name.ADMIN: ("administration", "Administration", ["Staff accounts", "Rooms and prices", "Service catalog"]),
    Role.Name.DESK: ("reception", "Front desk", ["Guest directory", "Reservations", "Check-in and billing"]),
    Role.Name.CLEANER: ("housekeeping", "Housekeeping", ["My assigned tasks", "Complete cleaning"]),
}


@login_required
def home(request):
    return redirect("workspace", area=AREAS[request.user.role.name][0])


@login_required
def workspace(request, area):
    allowed, title, items = AREAS[request.user.role.name]
    if area != allowed:
        raise PermissionDenied
    return render(request, "workspace.html", {"title": title, "items": items})
