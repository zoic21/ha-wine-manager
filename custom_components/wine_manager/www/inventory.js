import { fields, scores, taste, countryName } from "./forms.js";

// Register once per version of the panel. The browser loads each font on first use.
for (const [family, file] of [["WineEstate", "estate.woff"], ["WineCuvee", "cuvee.woff"]]) {
  const url = new URL(file, import.meta.url);
  document.fonts.add(new FontFace(family, `url("${url}")`, { display: "swap" }));
}

// Inventory views share a single snapshot. Only the integration writes stock.
export const colors = ["Rouge", "Blanc", "Rosé", "Bulles", "Orange", "Autre"];
export const periods = ["En cave", "Priorité", "À déguster", "À garder", "Non renseignée"];
const columns = ["Nom", "Millésime", "Clayette", "Maturité", "Note", "Quantité"];
export const orders = ["Ordre de la cave", ...columns, "Fin de garde"];
export const tint = ["#ae304b", "#d9a333", "#ed8d80", "#8e81ac", "#c77722", "#657380"];
const format = new Intl.NumberFormat("fr-FR");
const euro = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR", trailingZeroDisplay: "stripIfInteger" });
const score = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
export const maturityIcons = ["bottle-wine-outline", "clock-outline", "check-circle-outline", "timer-sand"];
const year = () => new Date().getFullYear();
export const norm = (s) =>
  s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replaceAll(",", ".").replace(/\s+/g, " ").trim();
const join = (...parts) => parts.filter(Boolean).join(" · ");

export function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

export function icon(name, slot = "") {
  return el("ha-icon", { icon: "mdi:" + name, slot });
}

export function iconButton(label, glyph, onclick) {
  return el("ha-icon-button", { label, title: label, onclick }, icon(glyph));
}

export function pageButtons(page, pages, select) {
  const prev = iconButton("Page précédente", "chevron-left", () => select(page - 1));
  const next = iconButton("Page suivante", "chevron-right", () => select(page + 1));
  prev.disabled = page === 0;
  next.disabled = page === pages - 1;
  return [prev, page + 1 + " / " + pages, next];
}

export function button(text, onclick, appearance = "plain", glyph) {
  const btn = el("ha-button", { onclick, appearance, type: "button" }, text);
  if (glyph) btn.prepend(icon(glyph, "start"));
  return btn;
}

export function menu(options, value, select, caption) {
  const trigger = button(caption ?? options.find(([key]) => key === value)[1], null, "outlined");
  trigger.slot = "trigger";
  trigger.append(icon("chevron-down", "end"));
  const dropdown = el(
    "ha-dropdown",
    { placement: "bottom-end" },
    trigger,
    ...options.map(([key, text]) => el("ha-dropdown-item", { value: key }, text)),
  );
  dropdown.addEventListener("wa-select", (e) => select(e.detail.item.value));
  return dropdown;
}

export function listItem(headline, onclick, start, ...end) {
  start.slot = "start";
  for (const item of end) item.slot = "end";
  return el("ha-list-item-button", { headline, wrapHeadline: true, onclick }, start, ...end);
}

export function chip(p, text, selected, choose, mark) {
  const onclick = () => {
    choose();
    p.renderPage();
    const active = [...p.main.querySelectorAll("ha-filter-chip")].find((item) => item.selected);
    active?.updateComplete.then(() => active.focus({ preventScroll: true }));
  };
  if (mark) mark.slot = "icon";
  return el("ha-filter-chip", { label: text, selected, onclick }, mark || "");
}

export function quantity(w) {
  return Object.values(w.stock).reduce((a, b) => a + b, 0);
}

export const bottles = (n) => n + (n === 1 ? " bouteille" : " bouteilles");
export const wineName = (w) => join(w.producer, w.wine);
export const title = (w) => wineName(w) + " " + (w.vintage || "NM");
const volume = (w) => format.format(w.format) + " cl";
export const shortTitle = (w) => join(title(w), w.format === 75 ? "" : volume(w));
export const description = (w) => join(title(w), volume(w), w.color, !w.wine && w.area);

// The plan, capacity checks and available colors always use the full stock.
export function countStock(wines) {
  let total = 0;
  const byRack = {};
  const availableColors = new Set();
  for (const [id, wine] of Object.entries(wines)) {
    for (const [rack, n] of Object.entries(wine.stock)) {
      availableColors.add(wine.color);
      const row = (byRack[rack] ??= { count: 0, ids: [] });
      row.ids.push(id);
      row.count += n;
      total += n;
    }
  }
  return { total, byRack, availableColors };
}

export function maturity(w, currentYear = year()) {
  if (w.end && w.end <= currentYear) return 1;
  if (w.start > currentYear) return 3;
  return w.start || w.end ? 2 : 4;
}

export function maturityCounts(wines) {
  const currentYear = year();
  const counts = periods.map(() => 0);
  for (const [, wine] of wines) {
    const n = quantity(wine);
    counts[0] += n;
    counts[maturity(wine, currentYear)] += n;
  }
  return counts;
}

function badge(w) {
  const m = maturity(w);
  return el("span", { className: "badge stage" + m }, maturityIcons[m] ? icon(maturityIcons[m]) : "", periods[m]);
}

export function rating(w) {
  return w.rating == null ? "" : el("span", { className: "rating" }, icon("star"), score.format(w.rating));
}

export function label(w, full = false) {
  const cover = el(full ? "header" : "span", { className: "cover" });
  const domain = w.producer || w.wine || "";
  const cuvee = w.producer && w.wine;
  const normalized = norm(domain);
  const name = normalized
    .replace(/^(domaine|chateau|maison|clos) (de la |du |de |des |d['’])?/, "")
    .replace(/^(la |le |les |l['’])/, "");
  const paper = el(
    "span",
    { className: "paper", ariaHidden: full ? null : "true" },
    el("b", full ? { role: "heading", ariaLevel: "2" } : {}, domain),
    cuvee ? el("em", {}, cuvee) : "",
    el("small", w.vintage ? {} : { title: "Sans millésime" }, String(w.vintage || "NM")),
  );
  if (full) {
    const origin = [w.region, countryName(w.country)].filter(Boolean).join(", ");
    const area = join(w.area, w.classification);
    if (area) paper.append(el("span", { className: "appellation" }, area));
    paper.append(el("span", { className: "origin" }, dot(w.color), join(w.color, volume(w), origin)));
  }
  // Fold a stable hash of the domain alone, independent of cuvée and vintage.
  let hash = 2166136261;
  for (const ch of normalized) hash = Math.imul(hash ^ ch.codePointAt(0), 16777619);
  paper.dataset.initial = name.match(/[\p{L}\p{N}]/u)?.[0].toUpperCase() || "";
  cover.dataset.color = w.color;
  cover.dataset.estate = (hash ^ (hash >>> 16)) & 7;
  cover.style.setProperty("--row", (100 * cover.dataset.estate) / 7 + "%");
  cover.classList.toggle("long-name", domain.length > 20);
  cover.append(paper);
  return cover;
}

export function winePreview(w) {
  return el(
    "div",
    { className: "choice" },
    label(w),
    el(
      "div",
      {},
      el("strong", {}, join(title(w), volume(w))),
      el("small", {}, join(w.color, w.area, bottles(quantity(w)) + " en cave")),
    ),
  );
}

export function dot(color) {
  const d = el("i", { className: "dot", title: color });
  d.style.background = tint[colors.indexOf(color)];
  return d;
}

function card(p, [id, w]) {
  const count = quantity(w);
  const size = w.format === 75 ? "" : volume(w);
  const name = join(shortTitle(w), w.color);
  const locations = p.locations(w.stock);
  const position = locations.map((k) => rackName(p.data.racks[k])).join(", ");
  const stage = maturity(w);
  const condensed = position.replaceAll("Clayette ", "Cl. ").replaceAll(", Cl. ", " et ");
  const item = el("ha-card", { className: "wine" });
  item.dataset.id = id;
  const cover = label(w);
  cover.toggleAttribute("data-multiple", locations.length > 1);
  const face = el(
    "button",
    { className: "face", ariaLabel: "Fiche de " + description(w), onclick: () => p.details(id) },
    cover,
    el(
      "span",
      { className: "summary" },
      el("span", { className: "line" }, el("strong", {}, w.producer || w.wine), el("small", {}, w.vintage || "NM")),
      el("span", { className: "area" }, dot(w.color), join(size, w.producer && w.wine, w.area || w.color)),
      el(
        "span",
        { className: "mobile-meta" },
        el("span", { className: "stage" + stage }, periods[stage]),
        condensed ? " · " + condensed : "",
      ),
    ),
  );
  if (p.filters.incomplete) {
    const missing = missingFields(w).join(" · ");
    face.querySelector(".summary").append(el("small", { className: "missing", title: missing }, missing));
  }
  const jump = el(
    "button",
    {
      className: "position",
      title: position,
      ariaLabel: "Localiser " + name + " sur " + position,
      onclick: () => p.locate(id, locations[0]),
    },
    icon("layers-outline"),
    el("span", {}, locations.map((k) => rackName(p.data.racks[k], true)).join(" · ")),
  );
  const step = el("div", { className: "step" });
  if (p.admin) step.append(iconButton("Ouvrir une bouteille de " + name, "minus", () => p.quick(id, "drink")));
  step.append(
    el(
      "span",
      { title: bottles(count) },
      el("strong", {}, String(count)),
      count < 100 ? el("small", {}, count === 1 ? " bouteille" : " bouteilles") : "",
    ),
  );
  if (p.admin) step.append(iconButton("Ajouter une bouteille de " + name, "plus", () => p.quick(id, "add")));
  const meta = el("div", { className: "meta" }, badge(w), rating(w));
  if (p.view === "list") {
    face.append(el("span", { className: "vintage" }, w.vintage || "NM"));
    if (w.rating == null) meta.append(el("span", { className: "unrated", title: "Sans note" }, "—"));
  }
  item.append(face, jump, meta, step);
  return item;
}

// Each inventory update replaces the wine objects. Weak keys release the old
// search text along with the corresponding snapshot, including after a restore.
const searchText = new WeakMap();

export function searchWines(wines, query, filters = {}) {
  const term = norm(query || "");
  return Object.entries(wines).filter(([, w]) => {
    if (!quantity(w) || (filters.color && filters.color !== w.color)) return false;
    if (filters.incomplete && !missingFields(w).length) return false;
    if (!term) return true;
    if (!searchText.has(w)) {
      searchText.set(w, norm([
        title(w), w.area, w.region, countryName(w.country), w.classification,
        w.grapes, w.aromas, w.color, w.format + " cl",
      ].join(" ")));
    }
    return searchText.get(w).includes(term);
  });
}

function missingFields(w) {
  const keys = ["producer", "country", "region", "grapes"].filter((key) => !w[key]);
  if (!w.pairing && !Object.keys(scores).some((key) => w[key] != null)) keys.push("pairing");
  return keys.map((key) => fields[key]);
}

const listSizes = ["5", "10", "20", "50", "100"];
const listKey = (p) => "wine-manager.list-size." + p._hass.user.id;
const autoSize = (p) => p.clientWidth < 650 ? 5 : 10;

function savedListSize(p) {
  try {
    const value = localStorage.getItem(listKey(p));
    if (value === "all" || listSizes.includes(value)) return value;
  } catch {
    // Storage can be disabled in an embedded browser.
  }
  return "auto";
}

function listSizeMenu(p) {
  const automatic = () => "Auto · " + autoSize(p) + " par page";
  const options = [
    ["auto", automatic()],
    ...listSizes.map((n) => [n, n + " par page"]),
    ["all", "Tous les vins"],
  ];
  const size = p.listSize === "all" ? "Tous" : p.listSize === "auto" ? "Auto (" + autoSize(p) + ")" : p.listSize;
  const dropdown = menu(options, p.listSize, (value) => {
    if (value === p.listSize) return;
    p.listSize = value;
    try {
      localStorage.setItem(listKey(p), value);
    } catch {
      // Keep the choice for this session.
    }
    results(p);
    const trigger = p.main.querySelector(".list-options ha-button");
    trigger.updateComplete.then(() => trigger.focus({ preventScroll: true }));
  }, "Par page : " + size);
  dropdown.className = "list-options";
  // With a fixed page size, resizing doesn't rebuild the menu.
  dropdown.addEventListener("wa-show", () => {
    dropdown.querySelector("ha-dropdown-item").textContent = automatic();
  });
  return dropdown;
}

export function pageSize(p) {
  if (p.view === "list") {
    p.listSize ??= savedListSize(p);
    if (p.listSize === "all") return Number.MAX_SAFE_INTEGER;
    return p.listSize === "auto" ? autoSize(p) : Number(p.listSize);
  }
  return p.clientWidth < 650 ? 4 : p.clientWidth < 950 ? 6 : 8;
}

const descending = (order, reversed) => ["Note", "Quantité"].includes(order) !== Boolean(reversed);

function sortWines(p, items) {
  const { order, reversed } = p.filters;
  if (!order) return;
  const direction = descending(order, reversed) ? -1 : 1;
  const shelves = order === "Clayette" && new Map(p.shelfOrder.map((id, i) => [id, i]));
  const currentYear = year();
  const value = {
    Nom: title,
    Millésime: (w) => w.vintage,
    Clayette: (w) => shelves.get(p.locations(w.stock)[0]),
    Maturité: (w) => w.start || w.end ? maturity(w, currentYear) : null,
    Note: (w) => w.rating,
    Quantité: quantity,
    "Fin de garde": (w) => w.end,
  }[order];
  // Compute one key per wine. Missing dates and ratings stay last in either direction.
  const keys = new Map(items.map(([id, w]) => [id, value(w)]));
  items.sort(([a], [b]) => {
    const x = keys.get(a), y = keys.get(b);
    if (x == null || y == null) return Number(x == null) - Number(y == null);
    return direction * (order === "Nom" ? x.localeCompare(y, "fr") : x - y);
  });
}

function listHeader(p) {
  const row = el("div", { className: "legend", role: "group", ariaLabel: "Tri des vins" });
  for (const order of columns) {
    const active = p.filters.order === order;
    const down = descending(order, active && p.filters.reversed);
    const label = "Trier par " + order.toLowerCase();
    const sort = el("button", {
      title: label, ariaPressed: String(active),
      ariaDescription: active ? (down ? "Tri décroissant" : "Tri croissant") : label,
      onclick: () => {
        const stuck = row.getBoundingClientRect().top > row.parentElement.getBoundingClientRect().top + 2;
        p.filters.reversed = active && !p.filters.reversed;
        p.filters.order = order;
        p.index = 0;
        p.renderPage();
        if (stuck) p.results.scrollIntoView({ block: "start", behavior: "instant" });
        p.results.querySelector('[data-sort="' + order + '"]').focus({ preventScroll: true });
      },
    }, el("span", {}, order), icon(down ? "arrow-down" : "arrow-up"));
    sort.dataset.sort = order;
    row.append(sort);
  }
  return row;
}

function showWines(p, visible, wineCount, bottleCount) {
  const box = p.results.querySelector("." + p.view) || el("div", { className: p.view });
  if (p.view === "list") {
    if (!box.parentNode) box.append(listHeader(p));
    box.querySelector('[data-sort="Nom"] span').textContent = wineCount + (wineCount === 1 ? " vin" : " vins");
    box.querySelector('[data-sort="Quantité"] span').textContent = bottles(bottleCount);
  }
  // Stock and sort changes create a fresh section. Resizing and searching
  // keep the same order, so leave matching cards and their labels mounted.
  for (const row of box.querySelectorAll(".wine"))
    if (!visible.has(row.dataset.id)) row.remove();
  let next = box.querySelector(".wine");
  for (const pair of visible) {
    if (next?.dataset.id === pair[0]) next = next.nextElementSibling;
    else box.insertBefore(card(p, pair), next);
  }
  if (!box.parentNode) p.results.replaceChildren(box);
}

export function results(p) {
  const f = p.filters;
  const matchesSearch = searchWines(p.data.wines, p.search, f);
  // The maturity shortcuts narrow the results, but keep the other totals visible.
  const counts = maturityCounts(matchesSearch);
  p.main.querySelectorAll(".totals strong").forEach((counter, i) => {
    counter.textContent = String(counts[i]);
  });
  const period = periods.indexOf(f.period || periods[0]);
  const items = period ? matchesSearch.filter(([, w]) => maturity(w) === period) : matchesSearch;
  sortWines(p, items);
  const limit = pageSize(p);
  const options = p.main.querySelector(".list-options");
  if (p.view !== "list") options?.remove();
  else if (!options || limit !== p.limit || options.dataset.size !== p.listSize) {
    options?.remove();
    const dropdown = listSizeMenu(p);
    dropdown.dataset.size = p.listSize;
    p.main.querySelector(".views").before(dropdown);
  }
  // Keep the first wine of the previous page in view when changing page size.
  if (p.view === "list" && p.index && p.limit !== limit)
    p.index = Math.floor((p.index * p.limit) / limit);
  p.limit = limit;
  const pages = Math.ceil(items.length / limit);
  p.index = Math.min(p.index, Math.max(0, pages - 1));
  if (!items.length)
    return p.results.replaceChildren(
      el(
        "ha-card",
        { className: "empty" },
        icon("magnify"),
        el("h2", {}, "Aucun résultat"),
        button("Effacer les filtres", () => p.reset()),
      ),
    );
  showWines(p, new Map(items.slice(limit * p.index, limit * (p.index + 1))), items.length, counts[period]);
  p.results.querySelector(".pagination")?.remove();
  const footer = el("div", { className: "pagination" });
  if (p.view === "grid")
    footer.append(el("span", {}, bottles(counts[period]) + " · " + items.length + " référence" + (items.length === 1 ? "" : "s")));
  if (pages > 1) {
    const go = (page) => {
      p.index = page;
      results(p);
      p.main.scrollIntoView({ block: "start", behavior: "instant" });
    };
    footer.append(...pageButtons(p.index, pages, go));
  }
  if (footer.childNodes.length) p.results.append(footer);
}

export function capacity(p) {
  const racks = Object.values(p.data.racks);
  const places =
    racks.length && racks.every((r) => r.capacity) ? racks.reduce((s, r) => s + r.capacity, 0) : Infinity;
  return Math.min(places, p.config.options.capacity || Infinity);
}

export function openCave(p, filters = {}) {
  p.search = "";
  p.index = 0;
  p.filters = filters;
  if (p.view === "racks") p.view = "grid";
  p.navigate("");
}

export function inventory(p) {
  const { total: count, availableColors } = p.stock;
  const plan = p.view === "racks";
  if (!plan) {
    const totals = el("div", { className: "totals" });
    for (const [i, text] of periods.slice(0, 4).entries()) {
      const active = (p.filters.period || periods[0]) === text;
      const choose = () => {
        p.filters.period = !i || active ? "" : text;
        p.index = 0;
        p.renderPage();
      };
      totals.append(
        el(
          "ha-card",
          { className: active ? "selected" : "" },
          el(
            "button",
            { onclick: choose, ariaPressed: String(active) },
            icon(maturityIcons[i]),
            el("span", {}, el("strong", {}, "0"), text),
          ),
        ),
      );
    }
    p.main.append(totals);
  }
  p.measures = el("div", { className: "measures" });
  const bar = el("div", { className: "toolbar" });
  if (plan) {
    const free = Math.max(0, capacity(p) - count);
    bar.append(
      el(
        "div",
        { className: "occupation" },
        el("strong", {}, bottles(count)),
        Number.isFinite(free) ? el("small", {}, free === 1 ? "1 place libre" : free + " places libres") : "",
      ),
    );
    if (count) bar.append(iconButton("Localiser", "magnify", () => p.findWine()));
  } else if (count) {
    const types = el("ha-chip-set", { className: "types", ariaLabel: "Type de vin" });
    for (const type of ["", ...colors.filter((c) => availableColors.has(c))]) {
      const choose = () => {
        p.filters.color = type;
        p.index = 0;
      };
      types.append(chip(p, type || "Tous", (p.filters.color || "") === type, choose, type && dot(type)));
    }
    const input = el("ha-input-search", {
      appearance: "outlined",
      type: "search",
      placeholder: "Rechercher…",
      accessibleLabel: "Rechercher un vin",
      value: p.search,
    });
    input.oninput = () => {
      p.search = input.value;
      p.index = 0;
      results(p);
    };
    input.addEventListener("wa-clear", () => {
      p.search = "";
      p.index = 0;
      results(p);
    });
    const filters = iconButton("Filtrer et trier", "tune", () => p.filterDialog());
    if (Object.values(p.filters).some(Boolean)) filters.className = "selected";
    bar.append(types, input, filters);
  }
  const picker = el("ha-control-select", {
    className: "views",
    label: "Affichage",
    hideOptionLabel: true,
    value: p.view,
    options: Object.entries(p.views).map(([value, [label, glyph]]) => ({ value, label, icon: icon(glyph) })),
  });
  picker.addEventListener("value-changed", (event) => {
    p.view = event.detail.value;
    p.index = 0;
    if (plan || p.view === "racks") p.renderPage();
    else if (count) results(p);
  });
  bar.append(picker);
  p.main.append(p.measures, bar);
  p.updateMeasures();
  if (plan) return rackPlan(p);
  if (!count) {
    const empty = el(
      "ha-card",
      { className: "empty" },
      icon("bottle-wine-outline"),
      el("h2", {}, "Votre cave est vide"),
    );
    if (p.admin)
      empty.append(
        el("p", {}, "Ajoutez votre première bouteille ou préparez vos clayettes."),
        button("Ajouter un vin", () => p.addWine(), "accent", "plus"),
      );
    p.main.append(empty);
    return;
  }
  for (const key of ["incomplete", "color", "period", "order"]) {
    if (!p.filters[key]) continue;
    const filter = button(
      key === "incomplete" ? fields.incomplete : p.filters[key],
      () => {
        delete p.filters[key];
        if (key === "order") delete p.filters.reversed;
        p.index = 0;
        p.renderPage();
      },
      "plain",
      "close",
    );
    if (key === "order" && columns.includes(p.filters.order)) {
      filter.className = ["Nom", "Quantité"].includes(p.filters.order) ? "column-order" : "desktop-order";
    }
    p.main.append(filter);
  }
  p.results = el("section", { ariaLive: "polite" });
  p.main.append(p.results);
  results(p);
}

export const shelfName = (name) => /^\d+$/.test(name) ? "Clayette " + name : name;
export function rackName({ name, cabinet }, compact = false) {
  const shelf = shelfName(name);
  return join(cabinet, compact ? shelf.replace(/^Clayette /i, "") : shelf);
}

// Keep the drag local to this snapshot. Ignore external drops and stale plans.
function enableRackDrag(p, cabinet) {
  let source;
  const clear = () => {
    source = undefined;
    cabinet.querySelector(".drop-target")?.classList.remove("drop-target");
  };
  cabinet.ondragstart = (event) => {
    const cork = event.target.closest("[data-wine]");
    if (!cork) return;
    source = cork;
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("application/x-wine-manager", "bottle");
  };
  cabinet.ondragend = clear;
  cabinet.ondragover = (event) => {
    const row = event.target.closest(".shelf");
    if (!source || !row || row.contains(source)) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    row.classList.add("drop-target");
  };
  cabinet.ondragleave = (event) => {
    const row = event.target.closest(".shelf");
    if (row && !row.contains(event.relatedTarget)) row.classList.remove("drop-target");
  };
  cabinet.ondrop = (event) => {
    const row = event.target.closest(".shelf");
    if (!source || !row || row.contains(source)) return;
    event.preventDefault();
    const from = source.closest(".shelf");
    const id = source.dataset.wine;
    const rack = from.dataset.rack;
    const destination = row.dataset.rack;
    clear();
    if (from.hasAttribute("data-grouped")) p.moveWine(id, rack, destination);
    else p.save({ action: "move", id, rack, destination, quantity: 1 }, p.data.revision);
  };
}

function rackPlan(p) {
  const { racks, cabinets } = p.data;
  const organize = button("Organiser", () => p.organize(), "plain", "sort-variant");
  if (!Object.keys(racks).length && cabinets.length === 1 && cabinets[0].name === "Rack 1") {
    const empty = el("ha-card", { className: "empty" }, icon("layers-outline"), el("h2", {}, "Aucune clayette"));
    if (p.admin) empty.append(button("Ajouter une clayette", () => p.rackDialog(), "accent", "plus"), organize);
    p.main.append(empty);
    return;
  }
  const plan = el("div", { className: "cabinets" });
  if (p.admin) {
    enableRackDrag(p, plan);
    p.main.append(el("div", { className: "line plan-actions" }, organize,
      button("Ajouter une clayette", () => p.rackDialog(), "plain", "plus")));
  }
  const detail = el("ha-card", { className: "where" });
  const select = (id, rack) => {
    p.selection = [id, rack];
    rackDetail(p, plan, detail);
  };
  for (const group of cabinets) plan.append(cabinetView(p, group, select));
  p.main.append(el("div", { className: "plan" }, plan, detail));
  rackDetail(p, plan, detail);
}

function cabinetView(p, group, select) {
  const { wines, racks, cabinets } = p.data;
  const cabinet = el("section", { className: "cabinet", ariaLabel: group.name });
  if (cabinets.length > 1 || group.name !== "Rack 1") {
    const count = group.shelves.reduce((n, k) => n + (p.stock.byRack[k]?.count || 0), 0);
    cabinet.append(el("div", { className: "line cabinet-title" }, el("strong", {}, group.name), bottles(count)));
  }
  if (!group.shelves.length) cabinet.append(el("div", { className: "rack-legend" }, "Aucune clayette"));
  let hasGroups = false;
  let hasUnknown = false;
  for (const rack of group.shelves) {
    const r = racks[rack];
    const { count: n, ids } = p.stock.byRack[rack] || { count: 0, ids: [] };
    const row = el("div", { className: "shelf" });
    row.dataset.rack = rack;
    const name = rackName(r);
    const number = el(p.admin ? "button" : "span", { className: "shelf-title", title: name }, shelfName(r.name));
    if (p.admin) {
      number.ariaLabel = "Modifier " + name;
      number.onclick = () => p.rackDialog(rack);
    }
    const cells = el("div", { className: "cells" });
    const grouped = n > 24;
    row.toggleAttribute("data-grouped", grouped);
    hasGroups ||= grouped;
    for (const key of ids) {
      const w = wines[key];
      const amount = w.stock[rack];
      hasUnknown ||= !grouped && !w.vintage;
      const text = join(
        wineName(w), w.vintage || "Millésime non renseigné", volume(w), w.color,
        !w.wine && w.area, name, grouped && bottles(amount),
      );
      for (let i = 0; i < (grouped ? 1 : amount); i++) {
        const cork = el(
          "button",
          {
            className: "cork",
            draggable: p.admin,
            title: text,
            ariaLabel: text,
            onclick: () => select(key, rack),
          },
          grouped ? "×" + amount : String(w.vintage || "—"),
        );
        cork.dataset.wine = key;
        cork.style.setProperty("--tint", tint[colors.indexOf(w.color)]);
        cells.append(cork);
      }
    }
    const free = r.capacity == null ? 1 : r.capacity - n;
    const compact = free > 24 || grouped;
    for (let i = 0; i < (compact ? Math.min(free, 1) : free); i++) {
      const slot = el(
        "button",
        {
          className: "cork slot",
          ariaLabel: "Ajouter sur " + name,
          disabled: !p.admin,
          onclick: () => p.addWine(false, rack),
        },
        compact ? "+" + free : p.admin ? "+" : "",
      );
      if (p.admin || r.capacity) cells.append(slot);
    }
    const stock = r.capacity ? n + " / " + bottles(r.capacity) : bottles(n);
    row.append(el("div", { className: "line" }, number, el("span", {}, stock)), cells);
    cabinet.append(row);
  }
  const legend = join(hasUnknown && "— Millésime non renseigné", hasGroups && "× Quantité du même vin");
  if (legend) {
    const note = el("div", { className: "rack-legend" }, legend);
    if (cabinets.length > 1) cabinet.append(note);
    else cabinet.querySelector(".shelf").before(note);
  }
  return cabinet;
}

function rackDetail(p, cabinet, detail) {
  const { wines, racks } = p.data;
  const [id, here] = p.selection;
  const w = wines[id];
  // Keep the focused cork and the scroll position, even on very long plans.
  cabinet.querySelector(".active")?.classList.remove("active");
  for (const cork of cabinet.querySelectorAll(".current,.other")) cork.classList.remove("current", "other");
  detail.replaceChildren();
  if (w?.stock[here]) {
    const active = cabinet.querySelector(`[data-rack="${here}"]`);
    active.classList.add("active");
    for (const cork of cabinet.querySelectorAll(`[data-wine="${id}"]`))
      cork.classList.add(active.contains(cork) ? "current" : "other");
    detail.append(
      el(
        "div",
        { className: "rack-name" },
        icon("layers-outline"),
        el("strong", {}, rackName(racks[here])),
        el("span", {}, bottles(w.stock[here])),
        iconButton("Fermer le résumé", "close", () => {
          p.selection = [];
          rackDetail(p, cabinet, detail);
        }),
      ),
      el(
        "button", { className: "identity", title: "Voir la fiche", onclick: () => p.details(id) },
        label(w), identity(w), icon("chevron-right"),
      ),
      el("div", { className: "line meta" }, badge(w), rating(w)),
    );
    for (const rack of p.locations(w.stock)) {
      if (rack !== here)
        detail.append(
          button(
            el("span", {}, bottles(w.stock[rack]) + " sur " + rackName(racks[rack])),
            () => p.locate(id, rack),
            "filled",
            "layers-outline",
          ),
        );
    }
    if (p.admin) {
      const actions = el("div", { className: "line" });
      if (Object.keys(racks).length > 1)
        actions.append(button("Déplacer", () => p.moveWine(id, here), "outlined", "swap-vertical"));
      actions.append(button("Ouvrir ici", () => p.quick(id, "drink", here), "accent"));
      detail.append(actions);
    }
    detail.scrollTop = 0;
  } else {
    detail.append(
      icon("layers-outline"),
      el("strong", {}, "Plan de la cave"),
      el(
        "span",
        {},
        p.admin && Object.keys(racks).length > 1
          ? "Sélectionnez une bouteille pour la déplacer ou faites-la glisser vers une autre clayette."
          : "Sélectionnez une bouteille pour retrouver sa fiche.",
      ),
    );
  }
}

function identity(w) {
  return el(
    "span",
    { className: "details" },
    el("small", {}, dot(w.color), join(w.color, w.vintage || "Sans millésime", volume(w))),
    el("b", {}, w.producer || w.wine),
    w.producer && w.wine ? el("span", {}, w.wine) : "",
    w.area || w.classification ? el("span", {}, join(w.area, w.classification)) : "",
    w.region || w.country ? el("small", {}, join(w.region, countryName(w.country))) : "",
    w.grapes ? el("small", { className: "grapes" }, icon("fruit-grapes-outline"), w.grapes) : "",
  );
}

export function tasteProfile(w) {
  const values = Object.entries(taste).filter(([key]) => w[key] != null);
  if (!values.length && !w.aromas) return "";
  const ai = el("span", { className: "ai" }, icon("creation"), "IA");
  const section = el("section", { className: "taste" }, el("strong", {}, "Profil gustatif ", ai));
  for (const [key, name] of values) {
    section.append(
      el(
        "div",
        {},
        name,
        el("progress", { ariaLabel: name, max: 100, value: w[key] }),
        el("span", {}, w[key] + "/100"),
      ),
    );
  }
  if (w.aromas) section.append(el("div", { className: "aromas" }, el("b", {}, "Arômes"), w.aromas));
  return section;
}

function setupResize(panel, drawer, handle) {
  let max;
  const resize = (width) => {
    const value = Math.max(360, Math.min(Math.round(width), max));
    // Keep layout work inside the drawer while the pointer moves.
    drawer.style.setProperty("--drawer-width", value + "px");
    handle.ariaValueNow = String(value);
    return value;
  };
  const fit = () => {
    // Alert Manager leaves room for the page on wide screens.
    const available = window.innerWidth > 1000 ? panel.clientWidth - 384 : window.innerWidth - 64;
    max = Math.max(360, Math.min(800, available));
    handle.ariaValueMax = String(max);
    resize(panel.drawerWidth ?? 560);
  };
  handle.ariaValueMin = "360";
  handle.onpointerdown = (event) => {
    if (!event.isPrimary || event.button !== 0) return;
    event.preventDefault();
    handle.setPointerCapture(event.pointerId);
    handle.classList.add("is-resizing");
    const start = drawer.getBoundingClientRect().width + event.clientX;
    handle.onpointermove = (move) => {
      if (move.pointerId === event.pointerId) panel.drawerWidth = resize(start - move.clientX);
    };
  };
  handle.onlostpointercapture = () => {
    handle.classList.remove("is-resizing");
    handle.onpointermove = null;
  };
  handle.onkeydown = (event) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    panel.drawerWidth = resize(drawer.offsetWidth + (event.key === "ArrowLeft" ? 16 : -16));
  };
  handle.ondblclick = () => {
    panel.drawerWidth = 560;
    fit();
  };
  fit();
  const observer = new ResizeObserver(fit);
  observer.observe(panel);
  return observer;
}

function showDrawer(p, id, card) {
  const opener = p.shadowRoot.activeElement;
  const title = "Fiche du vin";
  let host, resize;
  const close = () => {
    if (p.drawer?.card !== card) return;
    p.drawer = undefined;
    resize?.disconnect();
    host.remove();
    opener?.focus({ preventScroll: true });
  };
  const place = () => {
    resize?.disconnect();
    host?.remove();
    card.querySelector(".resize")?.remove();
    if (p.narrow) {
      host = el("ha-bottom-sheet", { accessibleLabel: title, flexContent: true, open: true }, card);
      host.addEventListener("closed", (event) => {
        if (event.target === host) close();
      });
      p.shadowRoot.append(host);
    } else {
      // Focusing the first link can scroll a long label out of view in WebKit.
      host = el("dialog", { className: "drawer-frame", ariaLabel: title, autofocus: true }, card);
      host.oncancel = close;
      host.onclick = (event) => {
        if (event.target === host) close();
      };
      p.shadowRoot.append(host);
      host.showModal();
      const handle = el("div", {
        className: "resize", role: "separator", ariaLabel: "Largeur de la fiche", ariaOrientation: "vertical", tabIndex: 0,
      });
      card.prepend(handle);
      resize = setupResize(p, host, handle);
    }
  };
  p.drawer = { id, card, place, close };
  place();
}

function detailHeader(p, id, close) {
  const header = label(p.data.wines[id], true);
  const back = p.page.render === inventory ? "Retour à la cave" : "Retour aux résultats";
  header.prepend(iconButton(back, "arrow-left", close));
  if (p.admin) {
    header.append(iconButton("Modifier le vin", "pencil-outline", () => {
      close();
      p.editor(id);
    }));
  }
  return header;
}

function wineInfo(p, w) {
  const info = el("section", { className: "wine-info" });
  if (w.grapes) info.append(el("span", { className: "grapes" }, icon("fruit-grapes-outline"), w.grapes));
  if (p.filters.incomplete && p.page.render === inventory && p.view !== "racks") {
    const missing = missingFields(w);
    if (missing.length)
      info.append(el("small", { className: "missing" }, [fields.incomplete, ...missing].join(" · ")));
  }
  return info.childElementCount ? info : "";
}

function wineStock(p, id, count, close) {
  const w = p.data.wines[id];
  const stock = el("div", { className: "line" }, el("strong", {}, bottles(count) + " en cave"));
  if (p.admin)
    stock.append(
      button(
        "Ajouter",
        () => {
          close();
          p.movement(id, "add");
        },
        "plain",
        "plus",
      ),
    );
  const places = el("div", { className: "places" });
  for (const rack of p.locations(w.stock)) {
    places.append(
      button(
        el("span", {}, rackName(p.data.racks[rack]) + " × " + w.stock[rack]),
        () => {
          close();
          p.locate(id, rack);
        },
        "filled",
        "layers-outline",
      ),
    );
  }
  const holding = el("section", { className: "stock" }, stock);
  if (w.price != null) {
    places.append(el("span", { className: "value" }, "Valeur en cave", el("strong", {}, euro.format(w.price * count))));
  }
  if (places.childElementCount) holding.append(places);
  if (w.purchase_date)
    holding.append(
      el(
        "div",
        { className: "line" },
        "Date d’achat",
        el("strong", {}, w.purchase_date.split("-").reverse().join("/")),
      ),
    );
  return holding;
}

function drinkingWindow(w) {
  const range = el("section", { className: "aging" }, el("div", { className: "line" }, el("strong", {}, "Garde estimée"), badge(w)));
  if (w.start && w.end) {
    const first = Math.min(w.vintage || w.start - 1, w.start - 1, year());
    const last = Math.max(w.end + 1, year());
    const pct = (y) => (100 * (y - first)) / (last - first) + "%";
    const fraction = (w.end - w.start) / (last - first);
    const band = el("span");
    band.style.left = pct(w.start);
    band.style.width = 100 * fraction + "%";
    const now = el("i");
    now.dataset.year = year();
    now.style.left = pct(year());
    const scale = el("div", { className: "scale" }, band, now);
    // Keep both years readable when the drinking window is very short.
    if (fraction < 0.2) {
      range.append(scale, el("span", { className: "dates" }, w.start === w.end ? w.start : w.start + " – " + w.end));
    } else {
      band.append(el("time", {}, w.start), el("time", {}, w.end));
      range.append(scale);
    }
  } else if (w.start || w.end) {
    const dates = w.start ? "À partir de " + w.start : "Jusqu’en " + w.end;
    range.append(el("span", { className: "dates" }, dates));
  }
  return range;
}

function wineService(w) {
  const serving = el(
    "section",
    { className: "serving" },
    el("div", { className: "line" },
      el("strong", {}, "Service et accords"),
      w.service ? el("span", {}, icon("thermometer"), w.service) : "",
    ),
    w.decant ? el("span", {}, icon("timer-outline"), w.decant) : "",
    w.pairing ? el("span", {}, icon("silverware-fork-knife"), w.pairing) : "",
  );
  const affinities = Object.entries(scores).filter(([key]) => w[key] != null);
  if (affinities.length) {
    const grid = el("div", { className: "meal-scores" });
    for (const [key, name] of affinities) {
      grid.append(el("div", { className: "line" }, name, el("b", {}, w[key] + " %")));
    }
    serving.append(grid);
  } else if (!w.service && !w.decant && !w.pairing) {
    serving.append(el("small", {}, "Service non renseigné"));
  }
  return serving;
}

export function detail(p, id, receipt) {
  const w = p.data.wines[id];
  const count = quantity(w);
  const close = () => p.drawer?.close();
  const note = el(
    "section",
    {},
    el("div", { className: "line" },
      el("strong", {}, w.tasting_count
        ? "Moyenne · " + w.tasting_count + (w.tasting_count > 1 ? " dégustations" : " dégustation")
        : "Ma dégustation"),
      rating(w)),
    !w.notes && w.rating == null ? el("small", {}, "Aucune note de dégustation") : "",
  );
  const card = el(
    "ha-card", { className: "drawer" },
    el("div", { className: "scroll" },
      detailHeader(p, id, close), wineInfo(p, w), wineStock(p, id, count, close),
      w.remark ? el("section", {}, el("strong", {}, fields.remark), el("div", {}, w.remark)) : "",
      drinkingWindow(w), tasteProfile(w), wineService(w), note,
    ),
  );
  if (receipt) {
    const where = rackName(p.data.racks[receipt.rack || Object.keys(w.stock)[0]]);
    const text = bottles(receipt.quantity) + (receipt.quantity === 1 ? " ajoutée" : " ajoutées") + " · " + where;
    const undo = button("Annuler", () => p.undo(receipt.revision));
    card.append(
      el("div", { className: "scan-receipt" }, icon("check-circle-outline"), el("span", {}, text), undo),
      el(
        "footer",
        { className: "scan-next" },
        button("Ma cave", close, "outlined"),
        button(
          "Scanner un autre vin",
          () => {
            close();
            p.addWine(true);
          },
          "accent",
          "camera-outline",
        ),
      ),
    );
  } else if (p.admin && count) {
    const actions = el(
      "footer",
      {},
      button(
        "Ouvrir une bouteille",
        () => {
          close();
          p.quick(id, "drink");
        },
        "accent",
        "glass-wine",
      ),
    );
    if (Object.keys(p.data.racks).length > 1) {
      const [selected, rack] = p.selection;
      const here = p.page.render === inventory && p.view === "racks" && selected === id && w.stock[rack];
      actions.prepend(button("Déplacer", () => {
        close();
        p.moveWine(id, here ? rack : undefined);
      }, "plain", "swap-vertical"));
    }
    card.append(actions);
  }
  showDrawer(p, id, card);
  return note;
}
