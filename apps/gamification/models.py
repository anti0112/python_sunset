"""Игровой слой: магазин, инвентарь, достижения, квесты, рейд, навыки."""
from django.conf import settings
from django.db import models


class Product(models.Model):
    id = models.CharField(max_length=60, primary_key=True)
    name = models.CharField(max_length=120)
    icon = models.CharField(max_length=8, default="🎁")
    category = models.CharField(max_length=40, blank=True, default="")
    rarity = models.CharField(max_length=20, blank=True, default="common")
    price = models.IntegerField(default=0)
    effect = models.JSONField(default=dict, blank=True)
    description = models.TextField(blank=True, default="")
    order_idx = models.IntegerField(default=0)

    class Meta:
        db_table = "products"
        ordering = ["order_idx", "id"]

    def __str__(self):
        return self.name


class Inventory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, db_column="product_id")
    qty = models.IntegerField(default=1)
    acquired_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "inventory"
        constraints = [models.UniqueConstraint(fields=["user", "product"], name="uniq_inventory")]


class Achievement(models.Model):
    code = models.CharField(max_length=80, primary_key=True)
    name = models.CharField(max_length=160)
    icon = models.CharField(max_length=8, default="🏆")
    description = models.TextField(blank=True, default="")
    metric = models.CharField(max_length=40, blank=True, default="")
    target = models.IntegerField(default=1)
    reward_xp = models.IntegerField(default=50)

    class Meta:
        db_table = "achievements"

    def __str__(self):
        return self.name


class UserAchievement(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    achievement = models.ForeignKey(
        Achievement, on_delete=models.CASCADE, to_field="code", db_column="code", related_name="unlocks"
    )
    unlocked_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "user_achievements"
        constraints = [models.UniqueConstraint(fields=["user", "achievement"], name="uniq_user_achievement")]


class Quest(models.Model):
    code = models.CharField(max_length=80, primary_key=True)
    title = models.CharField(max_length=160)
    icon = models.CharField(max_length=8, default="🎯")
    description = models.TextField(blank=True, default="")
    metric = models.CharField(max_length=40, blank=True, default="")
    target = models.IntegerField(default=1)
    reward_xp = models.IntegerField(default=0)
    reward_gold = models.IntegerField(default=0)
    reward_item = models.CharField(max_length=60, blank=True, default="")
    difficulty = models.CharField(max_length=20, blank=True, default="easy")

    class Meta:
        db_table = "quests"

    def __str__(self):
        return self.title


class UserQuest(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    quest = models.ForeignKey(Quest, on_delete=models.CASCADE, to_field="code", db_column="code", related_name="progress")
    progress = models.IntegerField(default=0)
    claimed = models.BooleanField(default=False)

    class Meta:
        db_table = "user_quests"
        constraints = [models.UniqueConstraint(fields=["user", "quest"], name="uniq_user_quest")]


class Daily(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    day = models.CharField(max_length=20)
    data = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "dailies"
        constraints = [models.UniqueConstraint(fields=["user", "day"], name="uniq_daily")]


class Raid(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=120, blank=True, default="")
    icon = models.CharField(max_length=8, default="🐲")
    hp_max = models.IntegerField(default=10000)
    hp = models.IntegerField(default=10000)
    generation = models.IntegerField(default=1)
    updated_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "raid"

    def __str__(self):
        return self.name or "Рейд-босс"


class RaidHit(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    damage = models.IntegerField(default=0)
    kills = models.IntegerField(default=0)

    class Meta:
        db_table = "raid_hits"
        constraints = [models.UniqueConstraint(fields=["user"], name="uniq_raid_hit")]


class UserSkill(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    skill = models.CharField(max_length=80)
    attempts = models.IntegerField(default=0)
    correct = models.IntegerField(default=0)
    seconds = models.IntegerField(default=0)
    updated_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "user_skills"
        constraints = [models.UniqueConstraint(fields=["user", "skill"], name="uniq_user_skill")]


class Snippet(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    title = models.CharField(max_length=160, blank=True, default="")
    code = models.TextField(blank=True, default="")
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "snippets"
        ordering = ["-id"]
