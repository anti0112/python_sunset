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
})();
