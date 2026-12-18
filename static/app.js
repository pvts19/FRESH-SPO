const $ = s => document.querySelector(s);
const money = n => new Intl.NumberFormat('ru-RU').format(n) + ' ₽';
const escapeHTML = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icons = {
  truck:'<path d="M3 6h12v11H3zM15 10h4l3 4v3h-7z"/><circle cx="7" cy="18" r="2"/><circle cx="18" cy="18" r="2"/>',
  calendar:'<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18m-13 5 2 2 5-5"/>',
  shield:'<path d="M12 2 4 5v6c0 5 3.5 8.5 8 11 4.5-2.5 8-6 8-11V5z"/><path d="m8 12 3 3 5-6"/>',
  receipt:'<path d="M5 3h14v18l-3-2-4 2-4-2-3 2zM8 8h8m-8 4h8m-8 4h5"/>',
  bag:'<path d="M4 8h16l-1 13H5zM8 9V6a4 4 0 0 1 8 0v3"/>',
  sparkles:'<path d="m10 2 2.2 6.8L19 11l-6.8 2.2L10 20l-2.2-6.8L1 11l6.8-2.2zM19 15l1 3 3 1-3 1-1 3-1-3-3-1 3-1z"/>',
  home:'<path d="m2 11 10-9 10 9M5 9v12h14V9M9 21v-8h6v8"/>'
};
const icon = name => '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">' + (icons[name] || '') + '</svg>';
document.querySelectorAll('[data-icon]').forEach(el => el.innerHTML = icon(el.dataset.icon));

const art = {
  coat:'<path fill="#91b4e9" d="M37 18 24 24 13 53l10 5 8-18-3 43h38l-3-43 8 18 10-5-11-29-13-6z"/><path fill="#c6d9f6" d="m37 18 10 9 10-9-3-7H40z"/><path fill="#d5e4fa" d="m37 18 10 9-7 13-7-17zm20 0-10 9 7 13 7-17z"/><path d="M47 28v53m-15-23 9 2m12 0 9-2"/><circle cx="51" cy="45" r="1.5"/><circle cx="51" cy="55" r="1.5"/>',
  jacket:'<path fill="#93c9b9" d="m34 21-12 5-10 32 11 4 8-21-2 34q18 5 36 0l-2-34 8 21 11-4-10-32-12-5z"/><path fill="#c1e1d5" d="m34 21 6-8h15l6 8-14 7z"/><path d="M47 28v48M30 38h34M30 49h34M29 61h36M18 45l8 3m42 0 8-3"/>',
  dress:'<path fill="#b9a2df" d="m37 14 6 3q4 8 9 0l6-3 3 18-7 13 15 38q-21 8-43 0l14-38-7-13z"/><path fill="#dfd0f0" d="M37 14q10 16 21 0l-5 18H42z"/><path d="M40 45h14m-11 5-7 29m15-29 8 29"/>',
  suit:'<path fill="#8ca7c8" d="m36 17-13 7-10 35 10 4 9-24-2 37 15-3 2-17 2 17 15 3-2-37 9 24 10-4-10-35-13-7z"/><path fill="#d6e4f4" d="m36 17 11 8 11-8-4 17-7 12-7-12z"/><path fill="#708eb5" d="m36 17 11 29-13-13 4-5-5-5zm22 0L47 46l13-13-4-5 5-5z"/><path d="M47 45v12m-13-4 8 1m11 0 8-1"/>',
  shoes:'<path fill="#dcaa79" d="M20 33q9 8 16 0l9 13 20 9q8 4 8 12H19q-6-4-3-13z"/><path fill="#f3d0a6" d="M16 62q21 5 57 1v6H19q-4 0-3-7z"/><path d="m37 40-6 5m12-1-6 5m11-1-5 5M21 36q1 14 10 17"/>',
  linen:'<path fill="#8ec4d9" d="M17 49q0-5 6-7l41-9 15 9v16l-43 13-19-9z"/><path fill="#c4e3ec" d="m17 49 19 10 43-17-15-9z"/><path fill="#add5e3" d="M24 33q0-5 5-6l32-9 15 8v12L35 51l-11-7z"/><path fill="#d8edf3" d="m24 33 12 8 40-15-15-8z"/><path d="m36 59 0 12m0-30v10m-13 5 10 5m10 1 28-10"/>'
};
const garment = id => '<svg class="garment" viewBox="0 0 94 94" aria-hidden="true"><circle cx="48" cy="48" r="42" fill="#ffffff" opacity=".45"/><g stroke="#526d94" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round">' + (art[id] || '') + '</g></svg>';
let catalog = [], quantities = {}, slots = [], returnTimes = [], today = '', minCleaningDays = 2, maxReturnDays = 30;
const modal = $('#modal'), content = $('#modal-content');
function openModal() { if (!modal.open) modal.showModal(); }
$('.close').addEventListener('click', () => modal.close());
modal.addEventListener('click', e => { if (e.target === modal) modal.close(); });
async function api(url, options = {}) {
  const response = await fetch(url, { ...options, headers: {'Content-Type':'application/json', ...(options.headers || {})} });
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.error || 'Не удалось выполнить запрос');
    error.status = response.status;
    throw error;
  }
  return result;
}
function selected() { return catalog.filter(i => quantities[i.id] > 0).map(i => ({...i, qty:quantities[i.id]})); }
function total() { return selected().reduce((sum,i) => sum + i.price * i.qty, 0); }
function countLabel(n) {
  const a = n % 100, b = n % 10;
  return n + ' ' + (a >= 11 && a <= 14 ? 'вещей' : b === 1 ? 'вещь' : b >= 2 && b <= 4 ? 'вещи' : 'вещей');
}
function renderCatalog() {
  $('#catalog').innerHTML = catalog.map(i => {
    const q = quantities[i.id] || 0;
    return '<article class="service-card ' + (q ? 'selected' : '') + '">' + garment(i.id) +
      '<h3>' + escapeHTML(i.name) + '</h3><div class="service-price">' + money(i.price) + ' / шт.</div>' +
      '<div class="counter"><button type="button" data-id="' + i.id + '" data-delta="-1" aria-label="Убрать: ' + escapeHTML(i.name) + '" ' + (!q ? 'disabled' : '') + '>−</button>' +
      '<output>' + q + '</output><button type="button" data-id="' + i.id + '" data-delta="1" aria-label="Добавить: ' + escapeHTML(i.name) + '" ' + (q >= 20 ? 'disabled' : '') + '>+</button></div></article>';
  }).join('');
  $('#summary-count').textContent = countLabel(selected().reduce((s,i) => s + i.qty,0));
  $('#summary-total').textContent = money(total());
  $('#checkout').disabled = !selected().length;
}
$('#catalog').addEventListener('click', e => {
  const b = e.target.closest('button[data-id]');
  if (!b) return;
  const id = b.dataset.id, delta = Number(b.dataset.delta);
  quantities[id] = Math.max(0, Math.min(20, (quantities[id] || 0) + delta));
  renderCatalog();
  const next = document.querySelector('button[data-id="' + id + '"][data-delta="' + delta + '"]');
  if (next && !next.disabled) next.focus();
});
function addDays(value, days) {
  const d = new Date(value + 'T12:00:00Z');
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0,10);
}
function maxDate() { return addDays(today, 30); }
function displayDate(value) { return value ? value.split('-').reverse().join('.') : ''; }
$('#checkout').addEventListener('click', async () => {
  if (!selected().length) return;
  if (!currentPhone) { showLogin(() => $('#checkout').click()); return; }
  if (currentNeedsPassword) { showPasswordSetup(() => $('#checkout').click()); return; }
  let profile;
  try { profile = await refreshProfile(); }
  catch (ex) {
    if (ex.status === 401) {
      currentPhone = null; currentProfile = null; currentNeedsPassword = false; updateAuthUI();
      showLogin(() => $('#checkout').click()); return;
    }
    content.innerHTML = '<h2>Оформление заказа</h2><p class="error">' + escapeHTML(ex.message) + '</p><button class="outline" id="retry-checkout">Повторить</button>';
    openModal();
    $('#retry-checkout').onclick = () => $('#checkout').click();
    return;
  }
  if (!profile.complete) { showProfile(() => $('#checkout').click(), true); return; }
  content.innerHTML = '<h2>Оформление заказа</h2><p>Выберите адрес и время приезда курьера.</p>' +
    '<div class="mini-summary">' + selected().map(i => '<div><span>' + escapeHTML(i.name) + ' × ' + i.qty + '</span><span>' + money(i.price*i.qty) + '</span></div>').join('') +
    '<div class="total"><span>Итого</span><span>' + money(total()) + '</span></div></div>' +
    '<form id="order-form" class="form-grid"><div class="verified-phone">Аккаунт · ' + escapeHTML(profile.name) + ' · ' + escapeHTML(currentPhone) + '</div>' +
    '<label>Адрес доставки<select name="address_id" required>' + profile.addresses.map(a =>
      '<option value="' + escapeHTML(a.id) + '" ' + (a.default ? 'selected' : '') + '>' + escapeHTML(a.label + ' · ' + a.line) + '</option>'
    ).join('') + '</select></label><div class="address-preview" id="address-preview"></div>' +
    '<button class="text-button edit-addresses" type="button" id="edit-addresses">Добавить или изменить адрес</button>' +
    '<fieldset class="schedule-fields"><legend>Забор вещей</legend>' +
    '<label>Дата забора<input name="pickup_date" type="date" required min="' + today + '" max="' + maxDate() + '" value="' + today + '"></label>' +
    '<label>Время приезда курьера<select name="slot">' + slots.map(s => '<option>' + s + '</option>').join('') + '</select></label></fieldset>' +
    '<fieldset class="schedule-fields"><legend>Обратная доставка</legend>' +
    '<p class="schedule-hint">Когда вам будет удобно получить чистые вещи?</p>' +
    '<label>Желаемая дата возврата<input name="return_date" type="date" required></label>' +
    '<label>Желаемое время<select name="return_time" required>' + returnTimes.map(s => '<option ' + (s === '12:00' ? 'selected' : '') + '>' + s + '</option>').join('') + '</select></label>' +
    '<p class="schedule-hint">Доступно через ' + minCleaningDays + '–' + maxReturnDays + ' дней после забора. Время указано по Москве.</p></fieldset>' +
    '<p class="error" role="alert" hidden></p><button class="button" type="submit">Подтвердить заказ</button></form>';
  openModal();
  const form = $('#order-form');
  function preview() {
    const a = profile.addresses.find(a => a.id === form.elements.address_id.value);
    $('#address-preview').textContent = a ? addressText(a) + (a.notes ? ' · ' + a.notes : '') : '';
  }
  form.elements.address_id.onchange = preview; preview();
  function updateReturnDate() {
    const pickup = form.elements.pickup_date.value, field = form.elements.return_date;
    if (!pickup) { field.value = ''; return; }
    field.min = addDays(pickup, minCleaningDays);
    field.max = addDays(pickup, maxReturnDays);
    if (!field.value || field.value < field.min || field.value > field.max) field.value = field.min;
  }
  form.elements.pickup_date.onchange = updateReturnDate; updateReturnDate();
  $('#edit-addresses').onclick = () => showProfile(() => $('#checkout').click());
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const btn = form.querySelector('[type="submit"]'), err = form.querySelector('.error');
    const data = Object.fromEntries(new FormData(form));
    data.items = Object.fromEntries(selected().map(i => [i.id, i.qty]));
    btn.disabled = true; err.hidden = true;
    try {
      const result = await api('/api/orders', {method:'POST', body:JSON.stringify(data)});
      try { localStorage.setItem('freshclean-last-order', result.code); } catch {}
      quantities = {}; renderCatalog();
      content.innerHTML = '<h2>Заказ принят</h2><p>Заказ сохранён в вашем аккаунте.</p><div class="code-box"><span>' + result.code + '</span><button class="outline" id="copy-code" type="button">Копировать</button></div><p>Стоимость: <strong>' + money(result.total) + '</strong></p><button class="button" id="show-order" type="button">Посмотреть статус</button>';
      $('#copy-code').onclick = async () => {
        try { await navigator.clipboard.writeText(result.code); $('#copy-code').textContent = 'Скопировано'; }
        catch { $('#copy-code').textContent = 'Выделите номер'; }
      };
      $('#show-order').onclick = async () => {
        try { await showStatus(result.code); } catch (ex) { $('#show-order').textContent = ex.message; }
      };
    } catch (ex) { err.textContent = ex.message; err.hidden = false; btn.disabled = false; }
  });
});
const statuses = ['Принят','Курьер назначен','В чистке','Готов к доставке','Доставлен'];
function showTracking() {
  let last = '';
  try { last = localStorage.getItem('freshclean-last-order') || ''; } catch {}
  content.innerHTML = '<h2>Мой заказ</h2><p>Введите номер заказа из подтверждения.</p><form id="track-form" class="form-grid">' +
    '<label>Номер заказа<input name="code" required maxlength="16" value="' + escapeHTML(last) + '" placeholder="Например, A1B2C3D4E5F60789" autocapitalize="characters"></label>' +
    '<p class="error" role="alert" hidden></p><button class="button" type="submit">Проверить статус</button></form>';
  openModal();
  $('#track-form').onsubmit = async e => {
    e.preventDefault();
    const form = e.currentTarget, err = form.querySelector('.error');
    try { await showStatus(new FormData(form).get('code').trim().toUpperCase()); }
    catch (ex) { err.textContent = ex.message; err.hidden = false; }
  };
}
async function showStatus(code) {
  const data = await api('/api/orders/' + encodeURIComponent(code));
  content.innerHTML = '<h2>Статус заказа</h2><p>№ ' + escapeHTML(data.code) + '</p><strong>' + escapeHTML(data.status) + '</strong>' +
    '<div class="timeline">' + statuses.map((s,i) => '<div class="' + (i <= data.status_index ? 'done' : '') + '"><i></i>' + s + '</div>').join('') + '</div>' +
    '<p>Забор: ' + escapeHTML(displayDate(data.pickup_date)) + ', ' + escapeHTML(data.slot) +
    '<br>Обратная доставка: ' + (data.return_date ? escapeHTML(displayDate(data.return_date) + ', ' + data.return_time) : 'не указана') + '<br>Адрес: ' + escapeHTML(data.address || '') + '<br>Стоимость: <strong>' + money(data.total) + '</strong></p>' +
    '<button class="outline" id="back-track" type="button">Другой заказ</button>';
  $('#back-track').onclick = openAccount;
}
document.querySelectorAll('.track-trigger').forEach(b => b.onclick = () => { closeMenu(); openAccount(); });
const menu = $('.menu-toggle'), mobile = $('.mobile-nav');
function closeMenu() { mobile.hidden = true; menu.setAttribute('aria-expanded','false'); menu.setAttribute('aria-label','Открыть меню'); }
menu.onclick = () => {
  if (!mobile.hidden) return closeMenu();
  mobile.hidden = false; menu.setAttribute('aria-expanded','true'); menu.setAttribute('aria-label','Закрыть меню');
};
mobile.querySelectorAll('a').forEach(a => a.onclick = closeMenu);
api('/api/catalog').then(data => {
  catalog = data.items; slots = data.slots; today = data.today;
  returnTimes = data.return_times; minCleaningDays = data.min_cleaning_days; maxReturnDays = data.max_return_days;
  renderCatalog();
}).catch(() => { $('#catalog').textContent = 'Не удалось загрузить каталог. Обновите страницу.'; });
