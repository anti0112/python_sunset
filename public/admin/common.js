/* Python Quest — общие элементы админки */
(function () {
  const PQ = window.PQ;

  const LINKS = [
    { href: 'index.html', ico: '📊', label: 'ОБЗОР' },
    { href: 'courses.html', ico: '📚', label: 'КУРСЫ' },
    { href: 'lessons.html', ico: '📖', label: 'УРОКИ' },
    { href: 'constructor.html', ico: '🛠️', label: 'КОНСТРУКТОР' },
  ];

  function topbar(active) {
    return `<header class="top-bar">
      <a class="top-logo" href="../index.html" style="text-decoration:none">
        <span class="logo-ico">🐍</span>
        <div>
          <div class="logo-title">PYTHON QUEST · АДМИНКА</div>
          <div class="logo-sub">◆ ПАНЕЛЬ УПРАВЛЕНИЯ ◆</div>
        </div>
      </a>
      <div class="top-actions">
        ${LINKS.map(l => `<a class="btn btn-small ${active === l.href ? 'btn-yellow' : 'btn-ghost'}" href="${l.href}">${l.ico} ${l.label}</a>`).join('')}
<<<<<<< HEAD
        <a class="btn btn-small btn-blue" href="../index.html">🏰 В ГИЛЬДИЮ</a>
=======
        <a class="btn btn-small btn-blue" href="../index.html">🏠 НА САЙТ</a>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
        <button class="btn btn-small btn-red" id="admin-logout">↩ ВЫХОД</button>
      </div>
    </header>`;
  }

  async function boot(active) {
    const user = await PQ.requireAdmin();
    if (!user) return null;
    const host = document.getElementById('topbar');
    if (host) host.outerHTML = topbar(active);
    const out = document.getElementById('admin-logout');
    if (out) out.onclick = () => PQ.logout();
    return user;
  }

  window.AdminUI = { boot, topbar };
})();
