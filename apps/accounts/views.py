"""Вход, регистрация, гость, выход и профиль."""
import secrets

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from accounts.forms import AVATARS, LoginForm, ProfileForm, RegisterForm
from accounts.services import public_user
from gamification import services as game
from organizations.services import ensure_personal_org


def _next_url(request):
    target = request.POST.get("next") or request.GET.get("next") or ""
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return reverse("dashboard")


@require_GET
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "accounts/login.html", {
        "form": LoginForm(), "register_form": RegisterForm(),
        "avatars": AVATARS, "next": request.GET.get("next", ""),
        "page_title": "Вход",
    })


@require_POST
def login_submit(request):
    form = LoginForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Проверь ник и пароль")
        return render(request, "accounts/login.html", {
            "form": form, "register_form": RegisterForm(), "avatars": AVATARS,
            "next": request.POST.get("next", ""), "page_title": "Вход",
        }, status=400)
    user = authenticate(
        request, username=form.cleaned_data["nick"], password=form.cleaned_data["password"]
    )
    if user is None:
        messages.error(request, "Неверный ник или пароль")
        return render(request, "accounts/login.html", {
            "form": form, "register_form": RegisterForm(), "avatars": AVATARS,
            "next": request.POST.get("next", ""), "page_title": "Вход",
        }, status=400)
    login(request, user)
    ensure_personal_org(user)
    messages.success(request, f"С возвращением, {user.nick}!")
    return redirect(_next_url(request))


@require_POST
def register_submit(request):
    form = RegisterForm(request.POST)
    if not form.is_valid():
        return render(request, "accounts/login.html", {
            "form": LoginForm(), "register_form": form, "avatars": AVATARS,
            "next": request.POST.get("next", ""), "page_title": "Регистрация",
            "tab": "register",
        }, status=400)
    User = get_user_model()
    user = User.objects.create_user(
        form.cleaned_data["nick"], form.cleaned_data["password"],
        avatar=form.cleaned_data.get("avatar") or "🐍", hero_class="Питонист",
    )
    login(request, user)
    ensure_personal_org(user)
    messages.success(request, "Аккаунт создан. Добро пожаловать в Python Quest!")
    return redirect(_next_url(request))


@require_POST
def guest_submit(request):
    User = get_user_model()
    nick = f"Гость_{secrets.token_hex(2).upper()}"
    while User.objects.filter(nick=nick).exists():
        nick = f"Гость_{secrets.token_hex(2).upper()}"
    user = User.objects.create_user(nick, None, avatar="👤", hero_class="Гость", is_guest=True)
    login(request, user)
    messages.info(request, "Гостевой вход: прогресс сохранится, пока ты не выйдешь.")
    return redirect("dashboard")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("home")


@require_GET
def me(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Требуется вход"}, status=401)
    return JsonResponse({"user": public_user(request.user)})


@require_GET
def profile(request):
    if not request.user.is_authenticated:
        return redirect(f"{reverse('login')}?next={request.path}")
    return render(request, "accounts/profile.html", {
        "form": ProfileForm(initial={"avatar": request.user.avatar, "hero_class": request.user.hero_class}),
        "avatars": AVATARS, "page_title": "Профиль", "page_eyebrow": "Твой герой",
        "active_nav": "profile", "profile": public_user(request.user),
        "achievements": game.achievements(request.user),
        "heatmap": game.heatmap(request.user),
        "counters": request.user.counters or {},
    })


@require_POST
def profile_save(request):
    if not request.user.is_authenticated:
        return redirect("login")
    form = ProfileForm(request.POST)
    if form.is_valid():
        request.user.avatar = form.cleaned_data["avatar"][:8]
        request.user.hero_class = form.cleaned_data["hero_class"][:40]
        request.user.save(update_fields=["avatar", "hero_class"])
        messages.success(request, "Профиль обновлён")
    else:
        messages.error(request, "Не удалось сохранить профиль")
    return redirect("profile")
