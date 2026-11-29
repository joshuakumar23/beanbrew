/* Bean & Brew - client-side behaviour (plain JavaScript + Fetch API) */
(function () {
  "use strict";

  const csrfToken = () => (document.querySelector('meta[name="csrf-token"]') || {}).content || "";

  /* ---- toast messages ---- */
  function toast(text, type) {
    let box = document.getElementById("toasts");
    if (!box) { box = document.createElement("div"); box.id = "toasts"; box.setAttribute("aria-live", "polite"); document.body.appendChild(box); }
    const t = document.createElement("div");
    t.className = "toast" + (type === "error" ? " error" : "");
    t.textContent = text;                       // textContent: never inject server text as HTML
    box.appendChild(t);
    setTimeout(() => t.remove(), 3500);
  }

  /* ---- Fetch helpers: JSON in, JSON out, CSRF header on POST ---- */
  async function postJSON(url, data) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
      body: JSON.stringify(data),
    });
    let body = {};
    try { body = await res.json(); } catch (e) { /* non-JSON error page */ }
    if (!res.ok) throw new Error(body.error || "Request failed (HTTP " + res.status + ")");
    return body;
  }

  /* ---- mobile navigation toggle ---- */
  const toggle = document.getElementById("navToggle"), nav = document.getElementById("mainNav");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  /* ---- dismiss message banners ---- */
  document.querySelectorAll(".message button").forEach(b => b.addEventListener("click", () => b.parentElement.remove()));

  /* ---- confirm before destructive actions: <form data-confirm="Delete X?"> ---- */
  document.addEventListener("submit", e => {
    const msg = e.target.dataset && e.target.dataset.confirm;
    if (msg && !window.confirm(msg)) e.preventDefault();
  });

  /* ---- live menu search (Fetch GET) ---------------------------------------- */
  const grid = document.getElementById("menuGrid");
  if (grid) {
    const search = document.getElementById("menuSearch"), select = document.getElementById("menuCategory");
    const canOrder = grid.dataset.canOrder === "1", isAdmin = grid.dataset.isAdmin === "1";
    const status = document.getElementById("menuStatus");
    let timer = null, ticket = 0;

    function el(tag, cls, text) {
      const n = document.createElement(tag);
      if (cls) n.className = cls;
      if (text !== undefined) n.textContent = text;
      return n;
    }

    function adminDelete(item) {
      if (!window.confirm("Delete " + item.name + "?")) return;
      const f = document.createElement("form");
      f.method = "post"; f.action = grid.dataset.deleteUrl.replace("/0/", "/" + item.id + "/");
      const t = document.createElement("input"); t.type = "hidden"; t.name = "csrfmiddlewaretoken"; t.value = csrfToken();
      f.appendChild(t); document.body.appendChild(f); f.submit();
    }

    function card(item) {
      const c = el("article", "card menu-card" + (item.available ? "" : " off"));
      const top = el("div", "top");
      top.append(el("h3", "", item.name), el("span", "price", "Rs. " + Number(item.price).toFixed(2)));
      const meta = el("div"); meta.appendChild(el("span", "chip", item.category));
      if (!item.available) meta.appendChild(el("span", "badge badge-off", " Unavailable"));
      c.append(top, meta, el("p", "desc", item.description || ""));
      const row = el("div", "actions");
      if (canOrder && item.available) {
        const b = el("button", "", "Add to cart"); b.type = "button"; b.dataset.addCart = item.id; row.appendChild(b);
      }
      if (isAdmin) {
        const a = el("a", "btn btn-light btn-sm", "Edit"); a.href = grid.dataset.editUrl.replace("/0/", "/" + item.id + "/");
        const d = el("button", "btn-danger btn-sm", "Delete"); d.type = "button"; d.addEventListener("click", () => adminDelete(item));
        row.append(a, d);
      }
      c.appendChild(row);
      return c;
    }

    async function refresh() {
      const my = ++ticket;                               // ignore out-of-order responses
      const cat = select.value, q = search.value.trim();
      status.textContent = "Searching...";
      try {
        const res = await fetch(grid.dataset.api + "?" + new URLSearchParams({ q: q, category: cat }));
        if (!res.ok) throw new Error("HTTP " + res.status);
        const data = await res.json();
        if (my !== ticket) return;
        grid.replaceChildren(...data.items.map(card));
        status.textContent = data.items.length ? data.items.length + " item(s) found." : "No items match your search.";
      } catch (err) {
        status.textContent = "Could not load the menu: " + err.message;
      }
      // keep the URL shareable and remember the category in a cookie (same cookie the server sets)
      history.replaceState(null, "", "?" + new URLSearchParams({ q: q, category: cat }));
      document.cookie = cat ? "last_category=" + cat + "; max-age=604800; path=/; SameSite=Lax"
                            : "last_category=; max-age=0; path=/; SameSite=Lax";
    }
    search.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(refresh, 250); });
    select.addEventListener("change", refresh);
    document.getElementById("menuFilters").addEventListener("submit", e => { e.preventDefault(); refresh(); });
  }

  /* ---- add to cart (Fetch POST) - works for server-rendered and JS-rendered cards ---- */
  document.addEventListener("click", async e => {
    const btn = e.target.closest("[data-add-cart]");
    if (!btn) return;
    btn.disabled = true;
    try {
      const data = await postJSON(btn.dataset.url || document.body.dataset.cartUrl, { item_id: Number(btn.dataset.addCart), qty: 1 });
      document.querySelectorAll(".cart-count").forEach(n => (n.textContent = data.count));
      toast(data.message);
    } catch (err) {
      toast(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });

  /* ---- admin: change order status without reloading (Fetch POST) ---- */
  function fillStatusSelect(sel, current, next) {
    sel.replaceChildren();
    [current].concat(next).forEach(s => { const o = document.createElement("option"); o.value = s; o.textContent = s; sel.appendChild(o); });
    sel.value = current; sel.dataset.current = current; sel.disabled = next.length === 0;
  }
  document.querySelectorAll(".status-select").forEach(sel => {
    sel.addEventListener("change", async () => {
      const wanted = sel.value, before = sel.dataset.current;
      if (wanted === before) return;
      sel.disabled = true;
      try {
        const data = await postJSON(sel.dataset.url, { status: wanted });
        fillStatusSelect(sel, data.status, data.next);
        const badge = document.getElementById("badge-" + sel.dataset.order);
        if (badge) { badge.textContent = data.status; badge.className = "badge badge-" + data.status.toLowerCase(); }
        toast(data.message);
      } catch (err) {
        sel.value = before; sel.disabled = false;
        toast(err.message, "error");
      }
    });
  });

  /* ---- cart: live line totals (client-side, from the Lab 'order form' script) ---- */
  const cartTable = document.getElementById("cartTable");
  if (cartTable) {
    const fmt = n => "Rs. " + n.toFixed(2);
    function recalc() {
      let total = 0;
      cartTable.querySelectorAll("tr[data-price]").forEach(row => {
        const input = row.querySelector("input.qty-input");
        let q = parseInt(input.value, 10);
        if (isNaN(q) || q < 0) q = 0;
        const sub = q * parseFloat(row.dataset.price);
        row.querySelector(".subtotal").textContent = fmt(sub);
        total += sub;
      });
      document.getElementById("cartTotal").textContent = fmt(total);
    }
    cartTable.addEventListener("input", recalc);
  }
})();
