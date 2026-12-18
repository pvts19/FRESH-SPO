let currentPhone = null, currentProfile = null, currentNeedsPassword = false;
function updateAuthUI() {
  document.querySelectorAll('.auth-trigger').forEach(b => {
    b.textContent = currentPhone ? 'Аккаунт' : 'Войти / Регистрация';
  });
  document.querySelectorAll('.header-logout').forEach(b => b.hidden = !currentPhone);
}
document.addEventListener('DOMContentLoaded', () => {
  api('/api/auth/me').then(async data => {
    currentPhone = data.phone; currentNeedsPassword = !!data.needs_password; updateAuthUI();
    if (currentPhone) await refreshProfile();
  }).catch(() => {});
});
document.querySelectorAll('.auth-trigger').forEach(b => b.onclick = () => {
  closeMenu();
  if (currentPhone) openAccount(); else showLogin();
});

async function signOut() {
  try {
    await api('/api/auth/logout', {method:'POST', body:'{}'});
    currentPhone = null; currentProfile = null; currentNeedsPassword = false; updateAuthUI();
    if (modal.open) modal.close();
    try { localStorage.removeItem('freshclean-last-order'); } catch {}
  } catch (ex) {
    content.innerHTML = '<h2>Не удалось выйти</h2><p class="error">' + escapeHTML(ex.message) + '</p><button class="outline" id="retry-logout">Повторить</button>';
    openModal(); $('#retry-logout').onclick = signOut;
  }
}
document.querySelectorAll('.header-logout').forEach(b => b.onclick = signOut);
function showLogin(afterLogin, mode='login') {
  const register = mode === 'register';
  content.innerHTML = '<div class="auth-heading"><span class="auth-symbol">✦</span><h2>' + (register ? 'Регистрация' : 'Вход в аккаунт') + '</h2></div>' +
    '<p>' + (register ? 'Создайте аккаунт по номеру телефона и паролю.' : 'Введите номер телефона и пароль.') + '</p>' +
    '<form id="credentials-form" class="form-grid"><label>Номер телефона<input name="phone" type="tel" autocomplete="username" required maxlength="30" placeholder="+7 999 123-45-67"></label>' +
    '<label>Пароль<input name="password" type="password" autocomplete="' + (register ? 'new-password' : 'current-password') + '" minlength="8" maxlength="128" required></label>' +
    (register ? '<label>Повторите пароль<input name="confirm" type="password" autocomplete="new-password" minlength="8" maxlength="128" required></label>' : '') +
    '<p class="error" role="alert" hidden></p><button class="button" type="submit">' + (register ? 'Создать аккаунт' : 'Войти') + '</button></form>' +
    '<div class="auth-actions"><button class="text-button" id="switch-auth" type="button">' + (register ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Регистрация') + '</button></div>';
  openModal();
  $('#switch-auth').onclick = () => showLogin(afterLogin, register ? 'login' : 'register');
  const form = $('#credentials-form');
  form.onsubmit = async e => {
    e.preventDefault();
    const button = form.querySelector('[type="submit"]'), err = form.querySelector('.error');
    const data = Object.fromEntries(new FormData(form));
    err.hidden = true;
    if (register && data.password !== data.confirm) {
      err.textContent = 'Пароли не совпадают'; err.hidden = false; return;
    }
    button.disabled = true;
    try {
      const result = await api('/api/auth/' + (register ? 'register' : 'login'),
        {method:'POST', body:JSON.stringify({phone:data.phone, password:data.password})});
      currentPhone = result.phone; currentNeedsPassword = false; updateAuthUI();
      await finishLogin(afterLogin);
    } catch (ex) { err.textContent = ex.message; err.hidden = false; button.disabled = false; }
  };
}

function showPasswordSetup(afterSetup) {
  content.innerHTML = '<h2>Установите пароль</h2><p>Для ранее созданного аккаунта нужен пароль для дальнейшего входа.</p>' +
    '<form id="setup-password" class="form-grid"><label>Новый пароль<input name="password" type="password" autocomplete="new-password" minlength="8" maxlength="128" required></label>' +
    '<label>Повторите пароль<input name="confirm" type="password" autocomplete="new-password" minlength="8" maxlength="128" required></label>' +
    '<p class="error" role="alert" hidden></p><button class="button" type="submit">Сохранить пароль</button></form>';
  openModal();
  const form = $('#setup-password');
  form.onsubmit = async e => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form)), err = form.querySelector('.error'), button = form.querySelector('button');
    if (data.password !== data.confirm) { err.textContent = 'Пароли не совпадают'; err.hidden = false; return; }
    button.disabled = true; err.hidden = true;
    try {
      await api('/api/auth/password', {method:'POST', body:JSON.stringify({password:data.password})});
      currentNeedsPassword = false;
      await finishLogin(afterSetup);
    } catch (ex) { err.textContent = ex.message; err.hidden = false; button.disabled = false; }
  };
}

async function openAccount() {
  if (!currentPhone) { showLogin(openAccount); return; }
  if (currentNeedsPassword) { showPasswordSetup(openAccount); return; }
  try {
    const profile = await refreshProfile();
    if (!profile.complete) { showProfile(openAccount, true); return; }
  } catch (ex) {
    if (ex.status === 401) {
      currentPhone = null; currentProfile = null; currentNeedsPassword = false; updateAuthUI(); showLogin(openAccount); return;
    }
    content.innerHTML = '<h2>Аккаунт</h2><p class="error">' + escapeHTML(ex.message) + '</p><button class="outline" id="retry-account">Повторить</button>';
    openModal(); $('#retry-account').onclick = openAccount; return;
  }
  content.innerHTML = '<div class="account-heading"><h2>Мой аккаунт</h2><button class="outline" id="sign-out" type="button">Выйти</button></div><p class="verified-phone">Номер аккаунта · ' + escapeHTML(currentPhone) + '</p>' +
    '<button class="outline profile-link" id="edit-profile" type="button">Профиль и адреса</button>' +
    '<h3>Мои заказы</h3><div id="account-orders"><p>Загрузка…</p></div>' +
    '<p class="error" id="account-error" role="alert" hidden></p>';
  openModal();
  const list = $('#account-orders'), err = $('#account-error');
  $('#edit-profile').onclick = () => showProfile(openAccount);
  $('#sign-out').onclick = signOut;
  try {
    const data = await api('/api/my/orders');
    if (!list.isConnected) return;
    list.innerHTML = data.orders.length ? data.orders.map(o =>
      '<button class="account-order" type="button" data-code="' + escapeHTML(o.code) + '"><span><strong>' + escapeHTML(o.status) +
      '</strong><small>№ ' + escapeHTML(o.code) + '</small></span><b>' + money(o.total) + '</b></button>'
    ).join('') : '<p>У вас пока нет заказов.</p>';
    list.querySelectorAll('[data-code]').forEach(b => b.onclick = async () => {
      try { await showStatus(b.dataset.code); } catch (ex) { err.textContent = ex.message; err.hidden = false; }
    });
  } catch (ex) { if (list.isConnected) { list.textContent = ''; err.textContent = ex.message; err.hidden = false; } }
}
