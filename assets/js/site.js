(function () {
  var contact = document.querySelector('[data-email-contact]');
  if (!contact) return;
  var button = contact.querySelector('[data-copy-email]');
  var status = contact.querySelector('[role="status"]');
  var email = button.dataset.copyEmail;

  function copyWithSelection() {
    var field = document.createElement('textarea');
    field.value = email;
    field.readOnly = true;
    field.setAttribute('aria-hidden', 'true');
    field.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0';
    document.body.appendChild(field);
    try {
      field.select();
      field.setSelectionRange(0, email.length);
      if (!document.execCommand('copy')) throw new Error('Copy unavailable');
    } finally {
      field.remove();
    }
  }

  button.addEventListener('click', async function () {
    button.disabled = true;
    try {
      try {
        await navigator.clipboard.writeText(email);
      } catch (error) {
        copyWithSelection();
      }
      status.textContent = 'Copied ' + email;
    } catch (error) {
      status.textContent = 'Select and copy this address: ' + email;
    } finally {
      button.disabled = false;
      button.focus({ preventScroll: true });
    }
  });
  button.hidden = false;
  contact.classList.add('profile__email--ready');
}());

(function () {
  var root = document.documentElement;
  var button = document.querySelector('.theme-toggle');

  if (!button) return;

  var system = window.matchMedia('(prefers-color-scheme: dark)');
  function systemTheme() {
    return system.matches ? 'dark' : 'light';
  }

  function applyTheme(theme) {
    root.dataset.theme = theme;
    var next = theme === 'dark' ? 'light' : 'dark';
    button.title = 'Switch to ' + next + ' theme';
    button.setAttribute('aria-label', button.title);
    var themeColor = document.querySelector('meta[name="theme-color"]');
    if (themeColor) {
      themeColor.setAttribute('content', getComputedStyle(root).getPropertyValue('--canvas').trim());
    }
  }

  applyTheme(root.dataset.theme || systemTheme());
  if (system.addEventListener) {
    system.addEventListener('change', function () {
      if (root.dataset.followSystem) applyTheme(systemTheme());
    });
  }

  button.addEventListener('click', function () {
    var next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    if (next === systemTheme()) root.dataset.followSystem = 'true';
    else delete root.dataset.followSystem;
    applyTheme(next);
    try {
      if (root.dataset.followSystem) localStorage.removeItem('qz-theme');
      else localStorage.setItem('qz-theme', next);
    } catch (error) {}
  });
  button.hidden = false;
}());
