from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from accounts.models import Role
from .forms import RoomForm, RoomTypeForm
from .models import Room, RoomType


def admin_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user.role.name != Role.Name.ADMIN:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper


@admin_required
@require_safe
def room_type_list(request):
    return render(request, "inventory/room_type_list.html", {
        "room_types": RoomType.objects.order_by("name"),
        "title": "Room Types",
    })


@admin_required
@require_http_methods(["GET", "POST"])
def room_type_create(request):
    return _room_type_form(request)


@admin_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def room_type_update(request, pk):
    return _room_type_form(request, get_object_or_404(RoomType.objects.select_for_update(), pk=pk))


def _room_type_form(request, instance=None):
    data = request.POST if request.method == "POST" else None
    form = RoomTypeForm(data, instance=instance)
    if form.is_valid():
        form.save()
        action = "updated" if instance else "created"
        messages.success(request, f"Room type {action} successfully.")
        return redirect("inventory:room_type_list")
    return render(request, "inventory/room_type_form.html", {
        "form": form,
        "title": "Edit Room Type" if instance else "Add Room Type",
    })


@admin_required
@require_http_methods(["GET", "POST"])
def room_type_delete(request, pk):
    room_type = get_object_or_404(RoomType, pk=pk)
    if request.method == "POST":
        try:
            room_type.delete()
        except ProtectedError:
            messages.error(request, "Cannot delete this room type because it is assigned to existing rooms.")
        else:
            messages.success(request, "Room type deleted successfully.")
        return redirect("inventory:room_type_list")
    return render(request, "inventory/room_type_confirm_delete.html", {
        "room_type": room_type, "title": "Delete Room Type",
    })


@admin_required
@require_safe
def room_list(request):
    rooms = Room.objects.select_related("room_type").order_by("room_number")
    return render(request, "inventory/room_list.html", {
        "rooms": rooms, "title": "Rooms",
    })


@admin_required
@require_http_methods(["GET", "POST"])
def room_create(request):
    return _room_form(request)


@admin_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def room_update(request, pk):
    return _room_form(request, get_object_or_404(Room.objects.select_for_update(), pk=pk))


@transaction.atomic
def _room_form(request, instance=None):
    from housekeeping.models import CleaningTask
    data = request.POST if request.method == "POST" else None
    form = RoomForm(data, instance=instance)
    if form.is_valid():
        room = form.save()
        if room.status == "Cleaning":
            CleaningTask.objects.get_or_create(room=room, completed_at=None)
        action = "updated" if instance else "created"
        messages.success(request, f"Room {action} successfully.")
        return redirect("inventory:room_list")
    taken = set(Room.objects.exclude(pk=instance.pk if instance else None)
                .values_list("room_number", flat=True))
    suggestion = 1
    while str(suggestion) in taken:
        suggestion += 1
    form.fields["room_number"].widget.attrs["aria-describedby"] = "number-feedback"
    return render(request, "inventory/room_form.html", {
        "taken": sorted(taken, key=lambda n: (len(n), n)),
        "suggestion": str(suggestion),
        "form": form, "title": "Edit Room" if instance else "Add Room",
        "has_types": RoomType.objects.exists(),
    })


@admin_required
@require_http_methods(["GET", "POST"])
def room_delete(request, pk):
    room = get_object_or_404(Room.objects.select_related("room_type"), pk=pk)
    if request.method == "POST":
        try:
            room.delete()
        except ProtectedError:
            messages.error(request, "Cannot delete this room because other records reference it.")
        else:
            messages.success(request, "Room deleted successfully.")
        return redirect("inventory:room_list")
    return render(request, "inventory/room_confirm_delete.html", {
        "room": room, "title": "Delete Room",
    })
