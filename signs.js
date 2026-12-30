/* The signs in the margin (scripts/signs.py, css/signs.css): each day's and
   essay's page carries one to four, written into it when it is built.
   Pressing a sign opens a card with one related page, and "turn the page"
   there brings the next, round to the first (Ryan, 30 December 2026: one
   at a time, not a list or an index).

   The order: pages sharing more of this page's signs first, then onward
   through the book's year from this page. Pages already visited by the
   signs, in this tab, go last, so that two close relations don't only lead
   back to each other. The pages are in days/signs.json, loaded at the
   first press. */
(() => {
  const aside = document.getElementById('margin-signs');
  if (!aside || !aside.dataset.page) return;
  const row = aside.querySelector('.margin-signs-row');
  const here = aside.dataset.page;
  const VISITED = 'earthlyhours-signs';
  let pages = null, open = null, card = null, order = [], at = 0;

  function visited() {
    try { return JSON.parse(sessionStorage.getItem(VISITED)) || []; } catch (e) { return []; }
  }
  function visit(...urls) {
    try { sessionStorage.setItem(VISITED, JSON.stringify([...new Set([...visited(), ...urls])])); } catch (e) {}
  }

  function related(sign) {
    const mine = [...row.querySelectorAll('.margin-sign')].map(b => b.dataset.sign);
    const start = pages.findIndex(p => p.url === here);
    const seen = new Set(visited());
    return pages
      .map((page, i) => ({
        page,
        seen: seen.has(page.url) ? 1 : 0,
        shared: page.signs.filter(s => mine.includes(s)).length,
        onward: (i - start + pages.length) % pages.length,
      }))
      .filter(r => r.page.url !== here && r.page.signs.includes(sign))
      .sort((a, b) => a.seen - b.seen || b.shared - a.shared || a.onward - b.onward)
      .map(r => r.page);
  }

  function close() {
    if (!open) return;
    open.setAttribute('aria-expanded', 'false');
    card.remove();
    open = card = null;
  }

  function draw() {
    const page = order[at];
    const label = open.title;
    card.innerHTML = `
      <p class="sign-card-head"><span>${escapeHTML(label)}</span><span class="sign-card-count">${at + 1} of ${order.length}</span></p>
      <a class="sign-card-page" href="${escapeHTML(page.url)}">
        ${page.image ? `<img src="/${escapeHTML(webVersion(page.image, 800))}" alt="">` : ''}
        <span class="sign-card-name">${escapeHTML(page.name)}</span>
        ${page.latin ? `<span class="sign-card-line">${escapeHTML(page.latin)}</span>` : ''}
        <span class="sign-card-line${page.essay ? ' is-essay' : ''}">${escapeHTML(page.essay ? `Essay, ${page.when}` : page.when)}</span>
      </a>
      <div class="sign-card-turn"><span aria-hidden="true">[</span><a href="${escapeHTML(page.url)}">go to this page</a>${order.length > 1
        ? '<span aria-hidden="true">|</span><button type="button" class="sign-card-next">turn the page</button>' : ''}<span aria-hidden="true">]</span></div>`;
  }

  async function press(button) {
    const again = open === button;
    close();
    if (again) return;
    if (!pages) {
      try {
        const response = await fetch('/days/signs.json');
        if (!response.ok) throw new Error(`days/signs.json (${response.status})`);
        pages = await response.json();
      } catch (error) { console.error(error); return; }
      if (open) return;   // another was pressed while the list loaded
    }
    order = related(button.dataset.sign);
    if (!order.length) return;
    at = 0;
    open = button;
    button.setAttribute('aria-expanded', 'true');
    card = document.createElement('div');
    card.className = 'sign-card';
    card.setAttribute('role', 'group');
    card.setAttribute('aria-live', 'polite');
    card.setAttribute('aria-label', button.title);
    row.appendChild(card);
    card.style.setProperty('--sign-top', `${button.offsetTop - 8}px`);
    draw();
    // Keep the whole card in the window: beside the signs (wide screens) it
    // moves up; beneath them the page scrolls to it.
    const box = card.getBoundingClientRect();
    const below = box.bottom + 40 - window.innerHeight;
    if (below > 0) {
      const up = Math.min(below, Math.max(0, box.top - 16));
      if (box.right <= button.getBoundingClientRect().left) {
        card.style.setProperty('--sign-top', `${button.offsetTop - 8 - up}px`);
      } else {
        window.scrollBy({ top: up, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      }
    }
  }

  aside.addEventListener('click', event => {
    const sign = event.target.closest('.margin-sign');
    if (sign) { press(sign); return; }
    if (event.target.closest('.sign-card-next')) {
      at = (at + 1) % order.length;
      draw();
      card.querySelector('.sign-card-next').focus({ preventScroll: true });
      return;
    }
    if (event.target.closest('.sign-card a')) visit(here, order[at].url);
  });
  document.addEventListener('click', event => {
    if (open && !event.composedPath().includes(aside)) close();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && open) { const sign = open; close(); sign.focus(); }
  });
})();
