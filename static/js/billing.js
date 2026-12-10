/* Python Quest — тарифы и подписки организаций (демо-режим без оплаты) */
(function () {
  const { $, esc, toast, fmt, confirm } = window.UI;
  const PQ = window.PQ;

  let data = null;
  let currentOrg = 0;
  let busy = false;

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    if (!PQ.user) {
      $('#billing-root').innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🔐</div><div class="empty-title">Войди в аккаунт</div>
        <p>Тариф и подписка привязаны к организации в твоём профиле.</p>
        <a class="btn btn-coral" href="/login/?next=/tariffs/">Войти</a>
      </div></div>`;
      return;
    }
    currentOrg = Number(PQ.params().get('org') || 0) || 0;
    document.addEventListener('click', onClick);
    document.addEventListener('change', onChange);
    await load();
  }

  async function load() {
    const root = $('#billing-root');
    try {
      const query = currentOrg ? '?org=' + currentOrg : '';
      data = await PQ.get('/api/billing' + query);
      if (data.org) currentOrg = data.org.id;
      render();
    } catch (e) {
      root.innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🚫</div><div class="empty-title">Тарифы недоступны</div>
        <p>${esc(e.message)}</p>
        <a class="btn btn-coral" href="/orgs/">← К команде</a>
      </div></div>`;
    }
  }

  function render() {
    if (!data) return;
    const root = $('#billing-root');
    if (!data.org) {
      root.innerHTML = noOrg(data);
      return;
    }
    root.innerHTML = [
      head(data),
      currentCard(data),
      invoicesBlock(data),
      plansGrid(data),
    ].join('');
  }

  function noOrg(data) {
    return `<div class="card"><div class="empty-state">
      <div class="ico">🏢</div><div class="empty-title">Пока нет организации</div>
      <p>Тарифы действуют для команд преподавателей. Создай организацию — и сможешь выбрать план.</p>
      <a class="btn btn-coral" href="/orgs/">Создать организацию</a>
    </div></div>` + plansGrid(data);
  }

  function head(data) {
    const options = (data.orgs || []).map(o =>
      `<option value="${o.id}"${o.id === data.org.id ? ' selected' : ''}>${esc(o.name)}${o.isPersonal ? ' · личный' : ''}</option>`
    ).join('');
    return `<div class="billing-head">
      <div class="row" style="gap:8px;flex-wrap:wrap;align-items:center">
        <span class="tag ${data.org.isPersonal ? 'soft' : 'coral'}">${esc(data.org.roleLabel || 'Участник')}</span>
        ${(data.orgs || []).length > 1
          ? `<select class="form-select billing-org" id="billing-org" aria-label="Организация">${options}</select>`
          : `<b style="font-family:var(--font-display)">${esc(data.org.name)}</b>`}
        ${data.org.isPersonal ? '<span class="tag soft">личный кабинет</span>' : ''}
      </div>
      <a class="tiny" style="color:var(--coral);font-weight:800" href="/orgs/">🧑‍🏫 Команда →</a>
    </div>`;
  }

  function currentCard(data) {
    const sub = data.subscription || {};
    const org = data.org;
    const plan = (data.usage && data.limits) ? data.limits : {};
    const usage = data.usage || {};
    const over = data.overLimit || {};
    return `<section class="card billing-current">
      <div class="card-head">
        <h2>💳 Текущий тариф</h2>
        <span class="tag ${sub.status === 'active' ? 'mint' : 'yellow'}">${esc(sub.statusLabel || 'Активна')}</span>
      </div>
      <div class="row" style="gap:8px;flex-wrap:wrap;margin-bottom:12px">
        <span class="tag coral">${esc(sub.planLabel || 'Пилот')}</span>
        ${sub.periodEnd ? `<span class="tag soft">до ${esc(sub.periodEnd)}</span>` : ''}
        ${sub.daysLeft != null ? `<span class="tag soft">${sub.daysLeft} дн.</span>` : ''}
        ${org.isPersonal ? '<span class="tag soft">бесплатно навсегда</span>' : ''}
      </div>
      <p class="billing-note">🛈 Демо-режим: реальные платежи не проводятся. Платные тарифы оформляются через счёт, оплата подтверждается на странице счёта.</p>
      <div class="usage-list">
        ${usageRow('Преподаватели', usage.teachers, plan.teachers, over.teachers)}
        ${usageRow('Классы', usage.classes, plan.classes, over.classes)}
        ${usageRow('Ученики', usage.students, plan.students, over.students)}
      </div>
      ${Object.values(over).some(Boolean)
        ? '<p class="tiny" style="color:var(--coral);font-weight:800;margin-top:10px">Лимиты превышены: новые участники и классы не добавляются сверх тарифа.</p>'
        : ''}
    </section>`;
  }

  function usageRow(label, value, limit, isOver) {
    const used = Number(value || 0);
    const max = Number(limit || 0);
    const pct = max > 0 ? Math.min(100, Math.round(used / max * 100)) : 0;
    return `<div class="usage-row">
      <div class="usage-top"><b>${esc(label)}</b><span class="${isOver ? 'over' : ''}">${fmt(used)} / ${fmt(max)}</span></div>
      <div class="progress"><i style="width:${pct}%"></i></div>
    </div>`;
  }

  function invoicesBlock(data) {
    const rows = data.invoices || [];
    if (!rows.length) return '';
    return `<section class="card billing-invoices">
      <div class="card-head"><h2>🧾 История счетов</h2><span class="tag soft">${rows.length}</span></div>
      <div class="table-wrap"><table class="table">
        <thead><tr><th>Счёт</th><th>Тариф</th><th>Сумма</th><th>Статус</th><th></th></tr></thead>
        <tbody>${rows.map(invoiceRow).join('')}</tbody>
      </table></div>
    </section>`;
  }

  function invoiceRow(inv) {
    const tone = inv.status === 'paid' ? 'mint' : inv.status === 'open' ? 'yellow' : 'soft';
    const action = inv.status === 'open'
      ? `<a class="btn btn-sm btn-coral" href="${esc(inv.url)}">Оплатить</a>`
      : inv.status === 'paid'
        ? `<span class="tiny muted">${esc((inv.paidAt || '').slice(0, 10))}</span>`
        : '';
    return `<tr>
      <td><b>${esc(inv.number || '—')}</b>
        <div class="tiny muted">${esc((inv.createdAt || '').slice(0, 10))}</div></td>
      <td>${esc(inv.planLabel || inv.planCode)}</td>
      <td>${fmt(inv.amount)} ${esc(inv.currency || 'RUB')}</td>
      <td><span class="tag ${tone}">${esc(inv.statusLabel)}</span></td>
      <td style="text-align:right">${action}</td>
    </tr>`;
  }

  function plansGrid(data) {
    const plans = data.plans || [];
    if (!plans.length) return '';
    return `<h2 class="billing-subtitle">Выбери тариф</h2>
      <div class="tariff-grid">
        ${plans.map(planCard).join('')}
      </div>`;
  }

  function planCard(plan) {
    const current = !!plan.current;
    const canManage = !!(data.org && data.canManage);
    const personal = !!(data.org && data.isPersonal);
    const price = Number(plan.priceMonthly || 0);
    const openInvoice = (data.invoices || []).find(
      inv => inv.status === 'open' && inv.planCode === plan.code
    );
    let label = 'Перейти на этот тариф';
    let disabled = false;
    if (current) { label = 'Текущий тариф'; disabled = true; }
    else if (!data.org) { label = 'Нужна организация'; disabled = true; }
    else if (personal) { label = 'Личный кабинет бесплатный'; disabled = true; }
    else if (!canManage) { label = 'Меняет владелец'; disabled = true; }
    else if (openInvoice) { label = 'Перейти к счёту'; }
    else if (price > 0) { label = 'Оформить подписку'; }
    else { label = 'Перейти на бесплатный'; }

    const priceBlock = price > 0
      ? `<div class="tariff-price"><b>${fmt(price)} ₽</b><span>в месяц</span></div>`
      : `<div class="tariff-price"><b>0 ₽</b><span>бесплатно</span></div>`;

    return `<article class="tariff-card${current ? ' current' : ''}">
      ${current ? '<span class="tariff-badge">Текущий</span>' : ''}
      <div class="tariff-name">
        <h3>${esc(plan.label)}</h3>
        <p class="tariff-tagline">${esc(plan.tagline || '')}</p>
      </div>
      ${priceBlock}
      <ul class="tariff-limits">
        <li>👥 ${fmt(plan.teachers)} преподавателей</li>
        <li>🏫 ${fmt(plan.classes)} классов</li>
        <li>🎓 ${fmt(plan.students)} учеников</li>
      </ul>
      <ul class="tariff-features">
        ${(plan.features || []).map(f => `<li>✓ ${esc(f)}</li>`).join('')}
      </ul>
      <button class="btn ${current ? 'btn-ghost' : 'btn-coral'} tariff-btn" type="button"
        data-plan="${esc(plan.code)}"${disabled ? ' disabled' : ''}>${esc(label)}</button>
    </article>`;
  }

  function onClick(e) {
    const btn = e.target.closest('[data-plan]');
    if (btn && !btn.disabled) changePlan(btn.dataset.plan);
  }

  function onChange(e) {
    if (e.target.id === 'billing-org') {
      currentOrg = Number(e.target.value || 0) || 0;
      const url = new URL(location.href);
      if (currentOrg) url.searchParams.set('org', currentOrg);
      else url.searchParams.delete('org');
      history.replaceState(null, '', url.pathname + url.search);
      load();
    }
  }

  async function changePlan(code) {
    if (busy || !data || !data.org) return;
    const plan = (data.plans || []).find(p => p.code === code);
    if (!plan) return;
    const openInvoice = (data.invoices || []).find(
      inv => inv.status === 'open' && inv.planCode === code
    );
    if (openInvoice) {
      location.href = openInvoice.url;
      return;
    }
    const price = Number(plan.priceMonthly || 0);
    const paid = price > 0;
    const ok = await confirm(
      paid ? `Оформить «${plan.label}»?` : `Перейти на «${plan.label}»?`,
      paid
        ? `Создадим счёт на ${fmt(price)} ₽ за 30 дней. В демо-режиме оплата подтверждается на следующем шаге.`
        : 'Тариф бесплатный, лимиты команды обновятся сразу.',
      paid ? 'Оформить' : 'Перейти'
    );
    if (!ok) return;
    busy = true;
    try {
      const result = await PQ.post('/api/billing/change', { orgId: data.org.id, plan: code });
      if (result && result.redirect) {
        location.href = result.redirect;
        return;
      }
      data = result;
      if (data.org) currentOrg = data.org.id;
      render();
      toast(`Тариф обновлён: ${plan.label} ✨`, 'gold');
    } catch (err) {
      toast(err.message, 'error');
    } finally {
      busy = false;
    }
  }
})();
