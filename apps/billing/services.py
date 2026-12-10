"""Логика тарифов, счетов и подписок организаций.

Оплата пока демонстрационная: счёт создаётся и оплачивается нажатием кнопки,
провайдер подключается позже через поле `provider` у счёта.
"""
from datetime import date, timedelta

from django.db import transaction

from billing.models import BillingEvent, Invoice, Plan, Subscription
from billing.plans import DEFAULT_PLANS
from core.utils import now_iso
from organizations.models import PLAN_LIMITS, ROLES
from organizations.services import memberships, usage


def _today():
    return date.today()


def _iso(value):
    return value.isoformat() if value else ""


def ensure_plans():
    """Идемпотентно создаёт тарифы по умолчанию. Существующие не перезаписывает."""
    created = 0
    for spec in DEFAULT_PLANS:
        defaults = {key: value for key, value in spec.items() if key != "code"}
        defaults["created_at"] = now_iso()
        _, made = Plan.objects.get_or_create(code=spec["code"], defaults=defaults)
        created += 1 if made else 0
    return created


def plan_map():
    ensure_plans()
    return {
        plan.code: plan
        for plan in Plan.objects.filter(is_active=True).order_by("order_idx", "id")
    }


def plan_payload(plan):
    return {
        "code": plan.code,
        "label": plan.label,
        "tagline": plan.tagline,
        "priceMonthly": plan.price_monthly,
        "priceYearly": plan.price_yearly,
        "currency": plan.currency,
        "teachers": plan.teachers,
        "classes": plan.classes,
        "students": plan.students,
        "features": list(plan.features or []),
        "isFree": plan.price_monthly == 0,
        "orderIdx": plan.order_idx,
    }


def ensure_subscription(org):
    today = _today()
    sub, _ = Subscription.objects.get_or_create(
        org=org,
        defaults={
            "plan_code": org.plan or "pilot",
            "status": "active",
            "started_at": now_iso(),
            "current_period_start": today,
            "current_period_end": today + timedelta(days=30),
            "updated_at": now_iso(),
        },
    )
    return sub


def sync_plan(user, org, code, action="plan_changed", note="", period_days=30):
    """Переводит организацию и подписку на тариф `code`."""
    plans = plan_map()
    if code not in plans:
        return None, "Неизвестный тариф"
    sub = ensure_subscription(org)
    old = sub.plan_code or org.plan or "pilot"
    today = _today()
    period_days = max(1, int(period_days or 30))
    with transaction.atomic():
        if org.plan != code:
            org.plan = code
            org.save(update_fields=["plan"])
        sub.plan_code = code
        sub.status = "active"
        sub.canceled_at = ""
        sub.trial_ends_at = None
        sub.current_period_start = today
        sub.current_period_end = today + timedelta(days=period_days)
        if note:
            sub.note = note[:200]
        sub.updated_at = now_iso()
        sub.save()
        if old != code:
            BillingEvent.objects.create(
                org=org,
                user=user if getattr(user, "is_authenticated", False) else None,
                action=action,
                from_plan=old,
                to_plan=code,
                payload={"demo": True},
                created_at=now_iso(),
            )
    return sub, None


def _subscription_payload(sub, plan):
    days_left = None
    if sub.current_period_end:
        days_left = (sub.current_period_end - _today()).days
    return {
        "planCode": sub.plan_code,
        "planLabel": plan["label"] if plan else sub.plan_code,
        "status": sub.status,
        "statusLabel": sub.status_label,
        "startedAt": sub.started_at,
        "periodStart": _iso(sub.current_period_start),
        "periodEnd": _iso(sub.current_period_end),
        "trialEndsAt": _iso(sub.trial_ends_at),
        "daysLeft": days_left,
        "note": sub.note,
    }


def invoice_payload(invoice, plan=None):
    return {
        "id": invoice.id,
        "number": invoice.number,
        "planCode": invoice.plan_code,
        "planLabel": plan.label if plan else invoice.plan_code,
        "amount": invoice.amount,
        "currency": invoice.currency,
        "periodDays": invoice.period_days,
        "status": invoice.status,
        "statusLabel": invoice.status_label,
        "provider": invoice.provider,
        "createdAt": invoice.created_at,
        "paidAt": invoice.paid_at,
        "url": f"/tariffs/checkout/{invoice.id}/",
    }


def _org_brief(member, plans):
    org = member.org
    plan = plans.get(org.plan)
    return {
        "id": org.id,
        "name": org.name,
        "slug": org.slug,
        "isPersonal": bool(org.is_personal),
        "planCode": org.plan or "pilot",
        "planLabel": plan.label if plan else (org.plan or "pilot"),
        "role": member.role,
        "roleLabel": ROLES.get(member.role, member.role),
        "canManage": member.role == "owner" and not org.is_personal,
    }


def _empty_overview(user, plans):
    return {
        "orgs": [],
        "org": None,
        "subscription": None,
        "plans": [{**plan_payload(plan), "current": False} for plan in plans.values()],
        "invoices": [],
        "usage": {"teachers": 0, "classes": 0, "students": 0},
        "limits": dict(PLAN_LIMITS["pilot"]),
        "overLimit": {"teachers": False, "classes": False, "students": False},
        "canManage": False,
        "isPersonal": False,
        "role": None,
        "roleLabel": "",
        "demoMode": True,
    }


def invoices_for(org_id, limit=12):
    rows = Invoice.objects.filter(org_id=org_id).select_related("org")[:limit]
    plans = plan_map()
    return [invoice_payload(row, plans.get(row.plan_code)) for row in rows]


def overview(user, org_id=None):
    """Данные страницы тарифов: организация, подписка, лимиты и каталог планов."""
    plans = plan_map()
    rows = [
        member for member in memberships(user).select_related("org")
        if member.org.status == "active"
    ]

    if org_id:
        try:
            oid = int(org_id)
        except (TypeError, ValueError):
            return None, "Организация не найдена"
        match = next((m for m in rows if m.org_id == oid), None)
        if match is None:
            return None, "Нет доступа к организации"
    elif not rows:
        return _empty_overview(user, plans), None
    else:
        match = (
            next((m for m in rows if m.role == "owner" and not m.org.is_personal), None)
            or next((m for m in rows if not m.org.is_personal), None)
            or rows[0]
        )

    org = match.org
    plans_by_code = plans
    sub = ensure_subscription(org)
    if org.plan in plans_by_code and sub.plan_code != org.plan:
        sub, _ = sync_plan(user, org, org.plan, action="sync")

    plan = plans_by_code.get(org.plan) or plans_by_code.get(sub.plan_code)
    limits = plan_payload(plan) if plan else dict(PLAN_LIMITS["pilot"])
    counts = usage(org.id)
    over = {
        key: counts[key] > limits[key]
        for key in ("teachers", "classes", "students")
    }
    plan_key = org.plan or sub.plan_code or "pilot"
    orgs = [_org_brief(member, plans_by_code) for member in rows]
    orgs.sort(key=lambda row: (row["isPersonal"], row["id"]))

    return {
        "orgs": orgs,
        "org": _org_brief(match, plans_by_code),
        "subscription": _subscription_payload(sub, plan_payload(plan) if plan else None),
        "plans": [
            {**plan_payload(item), "current": item.code == plan_key}
            for item in plans_by_code.values()
        ],
        "invoices": invoices_for(org.id),
        "usage": counts,
        "limits": limits,
        "overLimit": over,
        "canManage": match.role == "owner" and not org.is_personal,
        "isPersonal": bool(org.is_personal),
        "role": match.role,
        "roleLabel": ROLES.get(match.role, match.role),
        "demoMode": True,
    }, None


def _owner_member(user, org_id):
    try:
        oid = int(org_id)
    except (TypeError, ValueError):
        return None, "Организация не найдена"
    member = memberships(user).select_related("org").filter(org_id=oid).first()
    if member is None or member.org.status != "active":
        return None, "Нет доступа к организации"
    if member.role != "owner":
        return None, "Менять тариф может только владелец организации"
    if member.org.is_personal:
        return None, "Личный кабинет всегда на бесплатном тарифе"
    return member, None


def _number(invoice):
    if not invoice.number:
        invoice.number = f"PQ-{invoice.created_at[:4] or _today().year}-{invoice.id:04d}"
        invoice.save(update_fields=["number"])
    return invoice


def create_invoice(user, org_id, code):
    """Создаёт (или возвращает уже открытый) счёт на оплату тарифа."""
    member, err = _owner_member(user, org_id)
    if err:
        return None, err
    plan = plan_map().get(code)
    if plan is None:
        return None, "Неизвестный тариф"
    if plan.price_monthly <= 0:
        return None, "Бесплатный тариф не требует оплаты"

    org = member.org
    existing = Invoice.objects.filter(
        org=org, plan_code=code, status="open"
    ).order_by("-id").first()
    if existing:
        return _number(existing), None

    with transaction.atomic():
        invoice = Invoice.objects.create(
            org=org,
            plan_code=code,
            amount=plan.price_monthly,
            currency=plan.currency,
            period_days=30,
            status="open",
            provider="demo",
            created_by=user if getattr(user, "is_authenticated", False) else None,
            created_at=now_iso(),
        )
        _number(invoice)
        BillingEvent.objects.create(
            org=org,
            user=invoice.created_by,
            action="invoice_created",
            from_plan=org.plan or "pilot",
            to_plan=code,
            payload={"invoice": invoice.id, "number": invoice.number, "amount": invoice.amount},
            created_at=now_iso(),
        )
    return invoice, None


def invoice_for(user, invoice_id):
    """Счёт, доступный владельцу организации."""
    try:
        invoice = Invoice.objects.select_related("org").filter(id=int(invoice_id)).first()
    except (TypeError, ValueError):
        invoice = None
    if invoice is None:
        return None, "Счёт не найден"
    role = memberships(user).filter(org_id=invoice.org_id).values_list("role", flat=True).first()
    if role != "owner" or invoice.org.is_personal:
        return None, "Нет доступа к счёту"
    return invoice, None


def pay_invoice(user, invoice_id):
    """Демо-оплата счёта: активирует тариф и продлевает подписку."""
    invoice, err = invoice_for(user, invoice_id)
    if err:
        return None, err
    if invoice.status == "paid":
        return None, "Счёт уже оплачен"
    if invoice.status != "open":
        return None, "Счёт отменён"

    org = invoice.org
    if org.status != "active":
        return None, "Организация архивная"
    plans = plan_map()
    plan = plans.get(invoice.plan_code)
    if plan is None:
        return None, "Тариф больше недоступен"

    note = f"Оплачен счёт {invoice.number}"
    old_plan = org.plan or "pilot"
    with transaction.atomic():
        sub, err = sync_plan(
            user, org, invoice.plan_code,
            action="plan_changed", note=note, period_days=invoice.period_days,
        )
        if err:
            return None, err

        invoice.status = "paid"
        invoice.paid_at = now_iso()
        invoice.save(update_fields=["status", "paid_at"])
        BillingEvent.objects.create(
            org=org,
            user=user if getattr(user, "is_authenticated", False) else None,
            action="payment",
            from_plan=old_plan,
            to_plan=invoice.plan_code,
            payload={
                "invoice": invoice.id,
                "number": invoice.number,
                "amount": invoice.amount,
                "provider": invoice.provider,
            },
            created_at=now_iso(),
        )

    from community.services import notify

    notify(
        org.owner_id,
        "billing",
        "Подписка оплачена",
        f"Тариф «{plan.label}» активен до {_iso(sub.current_period_end)}.",
        "/tariffs/",
    )
    return invoice, None


def cancel_invoice(user, invoice_id):
    invoice, err = invoice_for(user, invoice_id)
    if err:
        return None, err
    if invoice.status == "paid":
        return None, "Оплаченный счёт нельзя отменить"
    if invoice.status != "open":
        return None, "Счёт уже отменён"
    invoice.status = "canceled"
    invoice.save(update_fields=["status"])
    BillingEvent.objects.create(
        org=invoice.org,
        user=user if getattr(user, "is_authenticated", False) else None,
        action="invoice_canceled",
        from_plan=invoice.org.plan or "pilot",
        to_plan=invoice.plan_code,
        payload={"invoice": invoice.id, "number": invoice.number},
        created_at=now_iso(),
    )
    return invoice, None


def change_plan(user, org_id, code):
    """Смена тарифа: бесплатный — сразу, платный — через счёт на оплату."""
    member, err = _owner_member(user, org_id)
    if err:
        return None, err
    plans = plan_map()
    plan = plans.get(code)
    if plan is None:
        return None, "Неизвестный тариф"

    if plan.price_monthly > 0:
        invoice, err = create_invoice(user, member.org_id, code)
        if err:
            return None, err
        return {"redirect": f"/tariffs/checkout/{invoice.id}/"}, None

    sub, err = sync_plan(user, member.org, code)
    if err:
        return None, err
    return overview(user, member.org_id)
