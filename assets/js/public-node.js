const dialog = document.querySelector('#guide-image-dialog');
if (dialog instanceof HTMLDialogElement && typeof dialog.showModal === 'function') {
  const image = dialog.querySelector('[data-enlarged-guide-image]');
  const caption = dialog.querySelector('[data-enlarged-guide-caption]');
  const title = dialog.querySelector('#guide-image-title');
  const fullSize = dialog.querySelector('[data-full-size-guide-image]');
  let opener = null;
  document.querySelectorAll('[data-guide-image]').forEach(link => {
    link.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const preview = link.querySelector('img');
      if (!(preview instanceof HTMLImageElement)) return;
      event.preventDefault();
      opener = link;
      image.src = link.href;
      image.alt = preview.alt;
      fullSize.href = link.href;
      caption.textContent = link.closest('figure')?.querySelector('figcaption')?.textContent || '';
      title.textContent = link.closest('section')?.querySelector('h2')?.textContent || 'Guide image';
      dialog.showModal();
    });
  });
  dialog.querySelector('[data-close-guide-image]').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener('close', () => { image.removeAttribute('src'); opener?.focus(); });
}

// A local reading aid only: no accounts, analytics, form submissions or storage.
const chapters = [...document.querySelectorAll('.node-chapter[id]')];
const contents = [...document.querySelectorAll('.node-contents a')];
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => {
    const current = entries.filter(entry => entry.isIntersecting)
      .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
    if (!current) return;
    contents.forEach(link => {
      if (link.hash === `#${current.target.id}`) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }, { rootMargin: '-15% 0px -55% 0px', threshold: 0 });
  chapters.forEach(chapter => observer.observe(chapter));
}
