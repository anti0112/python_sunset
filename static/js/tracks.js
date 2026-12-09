/* Python Quest — карьерные треки: список, цель, шаги и прогресс */
(function () {
  const { $, esc, toast } = window.UI;
  const PQ = window.PQ;
  let tracks = [];
  const ICON = { course: '📚', practice: '🧠', project: '🧩', diagnostic: '🩺', review: '📕' };
  const KIND = { course: 'Курс', practice: 'Практика', project: 'Проект', diagnostic: 'Диагностика', review: 'Повторение' };

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    window.UI.renderShell('tracks', {});
    wire();
    await load();
  }

  function wire() {
    document.addEventListener('click', e => {
      const enroll = e.target.closest('[data-enroll]');
      if (enroll) { doEnroll(enroll.dataset.enroll, enroll); }
    });
  }

  async function load() {
    const root = $('#tracks-root');
    try {
      const d = await PQ.get('/api/tracks');
      tracks = d.tracks || [];
      render();
    } catch (e) {
      root.innerHTML = `<div class="card"><div class="empty-state"><div class="ico">💀</div>
        <div class="empty-title">Не удалось загрузить треки</div><p>${esc(e.message)}</p></div></div>`;
    }
  }

  function render() {
    const root = $('#tracks-root');
    const slug = PQ.params().get('slug');
    if (slug) {
      const t = tracks.find(x => x.slug === slug);
      if (t) { renderDetail(t); return; }
    }
    root.innerHTML = `
      <div class="page-head">
        <div class="tiny" style="color:var(--coral);margin-bottom:10px">Карьерные треки</div>
        <h1>Выбери цель — получи путь</h1>
        <p class="lead">Трек связывает курсы, практику, проекты и повторение в один маршрут. Прогресс считается автоматически: не нужно отмечать шаги вручную.</p>
      </div>
      <div class="track-grid">
        ${tracks.map(t => `
          <a class="track-card" href="tracks.html?slug=${encodeURIComponent(t.slug)}">
            <span class="track-icon">${esc(t.icon || '🗺️')}</span>
            <div>
              <div class="track-meta">
                <span class="tag ${t.level === 'EASY' ? 'mint' : 'yellow'}">${t.level === 'EASY' ? 'Старт' : 'Средний'}</span>
                <span class="tag soft">${t.hours || 0} ч</span>
                ${t.enrolled ? '<span class="tag coral">В работе</span>' : ''}
              </div>
              <h3>${esc(t.title)}</h3>
              <p>${esc(t.goal)}</p>
            </div>
            <div class="mini-progress"><i style="width:${t.pct || 0}%"></i></div>
            <div class="row between tiny muted"><span>${t.done || 0} из ${t.total || 0} шагов</span><b>${t.pct || 0}%</b></div>
            <span class="btn btn-sm btn-coral" style="align-self:flex-start">Открыть трек →</span>
          </a>`).join('')}
      </div>

      <section class="card" style="margin-top:20px">
        <div class="card-head"><h2>🧭 Как это работает</h2><span class="tag soft">автоматически</span></div>
        <div class="study-grid">
          <div class="study-stat coral"><b>1</b><span>Пройди курс или реши практику — шаг засчитается сам.</span></div>
          <div class="study-stat yellow"><b>2</b><span>Сдай проект: тесты проверят код, затем ревью.</span></div>
          <div class="study-stat mint"><b>3</b><span>Возвращайся в тетрадь ошибок, пока трек не закрыт.</span></div>
        </div>
      </section>`;
  }

  function renderDetail(t) {
    const root = $('#tracks-root');
    const next = t.next;
    root.innerHTML = `
      <div class="page-head">
        <a href="tracks.html" class="tiny" style="color:var(--coral);font-weight:800">← Все треки</a>
        <h1>${esc(t.icon || '🗺️')} ${esc(t.title)}</h1>
        <p class="lead">${esc(t.goal)}</p>
      </div>

      <div class="proj-layout">
        <div>
          <section class="card">
            <div class="row between" style="flex-wrap:wrap;gap:10px">
              <div>
                <div class="tiny muted">Прогресс трека</div>
                <h2 style="margin:4px 0 0;padding:0;border:none;font-size:24px">${t.pct || 0}%</h2>
              </div>
              <div class="row" style="gap:6px;flex-wrap:wrap">
                <span class="tag ${t.level === 'EASY' ? 'mint' : 'yellow'}">${t.level === 'EASY' ? 'Старт' : 'Средний'}</span>
                <span class="tag soft">${t.hours || 0} ч</span>
                <span class="tag soft">${t.done || 0} / ${t.total || 0}</span>
              </div>
            </div>
            <div class="progress" style="margin-top:14px"><i style="width:${t.pct || 0}%"></i></div>
            <p class="muted small" style="margin-top:12px;font-weight:700">${esc(t.description || '')}</p>
            ${next ? `<a class="btn btn-coral mt" href="${esc(next.progress.href)}">▶ Следующий шаг: ${esc(next.title)}</a>` : '<div class="alert ok" style="margin-top:14px">Трек пройден. Отличная работа!</div>'}
          </section>

          <section class="card" style="margin-top:18px">
            <div class="card-head"><h2>Шаги трека</h2><span class="tag soft">${t.total || 0}</span></div>
            <div class="track-items">
              ${(t.items || []).map((it, i) => {
                const p = it.progress || {};
                return `<a class="track-item ${p.done ? 'done' : ''}" href="${esc(p.href || '#')}">
                  <div class="ti-ico">${p.done ? '✓' : (ICON[it.kind] || '•')}</div>
                  <div class="ti-body">
                    <div class="row between" style="gap:8px">
                      <b>${i + 1}. ${esc(it.title)}</b>
                      <span class="ti-pct">${p.done ? 'Готово' : (p.pct || 0) + '%'}</span>
                    </div>
                    <small>${esc(KIND[it.kind] || '')}${it.note ? ' · ' + esc(it.note) : ''}</small>
                    <div class="mini-progress"><i style="width:${p.pct || 0}%"></i></div>
                  </div>
                </a>`;
              }).join('')}
            </div>
          </section>
        </div>

        <aside>
          <section class="card">
            <div class="tiny muted mb-1">Цель трека</div>
            <p style="font-weight:700;line-height:1.6;margin:0">${esc(t.goal)}</p>
            <div class="alert info" style="margin:16px 0 0;font-size:13px">
              <div class="ico">💡</div>
              <div>Прогресс обновляется по курсам, реальным заданиям КЕГЭ и принятым проектам.</div>
            </div>
            ${PQ.user
              ? `<button class="btn btn-block mt" data-enroll="${esc(t.slug)}">${t.enrolled ? '✓ Трек в работе' : '🎯 Взять трек'}</button>`
              : `<a class="btn btn-block mt" href="login.html?next=${encodeURIComponent('tracks.html?slug=' + t.slug)}">Войти и начать</a>`}
          </section>
      </aside>
      </div>`;
  }

  async function doEnroll(slug, btn) {
    if (!PQ.user) {
      location.href = 'login.html?next=' + encodeURIComponent('tracks.html?slug=' + slug);
      return;
    }
    btn.disabled = true;
    try {
      const d = await PQ.post(`/api/tracks/${encodeURIComponent(slug)}/enroll`, {});
      const t = d.track;
      tracks = tracks.map(x => x.slug === t.slug ? t : x);
      toast('Трек добавлен в работу 🎯', 'gold');
      renderDetail(t);
    } catch (e) {
      toast(e.message, 'error');
      btn.disabled = false;
    }
  }
})();
