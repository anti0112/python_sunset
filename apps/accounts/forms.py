"""Формы входа, регистрации и профиля."""
from django import forms
from django.contrib.auth import get_user_model

AVATARS = ["🐍", "🦊", "🐼", "🐧", "🦉", "🐉", "🤖", "👾", "🧙", "🥷", "🧑‍🚀", "🦄"]


class LoginForm(forms.Form):
    nick = forms.CharField(
        label="Никнейм", max_length=40,
        widget=forms.TextInput(attrs={"placeholder": "Пифагор", "autocomplete": "username", "class": "form-input"}),
    )
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(attrs={"placeholder": "••••••", "autocomplete": "current-password", "class": "form-input"}),
    )


class RegisterForm(LoginForm):
    password2 = forms.CharField(
        label="Повтори пароль",
        widget=forms.PasswordInput(attrs={"placeholder": "••••••", "autocomplete": "new-password", "class": "form-input"}),
    )
    avatar = forms.ChoiceField(
        label="Выбери аватар", choices=[(a, a) for a in AVATARS], initial="🐍",
        required=False, widget=forms.RadioSelect,
    )

    def clean_nick(self):
        nick = self.cleaned_data["nick"].strip()
        User = get_user_model()
        if User.objects.filter(nick__iexact=nick).exists():
            raise forms.ValidationError("Этот ник уже занят")
        return nick

    def clean(self):
        data = super().clean()
        if data.get("password") and data.get("password2") != data.get("password"):
            self.add_error("password2", "Пароли не совпадают")
        return data


class ProfileForm(forms.Form):
    avatar = forms.CharField(max_length=8, label="Аватар")
    hero_class = forms.CharField(max_length=40, label="Класс героя")
