from django import forms
from django.contrib.auth.models import User
from .models import Driver


class UserRegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['username', 'email', 'password']


from .models import Driver, VehicleDocument, BusRoute

class DriverRegisterForm(forms.ModelForm):
    vehicle_documents = forms.FileField(widget=forms.ClearableFileInput(attrs={'multiple': True}), required=False)
    seat_count = forms.IntegerField(min_value=1, max_value=100, initial=25)
    route = forms.ModelChoiceField(queryset=BusRoute.objects.all(), required=False, help_text="Select a route assigned by admin.")

    class Meta:
        model = Driver
        fields = ['phone', 'vehicle_number', 'seat_count', 'route']
