"""URL игрового слоя."""
from django.urls import path

from . import views

urlpatterns = [
    path("shop/", views.shop, name="shop"),
    path("shop/buy/", views.shop_buy, name="shop_buy"),
    path("inventory/", views.inventory, name="inventory"),
    path("inventory/use/", views.inventory_use, name="inventory_use"),
    path("quests/claim/", views.quest_claim, name="quest_claim"),
    path("quests/campaign/claim/", views.campaign_claim, name="campaign_claim"),
    path("quests/chest/", views.quest_chest, name="quest_chest"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("achievements/", views.achievements, name="achievements"),
]
