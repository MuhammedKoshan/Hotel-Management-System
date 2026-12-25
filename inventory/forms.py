from django import forms
from .models import RoomType, Room


class RoomTypeForm(forms.ModelForm):

    capacity = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter capacity',
        })
    )

    class Meta:
        model = RoomType

        fields = [
            'name',
            'capacity',
            'price_per_night',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter room type name',
            }),

            'price_per_night': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'step': '0.01',
                'placeholder': 'Enter price per night',
            }),
        }


    def clean_capacity(self):
        capacity = self.cleaned_data["capacity"]
        if self.instance.pk and self.instance.rooms.filter(
            reservations__status__in=["Confirmed", "Checked-in"],
            reservations__guest_count__gt=capacity,
        ).exists():
            raise forms.ValidationError("An active reservation requires more capacity.")
        return capacity


class RoomForm(forms.ModelForm):
    def clean_status(self):
        status = self.cleaned_data["status"]
        old = self.instance.status
        if status != old and (old != "Available" or status != "Cleaning"):
            raise forms.ValidationError("Use check-in, checkout or the cleaning checklist to change this status.")
        return status

    def clean_room_type(self):
        kind = self.cleaned_data["room_type"]
        if self.instance.pk:
            kind = RoomType.objects.select_for_update().get(pk=kind.pk)
            if self.instance.reservations.filter(
                status__in=["Confirmed", "Checked-in"], guest_count__gt=kind.capacity
            ).exists():
                raise forms.ValidationError("An active reservation requires more capacity.")
        return kind


    class Meta:
        model = Room

        fields = [
            'room_number',
            'room_type',
            'status',
        ]

        widgets = {
            'room_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter room number',
            }),

            'room_type': forms.Select(attrs={
                'class': 'form-control',
            }),

            'status': forms.Select(attrs={
                'class': 'form-control',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        current = self.instance.status
        self.fields["status"].choices = [(current, current)]
        if current == "Available":
            self.fields["status"].choices.append(("Cleaning", "Request cleaning"))

        self.fields['room_type'].queryset = (
            RoomType.objects.all().order_by('name')
        )

        self.fields['room_type'].empty_label = (
            'Select room type'
        )