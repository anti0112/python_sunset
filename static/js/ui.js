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
    const colors = ['#ffc93c', '#ffa23c', '#ff7a2f', '#ff5c39', '#fff4e6'];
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

  function rewardModal({ icon = '🏆', title = 'Готово', text = '', rewards = {}, unlocked = [], okLabel = 'Продолжить', onOk }) {
    const chips = [];
    if (rewards.xp) chips.push(`<div class="modal-reward" style="background:var(--accent)">+${rewards.xp} XP</div>`);
    if (rewards.gold) chips.push(`<div class="modal-reward" style="background:var(--gold)">+${rewards.gold} 💰</div>`);
    if (rewards.gems) chips.push(`<div class="modal-reward" style="background:var(--sun-beige);color:var(--ink)">+${rewards.gems} 💎</div>`);
    if (rewards.hp > 0) chips.push(`<div class="modal-reward" style="background:var(--sun-amber);color:var(--ink)">+${rewards.hp} здоровья</div>`);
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

  /* ---------------- каркас приложения: рейл + верхняя панель ---------------- */
  const SPA_PAGES = ['dashboard', 'quests', 'inventory', 'shop', 'leaderboard'];
  const NAV_GROUPS = [
    {
      label: 'Учёба', items: [
        { page: 'dashboard', ico: '🏠', label: 'Кабинет', href: 'dashboard.html' },
        { page: 'lessons', ico: '📚', label: 'Курсы', href: 'courses.html' },
        { page: 'tracks', ico: '🗺️', label: 'Треки', href: 'tracks.html' },
        { page: 'classes', ico: '🏫', label: 'Классы', href: 'classes.html' },
        { page: 'orgs', ico: '🧑‍🏫', label: 'Команда', href: 'orgs.html' },
        { page: 'library', ico: '🗂️', label: 'Библиотека', href: 'library.html' },
        { page: 'projects', ico: '🧩', label: 'Проекты', href: 'projects.html' },
        { page: 'practice', ico: '🧠', label: 'Тренажёр ЕГЭ', href: 'practice.html' },
        { page: 'errors', ico: '📕', label: 'Тетрадь ошибок', href: 'errors.html' },
        { page: 'playground', ico: '💻', label: 'Песочница', href: 'playground.html' },
      ]
    },
    {
      label: 'Герой', items: [
        { page: 'quests', ico: '🎯', label: 'Задания', href: 'dashboard.html#quests' },
        { page: 'inventory', ico: '🎒', label: 'Инвентарь', href: 'dashboard.html#inventory' },
        { page: 'shop', ico: '🏪', label: 'Магазин', href: 'dashboard.html#shop' },
        { page: 'leaderboard', ico: '🏆', label: 'Рейтинг', href: 'dashboard.html#leaderboard' },
        { page: 'profile', ico: '🧙', label: 'Профиль', href: 'profile.html' },
      ]
    },
  ];
  const PAGE_META = {
    dashboard: ['Кабинет', 'Обзор дня'],
    quests: ['Задания', 'Ежедневные цели'],
    inventory: ['Инвентарь', 'Снаряжение героя'],
    shop: ['Магазин', 'Усилители и награды'],
    leaderboard: ['Рейтинг', 'Лучшие ученики'],
    lessons: ['Курсы', 'Каталог обучения'],
    lesson: ['Урок', 'Обучение'],
    practice: ['Тренажёр ЕГЭ', 'Практика'],
    playground: ['Песочница', 'Python в браузере'],
    profile: ['Профиль', 'Твой герой'],
    tracks: ['Карьерные треки', 'Цель и путь'],
    classes: ['Классы', 'Учитель и ученики'],
    orgs: ['Команда', 'Пространство репетитора'],
    library: ['Библиотека', 'Свои курсы и уроки'],
    projects: ['Проекты', 'Портфолио'],
    errors: ['Тетрадь ошибок', 'Повторение'],
    notifications: ['Уведомления', 'События'],
  };


  const boosterName = { xp: 'XP ×2', gold: 'Золото ×2', damage: 'Урон +50%', shield: 'Щит серии' };
  let boosterTimer = null;

  function renderShell(active, opts = {}) {
    const side = $('#sidebar');
    if (!side) return;
    const inAdmin = location.pathname.includes('/admin/');
    const base = inAdmin ? '../' : '';
    const spa = !!opts.spa;
    const guest = !PQ.user;

    const itemHtml = (n) => {
      const on = n.page === active ? ' active' : '';
      if (spa && SPA_PAGES.includes(n.page)) {
        return `<button class="nav-btn${on}" data-page="${n.page}"><span class="ico">${n.ico}</span><span>${n.label}</span></button>`;
      }
      return `<a class="nav-btn${on}" href="${base}${n.href}"><span class="ico">${n.ico}</span><span>${n.label}</span></a>`;
    };
    const navHtml = NAV_GROUPS.map(g => `
      <div class="rail-group">
        <div class="rail-label">${g.label}</div>
        <div class="rail-items">${g.items.map(itemHtml).join('')}</div>
      </div>`).join('');

    side.innerHTML = `
      <div class="rail">
        <div class="rail-head">
          <a class="rail-logo" href="${base}index.html">
            <span class="mark">🐍</span>
            <span class="rail-logo-text">Python<b>Quest</b></span>
          </a>
          <button class="rail-close" id="rail-close" aria-label="Закрыть меню">✕</button>
        </div>

        <div class="rail-hero" id="rail-hero">${guest ? `
          <div class="rail-avatar">👤</div>
          <div class="rail-hero-copy">
            <b class="rail-nick">Гость</b>
            <span class="rail-sub">Войди, чтобы сохранять прогресс</span>
          </div>` : ''}</div>

        <nav class="rail-nav" aria-label="Основное меню">${navHtml}</nav>

        <div class="rail-bonus" id="rail-bonus">${guest ? `
          <a class="rail-bonus-empty" href="${base}login.html"><span>🔐</span><div>
            <b>Вход в аккаунт</b><small>XP, серия и награды сохранятся</small>
          </div></a>` : ''}</div>

        <div class="rail-foot">
          <a class="rail-admin hidden" id="nav-admin" href="${base}admin/index.html"><span>🛠️</span>Админка</a>
          <button class="rail-sound" id="sb-sound" title="Звук">🔊</button>
          <button class="rail-logout" id="sb-logout">${guest ? 'Войти' : 'Выйти'}</button>
        </div>
      </div>`;

    const appbar = $('#appbar');
    if (appbar) {
      appbar.innerHTML = `
        <div class="appbar-left">
          <button class="appbar-burger" id="appbar-burger" aria-label="Меню">☰</button>
          <div class="appbar-title-wrap">
            <span class="appbar-eyebrow">${(PAGE_META[active] || ['Кабинет', 'Python Quest'])[1] || 'Python Quest'}</span>
            <b id="appbar-title">${(PAGE_META[active] || ['Кабинет'])[0]}</b>
          </div>
        </div>
        <div class="appbar-right">
          ${guest ? `<a class="appbar-cta" href="${base}login.html"><span>👤</span> Войти</a>` : `
          <div class="appbar-hud">
            <span class="hud-chip gold" title="Золото">💰 <b id="sb-gold">0</b></span>
            <span class="hud-chip gem" title="Гемы">💎 <b id="sb-gems">0</b></span>
            <span class="hud-chip fire" title="Серия">🔥 <b id="sb-streak">0</b></span>
          </div>`}
          ${guest ? '' : `<a class="appbar-bell" id="appbar-bell" href="${base}notifications.html" title="Уведомления">🔔<span id="bell-count" class="hidden"></span></a>`}
          ${guest ? '' : `<a class="appbar-avatar" id="hero-mini" href="${base}profile.html" title="Профиль героя"></a>`}
        </div>`;
    }

    let tabbar = $('#tabbar');
    if (!tabbar) {
      tabbar = document.createElement('nav');
      tabbar.id = 'tabbar';
      tabbar.className = 'tabbar';
      document.body.appendChild(tabbar);
    }
    const tab = (page, ico, label, href) => {
      const on = page === active ? ' active' : '';
      if (spa && SPA_PAGES.includes(page)) {
        return `<button class="tab${on}" data-tab-page="${page}"><span>${ico}</span>${label}</button>`;
      }
      return `<a class="tab${on}" href="${base}${href}"><span>${ico}</span>${label}</a>`;
    };
    tabbar.innerHTML = [
      tab('dashboard', '🏠', 'Кабинет', 'dashboard.html'),
      tab('lessons', '📚', 'Курсы', 'courses.html'),
      tab('quests', '🎯', 'Задания', 'dashboard.html#quests'),
      tab('shop', '🏪', 'Магазин', 'dashboard.html#shop'),
      tab('profile', '🧙', 'Профиль', 'profile.html'),
    ].join('');

    let scrim = $('#rail-scrim');
    if (!scrim) {
      scrim = document.createElement('div');
      scrim.id = 'rail-scrim';
      scrim.className = 'rail-scrim';
      document.body.appendChild(scrim);
    }
    const closeRail = () => document.body.classList.remove('rail-open');
    const toggleRail = () => document.body.classList.toggle('rail-open');
    scrim.onclick = closeRail;
    const railClose = $('#rail-close');
    if (railClose) railClose.onclick = closeRail;
    const appbarBurger = $('#appbar-burger');
    if (appbarBurger) appbarBurger.onclick = toggleRail;
    const oldBurger = $('#burger');
    if (oldBurger) oldBurger.onclick = toggleRail;
    $$('.rail-nav .nav-btn, .tabbar .tab').forEach(el => el.addEventListener('click', closeRail));

    document.body.classList.add('has-rail');
    $('#sb-logout').onclick = () => {
      if (PQ.user) PQ.logout();
      else location.href = base + 'login.html';
    };
    const soundBtn = $('#sb-sound');
    const paintSound = () => {
      soundBtn.textContent = sound.enabled ? '🔊' : '🔇';
      soundBtn.title = sound.enabled ? 'Звук включён' : 'Звук выключен';
    };
    paintSound();
    soundBtn.onclick = () => { sound.toggle(); paintSound(); sound.play('click'); };

    PQ.onUser(renderHero);
    if (PQ.user) renderHero(PQ.user);
    if (!guest) loadBell();
    clearInterval(boosterTimer);
    if (!guest) boosterTimer = setInterval(() => { if (PQ.user) renderRailBonus(PQ.user); }, 30000);
  }

  async function loadBell() {
    const dot = $('#bell-count');
    if (!dot || !PQ.token) return;
    try {
      const d = await PQ.get('/api/notifications?limit=1');
      const n = Number(d.unread || 0);
      dot.textContent = n > 9 ? '9+' : String(n);
      dot.classList.toggle('hidden', !n);
    } catch (e) { /* тихо */ }
  }

  function renderRailBonus(u) {    const box = $('#rail-bonus');
    if (!box) return;
    const now = Date.now();
    const active = Object.entries(u.boosters || {})
      .filter(([, ts]) => Number(ts) * 1000 > now)
      .sort((a, b) => a[1] - b[1]);
    if (!active.length) {
      box.innerHTML = `<a class="rail-bonus-empty" href="dashboard.html#shop"><span>⚡</span><div><b>Бонусы не активны</b><small>Загляни в магазин за усилителями</small></div></a>`;
      return;
    }
    box.innerHTML = `
      <div class="rail-bonus-head"><span>⚡ Активные бонусы</span><a href="dashboard.html#inventory">Все →</a></div>
      <div class="rail-bonus-list">${active.map(([kind, ts]) => {
        const mins = Math.max(1, Math.ceil((Number(ts) * 1000 - now) / 60000));
        return `<span class="rail-booster"><b>${boosterName[kind] || kind}</b><small>${mins} мин</small></span>`;
      }).join('')}</div>`;
  }

  function renderHero(u) {
    if (!u) return;
    const box = $('#hero-mini');
    if (box) {
      box.innerHTML = `<span class="appbar-avatar-emoji">${u.avatar}</span><span class="appbar-avatar-lvl">${u.level}</span>`;
      box.title = `${u.nick} · ${u.heroClass} · ${fmt(u.xp)} XP`;
    }
    const rail = $('#rail-hero');
    if (rail) {
      rail.innerHTML = `
        <div class="rail-avatar">${u.avatar}</div>
        <div class="rail-hero-copy">
          <b class="rail-nick">${esc(u.nick)}</b>
          <span class="rail-sub">Уровень ${u.level} · ${fmt(u.intoLevel)}/${fmt(u.needForNext)} XP</span>
          <div class="rail-xp"><i style="width:${u.pct || 0}%"></i></div>
        </div>
        <span class="rail-fire" title="Серия дней">🔥 ${u.streak}</span>`;
      rail.onclick = () => { location.href = 'profile.html'; };
    }
    const set = (id, v) => { const el = $(id); if (el) el.textContent = v; };
    set('#sb-gold', fmt(u.gold)); set('#sb-gems', fmt(u.gems)); set('#sb-streak', u.streak + ' дн.');
    const adminLink = $('#nav-admin');
    if (adminLink) adminLink.classList.toggle('hidden', !u.isAdmin);
    $$('[data-gold]').forEach(el => el.textContent = fmt(u.gold));
    $$('[data-gems]').forEach(el => el.textContent = fmt(u.gems));
    $$('[data-xp]').forEach(el => el.textContent = fmt(u.xp));
    $$('[data-level]').forEach(el => el.textContent = u.level);
    renderRailBonus(u);
  }

  function setAppbarTitle(title, sub) {
    const t = $('#appbar-title');
    if (t) t.textContent = title;
    const e = $('.appbar-eyebrow');
    if (e && sub) e.textContent = sub;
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
      <div class="empty-title" style="margin-bottom:10px">Ошибка загрузки</div>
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
    if (rewards?.petLevelUp) {
      const pet = rewards.petLevelUp;
      setTimeout(() => toast(`${pet.icon} ${pet.name} вырос до уровня ${pet.level}: ${pet.text}`, 'gold'), 900);
    }
  }

  window.UI = {
    $, $$, esc, fmt, toast, confetti, sound, overlay, confirm: confirmDialog, rewardModal,
    highlight, codeBlock, renderShell, renderHero, setAppbarTitle, loading, errorBox, diffTag, startPing, rewardToast,
  };
})();
