/* Python Quest — вход, регистрация, гость */
(function () {
  const $ = s => document.querySelector(s);
  const $$ = s => Array.from(document.querySelectorAll(s));
  const PQ = window.PQ;
  const AVATARS = ['🧙', '🧙‍♀️', '🧝', '🥷', '🤖', '🐣', '👑', '🦊', '🐍', '🧛', '🧚', '🦉'];
  let mode = 'login';
  let avatar = AVATARS[0];

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    if (PQ.token) {
      try {
        await PQ.loadUser();
        if (PQ.user) { redirect(); return; }
      } catch (e) { PQ.token = ''; }
    }

    $('#avatar-picker').innerHTML = AVATARS.map((a, i) =>
      `<button type="button" class="avatar-opt ${i === 0 ? 'active' : ''}" data-avatar="${a}" title="${a}">${a}</button>`).join('');
    $$('.avatar-opt').forEach(b => b.addEventListener('click', () => {
      avatar = b.dataset.avatar;
      $$('.avatar-opt').forEach(x => x.classList.toggle('active', x === b));
    }));

    $$('.auth-tab').forEach(tab => tab.addEventListener('click', () => setMode(tab.dataset.tab)));
    $('#auth-form').addEventListener('submit', submit);
    $('#guest-btn').addEventListener('click', guest);
    setMode(new URLSearchParams(location.search).get('mode') === 'register' ? 'register' : 'login');
  }

  function setMode(next) {
    mode = next;
    $$('.auth-tab').forEach(t => t.classList.toggle('active', t.dataset.tab === mode));
    $('#register-extra').classList.toggle('hidden', mode !== 'register');
<<<<<<< HEAD
    $('#submit-btn').textContent = mode === 'login' ? '▶ ВОЙТИ В ИГРУ' : '✨ СОЗДАТЬ ГЕРОЯ';
=======
    $('#submit-btn').textContent = mode === 'login' ? '▶ ВОЙТИ' : '✨ СОЗДАТЬ АККАУНТ';
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    $('#password').autocomplete = mode === 'login' ? 'current-password' : 'new-password';
    hideError();
  }

  function showError(msg) {
    const el = $('#auth-error');
    el.textContent = msg;
    el.classList.add('show');
  }
  function hideError() { $('#auth-error').classList.remove('show'); }

  async function submit(e) {
    e.preventDefault();
    hideError();
    const nick = $('#nick').value.trim();
    const password = $('#password').value;
    if (!nick || !password) { showError('Заполни имя героя и пароль'); return; }
    const btn = $('#submit-btn');
    btn.disabled = true;
    const label = btn.textContent;
    btn.innerHTML = '<span class="spinner"></span> ЗАГРУЗКА...';
    try {
      const path = mode === 'login' ? '/api/auth/login' : '/api/auth/register';
      const body = mode === 'login' ? { nick, password } : { nick, password, avatar };
      const res = await fetch(path, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || `Ошибка ${res.status}`);
      PQ.token = data.token;
      PQ.setUser(data.user);
      redirect();
    } catch (err) {
      showError(err.message);
      btn.disabled = false;
      btn.textContent = label;
    }
  }

  async function guest() {
    const btn = $('#guest-btn');
    btn.disabled = true;
    try {
      const res = await PQ.post('/api/auth/guest');
      PQ.token = res.token;
      PQ.setUser(res.user);
      redirect();
    } catch (e) {
      showError(e.message);
      btn.disabled = false;
    }
  }

  function redirect() {
    const raw = new URLSearchParams(location.search).get('next') || '';
    let next = '';
    try { next = decodeURIComponent(raw); } catch (e) { next = raw; }
<<<<<<< HEAD
    if (!next || /^(https?:)?\/\//i.test(next) || next.startsWith('javascript:')) next = 'index.html';
=======
    if (!next || /^(https?:)?\/\//i.test(next) || next.startsWith('javascript:')) next = 'dashboard.html';
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    location.href = next;
  }
})();
