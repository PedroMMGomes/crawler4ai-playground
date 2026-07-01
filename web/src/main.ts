import "./style.css";

type TabId = "search" | "scrape" | "map" | "crawl";

const API_BASE = "/api";

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  cls?: string,
  text?: string
): HTMLElementTagNameMap[K] {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
}

function render(): void {
  const root = document.getElementById("app");
  if (!root) return;

  const state: { tab: TabId; loading: boolean } = { tab: "scrape", loading: false };

  const h1 = el("h1", "", "Playground");
  const sub = el("p", "sub", "Search · Scrape · Map · Crawl — local Crawl4AI microservices");

  const tabs = el("div", "tabs");
  const tabIds: TabId[] = ["search", "scrape", "map", "crawl"];
  const tabButtons: Record<TabId, HTMLButtonElement> = {} as Record<TabId, HTMLButtonElement>;

  tabIds.forEach((id) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "tab" + (state.tab === id ? " active" : "");
    b.textContent = id[0].toUpperCase() + id.slice(1);
    b.dataset.tab = id;
    tabButtons[id] = b;
    tabs.appendChild(b);
  });

  const panels: Record<TabId, HTMLElement> = {
    search: buildSearchPanel(),
    scrape: buildScrapePanel(),
    map: buildMapPanel(),
    crawl: buildCrawlPanel(),
  };

  Object.values(panels).forEach((p) => {
    p.classList.add("panel");
    if (p.dataset.tab === state.tab) p.classList.add("visible");
  });

  function setTab(t: TabId): void {
    state.tab = t;
    tabIds.forEach((id) => {
      tabButtons[id].classList.toggle("active", id === t);
      panels[id].classList.toggle("visible", id === t);
    });
  }

  tabs.addEventListener("click", (e) => {
    const t = (e.target as HTMLElement).closest("button")?.dataset.tab as TabId | undefined;
    if (t && tabIds.includes(t)) setTab(t);
  });

  const main = el("main", "");
  tabIds.forEach((id) => main.appendChild(panels[id]));

  const footer = el("footer", "");
  footer.innerHTML =
    "Local stack: gateway <code>:8080</code> · services <code>8001–8004</code> · " +
    "<code>npm run dev</code> (Vite) proxies <code>/api</code> to the gateway.";

  root.appendChild(h1);
  root.appendChild(sub);
  root.appendChild(tabs);
  root.appendChild(main);
  root.appendChild(footer);

  function buildSearchPanel(): HTMLElement {
    const wrap = el("div");
    wrap.dataset.tab = "search";
    const q = el("input", "") as HTMLInputElement;
    q.type = "text";
    q.placeholder = "Search query";
    const lim = el("input", "") as HTMLInputElement;
    lim.type = "number";
    lim.value = "10";
    lim.min = "1";
    lim.max = "25";
    const out = el("textarea", "");
    out.readOnly = true;
    out.placeholder = "JSON results";
    const status = el("div", "status");
    const code = el("pre", "code");
    code.hidden = true;

    const run = async () => {
      status.textContent = "Running…";
      status.className = "status";
      try {
        const r = await fetch(`${API_BASE}/search`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: q.value.trim(), limit: Number(lim.value) || 10 }),
        });
        const data = await r.json();
        out.value = JSON.stringify(data, null, 2);
        status.textContent = r.ok ? "Done." : `HTTP ${r.status}`;
        status.className = "status " + (r.ok ? "ok" : "error");
      } catch (e) {
        status.textContent = String(e);
        status.className = "status error";
      }
    };

    const genCode = () => {
      const body = JSON.stringify(
        { query: q.value.trim() || "example", limit: Number(lim.value) || 10 },
        null,
        0
      );
      code.textContent = `curl -s -X POST "${location.origin}${API_BASE}/search" \\
  -H "Content-Type: application/json" \\
  -d '${body.replace(/'/g, "'\\''")}'`;
      code.hidden = false;
    };

    wrap.appendChild(wrapField("Query", q));
    const row = el("div", "row cols-2");
    row.appendChild(wrapField("Limit", lim));
    wrap.appendChild(row);
    wrap.appendChild(wrapField("Response", out));
    const actions = el("div", "actions");
    actions.appendChild(btnPrimary("Run search", run));
    actions.appendChild(btnSecondary("Get code", genCode));
    wrap.appendChild(actions);
    wrap.appendChild(status);
    wrap.appendChild(code);
    return wrap;
  }

  function buildScrapePanel(): HTMLElement {
    const wrap = el("div");
    wrap.dataset.tab = "scrape";
    const url = el("input", "") as HTMLInputElement;
    url.type = "url";
    url.placeholder = "https://example.com";
    url.value = "https://example.com";
    const fmt = el("select", "") as HTMLSelectElement;
    ["markdown", "html"].forEach((v) => {
      const o = document.createElement("option");
      o.value = v;
      o.textContent = v;
      fmt.appendChild(o);
    });
    const out = el("textarea", "");
    out.readOnly = true;
    out.placeholder = "Markdown or HTML preview";
    const status = el("div", "status");
    const code = el("pre", "code");
    code.hidden = true;

    const run = async () => {
      status.textContent = "Scraping…";
      status.className = "status";
      try {
        const r = await fetch(`${API_BASE}/scrape`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: url.value.trim(), format: fmt.value }),
        });
        const data = await r.json();
        if (data.markdown) out.value = data.markdown;
        else if (data.html) out.value = data.html.slice(0, 120_000);
        else out.value = JSON.stringify(data, null, 2);
        status.textContent = r.ok ? "Done." : `HTTP ${r.status}`;
        status.className = "status " + (r.ok ? "ok" : "error");
      } catch (e) {
        status.textContent = String(e);
        status.className = "status error";
      }
    };

    const genCode = () => {
      const body = JSON.stringify(
        { url: url.value.trim(), format: fmt.value },
        null,
        0
      );
      code.textContent = `curl -s -X POST "${location.origin}${API_BASE}/scrape" \\
  -H "Content-Type: application/json" \\
  -d '${body.replace(/'/g, "'\\''")}'`;
      code.hidden = false;
    };

    wrap.appendChild(wrapField("URL", url));
    wrap.appendChild(wrapField("Format", fmt));
    wrap.appendChild(wrapField("Result", out));
    const actions = el("div", "actions");
    actions.appendChild(btnPrimary("Start scraping", run));
    actions.appendChild(btnSecondary("Get code", genCode));
    wrap.appendChild(actions);
    wrap.appendChild(status);
    wrap.appendChild(code);
    return wrap;
  }

  function buildMapPanel(): HTMLElement {
    const wrap = el("div");
    wrap.dataset.tab = "map";
    const url = el("input", "") as HTMLInputElement;
    url.type = "url";
    url.placeholder = "https://example.com";
    url.value = "https://example.com";
    const lim = el("input", "") as HTMLInputElement;
    lim.type = "number";
    lim.value = "50";
    lim.min = "1";
    lim.max = "500";
    const mode = el("select", "") as HTMLSelectElement;
    ["auto", "sitemap", "bfs", "links"].forEach((v) => {
      const o = document.createElement("option");
      o.value = v;
      o.textContent = v;
      if (v === "auto") o.selected = true;
      mode.appendChild(o);
    });
    const qmap = el("input", "") as HTMLInputElement;
    qmap.type = "text";
    qmap.placeholder = "filter substring (optional)";
    const out = el("textarea", "");
    out.readOnly = true;
    const status = el("div", "status");
    const code = el("pre", "code");
    code.hidden = true;

    const run = async () => {
      status.textContent = "Mapping…";
      status.className = "status";
      try {
        const q = qmap.value.trim();
        const r = await fetch(`${API_BASE}/map`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            url: url.value.trim(),
            limit: Number(lim.value) || 50,
            mode: mode.value,
            query: q.length ? q : null,
          }),
        });
        const data = await r.json();
        out.value = JSON.stringify(data, null, 2);
        status.textContent = r.ok ? "Done." : `HTTP ${r.status}`;
        status.className = "status " + (r.ok ? "ok" : "error");
      } catch (e) {
        status.textContent = String(e);
        status.className = "status error";
      }
    };

    const genCode = () => {
      const q = qmap.value.trim();
      const body = JSON.stringify(
        {
          url: url.value.trim(),
          limit: Number(lim.value) || 50,
          mode: mode.value,
          query: q.length ? q : null,
        },
        null,
        0
      );
      code.textContent = `curl -s -X POST "${location.origin}${API_BASE}/map" \\
  -H "Content-Type: application/json" \\
  -d '${body.replace(/'/g, "'\\''")}'`;
      code.hidden = false;
    };

    wrap.appendChild(wrapField("URL", url));
    wrap.appendChild(wrapField("Link limit", lim));
    wrap.appendChild(wrapField("Mode", mode));
    wrap.appendChild(wrapField("Query filter", qmap));
    wrap.appendChild(wrapField("Response", out));
    const actions = el("div", "actions");
    actions.appendChild(btnPrimary("Map site", run));
    actions.appendChild(btnSecondary("Get code", genCode));
    wrap.appendChild(actions);
    wrap.appendChild(status);
    wrap.appendChild(code);
    return wrap;
  }

  function buildCrawlPanel(): HTMLElement {
    const wrap = el("div");
    wrap.dataset.tab = "crawl";
    const url = el("input", "") as HTMLInputElement;
    url.type = "url";
    url.placeholder = "https://example.com";
    url.value = "https://example.com";
    const maxp = el("input", "") as HTMLInputElement;
    maxp.type = "number";
    maxp.value = "5";
    maxp.min = "1";
    maxp.max = "100";
    const out = el("textarea", "");
    out.readOnly = true;
    const status = el("div", "status");
    const code = el("pre", "code");
    code.hidden = true;

    const run = async () => {
      status.textContent = "Crawling (may take a while)…";
      status.className = "status";
      try {
        const r = await fetch(`${API_BASE}/crawl`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: url.value.trim(), max_pages: Number(maxp.value) || 5 }),
        });
        const data = await r.json();
        out.value = JSON.stringify(data, null, 2);
        status.textContent = r.ok ? "Done." : `HTTP ${r.status}`;
        status.className = "status " + (r.ok ? "ok" : "error");
      } catch (e) {
        status.textContent = String(e);
        status.className = "status error";
      }
    };

    const genCode = () => {
      const body = JSON.stringify(
        { url: url.value.trim(), max_pages: Number(maxp.value) || 5 },
        null,
        0
      );
      code.textContent = `curl -s -X POST "${location.origin}${API_BASE}/crawl" \\
  -H "Content-Type: application/json" \\
  -d '${body.replace(/'/g, "'\\''")}'`;
      code.hidden = false;
    };

    wrap.appendChild(wrapField("Start URL", url));
    wrap.appendChild(wrapField("Max pages", maxp));
    wrap.appendChild(wrapField("Response", out));
    const actions = el("div", "actions");
    actions.appendChild(btnPrimary("Start crawl", run));
    actions.appendChild(btnSecondary("Get code", genCode));
    wrap.appendChild(actions);
    wrap.appendChild(status);
    wrap.appendChild(code);
    return wrap;
  }

  function wrapField(lbl: string, control: HTMLElement): HTMLElement {
    const d = el("div");
    const lab = el("label", "", lbl);
    d.appendChild(lab);
    d.appendChild(control);
    return d;
  }

  function btnPrimary(t: string, onClick: () => void): HTMLButtonElement {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "primary";
    b.textContent = t;
    b.addEventListener("click", onClick);
    return b;
  }

  function btnSecondary(t: string, onClick: () => void): HTMLButtonElement {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "secondary";
    b.textContent = t;
    b.addEventListener("click", onClick);
    return b;
  }
}

render();
