from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password

from .models import Event

User = get_user_model()


class RegisterForm(forms.Form):
    full_name = forms.CharField(label="Ім’я", max_length=255)
    email = forms.EmailField(label="Email")
    password1 = forms.CharField(label="Пароль", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Підтвердження пароля", widget=forms.PasswordInput)
    request_manager = forms.BooleanField(label="Хочу бути менеджером", required=False)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username__iexact=email).exists():
            raise ValidationError("Такий email вже зареєстрований.")
        return email

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Паролі не співпадають.")
        if p1:
            try:
                validate_password(p1)
            except ValidationError as e:
                self.add_error("password1", e)
        return cleaned

    def save(self):
        full_name = self.cleaned_data["full_name"].strip()
        email = self.cleaned_data["email"].strip().lower()
        password = self.cleaned_data["password1"]
        request_manager = self.cleaned_data["request_manager"]

        user = User.objects.create_user(username=email, email=email, password=password)

        # профіль або вже є з сигналу, або доб’ємо
        profile = getattr(user, "profile", None)
        if not profile:
            from .models import Profile
            profile, _ = Profile.objects.get_or_create(user=user)

        profile.full_name = full_name
        profile.manager_requested = request_manager
        profile.manager_approved = False
        profile.save()

        return user


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "description", "date", "location", "seats_total", "image", "image_url"]
        widgets = {
            "date": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date"].input_formats = ["%Y-%m-%dT%H:%M"]
