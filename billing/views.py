import uuid
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Sum, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from inventory.models import Room
from inventory.views import admin_required
from stays.models import Reservation
from stays.reservation_views import access, records
from stays.reservation_service import ledger
from .models import Service, Payment, Invoice
from .operations import process


class CatalogForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ["name", "unit_price", "active"]


class PaymentForm(forms.Form):
    request_key = forms.UUIDField(initial=uuid.uuid4, widget=forms.HiddenInput)
    method = forms.ChoiceField(choices=Payment.METHOD)
    amount = forms.DecimalField(min_value=Decimal("0.01"), max_digits=20, decimal_places=2)
    received = forms.BooleanField(label="I have received this payment")


class OrderForm(forms.Form):
    request_key = forms.UUIDField(initial=uuid.uuid4, widget=forms.HiddenInput)
    price = forms.DecimalField(widget=forms.HiddenInput)
    quantity = forms.IntegerField(min_value=1, max_value=999, initial=1)


class Confirmation(forms.Form):
    confirm = forms.BooleanField()


@admin_required
@require_http_methods(["GET", "POST"])
def catalog(request, pk=None):
    item = get_object_or_404(Service, pk=pk) if pk else None
    form = CatalogForm(request.POST if request.method == "POST" else None, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, "Service saved.")
        return redirect("catalog")
    return render(request, "catalog.html", dict(title="Service catalog", form=form, items=Service.objects.all()))


@access(True)
@require_http_methods(["GET", "POST"])
def action(request, pk, operation, item_id=None):
    stay = get_object_or_404(records(), pk=pk)
    paid, extras = ledger(stay)
    due = stay.room_total + extras - paid
    data = request.POST if request.method == "POST" else None
    item = None
    if operation == "service":
        item = get_object_or_404(Service, pk=item_id, active=True)
        form = OrderForm(data, initial={"price": item.unit_price})
        title = "Add service"
    elif operation == "payment":
        form = PaymentForm(data, initial={"amount": due})
        title = "Record payment"
    else:
        form = Confirmation(data)
        if operation == "check-in":
            title = "Check in"
            form.fields["confirm"].label = "I verified the guest’s identity and room readiness"
        else:
            title = "Check out"
            form.fields["confirm"].label = "Finalize all booked nights and release the room for cleaning"
    if form.is_valid():
        try:
            receipt = process(stay, request.user, operation, dict(form.cleaned_data, service=item))
        except ValidationError as exc:
            form.add_error(None, exc)
        except IntegrityError:
            form.add_error(None, "Conflicting or repeated submission. Reopen this stay to check its latest bill.")
        else:
            if receipt:
                return redirect("invoice", pk=receipt.pk)
            messages.success(request, f"{title} completed.")
            return redirect("reservations:detail", pk=pk)
    return render(request, "action.html", dict(title=title, stay=stay, form=form, item=item,
                                                due=due, operation=operation))


@access()
@require_safe
def invoices(request, pk=None):
    if pk:
        bill = get_object_or_404(Invoice, pk=pk)
        return render(request, "invoice.html", {"bill": bill, "title": bill.number})
    query = request.GET.get("q", "").strip()[:100]
    rows = Invoice.objects.order_by("-issued_at")
    if query:
        number = query.upper().removeprefix("INV-")
        if number.isascii() and number.isdigit() and len(number) <= 18:
            rows = rows.filter(pk=int(number))
        else:
            rows = rows.filter(guest_name__icontains=query)
    return render(request, "invoices.html", dict(title="Invoices", rows=Paginator(rows, 25).get_page(request.GET.get("page")), query=query))


class ReportForm(forms.Form):
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))


@admin_required
@require_safe
def reports(request):
    form = ReportForm(request.GET or {"date": timezone.localdate()})
    context = dict(title="Daily report", form=form)
    if form.is_valid():
        day = form.cleaned_data["date"]
        payments = Payment.objects.filter(created_at__date=day)
        bills = Invoice.objects.filter(issued_at__date=day)
        total = Room.objects.count()
        occupied = Room.objects.filter(status="Occupied").count()
        context.update(
            day=day, collected=payments.aggregate(s=Sum("amount"))["s"] or 0,
            methods=payments.values("method").annotate(amount=Sum("amount"), count=Count("pk")),
            invoiced=bills.aggregate(s=Sum("total"))["s"] or 0,
            arrivals=Reservation.objects.filter(checked_in_at__date=day).count(),
            departures=bills.count(), occupied=occupied, total=total,
            occupancy=round(100 * occupied / total, 1) if total else 0,
        )
    return render(request, "reports.html", context)
