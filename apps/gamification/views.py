"""Магазин, инвентарь, квесты и рейтинг."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from accounts.services import public_user
from gamification import services


@login_required
@require_GET
def shop(request):
    data = services.shop_items(request.user)
    return render(request, "gamification/shop.html", {
        "items": data["items"], "next_unlock": data["next_unlock"],
        "lessons_done": data["lessons_done"],
        "bonuses": services.equipped_bonuses(request.user),
        "page_title": "Магазин", "page_eyebrow": "Снаряжение героя", "active_nav": "shop",
    })


@login_required
@require_POST
def shop_buy(request):
    try:
        result = services.buy_product(request.user, request.POST.get("product_id", ""))
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Куплено: {result['product'].icon} {result['product'].name}")
        for item in result["unlocked"]:
            messages.info(request, f"Достижение: {item['icon']} {item['name']} (+{item['xp']} XP)")
    return redirect("shop")


@login_required
@require_GET
def inventory(request):
    data = services.inventory_items(request.user)
    return render(request, "gamification/inventory.html", {
        "items": data["items"], "equipped": data["equipped"],
        "bonuses": data["bonuses"], "pet_progress": data["pet_progress"],
        "achievements": services.achievements(request.user),
        "page_title": "Инвентарь", "page_eyebrow": "Коллекция героя", "active_nav": "inventory",
    })


@login_required
@require_POST
def inventory_use(request):
    try:
        result = services.use_item(request.user, request.POST.get("product_id", ""))
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, result["message"])
    return redirect("inventory")


@login_required
@require_POST
def quest_claim(request):
    try:
        rewards = services.claim_daily(request.user, request.POST.get("code", ""))
        messages.success(
            request, f"Награда получена: +{rewards['xp']} XP, +{rewards['gold']} золота"
        )
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect(request.POST.get("next") or "dashboard")


@login_required
@require_POST
def quest_chest(request):
    try:
        rewards = services.claim_daily_chest(request.user)
        messages.success(
            request,
            f"Сундук открыт: +{rewards['xp']} XP, +{rewards['gold']} золота, +{rewards['gems']} гемов",
        )
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("dashboard")


@login_required
@require_POST
def campaign_claim(request):
    try:
        rewards = services.claim_quest(request.user, request.POST.get("code", ""))
        messages.success(
            request, f"Квест сдан: +{rewards['xp']} XP, +{rewards['gold']} золота"
        )
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect(request.POST.get("next") or "dashboard")


@require_GET
def leaderboard(request):
    data = services.leaderboard(
        request.user if request.user.is_authenticated else None
    )
    return render(request, "gamification/leaderboard.html", {
        "leaders": data["leaders"], "me": data["me"], "total": data["total"],
        "page_title": "Рейтинг", "page_eyebrow": "Герои Python Quest",
        "active_nav": "leaderboard",
    })


@login_required
@require_GET
def achievements(request):
    return render(request, "gamification/achievements.html", {
        "achievements": services.achievements(request.user),
        "profile": public_user(request.user, extra=False),
        "page_title": "Достижения", "page_eyebrow": "Коллекция наград",
        "active_nav": "profile",
    })
