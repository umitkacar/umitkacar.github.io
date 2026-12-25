"use strict";
// Search, copy buttons, the menu on a phone and the place on the page. Everything happens in this browser; nothing is sent.
(() => {
  const small = matchMedia("(max-width: 60rem)"), menu = document.querySelector(".menu");
  const fold = () => { if (menu) menu.open = !small.matches; };
  fold(); small.addEventListener("change", fold);

  const tr = document.documentElement.lang === "tr";
  for (const block of document.querySelectorAll("article pre")) {
    const button = document.createElement("button");
    button.type = "button"; button.className = "copy"; button.textContent = tr ? "Kopyala" : "Copy";
    button.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(block.querySelector("code").textContent.replace(/\n$/, "")); button.textContent = tr ? "Kopyalandı" : "Copied"; }
      catch { getSelection().selectAllChildren(block.querySelector("code")); button.textContent = tr ? "Seçildi, şimdi kopyalayın" : "Selected, now copy it"; }
      setTimeout(() => { button.textContent = tr ? "Kopyala" : "Copy"; }, 1600);
    });
    const around = document.createElement("div"); around.className = "code"; block.replaceWith(around); around.append(block, button);
  }

  // The heading that was passed last is the place, whichever way one scrolls.
  const places = [...document.querySelectorAll("aside a")], heads = [...document.querySelectorAll("article h2, article h3")];
  if (places.length) {
    let due = false;
    const place = () => {
      due = false;
      const line = document.querySelector("header").getBoundingClientRect().bottom + 90, end = scrollY > 0 && scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
      const now = end ? heads.at(-1) : heads.filter((h) => h.getBoundingClientRect().top <= line).at(-1);
      for (const a of places) { const on = !!now && decodeURIComponent(a.hash.slice(1)) === now.id; a.classList.toggle("now", on); on ? a.setAttribute("aria-current", "location") : a.removeAttribute("aria-current"); }
    };
    const soon = () => { if (!due) { due = true; requestAnimationFrame(place); } };
    addEventListener("scroll", soon, { passive: true }); addEventListener("resize", soon); place();
  }

  const map = document.querySelector(".map");
  if (map) {
    const all = map.querySelector("button"), cells = [...map.querySelectorAll("g")], lines = [...map.querySelectorAll("line")], rows = [...document.querySelectorAll(".near > li")];
    const only = (id) => {
      const near = new Set([id]);
      for (const l of lines) { const on = id !== null && (l.dataset.a === id || l.dataset.b === id); if (on) { near.add(l.dataset.a); near.add(l.dataset.b); } l.classList.toggle("on", on); l.classList.toggle("off", id !== null && !on); }
      for (const g of cells) g.classList.toggle("off", id !== null && !near.has(g.dataset.id));
      for (const r of rows) r.hidden = id !== null && r.dataset.id !== id;
      all.hidden = id === null;
    };
    for (const g of cells) g.addEventListener("click", () => only(g.dataset.id));
    all.addEventListener("click", () => only(null));
    document.querySelector(".near").addEventListener("click", (c) => { if (c.target.hash) only(null); });
  }

  const field = document.querySelector(".search input"), found = document.querySelector(".found");
  if (!field) return;
  // "ı", "İ" and accents: whoever types without them finds it all the same.
  const flat = (t) => t.toLocaleLowerCase(tr ? "tr" : "en").replaceAll("ı", "i").normalize("NFD").replace(/\p{M}/gu, "");
  let index = null, asked = false;
  // The words of all pages come only when somebody searches.
  const fetchWords = () => { if (asked) return; asked = true; const s = document.createElement("script"); s.src = field.dataset.back + "words.js"; s.onload = () => { if (document.activeElement === field) look(); };
    s.onerror = () => { asked = false; s.remove(); const p = document.createElement("p"); p.textContent = tr ? "Arama yüklenemedi. Yeniden yazmayı deneyin." : "Search could not be loaded. Type again to try once more."; found.replaceChildren(p); found.hidden = false; }; document.head.append(s); };
  const look = () => {
    if (!window.WORDS) { fetchWords(); return; }
    index ??= window.WORDS.map(([page, title, at, head, text]) => ({ page, title, at, head, text, h: flat(head), t: flat(text) }));
    const words = flat(field.value).split(/\s+/).filter(Boolean);
    found.replaceChildren(); found.hidden = !words.length;
    if (!words.length) return;
    const hits = index.map((one) => ({ one, points: words.every((w) => one.h.includes(w) || one.t.includes(w)) ? words.reduce((n, w) => n + (one.h.includes(w) ? 10 : 1), 0) : 0 }))
      .filter((h) => h.points).sort((a, b) => b.points - a.points).slice(0, 12);
    if (!hits.length) { const p = document.createElement("p"); p.textContent = field.dataset.none; found.append(p); }
    for (const { one } of hits) {
      const a = document.createElement("a"), b = document.createElement("b"), i = document.createElement("small"), s = document.createElement("span");
      a.href = field.dataset.back + one.page + (one.at ? "#" + encodeURIComponent(one.at) : "");
      b.textContent = one.head; i.textContent = one.title;
      const at = Math.max(0, one.t.indexOf(words.find((w) => one.t.includes(w)) ?? "") - 40);
      s.textContent = (at ? "… " : "") + one.text.slice(at, at + 130) + (one.text.length > at + 130 ? " …" : "");
      a.append(i, b, s); found.append(a);
    }
  };
  let back = false; // the field gets the focus back from a closed list: that opens nothing
  field.addEventListener("input", look); field.addEventListener("focus", () => { if (!back) look(); });
  field.closest(".search").addEventListener("focusout", (f) => { if (f.relatedTarget && !f.currentTarget.contains(f.relatedTarget)) found.hidden = true; });
  field.addEventListener("keydown", (k) => { if (k.key === "Escape") { found.hidden = true; field.blur(); } if (k.key === "Enter" || k.key === "ArrowDown") { const a = found.querySelector("a"); if (a) { k.preventDefault(); k.key === "Enter" ? a.click() : a.focus(); } } });
  found.addEventListener("keydown", (k) => { const a = [...found.querySelectorAll("a")], n = a.indexOf(document.activeElement); if (k.key === "ArrowDown") { k.preventDefault(); a[Math.min(n + 1, a.length - 1)].focus(); } if (k.key === "ArrowUp") { k.preventDefault(); n > 0 ? a[n - 1].focus() : field.focus(); } if (k.key === "Escape") { found.hidden = true; back = true; field.focus(); back = false; } });
  found.addEventListener("click", () => { found.hidden = true; });
  document.addEventListener("click", (c) => { if (!c.target.closest(".search")) found.hidden = true; });
  document.addEventListener("keydown", (k) => { if (k.key === "/" && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) { k.preventDefault(); field.focus(); } });
})();
