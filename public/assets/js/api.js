/* Python Quest — клиент API и сессия героя */
(function () {
  const TOKEN_KEY = 'pq_token';
  const listeners = [];

  const PQ = {
    get token() { return localStorage.getItem(TOKEN_KEY) || ''; },
    set token(v) { v ? localStorage.setItem(TOKEN_KEY, v) : localStorage.removeItem(TOKEN_KEY); },
    user: null,

    async request(method, path, body) {
      const headers = { 'Content-Type': 'application/json' };
      if (PQ.token) headers.Authorization = 'Bearer ' + PQ.token;
      let res;
      try {
        res = await fetch(path, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
      } catch (e) {
        throw new Error('Сервер недоступен. Проверь, что backend запущен.');
      }
      let data = null;
      try { data = await res.json(); } catch (e) { data = null; }
      if (!res.ok) {
        const msg = (data && data.error) || `Ошибка ${res.status}`;
        if (res.status === 401) { PQ.token = ''; PQ.user = null; }
        const err = new Error(msg);
        err.status = res.status;
        throw err;
      }
      if (data && data.user) PQ.setUser(data.user);
      return data;
    },
    get(p) { return PQ.request('GET', p); },
    post(p, b) { return PQ.request('POST', p, b || {}); },
    patch(p, b) { return PQ.request('PATCH', p, b || {}); },
    del(p) { return PQ.request('DELETE', p); },

    setUser(u) {
      PQ.user = u;
      listeners.forEach(fn => { try { fn(u); } catch (e) { console.error(e); } });
      document.dispatchEvent(new CustomEvent('pq:user', { detail: u }));
    },
    onUser(fn) { listeners.push(fn); if (PQ.user) fn(PQ.user); },

    async loadUser() {
      if (!PQ.token) return null;
      try {
        const d = await PQ.get('/api/me');
        PQ.setUser(d.user);
        return d.user;
      } catch (e) {
        PQ.token = '';
        return null;
      }
    },
    async requireAuth() {
      const u = await PQ.loadUser();
      if (!u) {
        const back = encodeURIComponent(location.pathname + location.search);
        location.href = 'login.html?next=' + back;
        return null;
      }
      return u;
    },
    async requireAdmin() {
      const u = await PQ.requireAuth();
      if (!u) return null;
      if (!u.isAdmin) {
        alert('Эта страница только для администраторов. Войди как admin.');
        location.href = '../login.html?next=' + encodeURIComponent(location.pathname);
        return null;
      }
      return u;
    },
    async logout() {
      try { await PQ.post('/api/auth/logout'); } catch (e) { /* игнорируем */ }
      PQ.token = '';
      PQ.user = null;
      location.href = location.pathname.includes('/admin/') ? '../login.html' : 'login.html';
    },
    params() { return new URLSearchParams(location.search); },
  };

  window.PQ = PQ;
})();
