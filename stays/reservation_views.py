from functools import wraps
from urllib.parse import urlencode
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe
from accounts.models import Role
from inventory.models import Room
from billing.models import Service
from .models import Reservation
from .reservation_forms import Booking, Dates, Search
from .reservation_service import available, cancel_booking, ledger, save_booking


def access(edit=False):
    def decorate(view):
        @login_required
        @wraps(view)
        def guard(request, *args, **kwargs):
            role = request.user.role.name
            if role != Role.Name.DESK and (edit or role != Role.Name.ADMIN):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return guard
    return decorate


def page(request, template, title, **data):
    return render(request, f'reservations/{template}.html', {
        'title': title, 'desk': request.user.role.name == Role.Name.DESK, **data,
    })


def records():
    return Reservation.objects.select_related('guest','room__room_type','created_by')


@access()
@require_safe
def index(request):
    form = Search(request.GET)
    rows = records().order_by('-arrival','-pk')
    if form.is_valid():
        d = form.cleaned_data
        if d['status']:
            rows = rows.filter(status=d['status'])
        if d['start']:
            rows = rows.filter(departure__gt=d['start'])
        if d['end']:
            rows = rows.filter(arrival__lte=d['end'])
        q = d['q']
        ref = q.upper().removeprefix('RES-')
        if ref.isascii() and ref.isdigit() and len(ref) < 19:
            rows = rows.filter(pk=int(ref))
        else:
            for part in q.split():
                rows = rows.filter(Q(guest__first_name__icontains=part) | Q(guest__last_name__icontains=part))
    else:
        rows = rows.none()
    return page(request,'list','Reservations',form=form,rows=Paginator(rows, 25).get_page(request.GET.get("page")))


@access(True)
@require_safe
def availability(request):
    form = Dates(request.GET or None)
    rooms, params = None, ''
    if form.is_valid():
        rooms = available(**form.cleaned_data)
        params = urlencode(form.cleaned_data)
    return page(request,'availability','Find a room',form=form,rooms=rooms,params=params)


@access(True)
@require_http_methods(['GET','POST'])
def book(request, pk=None):
    obj = get_object_or_404(records(),pk=pk) if pk else None
    if obj and obj.status != 'Confirmed':
        messages.error(request,'Only confirmed reservations can be edited.')
        return redirect('reservations:detail',pk=pk)
    initial = {key: request.GET.get(key) for key in ('guest','room','arrival','departure','guest_count')}
    if obj:
        initial = dict(guest=obj.guest_id, room=obj.room_id, arrival=obj.arrival,
                       departure=obj.departure, guest_count=obj.guest_count)
    form = Booking(request.POST if request.method == 'POST' else None,initial=initial,booking=obj)
    quote = None
    if form.is_valid() and 'revise' not in request.POST:
        data = form.cleaned_data
        rate = obj.agreed_rate if obj else data['room'].room_type.price_per_night
        if request.POST.get('confirm') == 'yes' and (obj or data.get('quoted_rate') is not None):
            try:
                stay = save_booking(request.user,data,pk)
            except ValidationError as exc:
                form.add_error(None, '; '.join(exc.messages))
            except (IntegrityError, Room.DoesNotExist, Reservation.DoesNotExist):
                form.add_error(None,'The booking conflicts with another change. Check the dates and room again.')
            else:
                messages.success(request, 'Reservation updated.' if pk else 'Reservation confirmed.')
                return redirect('reservations:detail',pk=stay.pk)
        elif data['guest_count'] > data['room'].room_type.capacity:
            form.add_error('guest_count','The party exceeds this room’s capacity.')
        else:
            nights = (data['departure'] - data['arrival']).days
            quote = dict(rate=rate, total=rate*nights,nights=nights,**{k:data[k] for k in
                         ['guest','room','arrival','departure','guest_count']})
    return page(request,'form','Edit reservation' if pk else 'New reservation',form=form,quote=quote,obj=obj)


@access()
@require_safe
def detail(request,pk):
    obj = get_object_or_404(records(),pk=pk)
    paid, extras = ledger(obj)
    due = (0 if obj.status == 'Cancelled' else obj.room_total) + (extras or 0) - (paid or 0)
    return page(request,'detail',obj.reference,obj=obj,paid=paid,extras=extras,due=due, services=Service.objects.filter(active=True))


@access(True)
@require_http_methods(['GET','POST'])
def cancel(request,pk):
    obj = get_object_or_404(records(),pk=pk)
    if request.method == 'POST':
        try:
            cancel_booking(pk)
        except ValidationError as exc:
            messages.error(request,'; '.join(exc.messages))
        else:
            messages.success(request,'Reservation cancelled. The dates are available again.')
        return redirect('reservations:detail',pk=pk)
    return page(request,'cancel','Cancel reservation',obj=obj)
