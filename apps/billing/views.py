"""Страницы тарифов и оплаты."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from billing import services


@login_required
@require_GET
def tariffs_page(request):
    return render(request, "billing/tariffs.html", {
        "page_title": "Тарифы",
        "page_eyebrow": "Тарифы и подписка",
        "active_nav": "tariffs",
    })


@login_required
@require_GET
def checkout_page(request, invoice_id):
    invoice, err = services.invoice_for(request.user, invoice_id)
    if err:
        messages.error(request, err)
        return redirect("tariffs")
    return render(request, "billing/checkout.html", {
        "page_title": "Оплата подписки",
        "page_eyebrow": "Тарифы и подписка",
        "active_nav": "tariffs",
        "invoice": invoice,
        "org": invoice.org,
        "plan": services.plan_map().get(invoice.plan_code),
    })


@login_required
@require_POST
def checkout_pay(request, invoice_id):
    invoice, err = services.pay_invoice(request.user, invoice_id)
    if err:
        messages.error(request, err)
        return redirect("tariffs")
    plan = services.plan_map().get(invoice.plan_code)
    label = plan.label if plan else invoice.plan_code
    messages.success(
        request,
        f"Счёт {invoice.number} оплачен — тариф «{label}» активирован.",
    )
    return redirect(f"{reverse('tariffs')}?org={invoice.org_id}")


@login_required
@require_POST
def checkout_cancel(request, invoice_id):
    invoice, err = services.cancel_invoice(request.user, invoice_id)
    if err:
        messages.error(request, err)
        return redirect("tariffs")
    messages.info(request, f"Счёт {invoice.number} отменён.")
    return redirect(f"{reverse('tariffs')}?org={invoice.org_id}")
