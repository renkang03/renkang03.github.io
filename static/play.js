// Gives the embedded game the keyboard, so Space jumps instead of scrolling the page.
{
  const frame = document.querySelector('iframe.game');

  // The game cancels the browser's default click, which would normally move the keyboard to it.
  const listen = () => frame.contentWindow.addEventListener('pointerdown', () => frame.contentWindow.focus());
  frame.addEventListener('load', listen);
  listen();

  // The title screen says "Press Space", so let that work without a click when the whole game is in view.
  addEventListener('keydown', (event) => {
    if (event.code !== 'Space' || event.shiftKey || event.ctrlKey || event.altKey || event.metaKey) return;
    if (document.activeElement !== document.body && document.activeElement !== frame) return;
    const box = frame.getBoundingClientRect();
    if (box.top < -10 || box.bottom > innerHeight + 10) return;
    event.preventDefault();
    const game = frame.contentWindow;
    game.focus();
    game.dispatchEvent(new game.KeyboardEvent('keydown', { code: 'Space', repeat: event.repeat, cancelable: true }));
  });
}
