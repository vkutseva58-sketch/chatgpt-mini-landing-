(() => {
  'use strict';
  const root = document.documentElement;
  const button = document.getElementById('fullscreen');
  const status = document.getElementById('status');
  let compact = false;
  let pending = false;
  const activeElement = () => document.fullscreenElement || document.webkitFullscreenElement;
  const supported = () => !!((root.requestFullscreen && document.fullscreenEnabled !== false) ||
    (root.webkitRequestFullscreen && document.webkitFullscreenEnabled !== false));
  function sync() {
    const active = !!activeElement() || compact;
    document.body.dataset.expanded = String(active);
    button.setAttribute('aria-pressed', String(active));
    const label = active ? 'Выйти из развёрнутого режима' : supported() ? 'На весь экран' : 'Развернуть игровое поле';
    button.setAttribute('aria-label', label);
    button.title = label;
    button.disabled = pending;
    button.querySelector('path').setAttribute('d', active
      ? 'M4 9h5V4m6 0v5h5M4 15h5v5m6 0v-5h5'
      : 'M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5');
  }
  function fallback() {
    compact = true;
    status.textContent = 'Браузер не разрешил полный экран. Поле расширено; панели браузера остаются. На iPhone можно открыть игру с домашнего экрана через меню «Поделиться» → «На экран Домой».';
    sync();
  }
  button.addEventListener('click', async () => {
    if (pending) return;
    if (compact && !activeElement()) { compact = false; sync(); return; }
    pending = true;
    sync();
    const exiting = !!activeElement();
    try {
      if (exiting) {
        const exit = document.exitFullscreen || document.webkitExitFullscreen;
        await exit.call(document);
      } else if (supported()) {
        if (root.requestFullscreen) await root.requestFullscreen({ navigationUI: 'hide' });
        else await root.webkitRequestFullscreen();
      } else fallback();
    } catch {
      if (exiting) status.textContent = 'Не удалось выйти из полного экрана. Используй Esc или системную кнопку выхода.';
      else fallback();
    } finally { pending = false; sync(); }
  });
  for (const event of ['fullscreenchange', 'webkitfullscreenchange']) {
    document.addEventListener(event, () => { compact = false; sync(); });
  }
  for (const event of ['fullscreenerror', 'webkitfullscreenerror']) {
    document.addEventListener(event, () => { if (!activeElement()) fallback(); });
  }
  // Let the browser handle native Escape; don't also open the game's pause dialog.
  window.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || document.getElementById('modal').open) return;
    if (compact || activeElement()) {
      event.stopImmediatePropagation();
      if (compact) { compact = false; sync(); }
    }
  }, true);
  sync();
})();
