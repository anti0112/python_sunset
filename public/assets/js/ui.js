/* Python Quest — общий UI: сайдбар, тосты, модалки, звук, подсветка кода */
(function () {
  const PQ = window.PQ;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('ru-RU');
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => Array.from(root.querySelectorAll(s));

  /* ---------------- звук (8-бит) ---------------- */
  let audioCtx = null;
  const sound = {
    get enabled() { return localStorage.getItem('pq_sound') !== 'off'; },
    toggle() { localStorage.setItem('pq_sound', sound.enabled ? 'off' : 'on'); return sound.enabled; },
    play(kind) {
      if (!sound.enabled) return;
      try {
        audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
        const seq = {
          click: [[440, .04]], ok: [[660, .06], [880, .09]], bad: [[220, .09], [160, .12]],
          reward: [[523, .07], [659, .07], [784, .07], [1046, .14]],
          hit: [[180, .05], [120, .1]], level: [[523, .08], [784, .08], [1046, .16]],
        }[kind] || [[440, .05]];
        let t = audioCtx.currentTime;
        seq.forEach(([freq, dur]) => {
          const o = audioCtx.createOscillator(), g = audioCtx.createGain();
          o.type = 'square'; o.frequency.value = freq;
          g.gain.setValueAtTime(.06, t); g.gain.exponentialRampToValueAtTime(.001, t + dur);
          o.connect(g); g.connect(audioCtx.destination); o.start(t); o.stop(t + dur);
          t += dur;
        });
      } catch (e) { /* без звука */ }
    },
  };

  /* ---------------- тост ---------------- */
  let toastTimer = null;
  function toast(msg, type = '') {
    let el = $('#toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'toast'; el.className = 'toast';
      document.body.appendChild(el);
    }
    el.className = 'toast show ' + type;
    el.innerHTML = msg;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 2800);
    if (type === 'error') sound.play('bad');
  }

  /* ---------------- конфетти ---------------- */
  function confetti(count = 26) {
<<<<<<< HEAD
    const colors = ['#f7d84c', '#3ec35d', '#3498db', '#e74c3c', '#8e44ad', '#f4e9d8'];
=======
    const colors = ['#ffc93c', '#2ec4b6', '#6c3ce9', '#ff5c39', '#fff4e6'];
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    for (let i = 0; i < count; i++) {
      const p = document.createElement('div');
      p.className = 'confetti';
      p.style.background = colors[i % colors.length];
      p.style.left = (40 + Math.random() * 20) + 'vw';
      p.style.top = '40vh';
      document.body.appendChild(p);
      const dx = (Math.random() - .5) * 700, dy = -260 - Math.random() * 320;
      p.animate([
        { transform: 'translate(0,0) rotate(0deg)', opacity: 1 },
        { transform: `translate(${dx}px,${dy}px) rotate(${Math.random() * 720}deg)`, opacity: 1, offset: .55 },
        { transform: `translate(${dx * 1.3}px,60vh) rotate(${Math.random() * 900}deg)`, opacity: 0 },
      ], { duration: 1500 + Math.random() * 700, easing: 'cubic-bezier(.2,.7,.4,1)' }).onfinish = () => p.remove();
    }
  }

  /* ---------------- модалки ---------------- */
  function overlay(html, cls = '') {
    const ov = document.createElement('div');
    ov.className = 'modal-overlay show';
    ov.innerHTML = `<div class="modal ${cls}">${html}</div>`;
    document.body.appendChild(ov);
    ov.addEventListener('click', e => { if (e.target === ov) close(); });
    function close() { ov.remove(); document.removeEventListener('keydown', onKey); }
    function onKey(e) { if (e.key === 'Escape') close(); }
    document.addEventListener('keydown', onKey);
    return { el: ov, close, box: ov.querySelector('.modal') };
  }

  function confirmDialog(title, text, okLabel = 'ПОДТВЕРДИТЬ', danger = true) {
    return new Promise(resolve => {
      const m = overlay(`
        <div class="modal-icon">❓</div>
        <h2>${esc(title)}</h2>
        <p>${text}</p>
        <div class="modal-actions">
          <button class="btn btn-ghost" data-no>ОТМЕНА</button>
          <button class="btn ${danger ? 'btn-red' : ''}" data-yes>${esc(okLabel)}</button>
        </div>`);
      m.box.querySelector('[data-no]').onclick = () => { m.close(); resolve(false); };
      m.box.querySelector('[data-yes]').onclick = () => { m.close(); resolve(true); };
    });
  }

<<<<<<< HEAD
  function rewardModal({ icon = '🏆', title = 'ПОБЕДА!', text = '', rewards = {}, unlocked = [], okLabel = '▶ ПРОДОЛЖИТЬ', onOk }) {
=======
  function rewardModal({ icon = '🏆', title = 'Готово', text = '', rewards = {}, unlocked = [], okLabel = 'Продолжить', onOk }) {
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    const chips = [];
    if (rewards.xp) chips.push(`<div class="modal-reward" style="background:var(--accent)">+${rewards.xp} XP</div>`);
    if (rewards.gold) chips.push(`<div class="modal-reward" style="background:var(--gold)">+${rewards.gold} 💰</div>`);
    if (rewards.gems) chips.push(`<div class="modal-reward" style="background:var(--purple);color:#fff">+${rewards.gems} 💎</div>`);
<<<<<<< HEAD
    if (rewards.hp > 0) chips.push(`<div class="modal-reward" style="background:var(--green);color:#fff">+${rewards.hp} HP</div>`);
=======
    if (rewards.hp > 0) chips.push(`<div class="modal-reward" style="background:var(--green);color:#fff">+${rewards.hp} здоровья</div>`);
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    const ach = unlocked.length ? `<div style="margin-bottom:14px">${unlocked.map(a =>
      `<div class="achievement" style="margin-bottom:8px"><div class="ach-icon">${a.icon}</div>
       <div class="ach-info"><div class="ach-name">${esc(a.name)}</div><div class="ach-desc">Достижение открыто! +${a.xp} XP</div></div></div>`).join('')}</div>` : '';
    const m = overlay(`
      <div class="modal-icon">${icon}</div>
      <h2>${esc(title)}</h2>
      <p>${text}</p>
      ${chips.length ? `<div class="modal-rewards">${chips.join('')}</div>` : ''}
      ${ach}
      <button class="btn" data-ok>${esc(okLabel)}</button>`);
    m.box.querySelector('[data-ok]').onclick = () => { m.close(); if (onOk) onOk(); };
    confetti();
    sound.play(unlocked.length ? 'level' : 'reward');
    return m;
  }

  /* ---------------- подсветка Python ---------------- */
  const KW = /\b(def|class|return|if|elif|else|for|while|in|not|and|or|import|from|as|with|try|except|finally|raise|pass|break|continue|lambda|yield|global|nonlocal|assert|del|is|None|True|False|self|async|await)\b/;
  function highlight(code) {
    const lines = String(code || '').split('\n');
    return lines.map(line => {
      let out = '', i = 0;
      while (i < line.length) {
        const rest = line.slice(i);
        let m;
        if ((m = rest.match(/^#.*/))) { out += `<span class="tok-com">${esc(m[0])}</span>`; i += m[0].length; continue; }
        if ((m = rest.match(/^(f|r|b)?("""|'''|"|')/))) {
          const q = m[2]; const start = i + m[0].length;
          let end = line.indexOf(q, start);
          if (end === -1) end = line.length;
          const chunk = line.slice(i, end + (end < line.length ? q.length : 0));
          out += `<span class="tok-str">${esc(chunk)}</span>`; i += chunk.length; continue;
        }
        if ((m = rest.match(/^\d+(\.\d+)?/))) { out += `<span class="tok-num">${m[0]}</span>`; i += m[0].length; continue; }
        if ((m = rest.match(/^[A-Za-zА-Яа-я_][\w]*/))) {
          const w = m[0];
          if (KW.test(w)) out += `<span class="tok-kw">${w}</span>`;
          else if (line[i + w.length] === '(') out += `<span class="tok-fn">${esc(w)}</span>`;
          else out += esc(w);
          i += w.length; continue;
        }
        if ((m = rest.match(/^[+\-*/%=<>!&|^~:,.[\]{}()]+/))) { out += `<span class="tok-op">${esc(m[0])}</span>`; i += m[0].length; continue; }
        out += esc(line[i]); i++;
      }
      return out;
    }).join('\n');
  }

  function codeBlock(code, title, copyable = true) {
    return `<div class="code-block">${title ? `<span class="code-title">▸ ${esc(title)}</span>` : ''}${copyable ? '<button class="copy-btn" type="button">КОПИЯ</button>' : ''}${highlight(code)}</div>`;
  }

  document.addEventListener('click', e => {
    const btn = e.target.closest('.copy-btn');
    if (!btn) return;
    const block = btn.closest('.code-block');
    const text = block.textContent.replace(/^▸[^\n]*\n?/, '').replace(/^КОПИЯ/, '').trim();
    navigator.clipboard?.writeText(text).then(() => toast('КОД СКОПИРОВАН 📋', 'info'), () => toast('Не удалось скопировать', 'error'));
  });

<<<<<<< HEAD
  /* ---------------- сайдбар героя ---------------- */
  const NAV = [
    { page: 'dashboard', ico: '🏰', label: 'ГЛАВНАЯ' },
    { page: 'lessons', ico: '📚', label: 'КУРСЫ' },
    { page: 'quests', ico: '⚔️', label: 'КВЕСТЫ' },
    { page: 'inventory', ico: '🎒', label: 'ИНВЕНТАРЬ' },
    { page: 'shop', ico: '🏪', label: 'МАГАЗИН' },
    { page: 'leaderboard', ico: '🏆', label: 'РЕЙТИНГ' },
=======
  /* ---------------- верхняя навигация героя ---------------- */
  const NAV = [
    { page: 'dashboard', ico: '🏠', label: 'Кабинет' },
    { page: 'quests', ico: '🎯', label: 'Задания' },
    { page: 'inventory', ico: '🎒', label: 'Инвентарь' },
    { page: 'shop', ico: '🏪', label: 'Магазин' },
    { page: 'leaderboard', ico: '🏆', label: 'Рейтинг' },
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
  ];

  function renderShell(active, opts = {}) {
    const side = $('#sidebar');
    if (!side) return;
    const inAdmin = location.pathname.includes('/admin/');
    const base = inAdmin ? '../' : '';
<<<<<<< HEAD
    const links = opts.nav || NAV.map(n => ({
      href: opts.spa ? '#' : `${base}index.html#${n.page}`, page: n.page, ico: n.ico, label: n.label, spa: opts.spa,
    }));
    side.innerHTML = `
      <div class="logo">
        <span class="logo-icon">🐍</span>
        <div class="logo-text">PYTHON QUEST<small>учи · играй · побеждай</small></div>
      </div>
      <div class="hero-mini" id="hero-mini"></div>
      <nav class="nav">
        ${links.map(l => `<a class="nav-btn ${l.page === active ? 'active' : ''}" href="${l.href}" ${l.spa ? `data-page="${l.page}"` : ''}>
            <span class="ico">${l.ico}</span>${l.label}</a>`).join('')}
        <a class="nav-btn ${active === 'playground' ? 'active' : ''}" href="${base}playground.html"><span class="ico">🧪</span>ПЕСОЧНИЦА</a>
        <a class="nav-btn ${active === 'profile' ? 'active' : ''}" href="${base}profile.html"><span class="ico">🧙</span>ПРОФИЛЬ</a>
        <a class="nav-btn hidden" id="nav-admin" href="${base}admin/index.html"><span class="ico">🛠️</span>АДМИНКА</a>
      </nav>
      <div class="sidebar-footer">
        <div class="currency"><span>💰 ЗОЛОТО</span><span id="sb-gold">0</span></div>
        <div class="currency"><span>💎 ГЕМЫ</span><span id="sb-gems">0</span></div>
        <div class="currency"><span>🔥 СЕРИЯ</span><span id="sb-streak">0</span></div>
        <button class="sound-toggle" id="sb-sound">🔊 ЗВУК: ВКЛ</button>
        <button class="logout-btn" id="sb-logout">↩ ВЫХОД</button>
      </div>`;
    $('#sb-logout').onclick = () => PQ.logout();
    const soundBtn = $('#sb-sound');
    const paintSound = () => soundBtn.textContent = sound.enabled ? '🔊 ЗВУК: ВКЛ' : '🔇 ЗВУК: ВЫКЛ';
=======
    const subnav = NAV.map(n => opts.spa
      ? `<button class="nav-btn ${n.page === active ? 'active' : ''}" data-page="${n.page}"><span class="ico">${n.ico}</span>${n.label}</button>`
      : `<a class="nav-btn ${n.page === active ? 'active' : ''}" href="${base}dashboard.html#${n.page}"><span class="ico">${n.ico}</span>${n.label}</a>`
    ).join('');
    side.innerHTML = `
      <header class="site">
        <nav class="site">
          <a class="logo" href="${base}index.html"><span class="mark">🐍</span>Python Quest</a>
          <div class="nav-links">
            <a class="${active === 'lessons' ? 'active' : ''}" href="${base}courses.html">Курсы</a>
            <a class="${active === 'practice' ? 'active' : ''}" href="${base}practice.html">Тренажёр ЕГЭ</a>
            <a class="${active === 'playground' ? 'active' : ''}" href="${base}playground.html">Песочница</a>
            <a href="${base}dashboard.html">Кабинет</a>
          </div>
          <div class="nav-user">
            <a class="hero-mini" id="hero-mini" href="${base}profile.html" title="Профиль героя"></a>
            <span class="currency" title="Золото">💰 <span id="sb-gold">0</span></span>
            <span class="currency" title="Гемы">💎 <span id="sb-gems">0</span></span>
            <span class="currency" title="Серия">🔥 <span id="sb-streak">0</span></span>
            <button class="sound-toggle" id="sb-sound" title="Звук">🔊</button>
            <button class="logout-btn" id="sb-logout">Выйти</button>
          </div>
        </nav>
        <div class="subnav-wrap">
          <div class="subnav">
            ${subnav}
            <a class="nav-btn ${active === 'profile' ? 'active' : ''}" href="${base}profile.html"><span class="ico">🧙</span>Профиль</a>
            <a class="nav-btn hidden" id="nav-admin" href="${base}admin/index.html"><span class="ico">🛠️</span>Админка</a>
          </div>
        </div>
      </header>`;
    $('#sb-logout').onclick = () => PQ.logout();
    const soundBtn = $('#sb-sound');
    const paintSound = () => { soundBtn.textContent = sound.enabled ? '🔊' : '🔇'; soundBtn.title = sound.enabled ? 'Звук включён' : 'Звук выключен'; };
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    paintSound();
    soundBtn.onclick = () => { sound.toggle(); paintSound(); sound.play('click'); };
    const burger = $('#burger');
    if (burger) burger.onclick = () => side.classList.toggle('open');
<<<<<<< HEAD
    document.addEventListener('click', e => {
      if (window.innerWidth <= 900 && !e.target.closest('#sidebar') && !e.target.closest('#burger')) side.classList.remove('open');
    });
=======
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    PQ.onUser(renderHero);
  }

  function renderHero(u) {
    if (!u) return;
    const box = $('#hero-mini');
    if (box) {
      box.innerHTML = `
<<<<<<< HEAD
        <div class="hero-mini-avatar">${u.avatar}</div>
        <div class="hero-mini-name">${esc(u.nick)}</div>
        <div class="hero-mini-class">◆ ${esc(u.heroClass)} · Ур. ${u.level} ◆</div>
        <div class="mini-stats">
          ${miniBar('❤️ HP', u.hp, u.hpMax, 'bar-hp')}
          ${miniBar('⭐ XP', u.intoLevel, u.needForNext, 'bar-xp', `${fmt(u.xp)} всего`)}
          ${miniBar('💎 MP', u.mp, u.mpMax, 'bar-mp')}
        </div>`;
=======
        <span class="hero-mini-avatar">${u.avatar}</span>
        <span class="hero-mini-name">${esc(u.nick)}</span>
        <span class="tag yellow" style="padding:1px 9px;font-size:11px">Ур. ${u.level}</span>`;
      box.title = `${u.nick} · ${u.heroClass} · ${fmt(u.xp)} XP`;
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    }
    const set = (id, v) => { const el = $(id); if (el) el.textContent = v; };
    set('#sb-gold', fmt(u.gold)); set('#sb-gems', fmt(u.gems)); set('#sb-streak', u.streak + ' дн.');
    const adminLink = $('#nav-admin');
    if (adminLink) adminLink.classList.toggle('hidden', !u.isAdmin);
    $$('[data-gold]').forEach(el => el.textContent = fmt(u.gold));
    $$('[data-gems]').forEach(el => el.textContent = fmt(u.gems));
    $$('[data-xp]').forEach(el => el.textContent = fmt(u.xp));
    $$('[data-level]').forEach(el => el.textContent = u.level);
  }

  function miniBar(label, val, max, cls, title) {
    const pct = Math.max(0, Math.min(100, (val / (max || 1)) * 100));
    return `<div class="mini-stat" ${title ? `title="${esc(title)}"` : ''}>
      <div class="mini-stat-label"><span>${label}</span><span>${fmt(val)}/${fmt(max)}</span></div>
      <div class="bar ${cls}"><div class="bar-fill" style="width:${pct}%"></div></div></div>`;
  }

  /* ---------------- утилиты страниц ---------------- */
  function loading(el, text = 'Загрузка...') {
    if (el) el.innerHTML = `<div class="loading-box"><span class="ico">⏳</span>${esc(text)}</div>`;
  }
  function errorBox(el, err, retry) {
    if (!el) return;
    el.innerHTML = `<div class="card"><div class="empty-state"><span class="ico">💀</span>
<<<<<<< HEAD
      <div class="pixel" style="margin-bottom:10px">ОШИБКА ЗАГРУЗКИ</div>
=======
      <div class="empty-title" style="margin-bottom:10px">Ошибка загрузки</div>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
      <p>${esc(err.message || err)}</p>
      ${retry ? '<button class="btn btn-blue mt" id="retry-btn">↺ ПОВТОРИТЬ</button>' : ''}</div></div>`;
    const b = el.querySelector('#retry-btn');
    if (b) b.onclick = retry;
  }
  function diffTag(d) {
    const cls = { EASY: 'diff-easy', MEDIUM: 'diff-medium', HARD: 'diff-hard' }[d] || 'diff-easy';
    return `<span class="difficulty ${cls}">${esc(d || 'EASY')}</span>`;
  }
  function startPing() {
    setInterval(() => { if (PQ.token && document.visibilityState === 'visible') PQ.post('/api/ping').catch(() => { }); }, 60000);
  }
  function rewardToast(rewards, prefix = '') {
    const bits = [];
    if (rewards?.xp) bits.push(`+${rewards.xp} XP`);
    if (rewards?.gold) bits.push(`+${rewards.gold} 💰`);
    if (rewards?.gems) bits.push(`+${rewards.gems} 💎`);
    if (bits.length) toast(`${prefix}${bits.join(' · ')}`, 'gold');
  }

  window.UI = {
    $, $$, esc, fmt, toast, confetti, sound, overlay, confirm: confirmDialog, rewardModal,
    highlight, codeBlock, renderShell, renderHero, loading, errorBox, diffTag, startPing, rewardToast,
  };
})();
