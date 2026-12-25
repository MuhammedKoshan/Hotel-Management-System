from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe

from accounts.models import Role, Staff
from inventory.models import Room
from inventory.views import admin_required
from .models import CleaningTask


def cleaners():
    return Staff.objects.filter(is_active=True, role__name=Role.Name.CLEANER).order_by("username")


@login_required
@require_safe
def queue(request):
    tasks = CleaningTask.objects.select_related("room__room_type", "assignee")
    admin = request.user.role.name == Role.Name.ADMIN
    if request.user.role.name == Role.Name.CLEANER:
        tasks = tasks.filter(assignee=request.user)
    elif not admin:
        raise PermissionDenied
    return render(request, "queue.html", dict(
        title="Cleaning queue" if admin else "My cleaning tasks", admin=admin,
        cleaners=cleaners() if admin else [], tasks=tasks.filter(completed_at=None).order_by("created_at"),
        history=tasks.exclude(completed_at=None).order_by("-completed_at")[:100]))


@admin_required
@require_POST
@transaction.atomic
def assign(request, pk):
    worker_id = request.POST.get("worker", "")
    if not (worker_id.isascii() and worker_id.isdigit() and len(worker_id) < 19):
        messages.error(request, "Select an active cleaner.")
        return redirect("queue")
    worker = get_object_or_404(cleaners().select_for_update(of=("self",)), pk=worker_id)
    task = get_object_or_404(CleaningTask.objects.select_for_update(), pk=pk)
    if task.started_at:
        messages.error(request, "Work already started.")
    else:
        task.assignee = worker
        task.save(update_fields=["assignee"])
        messages.success(request, "Assignment saved.")
    return redirect("queue")


@login_required
@require_POST
@transaction.atomic
def update(request, pk, operation):
    if request.user.role.name != Role.Name.CLEANER:
        raise PermissionDenied
    owned = CleaningTask.objects.filter(assignee=request.user)
    room = Room.objects.select_for_update().get(pk=get_object_or_404(owned, pk=pk).room_id)
    task = get_object_or_404(owned.select_for_update(), pk=pk)
    if task.completed_at or room.status != "Cleaning":
        messages.error(request, "This room is no longer awaiting cleaning.")
    elif operation == "start" and not task.started_at:
        task.started_at = timezone.now()
        task.save(update_fields=["started_at"])
    elif operation == "complete" and task.started_at and all(
            request.POST.get(k) == "on" for k in ("linen", "bathroom", "inspection")):
        task.completed_at = timezone.now()
        task.save(update_fields=["completed_at"])
        room.status = "Available"
        room.save(update_fields=["status"])
        messages.success(request, f"Room {room} is ready.")
    else:
        messages.error(request, "Start the task and complete every check before release.")
    return redirect("queue")
