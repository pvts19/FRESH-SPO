const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g,c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const statuses = ['Принят','Курьер назначен','В чистке','Готов к доставке','Доставлен'];
let password = '';
async function request(path, method='GET', body) {
  const r = await fetch(path, {method, headers:{'Content-Type':'application/json','X-Admin-Password':password}, ...(body ? {body:JSON.stringify(body)} : {})});
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || 'Ошибка запроса');
  return data;
}
async function load() {
  const data = await request('/api/admin/orders');
  $('#order-list').innerHTML = data.orders.length ? data.orders.map(o =>
    '<article class="admin-order"><h3>№ ' + esc(o.code) + '</h3><p>' + esc(o.name) + ' · ' + esc(o.phone) + '</p><p>' + esc(o.address) + '</p><p>Забор ' + esc(o.pickup_date.split('-').reverse().join('.')) + ', ' + esc(o.slot) + '</p><p><strong>Обратная доставка</strong> ' +
    (o.return_date ? esc(o.return_date.split('-').reverse().join('.')) + ', ' + esc(o.return_time || '') : 'не указана') + '</p><p>' +
    o.items.map(i => esc(i.name) + ' × ' + i.qty).join(', ') + ' · <strong>' + new Intl.NumberFormat('ru-RU').format(o.total) + ' ₽</strong></p>' +
    '<label class="field-label">Статус<select data-code="' + esc(o.code) + '">' + statuses.map((s,i) => '<option value="' + i + '" ' + (i === o.status_index ? 'selected' : '') + '>' + s + '</option>').join('') + '</select></label></article>').join('') : '<p>Заказов пока нет.</p>';
  await loadTickets();
}
async function loadTickets() {
  const data = await request('/api/admin/tickets');
  $('#ticket-list').innerHTML = data.tickets.length ? data.tickets.map(t =>
    '<article class="admin-order"><h3>' + (t.reply ? 'Ответ отправлен' : 'Новый вопрос') + '</h3><p>' +
    esc(new Date(t.created * 1000).toLocaleString('ru-RU', {timeZone:'Europe/Moscow'})) + '</p><p>' + esc(t.question) + '</p>' +
    '<form class="ticket-reply form-grid" data-code="' + esc(t.code) + '"><label>Ответ клиенту<textarea name="reply" required maxlength="1000" rows="3">' +
    esc(t.reply) + '</textarea></label><p class="error" role="alert" hidden></p><button class="outline" type="submit">Сохранить ответ</button></form></article>'
  ).join('') : '<p>Обращений пока нет.</p>';
}
$('#ticket-list').onsubmit = async e => {
  const form = e.target.closest('.ticket-reply');
  if (!form) return;
  e.preventDefault();
  const button = form.querySelector('button'), err = form.querySelector('.error');
  button.disabled = true; err.hidden = true;
  try {
    await request('/api/admin/tickets/' + form.dataset.code, 'PATCH', {reply:new FormData(form).get('reply')});
    await loadTickets();
  } catch (ex) { err.textContent = ex.message; err.hidden = false; button.disabled = false; }
};
$('#login').onsubmit = async e => {
  e.preventDefault();
  password = new FormData(e.currentTarget).get('password');
  const err = $('#login .error'); err.hidden = true;
  try { await load(); $('#login').hidden = true; $('#orders').hidden = false; $('#login').reset(); }
  catch (ex) { password = ''; err.textContent = ex.message; err.hidden = false; }
};
function report(ex) { $('#admin-error').textContent = ex.message; $('#admin-error').hidden = false; }
$('#refresh').onclick = async () => { try { $('#admin-error').hidden = true; await load(); } catch(ex) { report(ex); } };
$('#logout').onclick = () => { password = ''; $('#orders').hidden = true; $('#login').hidden = false; $('#order-list').innerHTML = ''; $('#ticket-list').innerHTML = ''; };
$('#order-list').onchange = async e => {
  if (!e.target.matches('select[data-code]')) return;
  const select = e.target; select.disabled = true; $('#admin-error').hidden = true;
  try { await request('/api/admin/orders/' + select.dataset.code, 'PATCH', {status:Number(select.value)}); }
  catch(ex) { report(ex); try { await load(); } catch(err) { report(err); } }
  finally { select.disabled = false; }
};
