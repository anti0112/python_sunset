/* Python Quest — админ-модерация: жалобы и проекты */
(function () {
  const { $, esc, fmt, toast, loading, errorBox } = window.UI;
  const PQ = window.PQ;
  let tab = 'reports';
  let reports = [];
  let submissions = [];
  let statusFilter = '';

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    const user = await AdminUI.boot('moderation.html');
    if (!user) return;
    $('#admin-content').addEventListener('click', onClick);
    $('#admin-content').addEventListener('change', e => {
      if (e.target.id === 'mod-status') {
        statusFilter = e.target.value;
        render();
      }
    });
    await load();
  }

  async function load() {
    const box = $('#admin-content');
    loading(box, 'Загрузка модерации...');
    try {
      const [r, p] = await Promise.all([
        PQ.get('/api/admin/reports'),
        PQ.get('/api/admin/projects/submissions'),
      ]);
      reports = r.reports || [];
      submissions = p.submissions || [];
      render();
    } catch (e) {
      errorBox(box, e, load);
    }
  }

  function render() {
    const box = $('#admin-content');
    const openReports = reports.filter(r => r.status === 'open').length;
    const pendingProjects = submissions.filter(s => s.status === 'review').length;
    box.innerHTML = `
      <div class="flex-between mb" style="flex-wrap:wrap;gap:12px">
        <h1 class="page-title" style="margin:0">🛡️ МОДЕРАЦИЯ</h1>
        <button class="btn btn-blue btn-small" id="mod-refresh">↻ ОБНОВИТЬ</button>
      </div>

      <div class="mode-tabs" id="mod-tabs">
        <button type="button" data-tab="reports" class="${tab === 'reports' ? 'active' : ''}">🚩 Жалобы · ${openReports}</button>
        <button type="button" data-tab="projects" class="${tab === 'projects' ? 'active' : ''}">🧩 Проекты · ${pendingProjects}</button>
      </div>

      <div style="margin-top:18px">
        ${tab === 'reports' ? renderReports() : renderProjects()}
      </div>`;
    $('#mod-refresh').onclick = load;
  }

  function renderReports() {
    if (!reports.length) {
      return `<div class="card"><p class="muted" style="margin:0">Жалоб пока нет. Сообщество ведёт себя прилично 🎉</p></div>`;
    }
    return `<div class="card">
      <h2>🚩 ЖАЛОБЫ СООБЩЕСТВА</h2>
      <div class="table-wrap"><table class="table">
        <thead><tr><th>ID</th><th>Автор</th><th>Цель</th><th>Причина</th><th>Статус</th><th>Когда</th><th>Действия</th></tr></thead>
        <tbody>${reports.map(r => `<tr>
          <td>${r.id}</td>
          <td>${esc(r.avatar || '🧙')} <b>${esc(r.nick || '—')}</b></td>
          <td><span class="tag soft">${esc(r.target_kind || '—')}</span> ${esc(r.target_id || '')}</td>
          <td style="max-width:280px;white-space:normal">${esc(r.reason || 'Без пояснения')}</td>
          <td>${statusTag(r.status)}</td>
          <td class="muted" style="font-size:13px">${esc((r.created_at || '').slice(0, 16))}</td>
          <td>
            <div class="row" style="gap:6px;flex-wrap:wrap">
              <button class="btn btn-small btn-yellow" data-report-action="hide" data-report="${r.id}">СКРЫТЬ</button>
              <button class="btn btn-small btn-red" data-report-action="delete" data-report="${r.id}">УДАЛИТЬ</button>
              <button class="btn btn-small btn-ghost" data-report-action="dismiss" data-report="${r.id}">ОТКЛОНИТЬ</button>
            </div>
          </td>
        </tr>`).join('')}</tbody>
      </table></div>
    </div>`;
  }

  function renderProjects() {
    const rows = statusFilter ? submissions.filter(s => s.status === statusFilter) : submissions;
    return `<div class="card">
      <div class="flex-between" style="flex-wrap:wrap;gap:10px;margin-bottom:12px">
        <h2 style="margin:0">🧩 РАБОТЫ УЧЕНИКОВ</h2>
        <select class="form-input" id="mod-status" style="max-width:220px">
          <option value=""${statusFilter === '' ? ' selected' : ''}>Все статусы</option>
          <option value="review"${statusFilter === 'review' ? ' selected' : ''}>На ревью</option>
          <option value="accepted"${statusFilter === 'accepted' ? ' selected' : ''}>Принятые</option>
          <option value="failed"${statusFilter === 'failed' ? ' selected' : ''}>С ошибками</option>
        </select>
      </div>
      ${rows.length ? `<div class="table-wrap"><table class="table">
        <thead><tr><th>ID</th><th>Проект</th><th>Ученик</th><th>Статус</th><th>Балл</th><th>Ссылка</th><th>Когда</th><th>Действия</th></tr></thead>
        <tbody>${rows.map(s => `<tr>
          <td>${s.id}</td>
          <td><b>${esc(s.icon || '🧩')} ${esc(s.title)}</b><br><span class="muted">${esc(s.slug)}</span></td>
          <td>${esc(s.avatar || '🧙')} <b>${esc(s.nick || '—')}</b></td>
          <td>${statusTag(s.status)}</td>
          <td>${fmt(s.score || 0)}</td>
          <td>${s.repoUrl ? `<a href="${esc(s.repoUrl)}" target="_blank" rel="noopener">репозиторий ↗</a>` : '<span class="muted">—</span>'}</td>
          <td class="muted" style="font-size:13px">${esc((s.createdAt || '').slice(0, 16))}</td>
          <td>
            <div class="row" style="gap:6px;flex-wrap:wrap">
              <button class="btn btn-small btn-mint" data-project-action="accepted" data-submission="${s.id}">ПРИНЯТЬ</button>
              <button class="btn btn-small btn-yellow" data-project-action="review" data-submission="${s.id}">НА РЕВЬЮ</button>
              <button class="btn btn-small btn-red" data-project-action="failed" data-submission="${s.id}">ВЕРНУТЬ</button>
              <button class="btn btn-small btn-ghost" data-project-view="${s.id}">КОД</button>
            </div>
          </td>
        </tr>
        <tr id="sub-code-${s.id}" class="hidden"><td colspan="8"><pre class="mod-code">${esc(s.code || '')}</pre></td></tr>`).join('')}</tbody>
      </table></div>` : `<p class="muted" style="margin:0">В этом фильтре работ нет.</p>`}
    </div>`;
  }

  async function onClick(e) {
    const tabBtn = e.target.closest('#mod-tabs [data-tab]');
    if (tabBtn) {
      tab = tabBtn.dataset.tab;
      render();
      return;
    }
    const reportBtn = e.target.closest('[data-report-action]');
    if (reportBtn) {
      await moderateReport(Number(reportBtn.dataset.report), reportBtn.dataset.reportAction);
      return;
    }
    const projectBtn = e.target.closest('[data-project-action]');
    if (projectBtn) {
      await reviewProject(Number(projectBtn.dataset.submission), projectBtn.dataset.projectAction);
      return;
    }
    const viewBtn = e.target.closest('[data-project-view]');
    if (viewBtn) {
      const row = document.getElementById('sub-code-' + viewBtn.dataset.projectView);
      if (row) row.classList.toggle('hidden');
    }
  }

  async function moderateReport(id, action) {
    const labels = { hide: 'скрыть', delete: 'удалить', dismiss: 'отклонить' };
    if (action === 'delete' && !window.confirm('Удалить комментарий и жалобу безвозвратно?')) return;
    try {
      await PQ.post(`/api/admin/reports/${id}/moderate`, { action });
      toast(`Жалоба: ${labels[action] || action} ✓`, 'gold');
      await load();
    } catch (err) {
      toast(err.message, 'error');
    }
  }

  async function reviewProject(id, status) {
    const sub = submissions.find(s => s.id === id);
    if (!sub) return;
    const verb = { accepted: 'принять', review: 'отправить на ревью', failed: 'вернуть на доработку' }[status];
    if (status === 'failed' && !window.confirm(`Вернуть работу «${sub.title}» на доработку?`)) return;
    const feedback = window.prompt('Комментарий ученику (необязательно):', sub.feedback || '');
    if (feedback === null) return;
    try {
      await PQ.patch(`/api/admin/projects/submissions/${id}`, {
        status,
        score: status === 'accepted' ? 100 : 0,
        feedback,
      });
      toast(`Работа ${verb} ✓`, 'gold');
      await load();
    } catch (err) {
      toast(err.message, 'error');
    }
  }

  function statusTag(status) {
    const map = {
      open: ['coral', 'открыта'],
      hidden: ['yellow', 'скрыто'],
      deleted: ['soft', 'удалено'],
      dismissed: ['mint', 'отклонена'],
      accepted: ['mint', 'принят'],
      review: ['yellow', 'на ревью'],
      failed: ['coral', 'ошибки'],
      pending: ['soft', 'ожидает'],
    };
    const [kind, label] = map[status] || ['soft', status || '—'];
    return `<span class="tag ${kind}">${esc(label)}</span>`;
  }
})();
