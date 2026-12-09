/* Python Quest — уведомления сообщества */
(function () {
  const { $, esc, toast } = window.UI;
  const PQ = window.PQ;
  const ICON = { reply: '💬', report: '🚩', project: '🧩', lesson: '📚', system: '🔔' };

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    window.UI.renderShell('notifications', {});
    if (!PQ.user) {
      $('#notifications-root').innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🔐</div><div class="empty-title">Войди в аккаунт</div>
        <p>Уведомления хранятся в профиле.</p>
        <a class="btn btn-coral" href="login.html?next=${encodeURIComponent('notifications.html')}">Войти</a>
      </div></div>`;
      return;
    }
    wire();
    await load();
  }

  function wire() {
    document.addEventListener('click', async e => {
      if (e.target.closest('#read-all')) {
        try { await PQ.post('/api/notifications/read', {}); syncBell(0); toast('Все уведомления прочитаны', 'info'); await load(); }
        catch (err) { toast(err.message, 'error'); }
      }
    });
  }

  function syncBell(unread) {
    const dot = document.getElementById('bell-count');
    if (!dot) return;
    dot.textContent = unread > 9 ? '9+' : String(unread || 0);
    dot.classList.toggle('hidden', !unread);
  }

  async function load() {
    const root = $('#notifications-root');
    try {
      const d = await PQ.get('/api/notifications?limit=60');
      const items = d.notifications || [];
      const unread = d.unread || 0;
      syncBell(unread);
      root.innerHTML = `
        <div class="row between" style="margin-bottom:14px;flex-wrap:wrap;gap:10px">
          <span class="tag ${unread ? 'coral' : 'mint'}">${unread ? 'непрочитанных: ' + unread : 'всё прочитано'}</span>
          ${unread ? '<button class="btn btn-sm" id="read-all">Отметить всё прочитанным</button>' : ''}
        </div>
        ${items.length ? `<div style="display:flex;flex-direction:column;gap:10px">${items.map(n => `
          <${n.link ? 'a' : 'div'} class="notif-row ${n.read ? '' : 'unread'}" ${n.link ? `href="${esc(n.link)}"` : ''}>
            <span class="notif-ico">${ICON[n.kind] || '🔔'}</span>
            <div class="notif-body"><b>${esc(n.title || 'Уведомление')}</b>
              ${n.body ? `<p>${esc(n.body)}</p>` : ''}
              <div class="tiny muted" style="margin-top:6px">${esc(n.created_at || '')}</div>
            </div>
            ${n.read ? '' : '<span class="tag coral">новое</span>'}
          </${n.link ? 'a' : 'div'}>`).join('')}</div>`
          : `<div class="card"><div class="empty-state"><div class="ico">🔔</div>
              <div class="empty-title">Пока пусто</div>
              <p>Здесь появятся ответы на комментарии и события модерации.</p>
             </div></div>`}`;
    } catch (e) {
      root.innerHTML = `<div class="card"><div class="empty-state"><div class="ico">💀</div>
        <div class="empty-title">Ошибка</div><p>${esc(e.message)}</p></div></div>`;
    }
  }
})();
