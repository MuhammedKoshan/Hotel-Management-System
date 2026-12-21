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


class RoomForm(forms.ModelForm):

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

        self.fields['room_type'].queryset = (
            RoomType.objects.all().order_by('name')
        )

        self.fields['room_type'].empty_label = (
            'Select room type'
        )