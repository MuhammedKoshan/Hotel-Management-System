from django import forms
from django.contrib import messages
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from inventory.views import admin_required
from .models import Role, Staff


class StaffForm(forms.ModelForm):
    new_password = forms.CharField(widget=forms.PasswordInput, required=False)
    repeat_password = forms.CharField(widget=forms.PasswordInput, required=False)

    class Meta:
        model = Staff
        fields = ["username", "first_name", "last_name", "email", "role", "is_active"]

    def clean(self):
        values = super().clean()
        password = values.get("new_password")
        if not self.instance.pk and not password:
            self.add_error("new_password", "Set an initial password.")
        if password != values.get("repeat_password"):
            self.add_error("repeat_password", "Passwords do not match.")
        if password:
            profile = Staff(**{key: values.get(key, "") for key in ("username", "first_name", "last_name", "email")})
            validate_password(password, profile)
        role = values.get("role")
        if role and self.instance.pk:
            if not values.get("is_active") or role.name != Role.Name.ADMIN:
                if not Staff.objects.filter(is_active=True, role__name=Role.Name.ADMIN).exclude(pk=self.instance.pk).exists():
                    raise forms.ValidationError("Keep at least one active administrator.")
            if not values.get("is_active") or role.name != Role.Name.CLEANER:
                if self.instance.cleaningtask_set.filter(completed_at=None).exists():
                    raise forms.ValidationError("Resolve assigned cleaning tasks first.")
        return values


@admin_required
@sensitive_post_parameters("new_password", "repeat_password")
@require_http_methods(["GET", "POST"])
@transaction.atomic
def staff(request, pk=None):
    if request.method == "POST":
        # Serialize changes to the last active administrator.
        Role.objects.select_for_update().get(name=Role.Name.ADMIN)
    member = get_object_or_404(Staff.objects.select_for_update(), pk=pk) if pk else None
    form = StaffForm(request.POST if request.method == "POST" else None, instance=member)
    if form.is_valid():
        user = form.save(commit=False)
        if form.cleaned_data["new_password"]:
            user.set_password(form.cleaned_data["new_password"])
        user.save()
        messages.success(request, "Staff account saved.")
        return redirect("home" if user.pk == request.user.pk else "staff")
    return render(request, "staff.html", dict(title="Staff accounts", form=form,
                  members=Staff.objects.select_related("role").order_by("username")))
