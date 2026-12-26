import { fields, clean, text, number, select, grid, group, purchaseDate } from "./forms.js";
import { sommelier } from "./sommelier.js";
import { importTracker } from "./tracker.js";
import { wineFields } from "./catalog.js";
import { scan, suggestionEditor } from "./scan.js";
import { historyPage, statistics } from "./reports.js";
import {
  el,
  icon,
  iconButton,
  button,
  inventory,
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

// A single Home Assistant toolbar with the tabs just below it on small screens.
const pages = [
  ["", "Ma cave", "glass-wine"],
  ["/sommelier", "Sommelier", "creation", sommelier],
  ["/historique", "Historique", "history", historyPage],
  ["/statistiques", "Statistiques", "chart-bar", statistics],
];
const views = {
  grid: ["Grille", "view-grid-outline"],
  list: ["Liste", "format-list-bulleted"],
  racks: ["Clayettes", "layers-outline"],
};
class WineManagerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.views = views;
    this.search = "";
    this.filters = {};
    this.index = 0;
    this.selection = [];
    this.journal = { period: "current", direction: "all", page: 0 };
    this.months = 12;
    this.groupBy = "color";
    this.busy = false;
    this.lastTap = -Infinity;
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

  set route(route) {
    const discussing = route.path === "/sommelier/discussion";
    const path = discussing ? "/sommelier" : route.path;
    const next = pages.find(([url]) => url === path) || pages[0];
    if (this.page === next && this.discussing === discussing) return;
    this.discussing = discussing;
    this.page = next;
    this.shadowRoot.querySelector(".drawer")?.close();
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
    const drawer = this.shadowRoot.querySelector(".drawer[open]");
    if (drawer) {
      const id = drawer.dataset.wineId;
      const wine = this.data.wines[id];
      const renamed = Object.keys(wine.stock).some(
        (key) => this.data.racks[key].name !== snapshot.racks[key]?.name,
      );
      const staleReceipt = drawer.querySelector(".scan-receipt") && this.data.revision !== snapshot.revision;
      if (renamed || staleReceipt || JSON.stringify(wine) !== JSON.stringify(snapshot.wines[id])) drawer.close();
    }
    const searching = this.main.querySelector("ha-input-search:focus-within, .ask ha-input:focus-within");
    this.data = snapshot;
    this.stock = countStock(snapshot.wines);
    this.renderPage({ stockUpdate: true });
    const input = searching && this.main.querySelector(searching.localName);
    if (input) input.updateComplete.then(() => input.focus());
  }

  disconnectedCallback() {
    this.resize.disconnect();
    this.stopScan?.();
    this.subscription?.then((unsubscribe) => unsubscribe?.());
    this.shadowRoot.querySelector(".drawer")?.close();
    this.cancelFlow?.();
    for (const dialog of this.shadowRoot.querySelectorAll(".wine-dialog")) dialog.remove();
  }

  build() {
    this.heading = el("div", { slot: "header", className: "heading" }, el("h1", {}, "Wine Manager"));
    const actions = el("div", { slot: "toolbar-icon", className: "actions" });
    if (this.admin)
      actions.append(
        iconButton("Réglages", "cog-outline", () => this.settings()),
        iconButton("Scanner une étiquette", "camera-outline", () => this.addWine(true)),
        el("ha-button", { appearance: "accent", onclick: () => this.addWine() }, icon("plus", "start"), "Ajouter"),
      );
    this.nav = el("nav", { ariaLabel: "Wine Manager" });
    for (const [path, name, glyph] of pages) {
      const link = el("a", { href: "/wine-manager" + path }, el("ha-tab", { name }, icon(glyph, "icon")));
      link.onclick = (event) => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        this.navigate(path);
      };
      this.nav.append(link);
    }
    this.main = el("main");
    this.layout = el(
      "hass-tabs-subpage",
      { hass: this._hass, backPath: "/", tabs: [] },
      this.heading,
      actions,
      this.main,
    );
    this.shadowRoot.append(
      el("link", { rel: "stylesheet", href: new URL("./inventory.css", import.meta.url).href }),
      el("link", { rel: "stylesheet", href: new URL("./scan.css", import.meta.url).href }),
      el("link", { rel: "stylesheet", href: new URL("./reports.css", import.meta.url).href }),
      el("link", { rel: "stylesheet", href: new URL("./sommelier.css", import.meta.url).href }),
      this.layout,
    );
    this.resize = new ResizeObserver(([entry]) => {
      if (this.results?.isConnected) results(this);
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

  navigate(path) {
    const url = "/wine-manager" + path;
    if (location.pathname === url) return this.renderPage();
    history.pushState(null, "", url);
    window.dispatchEvent(new CustomEvent("location-changed"));
  }

  renderPage(options) {
    for (const [i, link] of Array.from(this.nav.children).entries()) {
      const active = pages[i] === this.page;
      link.firstChild.active = active;
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
    this.main.replaceChildren();
    if (this.data) (this.page[3] || inventory)(this, options);
  }

  reset() {
    this.search = "";
    this.filters = {};
    this.index = 0;
    this.renderPage();
  }

  locate(id, rack) {
    this.view = "racks";
    this.selection = [id, rack];
    this.navigate("");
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

  async undo(revision, uploaded) {
    const saved = await this.save({ action: "undo" }, revision);
    if (saved && uploaded) await this.discardPhoto(uploaded);
  }

  notify(message, revision, uploaded) {
    const action = revision ? { text: "Annuler", action: () => this.undo(revision, uploaded) } : undefined;
    this.dispatchEvent(
      new CustomEvent("hass-notification", {
        bubbles: true,
        composed: true,
        detail: { id: "wine-manager", message, action, duration: !message ? 0 : action ? 8500 : 4500 },
      }),
    );
  }

  async discardPhoto(image_id) {
    await this._hass
      .callWS({ type: "image/delete", image_id })
      .catch(() => this.notify("La photo reste dans Home Assistant."));
  }

  async save(change, revision, dialog, photo) {
    if (this.busy || !this.admin) return;
    if (dialog && revision !== this.data.revision)
      return this.error(dialog, "La cave a changé. Rouvrez la fiche ou le formulaire.");
    this.busy = true;
    let uploaded;
    try {
      if (photo) {
        const body = new FormData();
        body.append("file", photo);
        const res = await this._hass.fetchWithAuth("/api/image/upload", { method: "POST", body });
        if (!res.ok) return this.error(dialog, "Image refusée. Choisissez un fichier JPEG ou PNG.");
        uploaded = (await res.json()).id;
        if (!dialog.open || !dialog.isConnected) return this.discardPhoto(uploaded);
        change.wine.image = uploaded;
      }
      const updated = await this._hass.callWS({ type: "wine_manager/write", revision, change });
      if (dialog) dialog.open = false;
      const { action, quantity: n, rack } = change;
      if (action === "undo") this.notify("Mouvement annulé");
      else if (action === "edit" || action === "rack")
        this.notify(action === "rack" ? "Clayette enregistrée" : "Fiche enregistrée");
      else {
        const verb = action === "gift" ? "offerte" : action === "drink" ? "ouverte" : "ajoutée";
        this.notify(
          bottles(n) + " " + verb + (n > 1 ? "s" : "") + " · " + (this.data.racks[rack]?.name || "Clayette 1"),
          updated,
          uploaded,
        );
      }
      return updated;
    } catch (error) {
      // Only remove a fresh upload on a definitive rejection. A lost reply may hide a successful write.
      if (uploaded && ["invalid", "unauthorized", "unavailable"].includes(error.code))
        await this.discardPhoto(uploaded);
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
      this.filters = {
        incomplete: data.incomplete,
        color: colors.includes(data.color) ? data.color : "",
        period: periods.includes(data.period) ? data.period : "",
        order: data.order === orders[0] ? "" : data.order,
      };
      box.dialog.open = false;
      this.index = 0;
      this.renderPage();
    });
  }

  rackDialog(id) {
    const revision = this.data.revision;
    const r = this.data.racks[id];
    const box = this.dialog(id ? "Modifier la clayette" : "Ajouter une clayette", "Annuler");
    box.form.schema = [{ ...text("name"), required: true }, number("capacity", 1, 100000)];
    box.form.data = r ? clean(r) : { name: "Clayette " + (Object.keys(this.data.racks).length + 1) };
    this.submit(box, "Enregistrer", (data) =>
      this.save(clean({ action: "rack", id, ...data }), revision, box.dialog),
    );
  }

  wineOptions(query) {
    return Object.entries(this.data.wines)
      .filter(([, w]) => query == null || (quantity(w) && matches(w, query)))
      .map(([value, w]) => ({ value, label: description(w) + " · " + bottles(quantity(w)) }));
  }

  findWine() {
    const { dialog, form } = this.dialog("Localiser un vin", "Fermer");
    form.schema = [text("query")];
    const list = el("div", { className: "matches" });
    dialog.append(list);
    const refresh = () => {
      const wines = this.wineOptions(form.data.query || "");
      list.replaceChildren(
        ...wines.map(({ value, label }) => {
          const onclick = () => {
            dialog.open = false;
            const wine = this.data.wines[value];
            if (wine && quantity(wine)) this.locate(value, Object.keys(wine.stock)[0]);
            else this.notify("Ce vin n’est plus en cave.");
          };
          return el("button", { onclick }, icon("layers-outline"), label);
        }),
      );
      if (!wines.length) list.textContent = "Aucun résultat";
    };
    form.addEventListener("value-changed", refresh);
    refresh();
  }

  quick(id, action, here) {
    // A second tap can land on a different wine after the list reflows.
    const now = performance.now();
    if (this.busy || now - this.lastTap < 450) return;
    const rack = here || singleRack(this.data.wines[id]);
    if (!rack || (action === "add" && this.remaining(rack) < 1)) return this.movement(id, action);
    this.lastTap = now;
    this.save({ action, id, rack, quantity: 1 }, this.data.revision);
  }

  remaining(id) {
    const max = this.config.options.capacity || Infinity;
    const capacity = this.data.racks[id]?.capacity || Infinity;
    return Math.min(max - this.stock.total, capacity - (this.stock.byRack[id]?.count || 0));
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
    const heading = adding
      ? "Ajouter des bouteilles"
      : action === "gift"
        ? "Offrir des bouteilles"
        : "Choisir la clayette";
    const box = this.dialog(heading, "Annuler");
    const { revision, wines } = this.data;
    const selected = id || Object.keys(wines)[0];
    const preview = el("div");
    preview.append(winePreview(wines[selected]));
    box.dialog.append(preview);
    const position = this.position(box.dialog, { rack, id: selected, removing: !adding });
    if (id) box.form.remove();
    else {
      box.form.schema = [select("id", this.wineOptions())];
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
    this.submit(box, adding ? "Ajouter" : action === "gift" ? "Offrir" : "Ouvrir", (data) => {
      const args = position.read();
      if (args) return this.save({ action, id: id || data.id, ...args }, revision, box.dialog);
    });
  }

  position(container, { rack, id, removing = false, onQuantity }) {
    const stock = removing ? this.data.wines[id].stock : null;
    const choices = Object.entries(this.data.racks)
      .filter(([id]) => !stock || stock[id])
      .map(([value, r]) => {
        const n = stock ? stock[value] : this.remaining(value);
        return {
          value,
          label:
            r.name +
            (stock ? " · " + bottles(n) : Number.isFinite(n) ? " · " + n + " libre" + (n === 1 ? "" : "s") : ""),
        };
      });
    const place = this.form(choices.length ? [select("rack", choices)] : []);
    let chosen = rack || (choices.length === 1 ? choices[0].value : undefined);
    const less = iconButton("Retirer une bouteille", "minus", () => change(-1));
    const more = iconButton("Ajouter une bouteille", "plus", () => change(1));
    let n = 1;
    const value = el("strong", { ariaLive: "polite" }, "1");
    const change = (delta) => {
      n = Math.min(100000, Math.max(1, n + delta));
      value.textContent = n;
      less.disabled = n === 1;
      onQuantity?.(n);
      check();
    };
    const note = el("ha-alert", { alertType: "warning", hidden: true });
    const check = (submitted = false) => {
      const rack = place.data.rack;
      if (choices.length && !rack) {
        note.textContent = "Choisissez la clayette.";
        note.hidden = !submitted;
        return false;
      }
      const enough = stock ? n <= stock[rack] : n <= this.remaining(rack);
      note.hidden = enough;
      if (!enough) {
        const alt = choices.find((o) => o.value !== rack && !stock && n <= this.remaining(o.value));
        note.textContent = stock
          ? "Stock insuffisant sur cette clayette."
          : alt
            ? "Place insuffisante. Essayez " + this.data.racks[alt.value].name + "."
            : "Place insuffisante. Réduisez la quantité ou vérifiez les capacités.";
      }
      return enough;
    };
    const selectWine = (key) => {
      place.data = clean({ rack: chosen || singleRack(this.data.wines[key]) });
      change(0);
    };
    place.addEventListener("value-changed", () => {
      chosen = place.data.rack;
      check();
    });
    const step = el("div", { className: "quantity" }, el("span", {}, "Quantité"), less, value, more);
    container.append(
      step,
      choices.length ? place : el("p", {}, "La première bouteille créera la clayette 1."),
      note,
    );
    selectWine(id);
    const read = () => {
      if (!check(true)) {
        note.scrollIntoView({ block: "nearest" });
        return null;
      }
      return clean({ rack: place.data.rack, quantity: n });
    };
    return { read, selectWine };
  }

  editor(id, rack, label) {
    const revision = this.data.revision;
    const box = this.dialog(id ? "Modifier le vin" : "Ajouter un vin", "Annuler", true);
    const { dialog, form } = box;
    if (!id && !label) dialog.prepend(this.scanButton(dialog, rack));
    const data = { ...(this.data.wines[id] || { format: 75, color: "Rouge" }) };
    delete data.stock;
    const field = wineFields(this.data.wines);
    const wide = (...schema) => ({ ...grid(...schema), column_min_width: "200px" });
    let country;
    const origin = () => {
      country = form.data.country;
      form.schema = [
        wide({ ...field("producer"), required: true }, field("wine")),
        grid(number("vintage", 1000, 9999), field("format")),
        field("grapes"),
        wide(select("color", colors), field("classification")),
        wide(field("country"), field("region", country)),
        field("area", country),
        wide(number("price", 0, 1000000, 0.01), purchaseDate),
      ];
    };
    form.addEventListener("value-changed", () => {
      if (country !== form.data.country) origin();
    });
    const file = el("input", { type: "file", accept: "image/jpeg,image/png", hidden: true });
    const photo = button(
      label ? "Étiquette sélectionnée" : data.image ? "Changer l’étiquette" : "Choisir une étiquette",
      () => file.click(),
      "plain",
      "image-outline",
    );
    file.onchange = () => {
      photo.lastChild.textContent = file.files.length ? "Étiquette sélectionnée" : "Choisir une étiquette";
    };
    dialog.append(photo, file);
    const position = id ? null : this.position(dialog, { rack });
    const extra = this.form([
      group(
        "Garde, service et accords",
        grid(number("start", 1000, 9999), number("end", 1000, 9999)),
        wide(field("service"), field("decant")),
        field("pairing"),
      ),
      group("Ma dégustation", number("rating", 0, 5, 0.5), {
        name: "notes",
        selector: { text: { multiline: true } },
      }),
    ]);
    dialog.append(extra);
    const readWine = suggestionEditor(this, box, data, extra, origin);
    this.submit(box, id ? "Enregistrer" : "Ajouter", async () => {
      const args = position?.read();
      if (position && !args) return;
      const wine = readWine();
      if (!wine.producer?.trim()) return this.error(dialog, "Indiquez le domaine.");
      if (!wine.format) return this.error(dialog, "Indiquez un format entre 1 et 10 000 cl.");
      return this.save(
        id ? { action: "edit", id, wine } : { action: "create", wine, ...args },
        revision,
        dialog,
        file.files[0] || label,
      );
    });
  }

  async settings() {
    const { dialog, form, footer } = this.dialog("Réglages", "Annuler");
    const endpoint = "config/config_entries/options/flow";
    const error = el("ha-alert", { alertType: "error", hidden: true });
    const save = el("ha-button", { appearance: "accent", slot: "primaryAction", disabled: true }, "Enregistrer");
    dialog.prepend(error);
    const migrate = button(
      "Importer Wine Tracker",
      () => {
        dialog.addEventListener("closed", () => importTracker(this), { once: true });
        dialog.open = false;
      },
      "outlined",
      "file-import-outline",
    );
    form.after(migrate);
    form.addEventListener("value-changed", () => {
      migrate.disabled = true;
      migrate.title = "Enregistrez les réglages avant l’import.";
    });
    footer.append(save);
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
      form.schema = step.data_schema;
      form.data = { view: "grid", show_conditions: true, ...this.config.options };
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
    }
  }
}

const name = new URL(import.meta.url).pathname.split("/").at(-2);
if (!customElements.get(name)) customElements.define(name, WineManagerPanel);

function singleRack(wine) {
  const locations = Object.keys(wine?.stock || {});
  return locations.length === 1 ? locations[0] : undefined;
}
