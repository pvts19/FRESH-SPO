let contact = {display:'+7 (800) 000-00-00', tel:null, demo:true};
api('/api/contact').then(data => {
  contact = data;
  document.querySelectorAll('[data-hotline]').forEach(el => el.textContent = data.display);
  document.querySelectorAll('[data-hotline-label]').forEach(el => el.textContent = data.demo ? 'Горячая линия · демо' : 'Горячая линия');
  document.querySelectorAll('.hotline-note').forEach(el => el.textContent = data.demo ? 'Демонстрационный номер' : 'Телефон горячей линии');
}).catch(() => {});
document.querySelectorAll('.hotline-trigger').forEach(b => b.onclick = () => { closeMenu(); showSupport(); });

function showSupport() {
  content.innerHTML = '<h2>Горячая линия</h2><p>Уточните детали заказа или доставки.</p>' +
    '<div class="support-contact"><strong>' + escapeHTML(contact.display) + '</strong>' +
    (contact.tel ? '<a class="button button-small" href="tel:' + escapeHTML(contact.tel) + '">Позвонить</a>' :
      '<small>Демонстрационный номер. Для звонков укажите рабочий номер в настройках.</small>') + '</div>' +
    '<h3>Задать вопрос оператору</h3><form id="support-form" class="form-grid">' +
    '<label>Ваш вопрос<textarea name="question" required minlength="5" maxlength="1000" rows="4" placeholder="Например, можно ли изменить время доставки?"></textarea></label>' +
    '<small class="schedule-hint">Не указывайте пароли и платёжные данные. Ответ можно посмотреть по коду обращения.</small>' +
    '<p class="error" role="alert" hidden></p><button class="button" type="submit">Отправить вопрос</button></form>' +
    '<button class="text-button support-lookup" id="lookup-ticket" type="button">Посмотреть ответ по коду</button>';
  openModal();
  $('#lookup-ticket').onclick = () => showTicketLookup();
  const form = $('#support-form');
  form.onsubmit = async e => {
    e.preventDefault();
    const button = form.querySelector('button'), err = form.querySelector('.error');
    button.disabled = true; err.hidden = true;
    try {
      const result = await api('/api/support', {method:'POST', body:JSON.stringify({question:new FormData(form).get('question')})});
      content.innerHTML = '<h2>Вопрос отправлен</h2><p>Сохраните код обращения, чтобы прочитать ответ оператора.</p>' +
        '<div class="code-box">' + escapeHTML(result.code) + '</div><div class="auth-actions">' +
        '<button class="outline" id="copy-ticket">Копировать код</button><button class="text-button" id="view-ticket">Посмотреть ответ</button></div>';
      $('#copy-ticket').onclick = async () => {
        try { await navigator.clipboard.writeText(result.code); $('#copy-ticket').textContent = 'Скопировано'; }
        catch { $('#copy-ticket').textContent = 'Выделите код'; }
      };
      $('#view-ticket').onclick = () => showTicketLookup(result.code);
    } catch (ex) { err.textContent = ex.message; err.hidden = false; button.disabled = false; }
  };
}
function showTicketLookup(code='') {
  content.innerHTML = '<h2>Ответ оператора</h2><form id="ticket-form" class="form-grid">' +
    '<label>Код обращения<input name="code" required maxlength="32" value="' + escapeHTML(code) + '"></label>' +
    '<p class="error" role="alert" hidden></p><button class="button" type="submit">Проверить</button></form>' +
    '<div id="ticket-result"></div><button class="text-button support-lookup" id="back-support">Назад к поддержке</button>';
  openModal(); $('#back-support').onclick = showSupport;
  const form = $('#ticket-form');
  async function lookup() {
    const err = form.querySelector('.error'), result = $('#ticket-result');
    err.hidden = true; result.textContent = '';
    try {
      const ticket = await api('/api/support/' + encodeURIComponent(form.elements.code.value.trim().toUpperCase()));
      result.innerHTML = '<p><strong>Вопрос</strong><br>' + escapeHTML(ticket.question) + '</p><p><strong>Ответ</strong><br>' +
        escapeHTML(ticket.reply || 'Оператор ещё не ответил.') + '</p>';
    } catch (ex) { err.textContent = ex.message; err.hidden = false; }
  }
  form.onsubmit = e => { e.preventDefault(); lookup(); };
  if (code) lookup();
}
