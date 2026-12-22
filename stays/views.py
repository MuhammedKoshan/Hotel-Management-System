from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_http_methods, require_safe

from .models import Guest
from .reservation_views import access, page


class GuestForm(forms.ModelForm):
    class Meta:
        model = Guest
        fields = ["first_name", "last_name", "identity_number", "nationality", "phone", "email"]

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if not 7 <= sum(c.isdigit() for c in phone) <= 15 or any(
            c not in "0123456789 +-()" for c in phone
        ):
            raise forms.ValidationError("Enter a phone number with 7 to 15 digits.")
        return phone

    def clean_identity_number(self):
        return self.cleaned_data["identity_number"].upper()


@access()
@require_safe
def directory(request):
    query = request.GET.get("q", "").strip()[:100]
    guests = Guest.objects.order_by("last_name", "first_name", "pk")
    for term in query.split():
        guests = guests.filter(
            Q(first_name__icontains=term) | Q(last_name__icontains=term)
            | Q(phone__icontains=term) | Q(email__icontains=term)
        )
    rows = Paginator(guests, 20).get_page(request.GET.get("page"))
    return page(request, "guests", "Guest directory", rows=rows, query=query)


@access()
@require_safe
def detail(request, pk):
    guest = get_object_or_404(Guest, pk=pk)
    history = guest.reservations.select_related("room").order_by("-arrival")
    return page(request, "guest", str(guest), guest=guest, history=history)


@access(True)
@require_http_methods(["GET", "POST"])
@transaction.atomic
def edit(request, pk=None):
    guest = get_object_or_404(Guest.objects.select_for_update(), pk=pk) if pk else None
    form = GuestForm(request.POST if request.method == "POST" else None, instance=guest)
    if form.is_valid():
        try:
            with transaction.atomic():
                guest = form.save()
        except IntegrityError:
            form.add_error("identity_number", "This identity number is already registered.")
        else:
            messages.success(request, "Guest saved.")
            return redirect("guests:detail", pk=guest.pk)
    return page(request, "guest_form", "Edit guest" if pk else "Register guest", form=form)


@access(True)
@require_http_methods(["GET", "POST"])
def delete(request, pk):
    guest = get_object_or_404(Guest, pk=pk)
    if request.method == "POST":
        try:
            with transaction.atomic():
                guest.delete()
        except (ProtectedError, IntegrityError):
            messages.error(request, "Guests with reservation history cannot be deleted.")
            return redirect("guests:detail", pk=pk)
        messages.success(request, "Guest removed.")
        return redirect("guests:list")
    return page(request, "guest_form", "Delete guest", guest=guest)
