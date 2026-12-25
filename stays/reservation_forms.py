from django import forms
from django.utils import timezone
from inventory.models import Room
from .models import Guest, Reservation


class Dates(forms.Form):
    arrival = forms.DateField(widget=forms.DateInput(format='%Y-%m-%d', attrs={'type':'date'}))
    departure = forms.DateField(widget=forms.DateInput(format='%Y-%m-%d', attrs={'type':'date'}))
    guest_count = forms.IntegerField(min_value=1, max_value=2147483647, label='Guests')

    def clean(self):
        data = super().clean()
        start, end = data.get('arrival'), data.get('departure')
        if start and start < timezone.localdate():
            self.add_error('arrival','Choose today or a later date.')
        if start and end and end <= start:
            self.add_error('departure','Departure must be after arrival.')
        return data


class Booking(Dates):
    guest = forms.ModelChoiceField(queryset=Guest.objects.order_by('last_name','first_name'))
    room = forms.ModelChoiceField(queryset=Room.objects.select_related('room_type').order_by('room_number'))
    quoted_rate = forms.DecimalField(widget=forms.HiddenInput, required=False)
    field_order = ['guest','arrival','departure','guest_count','room','quoted_rate']

    def __init__(self, *args, booking=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['guest'].label_from_instance = lambda g: f'{g.first_name} {g.last_name} (#{g.pk})'
        self.fields['guest'].disabled = booking is not None
        self.fields['room'].label_from_instance = lambda r: (
            f'{r.room_number} · {r.room_type.name} · {r.room_type.capacity} guests · '
            f'TRY {booking.agreed_rate if booking else r.room_type.price_per_night}/night'
        )


class Search(forms.Form):
    q = forms.CharField(required=False, label='Reference or guest', max_length=100)
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={'type':'date'}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={'type':'date'}))
    status = forms.ChoiceField(required=False,choices=[('', 'All statuses'),*Reservation.Status.choices])

    def clean(self):
        data = super().clean()
        if data.get('start') and data.get('end') and data['end'] < data['start']:
            self.add_error('end','Choose an end date on or after the start date.')
        return data
