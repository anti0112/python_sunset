/* Оболочка страницы: мобильное меню и звук. */
(function () {
  const body = document.body;
  const scrim = document.getElementById('rail-scrim');
  const close = () => body.classList.remove('rail-open');
  const toggle = () => body.classList.toggle('rail-open');

  document.getElementById('burger')?.addEventListener('click', toggle);
  document.getElementById('appbar-burger')?.addEventListener('click', toggle);
  document.getElementById('rail-close')?.addEventListener('click', close);
  scrim?.addEventListener('click', close);
  document.querySelectorAll('.rail-nav .nav-btn, .tabbar .tab').forEach(el => {
    el.addEventListener('click', close);
  });

  const soundBtn = document.getElementById('sb-sound');
  const enabled = () => localStorage.getItem('pq_sound') !== 'off';
  const paint = () => {
    if (!soundBtn) return;
    soundBtn.textContent = enabled() ? '🔊' : '🔇';
    soundBtn.title = enabled() ? 'Звук включён' : 'Звук выключен';
  };
  paint();
  soundBtn?.addEventListener('click', () => {
    localStorage.setItem('pq_sound', enabled() ? 'off' : 'on');
    paint();
  });

  const bell = document.getElementById('bell-count');
  if (bell && document.getElementById('appbar-bell')) {
    fetch('/api/notifications?limit=1', { credentials: 'same-origin' })
      .then(r => (r.ok ? r.json() : null))
      .then(d => {
        if (!d) return;
        const unread = d.unread || 0;
        bell.textContent = unread > 9 ? '9+' : String(unread);
        bell.classList.toggle('hidden', !unread);
      })
      .catch(() => {});
  }
})();
