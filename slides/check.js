// Paste into the browser console (or run via the browser tool) on a deck built from slides/build.py.
// Reports, per slide: overflow past the footer, text past the right edge, wrapped titles,
// labels touching arrows, text wider than its box, and every font size in use.
(() => {
  const slides = [...document.querySelectorAll('.slide')]; const out = []; const sizes = new Set();
  slides.forEach((s, k) => {
    const was = s.classList.contains('active'); s.classList.add('active');
    const r = s.getBoundingClientRect(), sc = r.width / 1280, issues = []; let bottom = 0;
    s.querySelectorAll('*').forEach(c => {
      if (c.closest('.notes') || c.classList.contains('pg') || c.closest('.foot')) return;
      const b = c.getBoundingClientRect(); if (!b.height) return;
      bottom = Math.max(bottom, (b.bottom - r.top) / sc);
      if ((b.right - r.left) / sc > 1281) issues.push('past right edge');
      const own = [...c.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
      if (own && !c.closest('svg')) sizes.add(getComputedStyle(c).fontSize);
    });
    if (bottom > 690) issues.push('content below ' + Math.round(bottom) + 'px');
    const h = s.querySelector('h2'); if (h && h.getBoundingClientRect().height / sc > 1.6 * parseFloat(getComputedStyle(h).fontSize) * 1.25) issues.push('title wraps 3+ lines');
    s.querySelectorAll('svg').forEach(svg => {
      const pts = []; svg.querySelectorAll('.e').forEach(e => { if (!e.getTotalLength) return; const L = e.getTotalLength(); for (let d = 0; d <= L; d += 2) pts.push(e.getPointAtLength(d)); });
      svg.querySelectorAll('text').forEach(t => {
        if (!t.textContent.trim() || t.closest('.badge')) return; const b = t.getBBox();
        if (pts.some(p => p.x >= b.x - 4 && p.x <= b.x + b.width + 4 && p.y >= b.y - 3 && p.y <= b.y + b.height + 3)) issues.push(`"${t.textContent}" touches an arrow`);
        const g = t.closest('g.nd, g.n'); if (g) { const bb = g.querySelector('rect,path').getBBox(); if (b.x < bb.x + 2 || b.x + b.width > bb.x + bb.width - 2) issues.push(`"${t.textContent}" wider than its box`); }
      });
    });
    if (!was) s.classList.remove('active');
    if (issues.length) out.push(`${k + 1}: ${[...new Set(issues)].join('; ')}`);
  });
  return `${slides.length} slides · sizes ${[...sizes].sort((a, b) => parseFloat(b) - parseFloat(a)).join(' ')} · ` + (out.length ? '\n' + out.join('\n') : 'no issues');
})();
