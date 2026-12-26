/* Mesh Atlas Lovelace card. Original implementation by Speedafix. */
const QUALITY = {
  good: { label: "Gut", color: "#22c55e" },
  fair: { label: "Mittel", color: "#eab308" },
  weak: { label: "Schwach", color: "#ef4444" },
  offline: { label: "Offline", color: "#94a3b8" },
};

const esc = (value) =>
  String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");

class MeshAtlasCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._filter = "all";
    this._node = null;
    this._query = "";
    this._selected = null;
  }

  static getConfigElement() {
    return document.createElement("mesh-atlas-card-editor");
  }

  static getStubConfig(hass) {
    const entity = Object.keys(hass?.states || {}).find((id) =>
      id.endsWith("_mesh_topology") || id.includes("mesh_atlas")
    );
    return { type: "custom:mesh-atlas-card", entity, title: "Mesh Atlas" };
  }

  setConfig(config) {
    if (!config?.entity) throw new Error("Mesh Atlas: entity is required");
    this._config = { title: "Mesh Atlas", show_offline: true, ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 7;
  }

  _topology() {
    const raw = this._hass?.states?.[this._config.entity]?.attributes?.topology || null;
    if (!raw) return null;
    if (!Array.isArray(raw.clients?.[0]) && !Array.isArray(raw.nodes?.[0])) return raw;
    const nodes = (raw.nodes || []).map((n) => Array.isArray(n) ? {
      id: n[0], name: n[1], model: n[2], firmware: n[3], role: n[4],
      client_count: n[5], wifi_count: n[6], lan_count: n[7], weak_count: n[8], uplink: n[9],
    } : n);
    const nodeNames = Object.fromEntries(nodes.map((n) => [n.id, n.name]));
    return {
      ...raw,
      nodes,
      clients: (raw.clients || []).map((c) => Array.isArray(c) ? {
        id: c[0], name: c[1], connected: c[2], node_id: c[3], node_name: c[4] || nodeNames[c[3]] || null,
        connection_type: c[5], band: c[6], channel: c[7], ssid: c[8],
        rx_mbps: c[9], tx_mbps: c[10], signal_dbm: c[11], quality: c[12],
        mac: c[13] || c[0], ip_addresses: c[14] || [],
      } : c),
    };
  }

  _clients(topology) {
    let clients = topology.clients || [];
    if (!this._config.show_offline) clients = clients.filter((c) => c.connected);
    if (this._node) clients = clients.filter((c) => c.node_id === this._node);
    if (this._filter === "wifi") clients = clients.filter((c) => c.connection_type === "WLAN");
    if (this._filter === "lan") clients = clients.filter((c) => c.connection_type === "LAN");
    if (this._filter === "weak") clients = clients.filter((c) => c.quality === "weak");
    if (this._filter === "offline") clients = clients.filter((c) => !c.connected);
    const q = this._query.trim().toLowerCase();
    if (q) {
      clients = clients.filter((c) =>
        [c.name, c.mac, c.node_name, c.band, ...(c.ip_addresses || [])]
          .join(" ")
          .toLowerCase()
          .includes(q)
      );
    }
    return clients;
  }

  _render() {
    if (!this._config || !this.shadowRoot) return;
    const topology = this._topology();
    const counts = topology?.counts || {};
    const clients = topology ? this._clients(topology) : [];
    const selected = clients.find((c) => c.id === this._selected) ||
      topology?.clients?.find((c) => c.id === this._selected);
    const filters = [
      ["all", "Alle"],
      ["wifi", "WLAN"],
      ["lan", "LAN"],
      ["weak", "Schwach"],
      ["offline", "Offline"],
    ];
    this.shadowRoot.innerHTML = `
      <style>
        :host { display:block; color:var(--primary-text-color); }
        ha-card { overflow:hidden; border-radius:var(--ha-card-border-radius,16px); }
        .wrap { padding:18px; background:
          radial-gradient(circle at 15% 0%, color-mix(in srgb, var(--primary-color) 18%, transparent), transparent 34%),
          var(--ha-card-background, var(--card-background-color)); }
        header { display:flex; justify-content:space-between; gap:16px; align-items:start; }
        h2 { margin:0; font-size:1.35rem; letter-spacing:-.02em; }
        .sub { color:var(--secondary-text-color); margin-top:3px; font-size:.9rem; }
        .stats { display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end; }
        .stat { min-width:64px; text-align:center; padding:8px 10px; border:1px solid var(--divider-color);
          border-radius:14px; background:color-mix(in srgb, var(--card-background-color) 82%, transparent); }
        .stat b { display:block; font-size:1.15rem; } .stat span { color:var(--secondary-text-color); font-size:.72rem; }
        .toolbar { display:flex; gap:8px; flex-wrap:wrap; margin:16px 0; }
        input { flex:1 1 180px; min-height:38px; border:1px solid var(--divider-color); border-radius:999px;
          padding:0 14px; color:inherit; background:var(--card-background-color); outline:none; }
        input:focus { border-color:var(--primary-color); box-shadow:0 0 0 3px color-mix(in srgb,var(--primary-color) 22%,transparent); }
        button { border:1px solid var(--divider-color); color:inherit; background:var(--card-background-color);
          border-radius:999px; padding:8px 12px; cursor:pointer; font:inherit; }
        button.active { background:var(--primary-color); border-color:var(--primary-color); color:var(--text-primary-color,#fff); }
        .nodes { display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:14px; }
        .node { position:relative; text-align:left; border-radius:20px; padding:16px; min-height:150px;
          background:linear-gradient(145deg,color-mix(in srgb,var(--primary-color) 13%,var(--card-background-color)),var(--card-background-color));
          box-shadow:0 10px 28px rgb(0 0 0 / .08); transition:transform .18s ease,border-color .18s ease; }
        .node:hover { transform:translateY(-2px); } .node.active { border-color:var(--primary-color); }
        .node .role { color:var(--primary-color); font-weight:700; text-transform:uppercase; font-size:.7rem; letter-spacing:.12em; }
        .node h3 { margin:5px 0 2px; font-size:1.08rem; } .model,.uplink { color:var(--secondary-text-color); font-size:.84rem; }
        .orbit { display:flex; flex-wrap:wrap; gap:6px; margin-top:14px; }
        .dot { width:12px; height:12px; border-radius:50%; box-shadow:0 0 0 4px color-mix(in srgb,currentColor 18%,transparent); }
        .nodecounts { display:flex; gap:10px; margin-top:12px; font-size:.82rem; }
        .clients { display:grid; grid-template-columns:repeat(auto-fill,minmax(190px,1fr)); gap:10px; margin-top:16px; }
        .client { text-align:left; border-radius:16px; padding:12px; display:grid; gap:4px; }
        .client.active { border-color:var(--primary-color); }
        .client .name { font-weight:650; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
        .meta { color:var(--secondary-text-color); font-size:.8rem; line-height:1.35; }
        .quality { display:inline-flex; align-items:center; gap:6px; font-size:.78rem; font-weight:650; }
        .quality i { width:9px; height:9px; border-radius:50%; background:currentColor; }
        .detail { margin-top:14px; border:1px solid var(--divider-color); border-radius:16px; padding:14px;
          display:grid; grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); gap:10px; }
        .detail div span { display:block; color:var(--secondary-text-color); font-size:.72rem; text-transform:uppercase; letter-spacing:.08em; }
        .empty { padding:28px; text-align:center; color:var(--secondary-text-color); }
        @media (max-width:560px) { header{flex-direction:column}.stats{justify-content:flex-start}.wrap{padding:14px} }
      </style>
      <ha-card><div class="wrap">
        <header>
          <div><h2>${esc(this._config.title)}</h2>
          <div class="sub">${topology ? `${esc(topology.master_name || "Mesh")} · ${counts.connected || 0} verbunden` : "Warte auf Mesh-Daten …"}</div></div>
          <div class="stats">
            <div class="stat"><b>${counts.nodes || 0}</b><span>Knoten</span></div>
            <div class="stat"><b>${counts.wifi || 0}</b><span>WLAN</span></div>
            <div class="stat"><b>${counts.lan || 0}</b><span>LAN</span></div>
            <div class="stat"><b>${counts.weak || 0}</b><span>Schwach</span></div>
          </div>
        </header>
        ${topology ? `
        <div class="toolbar">
          <input id="search" type="search" placeholder="Gerät, IP oder MAC suchen" value="${esc(this._query)}" aria-label="Geräte suchen">
          ${filters.map(([key,label]) => `<button data-filter="${key}" class="${this._filter===key?"active":""}">${label}</button>`).join("")}
        </div>
        <section class="nodes" aria-label="Mesh-Knoten">
          ${(topology.nodes || []).map((node) => {
            const own = (topology.clients || []).filter((c) => c.connected && c.node_id === node.id);
            return `<button class="node ${this._node===node.id?"active":""}" data-node="${esc(node.id)}">
              <span class="role">${node.role === "master" ? "Mesh-Master" : "Mesh-Knoten"}</span>
              <h3>${esc(node.name)}</h3>
              <div class="model">${esc(node.model || "")}${node.firmware ? ` · ${esc(node.firmware)}` : ""}</div>
              ${node.uplink ? `<div class="uplink">Uplink: ${esc(node.uplink.connection_type || "")} ${esc(node.uplink.band || "")} · ${node.uplink.rx_mbps ?? "–"} Mbit/s</div>` : ""}
              <div class="orbit">${own.slice(0,42).map((c) => `<span class="dot" title="${esc(c.name)}" style="background:${QUALITY[c.quality]?.color};color:${QUALITY[c.quality]?.color}"></span>`).join("")}</div>
              <div class="nodecounts"><span>${node.client_count} Geräte</span><span>${node.wifi_count} WLAN</span><span>${node.lan_count} LAN</span>${node.weak_count?`<span>${node.weak_count} schwach</span>`:""}</div>
            </button>`;
          }).join("")}
        </section>
        <section class="clients" aria-label="Clients">
          ${clients.length ? clients.map((client) => `
            <button class="client ${this._selected===client.id?"active":""}" data-client="${esc(client.id)}">
              <span class="name">${esc(client.name)}</span>
              <span class="quality" style="color:${QUALITY[client.quality]?.color}"><i></i>${QUALITY[client.quality]?.label || client.quality}</span>
              <span class="meta">${client.connected ? `${esc(client.node_name || "")} · ${esc(client.connection_type || "")}${client.band ? ` · ${esc(client.band)}` : ""}` : "Nicht verbunden"}</span>
              <span class="meta">${client.signal_dbm != null ? `${client.signal_dbm} dBm · ` : ""}${client.rx_mbps != null ? `${client.rx_mbps} Mbit/s` : ""}</span>
            </button>`).join("") : `<div class="empty">Keine Geräte für diese Auswahl.</div>`}
        </section>
        ${selected ? `<section class="detail">
          ${[
            ["Gerät", selected.name], ["Knoten", selected.node_name || "–"],
            ["Verbindung", [selected.connection_type, selected.band, selected.channel ? `Kanal ${selected.channel}` : ""].filter(Boolean).join(" · ") || "Offline"],
            ["Signal", selected.signal_dbm != null ? `${selected.signal_dbm} dBm` : "–"],
            ["Rate RX/TX", `${selected.rx_mbps ?? "–"} / ${selected.tx_mbps ?? "–"} Mbit/s`],
            ["IP", (selected.ip_addresses || []).join(", ") || "–"], ["MAC", selected.mac || "–"],
            ["SSID", selected.ssid || "–"],
          ].map(([label,value]) => `<div><span>${label}</span>${esc(value)}</div>`).join("")}
        </section>` : ""}
        ` : `<div class="empty">Die Integration liefert noch keine Topologie. Prüfe die ausgewählte Entität.</div>`}
      </div></ha-card>`;

    this.shadowRoot.querySelector("#search")?.addEventListener("input", (event) => {
      this._query = event.target.value;
      const pos = event.target.selectionStart;
      this._render();
      const input = this.shadowRoot.querySelector("#search");
      input?.focus();
      input?.setSelectionRange(pos, pos);
    });
    this.shadowRoot.querySelectorAll("[data-filter]").forEach((button) =>
      button.addEventListener("click", () => { this._filter = button.dataset.filter; this._render(); })
    );
    this.shadowRoot.querySelectorAll("[data-node]").forEach((button) =>
      button.addEventListener("click", () => {
        this._node = this._node === button.dataset.node ? null : button.dataset.node;
        this._render();
      })
    );
    this.shadowRoot.querySelectorAll("[data-client]").forEach((button) =>
      button.addEventListener("click", () => {
        this._selected = this._selected === button.dataset.client ? null : button.dataset.client;
        this._render();
      })
    );
  }
}

class MeshAtlasCardEditor extends HTMLElement {
  setConfig(config) { this._config = config; this._render(); }
  set hass(hass) { this._hass = hass; this._render(); }
  _emit(patch) {
    this._config = { ...this._config, ...patch };
    this.dispatchEvent(new CustomEvent("config-changed", {
      detail: { config: this._config }, bubbles: true, composed: true,
    }));
  }
  _render() {
    if (!this._config) return;
    const entities = Object.keys(this._hass?.states || {}).filter((id) => id.startsWith("sensor."));
    this.innerHTML = `
      <style>label{display:grid;gap:6px;margin:12px 0}input,select{padding:10px;border-radius:8px}</style>
      <label>Topologie-Entität
        <select id="entity">${entities.map((id) => `<option ${id===this._config.entity?"selected":""}>${esc(id)}</option>`).join("")}</select>
      </label>
      <label>Titel<input id="title" value="${esc(this._config.title || "Mesh Atlas")}"></label>
      <label><span><input id="offline" type="checkbox" ${this._config.show_offline !== false ? "checked" : ""}> Offline-Geräte zeigen</span></label>`;
    this.querySelector("#entity")?.addEventListener("change", (e) => this._emit({ entity: e.target.value }));
    this.querySelector("#title")?.addEventListener("change", (e) => this._emit({ title: e.target.value }));
    this.querySelector("#offline")?.addEventListener("change", (e) => this._emit({ show_offline: e.target.checked }));
  }
}

if (!customElements.get("mesh-atlas-card")) customElements.define("mesh-atlas-card", MeshAtlasCard);
if (!customElements.get("mesh-atlas-card-editor")) customElements.define("mesh-atlas-card-editor", MeshAtlasCardEditor);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "mesh-atlas-card",
  name: "Mesh Atlas",
  description: "Interactive FRITZ!Box mesh map with nodes, clients and signal quality.",
  preview: true,
});
