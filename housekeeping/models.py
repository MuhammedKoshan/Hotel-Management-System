from django.conf import settings
from django.db import models
from django.db.models import Q


class CleaningTask(models.Model):
    room = models.ForeignKey("inventory.Room", on_delete=models.PROTECT)
    reservation = models.OneToOneField("stays.Reservation", null=True, on_delete=models.PROTECT)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True)
    completed_at = models.DateTimeField(null=True)

    @property
    def status(self):
        if self.completed_at:
            return "Completed"
        if self.started_at:
            return "In progress"
        return "Assigned" if self.assignee_id else "Pending"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["room"], condition=Q(completed_at=None), name="one_open_clean"),
            models.CheckConstraint(condition=(Q(started_at=None, completed_at=None) |
                (Q(assignee__isnull=False, started_at__isnull=False) &
                 (Q(completed_at=None) | Q(completed_at__gte=models.F("started_at"))))),
                name="cleaning_dates_valid"),
        ]
