async function refreshProfile() {
  currentProfile = await api('/api/profile');
  return currentProfile;
}
async function finishLogin(afterLogin) {
  try {
    const profile = await refreshProfile();
    const next = afterLogin || openAccount;
    if (!profile.complete) { showProfile(next, true); return; }
    modal.close();
    next();
  } catch {
    content.innerHTML = '<h2>Не удалось загрузить профиль</h2><p>Попробуйте ещё раз.</p><button class="button" id="retry-profile">Повторить</button>';
    $('#retry-profile').onclick = () => finishLogin(afterLogin);
  }
}
function blankAddress() {
  return {id:'', label:'Дом', line:'', apartment:'', entrance:'', floor:'', intercom:'', notes:'', default:false};
}
function addressText(a) {
  return [a.line, a.apartment && 'кв. ' + a.apartment, a.entrance && 'подъезд ' + a.entrance,
    a.floor && 'этаж ' + a.floor, a.intercom && 'домофон ' + a.intercom].filter(Boolean).join(', ');
}
function profileField(label, field, value, max, placeholder='', required=false) {
  return '<label>' + label + '<input data-field="' + field + '" value="' + escapeHTML(value || '') +
    '" maxlength="' + max + '" placeholder="' + escapeHTML(placeholder) + '" ' + (required ? 'required' : '') + '></label>';
}
async function showProfile(onSaved, onboarding=false) {
  modal.classList.add('wide');
  content.innerHTML = '<h2>Профиль клиента</h2><p>Загрузка…</p>';
  openModal();
  let profile;
  try { profile = await refreshProfile(); }
  catch (ex) {
    if (ex.status === 401) {
      currentPhone = null; currentProfile = null; currentNeedsPassword = false; updateAuthUI();
      modal.classList.remove('wide'); showLogin(() => showProfile(onSaved, onboarding)); return;
    }
    content.innerHTML = '<h2>Профиль клиента</h2><p class="error">' + escapeHTML(ex.message) + '</p><button class="outline" id="retry-profile">Повторить</button>';
    $('#retry-profile').onclick = () => showProfile(onSaved, onboarding);
    return;
  }
  if (!modal.open) return;
  const draft = {name:profile.name, email:profile.email, addresses:profile.addresses.map(a => ({...a}))};
  if (!draft.addresses.length) { const a = blankAddress(); a.default = true; draft.addresses.push(a); }
  function draw() {
    content.innerHTML = '<div class="kicker">' + (onboarding ? 'ЗАВЕРШЕНИЕ РЕГИСТРАЦИИ' : 'ЛИЧНЫЙ КАБИНЕТ') + '</div>' +
      '<div class="account-heading"><h2>' + (onboarding ? 'Заполните профиль' : 'Профиль и адреса') + '</h2><button class="outline" id="profile-logout" type="button">Выйти</button></div>' +
      '<p class="verified-phone">Номер аккаунта · ' + escapeHTML(currentPhone) + '</p>' +
      '<form id="profile-form" class="form-grid">' +
      '<label>Имя и фамилия<input name="name" autocomplete="name" required minlength="2" maxlength="100" value="' + escapeHTML(draft.name) + '" placeholder="Как к вам обращаться"></label>' +
      '<label>Email <span class="optional">необязательно</span><input name="email" type="email" autocomplete="email" maxlength="254" value="' + escapeHTML(draft.email) + '" placeholder="mail@example.com"></label>' +
      '<div class="profile-section-title"><h3>Адреса доставки</h3><span>' + draft.addresses.length + ' из 10</span></div>' +
      '<div id="address-list">' + draft.addresses.map((a,i) =>
        '<fieldset class="address-card" data-index="' + i + '" data-id="' + escapeHTML(a.id) + '">' +
        '<legend>Адрес ' + (i+1) + '</legend><div class="address-fields">' +
        profileField('Название', 'label', a.label, 40, 'Дом, работа', true) +
        profileField('Город, улица, дом', 'line', a.line, 180, 'Москва, ул. Лесная, д. 10', true) +
        '<div class="address-grid">' + profileField('Квартира', 'apartment', a.apartment, 30) +
        profileField('Подъезд', 'entrance', a.entrance, 20) + profileField('Этаж', 'floor', a.floor, 20) +
        profileField('Домофон', 'intercom', a.intercom, 30) + '</div>' +
        profileField('Комментарий курьеру', 'notes', a.notes, 300, 'Необязательно') +
        '<div class="address-actions"><label class="radio-label"><input type="radio" name="default-address" ' + (a.default ? 'checked' : '') + '> Основной адрес</label>' +
        (draft.addresses.length > 1 ? '<button class="text-button remove-address" type="button" data-index="' + i + '">Удалить</button>' : '') + '</div></div></fieldset>'
      ).join('') + '</div>' +
      '<button class="outline" id="add-address" type="button" ' + (draft.addresses.length >= 10 ? 'disabled' : '') + '>Добавить адрес</button>' +
      '<p class="error" role="alert" hidden></p><button class="button" type="submit">Сохранить профиль</button></form>';
    $('#profile-logout').onclick = signOut;
    const form = $('#profile-form');
    function readDraft() {
      draft.name = form.elements.name.value;
      draft.email = form.elements.email.value;
      draft.addresses = [...form.querySelectorAll('.address-card')].map(card => {
        const a = {id:card.dataset.id, default:card.querySelector('[name="default-address"]').checked};
        card.querySelectorAll('[data-field]').forEach(input => a[input.dataset.field] = input.value);
        return a;
      });
    }
    $('#add-address').onclick = () => {
      readDraft();
      if (draft.addresses.length >= 10) return;
      const a = blankAddress(); a.label = 'Адрес ' + (draft.addresses.length + 1);
      draft.addresses.push(a); draw();
      form.closest('dialog')?.scrollTo(0,0);
      $('#address-list .address-card:last-child input').focus();
    };
    form.querySelectorAll('.remove-address').forEach(button => button.onclick = () => {
      readDraft(); draft.addresses.splice(Number(button.dataset.index), 1);
      if (!draft.addresses.some(a => a.default)) draft.addresses[0].default = true;
      draw();
    });
    form.onsubmit = async e => {
      e.preventDefault(); readDraft();
      const button = form.querySelector('[type="submit"]'), err = form.querySelector('.error');
      button.disabled = true; err.hidden = true;
      try {
        currentProfile = await api('/api/profile', {method:'PUT', body:JSON.stringify(draft)});
        modal.classList.remove('wide'); modal.close();
        if (onSaved) onSaved(); else openAccount();
      } catch (ex) { err.textContent = ex.message; err.hidden = false; button.disabled = false; }
    };
  }
  draw();
}
modal.addEventListener('close', () => modal.classList.remove('wide'));
