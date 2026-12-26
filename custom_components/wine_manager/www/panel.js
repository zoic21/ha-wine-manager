// A single Home Assistant toolbar with the tabs just below it on small screens.
const pages = [
  ["", "Ma cave", "glass-wine"],
  ["/sommelier", "Sommelier", "creation", "Les accords et la discussion avec le sommelier arriveront en J5."],
  ["/historique", "Historique", "history", "Les mouvements de la cave seront consultables ici en J4."],
  ["/statistiques", "Statistiques", "chart-bar", "Les statistiques de la cave arriveront en J4."],
];
const views = {
  grid: ["Grille", "view-grid-outline"],
  list: ["Liste", "format-list-bulleted"],
  racks: ["Clayettes", "layers-outline"],
};
const fields = {
  view: "Affichage par défaut",
  show_conditions: "Afficher les mesures disponibles",
  capacity: "Capacité en bouteilles",
  temperature: "Température",
  humidity: "Humidité",
  wine: "Cuvée",
  producer: "Domaine",
  vintage: "Millésime",
};

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function icon(name, slot = "") {
  return el("ha-icon", { icon: "mdi:" + name, slot });
}

function iconButton(label, glyph, onclick) {
  return el("ha-icon-button", { label, title: label, onclick }, icon(glyph));
}

const styles = `
  :host{display:block;height:100%;container-type:inline-size;color:var(--primary-text-color);
    background:var(--primary-background-color);--main-title-margin:6px}
  .heading,.actions,.views,.toolbar,.measures,nav,.quantity{display:flex;align-items:center}
  .heading,.toolbar{justify-content:space-between}
  h1{font-size:19px;letter-spacing:-.4px;margin:0;font-weight:600;white-space:nowrap}
  .actions{gap:4px;padding-right:12px}
  .actions ha-button{margin-left:6px}
  .actions ha-icon-button:last-of-type{color:var(--primary-color)}
  nav{flex:1;justify-content:center;--mdc-icon-size:19px;font-size:15px;font-weight:400;--ha-space-8:20px}
  nav a{color:var(--secondary-text-color);text-decoration:none}
  nav a[aria-current]{color:var(--primary-color);box-shadow:inset 0 -3px;font-weight:600}
  nav a:focus-visible{outline:2px solid var(--primary-color);outline-offset:-3px}
  nav.compact{background:var(--sidebar-background-color);border-bottom:1px solid var(--divider-color);
    --header-height:56px;position:sticky;top:0;z-index:1;font-size:12px}
  nav.compact a{flex:1;text-align:center;min-width:0}
  main{max-width:1180px;padding:24px 24px calc(24px + var(--safe-area-inset-bottom,0px));margin:auto}
  .totals{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
  .totals ha-card,.empty{text-align:center;padding:16px 4px;line-height:1.5}
  .totals strong{font-size:26px;display:block;color:var(--primary-color)}
  .totals ha-card:first-child,.selected{background:color-mix(in srgb,var(--primary-color) 10%,var(--card-background-color));
    border-color:var(--primary-color)}
  .totals ha-card:nth-child(2) strong{color:var(--warning-color)}
  .totals ha-card:nth-child(3) strong{color:var(--success-color)}
  .totals ha-card:nth-child(4) strong{color:color-mix(in srgb,var(--indigo-color,#748bce) 70%,var(--primary-text-color))}
  .toolbar{gap:8px;flex-wrap:wrap;margin:16px 0}
  .views{padding:2px;margin-left:auto}
  .views ha-icon-button{border-radius:var(--ha-border-radius-md,10px);color:var(--secondary-text-color)}
  .views .selected{color:var(--primary-color)}
  .measures{flex-wrap:wrap;color:var(--secondary-text-color);gap:8px}
  .measures ha-button{--mdc-icon-size:18px}
  .empty{padding:clamp(36px,8cqw,90px) 20px}
  .empty>ha-icon{--mdc-icon-size:38px;display:inline-grid;place-items:center;width:70px;height:70px;border-radius:50%;background:color-mix(in srgb,
    var(--primary-color) 10%,transparent);color:var(--primary-color)}
  h2{margin:16px 0 6px;font-size:21px}
  p{color:var(--secondary-text-color);margin:0 auto 20px;max-width:400px}
  ha-form,ha-alert:not([hidden]){display:block;margin-bottom:16px}
  .quantity{gap:12px}
  .quantity span{margin-right:auto}
  .quantity ha-icon-button{background:color-mix(in srgb,currentColor 13%,transparent);
    color:var(--primary-color);border-radius:50%}
  .quantity ha-icon-button:first-of-type{color:var(--error-color)}
  @container(max-width:600px){
    main{padding:12px 12px calc(12px + var(--safe-area-inset-bottom,0px))}
    h1{font-size:16px}
    .actions{padding-right:8px;gap:0}
    .actions ha-button{margin-left:2px}
    .totals{gap:6px}
    .totals ha-card{font-size:12px;padding:7px 0}
    .totals strong{font-size:21px}
    .toolbar{margin:10px 0}
    .measures{gap:0;font-size:12px}
  }
  @container(max-width:380px){
    hass-tabs-subpage{--main-title-margin:0}
    .actions ha-icon-button{--ha-icon-button-size:42px}
  }
  @container(max-width:349px){
    .actions ha-button{--ha-button-padding:0 10px}
    .actions ha-icon[slot=start]{display:none}
    .totals ha-card,nav.compact{font-size:11px}
    h1{font-size:14px}
  }
`;

class WineManagerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  set hass(value) {
    const previous = this._hass;
    this._hass = value;
    if (!this.layout) return;
    this.layout.hass = value;
    const form = this.shadowRoot.querySelector("ha-form");
    if (form) form.hass = value;
    const { temperature, humidity } = this.config.options;
    if ([temperature, humidity].some((id) => id && previous?.states[id] !== value.states[id])) {
      this.updateMeasures();
    }
  }

  set route(route) {
    this.page = pages.find(([path]) => path === route.path) || pages[0];
    if (this.layout) this.renderPage();
  }

  set panel(panel) {
    if (this.config === panel.config) return;
    this.config = panel.config;
    this.view = this.config.options.view || "grid";
    if (this.layout) this.renderPage();
  }

  connectedCallback() {
    if (!this.layout) this.build();
    this.resize.observe(this);
  }

  disconnectedCallback() {
    this.resize.disconnect();
    this.cancelFlow?.();
    this.shadowRoot.querySelector("ha-dialog")?.remove();
  }

  build() {
    this.heading = el("div", { slot: "header", className: "heading" }, el("h1", {}, "Wine Manager"));
    const actions = el("div", { slot: "toolbar-icon", className: "actions" });
    if (this._hass.user.is_admin) {
      actions.append(iconButton("Réglages", "cog-outline", () => this.settings()));
    }
    actions.append(
      iconButton("Scanner une étiquette", "camera-outline", () => this.addWine(true)),
      el("ha-button", { appearance: "accent", onclick: () => this.addWine() }, icon("plus", "start"), "Ajouter"),
    );
    this.nav = el("nav", { ariaLabel: "Wine Manager" });
    for (const [path, name, glyph] of pages) {
      const link = el("a", { href: "/wine-manager" + path }, el("ha-tab", { name }, icon(glyph, "icon")));
      link.onclick = (event) => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (link.pathname === location.pathname) return;
        history.pushState(null, "", link.pathname);
        window.dispatchEvent(new CustomEvent("location-changed"));
      };
      this.nav.append(link);
    }
    this.main = el("main");
    this.layout = el("hass-tabs-subpage", { hass: this._hass, backPath: "/", tabs: [] },
      this.heading, actions, this.main);
    this.shadowRoot.append(el("style", {}, styles), this.layout);
    this.resize = new ResizeObserver(([entry]) => {
      const compact = entry.contentRect.width < 1020;
      const parent = compact ? this.layout : this.heading;
      if (this.nav.parentNode === parent) return;
      this.nav.classList.toggle("compact", compact);
      for (const tab of this.nav.querySelectorAll("ha-tab")) tab.narrow = compact;
      if (compact) this.main.before(this.nav);
      else this.heading.append(this.nav);
    });
    this.renderPage();
  }

  renderPage() {
    for (const [i, link] of Array.from(this.nav.children).entries()) {
      const active = pages[i] === this.page;
      link.firstChild.active = active;
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
    const [path, title, glyph, message] = this.page;
    this.main.replaceChildren();
    if (path) {
      this.main.append(el("ha-card", { className: "empty" }, icon(glyph), el("h2", {}, title), el("p", {}, message)));
      return;
    }
    const totals = el("div", { className: "totals" });
    for (const label of ["En cave", "Priorité", "À déguster", "À garder"]) {
      totals.append(el("ha-card", {}, el("strong", {}, "0"), label));
    }
    const picker = el("ha-card", { className: "views", role: "group", ariaLabel: "Affichage" });
    const empty = el("ha-card", { className: "empty" });
    const select = (mode) => {
      this.view = mode;
      for (const button of picker.children) {
        const selected = button.label === views[mode][0];
        button.classList.toggle("selected", selected);
        button.ariaPressed = String(selected);
      }
      const racks = mode === "racks";
      empty.replaceChildren(
        icon(racks ? "layers-outline" : "bottle-wine-outline"),
        el("h2", {}, racks ? "Aucune clayette" : "Votre cave est vide"),
        el("p", {}, racks ? "Le plan des clayettes arrivera avec la gestion du stock en J2." :
          "Vous pouvez déjà essayer la saisie manuelle. L’enregistrement des bouteilles arrivera en J2."),
        el("ha-button", { appearance: "accent", onclick: () => this.addWine() }, icon("plus", "start"), "Ajouter un vin"),
      );
    };
    for (const [id, [label, glyph]] of Object.entries(views)) {
      picker.append(iconButton(label, glyph, () => select(id)));
    }
    select(this.view);
    this.measures = el("div", { className: "measures" });
    this.main.append(totals, el("div", { className: "toolbar" }, this.measures, picker), empty);
    this.updateMeasures();
  }

  updateMeasures() {
    if (!this.measures?.isConnected) return;
    const options = this.config.options;
    const readings = [];
    if (options.capacity) readings.push("0 / " + options.capacity + " bouteilles");
    if (options.show_conditions !== false) {
      for (const key of ["temperature", "humidity"]) {
        const entityId = options[key];
        const state = this._hass.states[entityId];
        if (!state || !state.state.trim() || !Number.isFinite(Number(state.state))) continue;
        const onclick = () => this.dispatchEvent(new CustomEvent("hass-more-info", {
          bubbles: true, composed: true, detail: { entityId },
        }));
        readings.push(el("ha-button", { appearance: "plain", title: fields[key], onclick },
          icon(key === "temperature" ? "thermometer" : "water-percent", "start"),
          this._hass.formatEntityState(state)));
      }
    }
    this.measures.replaceChildren(...readings);
  }

  dialog(headerTitle, closeLabel) {
    const dialog = el("ha-dialog", { headerTitle });
    const close = el("ha-button", { slot: "secondaryAction", appearance: "plain",
      onclick: () => { dialog.open = false; } }, closeLabel);
    const footer = el("ha-dialog-footer", { slot: "footer" }, close);
    const form = el("ha-form", { schema: [], data: {}, hass: this._hass, narrow: this.narrow,
      computeLabel: (field) => fields[field.name] });
    form.addEventListener("value-changed", (event) => { form.data = event.detail.value; });
    dialog.append(form, footer);
    dialog.addEventListener("closed", () => dialog.remove());
    this.shadowRoot.append(dialog);
    dialog.open = true;
    return { dialog, form, footer };
  }

  addWine(camera = false) {
    const { dialog, form } = this.dialog("Ajouter un vin", "Fermer");
    dialog.prepend(el("ha-alert", { alertType: "info" },
      (camera ? "La lecture d’étiquette arrivera en J3. " : "") +
      "Essai de saisie manuelle. Aucune bouteille ne sera enregistrée."));
    form.schema = ["wine", "producer", "vintage"].map((name) => ({ name, selector: { text: {} } }));
    let count = 1;
    const value = el("strong", { ariaLive: "polite" }, "1");
    const less = iconButton("Retirer une bouteille", "minus", () => change(-1));
    const more = iconButton("Ajouter une bouteille", "plus", () => change(1));
    const change = (delta) => {
      count = Math.max(1, count + delta);
      value.textContent = count;
      less.disabled = count === 1;
    };
    change(0);
    dialog.append(el("div", { className: "quantity" }, el("span", {}, "Quantité"), less, value, more));
  }

  async settings() {
    const { dialog, form, footer } = this.dialog("Réglages", "Annuler");
    const endpoint = "config/config_entries/options/flow";
    const error = el("ha-alert", { alertType: "error", hidden: true });
    const save = el("ha-button", { appearance: "accent", slot: "primaryAction", disabled: true }, "Enregistrer");
    dialog.prepend(error);
    footer.append(save);
    try {
      const step = await this._hass.callApi("POST", endpoint, { handler: this.config.entry_id });
      const url = endpoint + "/" + step.flow_id;
      const cancel = () => {
        this.cancelFlow = undefined;
        this._hass.callApi("DELETE", url).catch(() => {});
      };
      if (!dialog.isConnected) return cancel();
      this.cancelFlow = cancel;
      dialog.addEventListener("closed", () => this.cancelFlow?.());
      const view = step.data_schema.find((field) => field.name === "view");
      view.selector.select.options = Object.entries(views).map(([value, [label]]) => ({ value, label }));
      form.schema = step.data_schema;
      form.data = { view: "grid", show_conditions: true, ...this.config.options };
      save.disabled = false;
      save.onclick = async () => {
        if (save.disabled) return;
        save.disabled = true;
        try {
          const result = await this._hass.callApi("POST", url, form.data);
          if (result.type === "create_entry") {
            this.cancelFlow = undefined;
            dialog.open = false;
            return;
          }
          error.textContent = "Indiquez un nombre entier positif pour la capacité.";
        } catch {
          error.textContent = "Enregistrement impossible. Vérifiez les réglages et la connexion.";
        }
        error.hidden = false;
        save.disabled = false;
      };
    } catch {
      error.textContent = "Impossible de charger les réglages. Fermez puis réessayez.";
      error.hidden = false;
    }
  }
}

const name = new URL(import.meta.url).pathname.split("/").at(-2);
if (!customElements.get(name)) customElements.define(name, WineManagerPanel);
