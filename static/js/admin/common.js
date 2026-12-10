/* Python Quest — общие элементы админки на Django-оболочке. */
(function () {
  const PQ = window.PQ;

  async function boot(active) {
    const user = await PQ.requireAdmin();
    if (!user) return null;
    const out = document.getElementById('admin-logout');
    if (out) out.onclick = () => PQ.logout();
    return user;
  }

  window.AdminUI = { boot };
})();
