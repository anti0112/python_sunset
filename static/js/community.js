/* Python Quest — комментарии, голоса и жалобы под уроками и проектами */
(function () {
  const { esc, toast } = window.UI;
  const PQ = window.PQ;
  const KIND = { lesson: 'уроку', project: 'проекту' };

  async function mount(root, targetKind, targetId) {
    if (!root) return;
    root.innerHTML = `
      <div class="card-head"><h2>💬 Обсуждение</h2><span class="tag soft" id="comment-count">…</span></div>
      <div id="comment-form-slot"></div>
      <div id="comment-list"><div class="loading-box"><span class="ico">⏳</span> Загружаем комментарии...</div></div>`;
    await load(root, targetKind, targetId);

    document.addEventListener('click', e => {
      if (!root.contains(e.target)) return;
      const reply = e.target.closest('[data-reply]');
      if (reply) { showReply(root, targetKind, targetId, Number(reply.dataset.reply)); return; }
      const vote = e.target.closest('[data-vote]');
      if (vote) { doVote(root, targetKind, targetId, Number(vote.dataset.vote), Number(vote.dataset.value), vote); return; }
      const report = e.target.closest('[data-report]');
      if (report) { doReport(Number(report.dataset.report)); return; }
    });

    const slot = root.querySelector('#comment-form-slot');
    if (PQ.user) {
      slot.innerHTML = `
        <form id="comment-form" class="comment-form">
          <textarea class="input" id="comment-body" rows="3" maxlength="2000" placeholder="Поделись мыслью, вопросом или решением…"></textarea>
          <div class="row between" style="margin-top:8px">
            <span class="tiny muted">Уважай других: без спойлеров к решениям и токсичности.</span>
            <button class="btn btn-coral btn-sm" type="submit">Отправить</button>
          </div>
        </form>`;
      slot.querySelector('#comment-form').onsubmit = async ev => {
        ev.preventDefault();
        const ta = slot.querySelector('#comment-body');
        await send(root, targetKind, targetId, ta.value, null, ta);
      };
    } else {
      slot.innerHTML = `
        <div class="alert info" style="margin:0 0 14px">
          <div class="ico">🔐</div>
          <div><b>Хочешь присоединиться?</b><br>
            <a href="login.html?next=${encodeURIComponent(location.pathname + location.search)}">Войди</a>,
            чтобы оставить комментарий, голосовать и получать ответы.</div>
        </div>`;
    }
  }

  async function load(root, kind, id) {
    const list = root.querySelector('#comment-list');
    const count = root.querySelector('#comment-count');
    try {
      const d = await PQ.get(`/api/comments?targetKind=${encodeURIComponent(kind)}&targetId=${encodeURIComponent(id)}`);
      const items = d.comments || [];
      if (count) count.textContent = String(flatten(items).length);
      list.innerHTML = items.length
        ? items.map(c => commentHtml(c)).join('')
        : `<div class="empty-state" style="padding:26px 10px"><div class="ico">💬</div>
             <div class="empty-title">Пока тихо</div><p>Начни обсуждение — задай вопрос или поделись решением.</p></div>`;
    } catch (e) {
      list.innerHTML = `<div class="empty-state"><p>${esc(e.message)}</p></div>`;
    }
  }

  function flatten(items) {
    return items.reduce((acc, c) => acc.concat([c], flatten(c.replies || [])), []);
  }

  function commentHtml(c) {
    const a = c.author || {};
    const up = c.myVote === 1 ? ' style="color:var(--coral)"' : '';
    const down = c.myVote === -1 ? ' style="color:var(--coral)"' : '';
    return `<div class="comment-item" data-comment="${c.id}">
      <div class="comment-head">
        <span>${esc(a.avatar || '🧙')}</span>
        <b>${esc(a.nick || 'Герой')}</b>
        <span class="tag soft" style="padding:0 7px">ур. ${a.level || 1}</span>
        <span>· ${formatDate(c.createdAt)}</span>
        ${c.mine ? '<span class="tag yellow" style="padding:0 7px">ты</span>' : ''}
      </div>
      <div class="comment-body">${esc(c.body)}</div>
      <div class="comment-actions">
        <button type="button" data-vote="${c.id}" data-value="1"${up}>▲ ${c.score || 0}</button>
        <button type="button" data-vote="${c.id}" data-value="-1"${down}>▼</button>
        <button type="button" data-reply="${c.id}">Ответить</button>
        ${c.mine ? '' : `<button type="button" data-report="${c.id}">Пожаловаться</button>`}
      </div>
      ${(c.replies || []).length ? `<div class="comment-replies">${c.replies.map(r => commentHtml(r)).join('')}</div>` : ''}
    </div>`;
  }

  function showReply(root, kind, id, parentId) {
    if (!PQ.user) { toast('Войди, чтобы ответить', 'error'); return; }
    const item = root.querySelector(`[data-comment="${parentId}"]`);
    if (!item) return;
    if (item.querySelector('.reply-form')) return;
    const form = document.createElement('form');
    form.className = 'reply-form';
    form.style.marginTop = '10px';
    form.innerHTML = `
      <textarea class="input" rows="2" maxlength="2000" placeholder="Ответ на комментарий…"></textarea>
      <div class="row" style="gap:8px;margin-top:8px">
        <button class="btn btn-coral btn-sm" type="submit">Ответить</button>
        <button class="btn btn-sm" type="button" data-cancel>Отмена</button>
      </div>`;
    item.appendChild(form);
    const ta = form.querySelector('textarea');
    ta.focus();
    form.querySelector('[data-cancel]').onclick = () => form.remove();
    form.onsubmit = async ev => {
      ev.preventDefault();
      await send(root, kind, id, ta.value, parentId, ta, form);
    };
  }

  async function send(root, kind, id, body, parentId, ta, form) {
    if (!body || body.trim().length < 3) { toast('Слишком короткий комментарий', 'error'); return; }
    try {
      await PQ.post('/api/comments', { targetKind: kind, targetId: String(id), body: body.trim(), parentId });
      if (ta) ta.value = '';
      if (form) form.remove();
      toast('Комментарий добавлен 💬', 'ok');
      await load(root, kind, id);
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  async function doVote(root, kind, id, commentId, value, btn) {
    if (!PQ.user) { toast('Войди, чтобы голосовать', 'error'); return; }
    try {
      await PQ.post(`/api/comments/${commentId}/vote`, { value });
      await load(root, kind, id);
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  async function doReport(commentId) {
    const reason = window.prompt('Почему жалоба? (необязательно)');
    if (reason === null) return;
    try {
      await PQ.post(`/api/comments/${commentId}/report`, { reason });
      toast('Жалоба отправлена модератору', 'info');
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  function formatDate(iso) {
    if (!iso) return '';
    const d = new Date(iso.includes('T') ? iso : iso.replace(' ', 'T') + 'Z');
    if (isNaN(d)) return iso;
    return d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' });
  }

  window.PQComments = { mount };
})();
