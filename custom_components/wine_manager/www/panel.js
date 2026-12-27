import { fields, clean, text, number, select } from "./forms.js";
import { sommelier } from "./sommelier.js";
import { importTracker } from "./tracker.js";
import { exportCellar, importCellar } from "./backup.js";
import { completeAll } from "./completion.js";
import { wineEditor } from "./editor.js";
import { scan } from "./scan.js";
import { historyPage, statistics, tastingDialog } from "./reports.js";
import { correctAll } from "./corrections.js";
import { organize } from "./organize.js";
import {
  el,
  icon,
  iconButton,
  pageButtons,
  button,
  listItem,
  inventory,
  rackName,
  shelfName,
  pageSize,
  results,
  detail,
  colors,
  periods,
  orders,
  description,
  winePreview,
  matches,
  countStock,
  bottles,
  quantity,
} from "./inventory.js";

// Use a distinct path for each tab. Home Assistant also matches nested pages.
const tabs = [
  ["/cave", "Ma cave", "M15.5,21.27L14.66,21.18C13.9,21.11 13.25,20.6 13,19.87C12.47,17.91 12.47,15.83 13,13.87C15.32,13.4 17,11.37 17,9C17,7 15,2 15,2H9C9,2 7,7 7,9C7,11.38 8.67,13.42 11,13.9C11.53,15.86 11.53,17.94 11,19.9C10.76,20.62 10.12,21.13 9.37,21.21L8.5,21.3C8.5,21.3 8,21.28 8,22H16C16,21.28 15.5,21.27 15.5,21.27M9.44,7L10.44,4H13.56L14.56,7H9.44Z"],
  ["/sommelier", "Sommelier", "M19,1L17.74,3.75L15,5L17.74,6.26L19,9L20.25,6.26L23,5L20.25,3.75M9,4L6.5,9.5L1,12L6.5,14.5L9,20L11.5,14.5L17,12L11.5,9.5M19,15L17.74,17.74L15,19L17.74,20.25L19,23L20.25,20.25L23,19L20.25,17.74", sommelier],
  ["/historique", "Historique", "M13.5,8H12V13L16.28,15.54L17,14.33L13.5,12.25V8M13,3A9,9 0 0,0 4,12H1L4.96,16.03L9,12H6A7,7 0 0,1 13,5A7,7 0 0,1 20,12A7,7 0 0,1 13,19C11.07,19 9.32,18.21 8.06,16.94L6.64,18.36C8.27,20 10.5,21 13,21A9,9 0 0,0 22,12A9,9 0 0,0 13,3", historyPage],
  ["/statistiques", "Statistiques", "M22,21H2V3H4V19H6V10H10V19H12V6H16V19H18V14H22V21Z", statistics],
].map(([path, name, iconPath, render = inventory]) => ({ path: "/wine-manager" + path, name, iconPath, render }));
const views = {
  grid: ["Grille", "view-grid-outline"],
  list: ["Liste", "format-list-bulleted"],
  racks: ["Clayettes", "layers-outline"],
};

// For a direct link, keep HA's native Back button but avoid the intermediate "/" panel.
function dashboardPath(hass) {
  if (history.state?.root || history.state?.from) return;
  const dashboard = hass.userData?.default_panel || hass.systemData?.default_panel;
  if (!dashboard && localStorage.getItem("defaultPanel")) return; // HA handles legacy preferences.
  const path = dashboard || "home";
  if (path !== "wine-manager" && hass.panels[path]) return "/" + path;
}

class WineManagerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.views = views;
    this.page = tabs[0];
    this.search = "";
    this.filters = {};
    this.index = 0;
    this.selection = [];
    this.journal = { period: "current", direction: "all", page: 0 };
    this.months = 12;
    this.groupBy = "color";
    this.busy = false;
    this.lastQuickSave = -Infinity;
  }

  get admin() {
    return this._hass.user.is_admin;
  }

  set hass(value) {
    const previous = this._hass;
    this._hass = value;
    if (!this.layout) return;
    this.layout.hass = value;
    for (const form of this.shadowRoot.querySelectorAll("ha-form")) form.hass = value;
    const { temperature, humidity } = this.config.options;
    if ([temperature, humidity].some((id) => id && previous?.states[id] !== value.states[id])) {
      this.updateMeasures();
    }
  }

  set narrow(value) {
    if (this._narrow === value) return;
    this._narrow = value;
    this.toggleAttribute("narrow", value);
    for (const form of this.shadowRoot.querySelectorAll("ha-form")) form.narrow = value;
    this.drawer?.place();
  }

  get narrow() {
    return this._narrow;
  }

  set route(route) {
    const discussing = route.path === "/sommelier/discussion";
    const path = discussing ? "/sommelier" : route.path;
    const next = tabs.find((tab) => tab.path === "/wine-manager" + path) || tabs[0];
    if (this.page === next && this.discussing === discussing) return;
    this.discussing = discussing;
    this.page = next;
    this.drawer?.close();
    for (const dialog of this.shadowRoot.querySelectorAll(".wine-dialog")) dialog.open = false;
    if (this.layout) this.renderPage();
  }

  set panel(panel) {
    if (this.config === panel.config) return;
    if (
      this.config?.entry_id !== panel.config.entry_id ||
      this.config?.options.sommelier_agent !== panel.config.options.sommelier_agent
    ) {
      this.sommelier = undefined;
    }
    this.config = panel.config;
    this.toggleAttribute("monogram", this.config.options.label_style === "monogram");
    this.view = this.config.options.view || "grid";
    if (this.layout) this.renderPage();
  }

  connectedCallback() {
    if (!this.layout) this.build();
    this.resize.observe(this);
    this.subscription = this._hass.connection
      .subscribeMessage((snapshot) => this.updateInventory(snapshot), { type: "wine_manager/subscribe" })
      .catch(() => {
        this.main.replaceChildren(el("ha-alert", { alertType: "error" }, "Cave indisponible. Rouvrez le panneau."));
      });
  }

  updateInventory(snapshot) {
    // An unrelated movement must not interrupt someone's search or open wine.
    if (this.drawer) {
      const { id, card, close } = this.drawer;
      const wine = this.data.wines[id];
      const renamed = Object.keys(wine.stock).some(
        (key) => this.data.racks[key].name !== snapshot.racks[key]?.name ||
          this.data.racks[key].cabinet !== snapshot.racks[key]?.cabinet,
      );
      const staleReceipt = card.querySelector(".scan-receipt") && this.data.revision !== snapshot.revision;
      if (renamed || staleReceipt || JSON.stringify(wine) !== JSON.stringify(snapshot.wines[id])) close();
    }
    const searching = this.main.querySelector("ha-input-search:focus-within, .ask ha-input:focus-within");
    this.data = snapshot;
    this.shelfOrder = snapshot.cabinets.flatMap((group) => group.shelves);
    this.stock = countStock(snapshot.wines);
    this.renderPage({ stockUpdate: true });
    const input = searching && this.main.querySelector(searching.localName);
    if (input) input.updateComplete.then(() => input.focus());
  }

  disconnectedCallback() {
    this.resize.disconnect();
    this.stopScan?.();
    this.subscription?.then((unsubscribe) => unsubscribe?.());
    this.drawer?.close();
    this.cancelFlow?.();
    for (const dialog of this.shadowRoot.querySelectorAll(".wine-dialog")) dialog.remove();
  }

  build() {
    const title = el("h1", { slot: "header" }, "Wine Manager");
    const actions = el("div", { slot: "toolbar-icon", className: "actions" });
    if (this.admin)
      actions.append(
        iconButton("Réglages", "cog-outline", () => this.settings()),
        iconButton("Scanner une étiquette", "camera-outline", () => this.addWine(true)),
        iconButton("Ajouter", "plus", () => this.addWine()),
      );
    this.main = el("main");
    this.layout = el(
      "hass-tabs-subpage",
      { hass: this._hass, mainPage: this.admin, backPath: dashboardPath(this._hass), tabs },
      title,
      actions,
      this.main,
    );
    // Native tab clicks replace history. Keep Back available between Wine Manager pages.
    this.layout.addEventListener("click", (event) => {
      if (event.target !== this.layout || event.defaultPrevented || event.button ||
          event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      const link = event.composedPath().find((node) => node instanceof HTMLAnchorElement);
      if (!link || link.origin !== location.origin || !tabs.some((tab) => tab.path === link.pathname)) return;
      event.preventDefault();
      this.navigate(link.pathname.slice("/wine-manager".length));
    }, { capture: true });
    this.shadowRoot.append(
      el("link", { rel: "stylesheet", href: new URL("./inventory.css", import.meta.url).href }),
      el("link", { rel: "stylesheet", href: new URL("./labels.css", import.meta.url).href }),
      el("link", { rel: "stylesheet", href: new URL("./scan.css", import.meta.url).href }),
      el("link", { rel: "stylesheet", href: new URL("./reports.css", import.meta.url).href }),
      el("link", { rel: "stylesheet", href: new URL("./sommelier.css", import.meta.url).href }),
      this.layout,
    );
    this.resize = new ResizeObserver(() => {
      if (this.results?.isConnected && this.limit !== pageSize(this)) results(this);
    });
    this.renderPage();
  }

  navigate(path) {
    const url = "/wine-manager" + (path || "/cave");
    if (location.pathname === url || (url === this.page.path && !this.discussing)) return this.renderPage();
    // Home Assistant uses "from" to go back instead of opening the default dashboard.
    history.pushState({ from: location.pathname }, "", url);
    window.dispatchEvent(new CustomEvent("location-changed"));
  }

  renderPage(options) {
    const { path } = this.page;
    if (this.layout.route?.path !== path) this.layout.route = { prefix: "", path };
    this.main.replaceChildren();
    if (this.data) this.page.render(this, options);
  }

  reset() {
    if (!this.search && !this.index && !Object.values(this.filters).some(Boolean)) return;
    this.search = "";
    this.filters = {};
    this.index = 0;
    this.renderPage();
  }

  locate(id, rack) {
    this.view = "racks";
    this.selection = [id, rack];
    this.navigate("");
    requestAnimationFrame(() => this.main.querySelector(".shelf.active")?.scrollIntoView({ block: "center" }));
  }

  details(id) {
    this.notify("");
    detail(this, id);
  }

  updateMeasures() {
    if (!this.measures?.isConnected) return;
    const options = this.config.options;
    const readings = [];
    if (options.capacity) readings.push(this.stock.total + " / " + options.capacity + " bouteilles");
    if (options.show_conditions !== false) {
      for (const key of ["temperature", "humidity"]) {
        const entityId = options[key];
        const state = this._hass.states[entityId];
        if (!state || !state.state.trim() || !Number.isFinite(Number(state.state))) continue;
        const onclick = () =>
          this.dispatchEvent(
            new CustomEvent("hass-more-info", {
              bubbles: true,
              composed: true,
              detail: { entityId },
            }),
          );
        readings.push(
          el(
            "ha-button",
            { appearance: "plain", title: fields[key], onclick },
            icon(key === "temperature" ? "thermometer" : "water-percent", "start"),
            this._hass.formatEntityState(state),
          ),
        );
      }
    }
    this.measures.replaceChildren(...readings);
  }

  form(schema = [], data = {}) {
    const form = el("ha-form", {
      schema,
      data,
      hass: this._hass,
      narrow: this.narrow,
      computeLabel: (field) => fields[field.name],
    });
    form.addEventListener("value-changed", (event) => {
      form.data = event.detail.value;
    });
    return form;
  }

  dialog(headerTitle, closeLabel, longForm = false) {
    this.notify("");
    const dialog = el(longForm ? "ha-dialog" : "ha-adaptive-dialog", { headerTitle, className: "wine-dialog" });
    const close = el(
      "ha-button",
      {
        slot: "secondaryAction",
        appearance: "plain",
        onclick: () => {
          dialog.open = false;
        },
      },
      closeLabel,
    );
    const footer = el("ha-dialog-footer", { slot: "footer" }, close);
    const form = this.form();
    dialog.append(form, footer);
    dialog.addEventListener("closed", () => dialog.remove());
    this.shadowRoot.append(dialog);
    dialog.open = true;
    return { dialog, form, footer };
  }

  undo(revision) {
    return this.save({ action: "undo" }, revision);
  }

  notify(message, revision) {
    const action = revision ? { text: "Annuler", action: () => this.undo(revision) } : undefined;
    this.dispatchEvent(
      new CustomEvent("hass-notification", {
        bubbles: true,
        composed: true,
        detail: { id: "wine-manager", message, action, duration: !message ? 0 : action ? 8500 : 4500 },
      }),
    );
  }

  async save(change, revision, dialog) {
    if (this.busy || !this.admin) return;
    if (dialog && revision !== this.data.revision)
      return this.error(dialog, "La cave a changé. Rouvrez la fiche ou le formulaire.");
    this.busy = true;
    try {
      const updated = await this._hass.callWS({ type: "wine_manager/write", revision, change });
      const { action, quantity: n, rack } = change;
      if (action === "drink") {
        const ask = () => {
          if (!this.isConnected || this.data.revision !== updated) return;
          tastingDialog(this, change.id, this.data.movements - 1, undefined, n);
        };
        if (dialog?.open) {
          dialog.addEventListener("closed", ask, { once: true });
          dialog.open = false;
        } else if (!dialog) ask();
        return updated;
      }
      if (dialog) dialog.open = false;
      if (action === "undo") this.notify("Mouvement annulé");
      else if (action === "layout") this.notify("Plan enregistré");
      else if (action === "taste") this.notify("Dégustation enregistrée");
      else if (action === "correct") {
        const count = Object.keys(change.changes).length;
        this.notify(count + (count === 1 ? " fiche corrigée" : " fiches corrigées"));
      } else if (action === "edit" || action === "rack")
        this.notify(action === "rack" ? "Clayette enregistrée" : "Fiche enregistrée");
      else {
        const verb = action === "move" ? "déplacée" : "ajoutée";
        const target = this.data.racks[change.destination || rack || Object.keys(this.data.racks)[0]];
        const location = target ? rackName(target) : "Clayette 1";
        this.notify(
          bottles(n) + " " + verb + (n > 1 ? "s" : "") + " · " + location,
          updated,
        );
      }
      return updated;
    } catch (error) {
      const text = error.message || "Enregistrement impossible. Vérifiez la connexion.";
      if (dialog) this.error(dialog, text);
      else this.notify(text);
    } finally {
      this.busy = false;
    }
  }

  error(dialog, text) {
    let alert = dialog.querySelector("ha-alert[alert-type=error]");
    if (!alert) {
      alert = el("ha-alert", { alertType: "error" });
      alert.setAttribute("alert-type", "error");
      dialog.prepend(alert);
    }
    alert.textContent = text;
    alert.scrollIntoView({ block: "nearest" });
  }

  submit(box, label, callback) {
    const send = button(
      label,
      async () => {
        if (send.disabled) return;
        send.disabled = true;
        try {
          await callback(box.form.data);
        } finally {
          send.disabled = false;
        }
      },
      "accent",
    );
    send.slot = "primaryAction";
    box.footer.append(send);
    return send;
  }

  filterDialog() {
    const box = this.dialog("Filtrer et trier", "Réinitialiser");
    box.form.schema = [
      select("color", ["Tous les vins", ...colors]),
      select("period", ["Toutes les périodes", ...periods.slice(1)]),
      select("order", orders),
      { name: "incomplete", selector: { boolean: {} } },
    ];
    box.form.computeHelper = ({ name }) =>
      name === "incomplete" ? "Domaine, pays, région, cépages ou accords manquants." : undefined;
    box.form.data = {
      incomplete: Boolean(this.filters.incomplete),
      color: this.filters.color || "Tous les vins",
      period: this.filters.period || "Toutes les périodes",
      order: this.filters.order || orders[0],
    };
    box.footer.firstChild.onclick = () => {
      box.dialog.open = false;
      this.reset();
    };
    this.submit(box, "Appliquer", (data) => {
      box.dialog.open = false;
      const filters = {
        incomplete: data.incomplete,
        color: colors.includes(data.color) ? data.color : "",
        period: periods.includes(data.period) ? data.period : "",
        order: data.order === orders[0] ? "" : data.order,
      };
      if (Object.keys(filters).every((key) => (filters[key] || "") === (this.filters[key] || ""))) return;
      this.filters = filters;
      this.index = 0;
      this.renderPage();
    });
  }

  organize() {
    organize(this);
  }

  rackDialog(id) {
    const { revision, racks, cabinets } = this.data;
    const r = racks[id];
    const box = this.dialog(id ? "Modifier la clayette" : "Ajouter une clayette", "Annuler");
    const { form } = box;
    const choose = !r && cabinets.length > 1;
    form.schema = [
      ...(choose ? [cabinetSelector(cabinets)] : []),
      { ...text("name"), required: true },
      number("capacity", 1, 100000),
    ];
    const nextName = (index) => {
      const { shelves } = cabinets[index];
      const names = new Set(shelves.map((k) => shelfName(racks[k].name).toLowerCase()));
      let n = shelves.length + 1;
      while (names.has("clayette " + n)) n++;
      return "Clayette " + n;
    };
    if (r) form.data = clean({ name: r.name, capacity: r.capacity });
    else {
      let suggested = nextName(0);
      form.data = { name: suggested, cabinet: "0" };
      if (choose) form.addEventListener("value-changed", () => {
        if (form.data.name !== suggested || !form.data.cabinet) return;
        suggested = nextName(form.data.cabinet);
        form.data = { ...form.data, name: suggested };
      });
    }
    this.submit(box, "Enregistrer", ({ name, capacity, cabinet }) => {
      const change = clean({ action: "rack", id, name, capacity });
      if (choose) change.cabinet = Number(cabinet);
      return this.save(change, revision, box.dialog);
    });
  }

  wineOptions(entries) {
    return entries.map(([value, w]) => ({ value, label: description(w) + " · " + bottles(quantity(w)) }));
  }

  findWine() {
    const { dialog, form } = this.dialog("Localiser un vin", "Fermer");
    form.schema = [text("query")];
    const limit = 20;
    const pager = el("div", { className: "report-pages" });
    const list = el("ha-list-nav", { className: "matches", ariaLabel: "Vins en cave" });
    dialog.append(list);
    const refresh = (page = 0) => {
      const wines = Object.entries(this.data.wines).filter(([, w]) => quantity(w) && matches(w, form.data.query));
      const pages = Math.ceil(wines.length / limit);
      page = Math.min(page, Math.max(0, pages - 1));
      if (pages > 1) {
        pager.replaceChildren(...pageButtons(page, pages, refresh));
        list.before(pager);
      } else pager.remove();
      const visible = wines.slice(page * limit, (page + 1) * limit);
      list.replaceChildren(
        ...this.wineOptions(visible).map(({ value, label }) => {
          const onclick = () => {
            dialog.open = false;
            const wine = this.data.wines[value];
            if (wine && quantity(wine)) this.locate(value, this.locations(wine.stock)[0]);
            else this.notify("Ce vin n’est plus en cave.");
          };
          return listItem(label, onclick, icon("layers-outline"));
        }),
      );
      if (!wines.length) list.textContent = "Aucun résultat";
    };
    form.addEventListener("value-changed", () => refresh());
    refresh();
  }

  async quick(id, action, here) {
    // Keep guarding the next card for a double tap even after a slow save.
    if (this.busy || performance.now() - this.lastQuickSave < 450) return;
    const rack = here || singleRack(this.data.wines[id]);
    if (!rack || (action === "add" && (this.data.cabinets.length > 1 || this.remaining(rack) < 1)))
      return this.movement(id, action, here);
    const saved = await this.save({ action, id, rack, quantity: 1 }, this.data.revision);
    if (saved) this.lastQuickSave = performance.now();
  }

  rackSpace(id) {
    const capacity = this.data.racks[id]?.capacity || Infinity;
    return capacity - (this.stock.byRack[id]?.count || 0);
  }

  remaining(id) {
    const max = this.config.options.capacity || Infinity;
    return Math.min(max - this.stock.total, this.rackSpace(id));
  }

  addWine(camera = false, rack) {
    if (!this.data || !this.admin) return;
    if (camera) return scan(this, rack);
    if (!Object.keys(this.data.wines).length) this.editor(null, rack);
    else this.movement(null, "add", rack);
  }

  scanButton(dialog, rack) {
    return button(
      "Scanner une étiquette",
      () => {
        dialog.open = false;
        this.addWine(true, rack);
      },
      "filled",
      "camera-outline",
    );
  }

  movement(id, action, rack) {
    const adding = action === "add";
    const heading = adding ? "Ajouter des bouteilles" : "Choisir la clayette";
    const box = this.dialog(heading, "Annuler");
    const { revision, wines } = this.data;
    const selected = id || Object.keys(wines)[0];
    const preview = el("div");
    preview.append(winePreview(wines[selected]));
    box.dialog.append(preview);
    const position = this.position(box.dialog, { rack, id: selected, removing: !adding });
    if (id) box.form.remove();
    else {
      box.form.schema = [select("id", this.wineOptions(Object.entries(this.data.wines)))];
      box.form.data = { id: selected };
      box.form.addEventListener("value-changed", () => {
        const key = box.form.data.id;
        preview.replaceChildren(winePreview(wines[key]));
        position.selectWine(key);
      });
      box.dialog.prepend(this.scanButton(box.dialog, rack));
      box.dialog.append(
        button(
          "Créer une nouvelle référence",
          () => {
            box.dialog.open = false;
            this.editor(null, rack);
          },
          "plain",
          "plus",
        ),
      );
    }
    this.submit(box, adding ? "Ajouter" : "Ouvrir", (data) => {
      const args = position.read();
      if (args) return this.save({ action, id: id || data.id, ...args }, revision, box.dialog);
    });
  }

  quantityControl() {
    return el("ha-control-number-buttons", {
      label: "Quantité", value: 1, step: 1, min: 1, max: 100000, locale: this._hass.locale,
    });
  }

  locations(stock) {
    if (!stock) return this.shelfOrder;
    const keys = Object.keys(stock);
    return keys.length < 2 ? keys : this.shelfOrder.filter((id) => stock[id]);
  }

  rackOptions({ stock, moving = false, from, separateCabinet = false } = {}) {
    const { racks } = this.data;
    return this.locations(stock)
      .filter((id) => id !== from)
      .map((value) => {
        let label = separateCabinet ? shelfName(racks[value].name) : rackName(racks[value]);
        if (stock) label += " · " + bottles(stock[value]);
        else {
          const n = moving ? this.rackSpace(value) : this.remaining(value);
          if (Number.isFinite(n)) label += " · " + n + (n === 1 ? " place libre" : " places libres");
        }
        return { value, label };
      });
  }

  moveWine(id, rack, destination) {
    const { revision, wines } = this.data;
    const wine = wines[id];
    const sources = this.rackOptions({ stock: wine.stock });
    const box = this.dialog("Déplacer des bouteilles", "Annuler");
    const { form, dialog } = box;
    const amount = this.quantityControl();
    const limit = amount.max;
    let source = null;
    form.before(winePreview(wine));
    form.after(el("div", { className: "quantity" }, el("span", {}, "Quantité"), amount));
    form.data = clean({ rack: rack || singleRack(wine), destination });
    form.computeLabel = ({ name }) => name === "rack" ? "Départ" : "Destination";
    const refresh = () => {
      const { rack, destination } = form.data;
      if (rack !== source) {
        source = rack;
        amount.max = Math.min(limit, wine.stock[rack] ?? quantity(wine));
        amount.value = amount.max;
      }
      const targets = this.rackOptions({ moving: true, from: rack });
      form.schema = [select("rack", sources), select("destination", targets)];
      if (rack && rack === destination) form.data = { rack };
    };
    form.addEventListener("value-changed", refresh);
    refresh();
    this.submit(box, "Déplacer", ({ rack, destination }) => {
      if (!rack || !destination) return this.error(dialog, "Choisissez le départ et la destination.");
      return this.save({ action: "move", id, rack, destination, quantity: amount.value }, revision, dialog);
    });
  }

  position(container, { rack, id, removing = false, onQuantity }) {
    const { cabinets, wines } = this.data;
    const stock = removing ? wines[id].stock : null;
    const separateCabinet = !removing && cabinets.length > 1;
    const choices = this.rackOptions({ stock, separateCabinet });
    const cabinet = separateCabinet ? this.form([cabinetSelector(cabinets)]) : null;
    const byId = cabinet && new Map(choices.map((option) => [option.value, option]));
    const place = this.form();
    if (cabinet) place.computeLabel = () => "Clayette";
    let userSelected = false;
    const showShelves = (shelf) => {
      const options = cabinet
        ? (cabinets[cabinet.data.cabinet]?.shelves || []).map((id) => byId.get(id))
        : choices;
      place.schema = options.length ? [select("rack", options)] : [];
      place.hidden = !options.length;
      place.data = clean({ rack: shelf || (options.length === 1 ? options[0].value : undefined) });
    };
    const amount = this.quantityControl();
    const note = el("ha-alert", { alertType: "warning", hidden: true });
    const check = (submitted = false) => {
      const rack = place.data.rack;
      const missingCabinet = cabinet && !cabinet.data.cabinet;
      if (missingCabinet || (choices.length && !rack)) {
        const empty = !missingCabinet && place.hidden;
        note.textContent = empty
          ? "Ajoutez d’abord une clayette à ce rack dans « Clayettes »."
          : missingCabinet ? "Choisissez le rack." : "Choisissez la clayette.";
        note.hidden = !empty && !submitted;
        return false;
      }
      const n = amount.value;
      const enough = stock ? n <= stock[rack] : n <= this.remaining(rack);
      note.hidden = enough;
      if (!enough) {
        const alt = choices.find((o) => o.value !== rack && !stock && n <= this.remaining(o.value));
        note.textContent = stock
          ? "Stock insuffisant sur cette clayette."
          : alt
            ? "Place insuffisante. Essayez " + rackName(this.data.racks[alt.value]) + "."
            : "Place insuffisante. Réduisez la quantité ou vérifiez les capacités.";
      }
      return enough;
    };
    const changed = () => {
      onQuantity?.(amount.value);
      check();
    };
    amount.addEventListener("value-changed", changed);
    const selectWine = (key) => {
      if (!userSelected) {
        const shelf = rack || singleRack(wines[key]) || (choices.length === 1 ? choices[0].value : undefined);
        if (cabinet) {
          const index = cabinets.findIndex((group) => group.shelves.includes(shelf));
          cabinet.data = index < 0 ? {} : { cabinet: String(index) };
        }
        showShelves(shelf);
      }
      changed();
    };
    cabinet?.addEventListener("value-changed", () => {
      userSelected = true;
      showShelves();
      check();
    });
    place.addEventListener("value-changed", () => {
      userSelected = true;
      check();
    });
    const step = el("div", { className: "quantity" }, el("span", {}, "Quantité"), amount);
    container.append(
      step,
      cabinet || "",
      choices.length ? place : el("p", {}, "La première bouteille créera la clayette 1."),
      note,
    );
    selectWine(id);
    const read = () => {
      if (!check(true)) {
        note.scrollIntoView({ block: "nearest" });
        return null;
      }
      if (cabinet && !choices.length) return { cabinet: Number(cabinet.data.cabinet), quantity: amount.value };
      return clean({ rack: place.data.rack, quantity: amount.value });
    };
    return { read, selectWine };
  }

  editor(id, rack) {
    const box = this.dialog(id ? "Modifier le vin" : "Ajouter un vin", "Annuler", true);
    if (!id) box.dialog.prepend(this.scanButton(box.dialog, rack));
    wineEditor(this, box, id, rack);
  }

  async settings() {
    const { dialog, form, footer } = this.dialog("Réglages", "Annuler");
    dialog.classList.add("settings-dialog");
    const loading = el(
      "div",
      { className: "settings-loading", role: "status" },
      el("ha-spinner", { size: "medium" }),
      "Chargement des réglages…",
    );
    form.hidden = true;
    form.after(loading);
    const endpoint = "config/config_entries/options/flow";
    const error = el("ha-alert", { alertType: "error", hidden: true });
    const save = el("ha-button", { appearance: "accent", slot: "primaryAction", disabled: true }, "Enregistrer");
    dialog.prepend(error);
    const open = (show) => () => {
      dialog.addEventListener("closed", () => show(this), { once: true });
      dialog.open = false;
    };
    const complete = button("Compléter tous les vins", open(completeAll), "outlined", "creation");
    const correct = button("Corriger tous les vins", open(correctAll), "outlined", "text-box-check-outline");
    const download = button("Exporter la cave", () => exportCellar(this, download, error), "outlined", "download-outline");
    const restore = button("Importer la cave", open(importCellar), "outlined", "upload-outline");
    const migrate = button("Importer Wine Tracker", open(importTracker), "plain", "file-import-outline");
    const actions = el("div", { className: "backup-actions" }, complete, correct, download, restore, migrate);
    form.addEventListener("value-changed", () => {
      complete.disabled = correct.disabled = true;
      complete.title = correct.title = "Enregistrez les réglages avant de modifier les vins.";
      restore.disabled = migrate.disabled = true;
      restore.title = migrate.title = "Enregistrez les réglages avant l’import.";
    });
    footer.append(save);
    let timeout;
    try {
      const step = await this._hass.callApi("POST", endpoint, { handler: this.config.entry_id });
      const url = endpoint + "/" + step.flow_id;
      const cancel = () => {
        if (this.cancelFlow === cancel) this.cancelFlow = undefined;
        this._hass.callApi("DELETE", url).catch(() => {});
      };
      if (!dialog.isConnected || !dialog.open) return cancel();
      this.cancelFlow = cancel;
      dialog.addEventListener("closed", cancel, { once: true });
      const view = step.data_schema.find((field) => field.name === "view");
      view.selector.select.options = Object.entries(views).map(([value, [label]]) => ({ value, label }));
      const style = step.data_schema.find((field) => field.name === "label_style");
      style.selector.select.options = [
        { value: "engraving", label: "Gravure" },
        { value: "monogram", label: "Monogramme" },
      ];
      form.schema = step.data_schema;
      form.data = { view: "grid", label_style: "engraving", show_conditions: true, ...this.config.options };
      // HA imports each selector on first use, after the options request completes.
      const types = new Set(form.schema.map((field) => Object.keys(field.selector)[0]));
      const selectors = [...types].map((type) => customElements.whenDefined("ha-selector-" + type));
      await Promise.race([
        Promise.all(selectors),
        new Promise((_, reject) => { timeout = setTimeout(reject, 15000); }),
      ]);
      if (!dialog.isConnected || !dialog.open) return;
      form.hidden = false;
      save.disabled = false;
      save.onclick = async () => {
        if (save.disabled) return;
        save.disabled = true;
        try {
          const result = await this._hass.callApi("POST", url, form.data);
          if (result.type === "create_entry") {
            dialog.removeEventListener("closed", cancel);
            if (this.cancelFlow === cancel) this.cancelFlow = undefined;
            dialog.open = false;
            return;
          }
          error.textContent =
            result.errors?.capacity === "capacity_below_stock"
              ? "La capacité est inférieure au stock actuel."
              : "Indiquez un nombre entier positif pour la capacité.";
        } catch {
          error.textContent = "Enregistrement impossible. Vérifiez les réglages et la connexion.";
        }
        error.hidden = false;
        save.disabled = false;
      };
    } catch {
      error.textContent = "Impossible de charger les réglages. Fermez puis réessayez.";
      error.hidden = false;
    } finally {
      clearTimeout(timeout);
      if (dialog.open) loading.replaceWith(actions);
    }
  }
}

const name = new URL(import.meta.url).pathname.split("/").at(-2);
if (!customElements.get(name)) customElements.define(name, WineManagerPanel);

function singleRack(wine) {
  const locations = Object.keys(wine?.stock || {});
  return locations.length === 1 ? locations[0] : undefined;
}

function cabinetSelector(cabinets) {
  return select("cabinet", cabinets.map(({ name }, i) => ({ value: String(i), label: name })));
}
