/* Python Quest — режим урока: шаги, ответы, таймер, полный экран. */
(function () {
  const steps = Array.from(document.querySelectorAll('[data-teach-step]'));
  const dots = Array.from(document.querySelectorAll('[data-teach-dot]'));
  const prev = document.getElementById('teach-prev');
  const next = document.getElementById('teach-next');
  const answers = document.getElementById('teach-answers');
  const full = document.getElementById('teach-full');
  const timerEl = document.getElementById('teach-timer');
  const timerBtn = document.getElementById('teach-timer-btn');
  const timerReset = document.getElementById('teach-timer-reset');
  let index = 0;
  let timer = null;
  let elapsed = 0;
  let startedAt = 0;

  function show(i) {
    if (!steps.length) return;
    index = Math.max(0, Math.min(steps.length - 1, i));
    steps.forEach((el, n) => el.classList.toggle('active', n === index));
    dots.forEach((el, n) => el.classList.toggle('active', n === index));
    if (prev) prev.disabled = index === 0;
    if (next) next.textContent = index === steps.length - 1 ? 'Готово ✓' : 'Далее →';
    if (next) next.disabled = false;
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  prev && prev.addEventListener('click', () => show(index - 1));
  next && next.addEventListener('click', () => {
    if (index < steps.length - 1) show(index + 1);
  });
  dots.forEach(dot => dot.addEventListener('click', () => show(Number(dot.dataset.teachDot))));

  document.addEventListener('keydown', e => {
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') {
      e.preventDefault();
      if (index < steps.length - 1) show(index + 1);
    } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
      e.preventDefault();
      show(index - 1);
    } else if (e.key === 'Home') {
      e.preventDefault();
      show(0);
    } else if (e.key === 'End') {
      e.preventDefault();
      show(steps.length - 1);
    } else if (e.key.toLowerCase() === 'a') {
      toggleAnswers();
    } else if (e.key.toLowerCase() === 'f') {
      toggleFull();
    }
  });

  function toggleAnswers() {
    document.body.classList.toggle('show-answers');
    const on = document.body.classList.contains('show-answers');
    if (answers) {
      answers.textContent = on ? 'Скрыть ответы' : 'Показать ответы';
      answers.classList.toggle('on', on);
    }
  }
  answers && answers.addEventListener('click', toggleAnswers);

  function toggleFull() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.().catch(() => {});
    } else {
      document.exitFullscreen?.().catch(() => {});
    }
  }
  full && full.addEventListener('click', toggleFull);

  function renderTimer() {
    const total = elapsed + (startedAt ? Date.now() - startedAt : 0);
    const sec = Math.floor(total / 1000);
    const m = String(Math.floor(sec / 60)).padStart(2, '0');
    const s = String(sec % 60).padStart(2, '0');
    if (timerEl) timerEl.textContent = `${m}:${s}`;
  }

  function startTimer() {
    if (startedAt) return;
    startedAt = Date.now();
    timer = setInterval(renderTimer, 250);
    if (timerBtn) timerBtn.textContent = 'Пауза';
  }

  function pauseTimer() {
    if (!startedAt) return;
    elapsed += Date.now() - startedAt;
    startedAt = 0;
    clearInterval(timer);
    timer = null;
    if (timerBtn) timerBtn.textContent = 'Старт';
    renderTimer();
  }

  timerBtn && timerBtn.addEventListener('click', () => {
    if (startedAt) pauseTimer(); else startTimer();
  });
  timerReset && timerReset.addEventListener('click', () => {
    pauseTimer();
    elapsed = 0;
    renderTimer();
  });

  show(0);
})();
