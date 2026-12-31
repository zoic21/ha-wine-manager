// The journal stays in Home Assistant. Only fetch the active page and its aggregate counts.
import {
  bottles,
  button,
  capacity,
  colors,
  description,
  el,
  icon,
  iconButton,
  winePreview,
  pageButtons,
  label,
  listItem,
  maturity,
  maturityCounts,
  menu,
  norm,
  openCave,
  periods,
  quantity,
  rackName,
  rating as wineRating,
  tint,
  shortTitle,
  scrubWave,
} from "./inventory.js";
import { showDrawer } from "./detail.js";

const euro = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 });
const monthName = new Intl.DateTimeFormat("fr-FR", { month: "long", year: "numeric" });
const shortMonth = new Intl.DateTimeFormat("fr-FR", { month: "short" });
const journalDay = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short", year: "numeric" });
const dayName = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", year: "numeric" });
const signed = (n) => (n > 0 ? "+" : "") + String(n).replace("-", "−");
const date = (key) => new Date(key + "T12:00:00");
const plural = (n, word) => n + " " + word + (n === 1 ? "" : "s");

function periodName(key) {
  if (key === "all") return "Toutes les dates";
  if (key.length === 4) return "Année " + key;
  const text = monthName.format(date(key + "-01"));
  return text[0].toUpperCase() + text.slice(1);
}

function heading(text, control) {
  return el("div", { className: "line report-title" }, el("h2", {}, text), control);
}

function choices(name, options, value, select) {
  const control = el("ha-control-select", {
    label: name,
    value,
    options: options.map(([value, label]) => ({ value, label })),
  });
  control.addEventListener("value-changed", (e) => {
    control.value = e.detail.value;
    select(control.value);
  });
  return control;
}

async function load(p, host, query, draw, retry = () => p.renderPage()) {
  try {
    const data = await p._hass.callWS({ type: "wine_manager/report", ...query });
    // A stock update or a tab change replaces the host while the request is in flight.
    if (host.isConnected && data.revision === p.data.revision) draw(data);
  } catch {
    host.replaceChildren(
      el(
        "ha-alert",
        { alertType: "error" },
        "Chargement impossible. ",
        button("Réessayer", retry),
      ),
    );
  }
}

function wineRow(p, id, caption, badge) {
  const w = p.data.wines[id];
  const row = listItem(shortTitle(w), () => {
    p.drawer?.close();
    p.details(id);
  }, label(w), badge, icon("chevron-right"));
  row.title = description(w);
  row.className = "wine-row";
  row.wrapSupportingText = true;
  row.append(el("span", { slot: "supporting-text" }, caption));
  return row;
}

function commentField({ dialog, form }, notes) {
  form.schema = [{ name: "notes", selector: { text: { multiline: true } } }];
  form.data = { notes: notes || "" };
  dialog.append(form);
  if (!notes) return;
  // Only change the draft. Saving an empty comment keeps the rating and opening.
  const clear = button("Supprimer le commentaire", () => {
    form.data = { notes: "" };
    clear.remove();
  }, "plain", "delete-outline");
  clear.variant = "danger";
  dialog.append(clear);
}

// Only an undated review belongs to the wine itself. Movement zero is a valid index.
export function tastingDialog(p, id, movement, tasting, opened) {
  const { revision, wines } = p.data;
  const legacy = movement === null;
  const title = legacy ? "Modifier l’avis antérieur"
    : opened ? bottles(opened) + (opened === 1 ? " ouverte" : " ouvertes")
    : tasting ? "Modifier la dégustation" : "Dégustation";
  const box = p.dialog(title, opened ? "Plus tard" : "Annuler", true);
  const { dialog } = box;
  dialog.type = "alert";
  dialog.classList.add("tasting-dialog");
  if (opened) {
    const undo = button("Annuler la sortie", () => p.save({ action: "undo" }, revision, dialog));
    undo.slot = "headerActionItems";
    dialog.append(undo);
  }
  const question = legacy ? "Note sur 5 (facultative)" : "Qu’avez-vous pensé de ce vin ?";
  const stars = el("div", { className: "stars", role: "group", ariaLabel: question });
  dialog.append(winePreview(wines[id]), el("h2", {}, question), stars);
  let rating = tasting?.rating;
  let clearRating;
  if (legacy) {
    clearRating = button("Supprimer la note", () => {
      rating = null;
      showRating();
      stars.firstElementChild.focus({ preventScroll: true });
    }, "plain", "delete-outline");
    clearRating.variant = "danger";
    dialog.append(clearRating);
  }
  commentField(box, tasting?.notes);
  const save = p.submit(box, opened ? "Enregistrer la note" : "Enregistrer", ({ notes }) => {
    notes = notes?.trim();
    if (legacy)
      return p.save({ action: "legacy_comment", id, rating: rating ?? null, notes: notes || "" }, revision, dialog);
    if (rating == null) return;
    return p.save({ action: "taste", id, movement, tasting: notes ? { rating, notes } : { rating } }, revision, dialog);
  });
  function showRating() {
    if (legacy) clearRating.hidden = rating == null;
    else save.disabled = rating == null;
    Array.from(stars.children).forEach((item, index) => {
      const glyph = rating >= index + 1 ? "star" : rating > index ? "star-half-full" : "star-outline";
      item.firstChild.icon = "mdi:" + glyph;
      item.classList.toggle("lit", rating > index);
      item.setAttribute("aria-pressed", String(Math.ceil(rating) === index + 1));
    });
    stars.ariaLabel = rating == null ? question : "Note " + rating.toLocaleString("fr-FR") + " sur 5";
  }
  for (let i = 1; i <= 5; i++) {
    const star = iconButton(i + " sur 5", "star-outline", () => {
      rating = rating === i ? i - 0.5 : i;
      showRating();
    });
    star.title = i + " sur 5 · Appuyez à nouveau pour retirer un demi-point";
    stars.append(star);
  }
  showRating();
}

export function wineTastings(p, id, section) {
  const wine = p.data.wines[id];
  const count = wine.tasting_count;
  // When there are dated reviews, wine.rating holds their average.
  const previous = count ? wine.legacy_rating : wine.rating;
  const edit = (movement, tasting) => () => {
    p.drawer.close();
    tastingDialog(p, id, movement, tasting);
  };
  const editPrevious = edit(null, { rating: previous, notes: wine.notes });
  const summary = el("div", { className: "line review-summary" }, wineRating(wine));
  const title = count ? "Moyenne · " + plural(count, "dégustation") : "Ma dégustation";
  section.append(el("div", { className: "line" }, el("strong", {}, title), summary));
  if (!count) {
    if (previous == null && !wine.notes) {
      section.append(el("small", {}, "Aucune note de dégustation"));
      return;
    }
    if (p.admin) summary.append(iconButton("Modifier l’avis antérieur", "pencil-outline", editPrevious));
    if (wine.notes) section.append(el("span", { className: "review-note" }, wine.notes));
    return;
  }
  const review = (caption, notes, onEdit) => {
    const line = el("div", { className: "line" }, el("small", {}, caption));
    if (p.admin) line.append(button("Modifier", onEdit, "plain", "pencil-outline"));
    return el("div", { className: "wine-review" }, line, notes ? el("span", { className: "review-note" }, notes) : "");
  };
  const list = el("div", { className: "wine-tastings" });
  section.append(list);
  if (wine.notes || previous != null) {
    const caption = previous != null
      ? "Note antérieure · " + previous.toLocaleString("fr-FR") + " / 5"
      : "Commentaire antérieur";
    section.append(review(caption, wine.notes, editPrevious));
  }

  const size = 6;
  let page = 0;
  const refresh = () => {
    const rows = el("div");
    list.replaceChildren(rows);
    load(p, rows, { period: "all", tastings_for: id, page, size }, (data) => {
      page = data.page;
      for (const { date: day, movement, tasting } of data.items) {
        const caption = dayName.format(date(day)) + " · " + tasting.rating.toLocaleString("fr-FR") + " / 5";
        rows.append(review(caption, tasting.notes, edit(movement, tasting)));
      }
      const pages = Math.ceil(data.total / size);
      if (pages > 1) rows.append(el("div", { className: "report-pages" }, ...pageButtons(page, pages, (next) => {
        page = next;
        refresh();
      })));
    }, refresh);
  };
  refresh();
  return refresh;
}

// The central stroke of each half-wave represents the number of bottles.
// Both halves use the same scale; an empty period has no colored strokes.
function flowBars(groups, index, max, steps) {
  const bars = el("span", { className: "flow-bars", ariaHidden: "true" });
  for (let i = 0; i < steps; i++) {
    const x = (i + .5) / steps;
    const neighbor = groups[index + (x < .5 ? -1 : 1)];
    const stroke = el("span");
    for (const side of ["in", "out"]) {
      const n = groups[index][side];
      if (!n) continue;
      const edge = Math.min(n, neighbor?.[side] || 0) * .78;
      const height = edge + (n - edge) * Math.sin(Math.PI * x);
      const half = el("i", { className: "flow-" + side });
      half.style.height = Math.max(2, 39 * height / max) + "px";
      stroke.append(half);
    }
    bars.append(stroke);
  }
  return bars;
}

function historyWave(host, caption, period, flow, direction, select) {
  const annual = period === "all";
  const year = period.slice(0, 4);
  const keys = annual ? Object.keys(flow).sort()
    : Array.from({ length: 12 }, (_, i) => year + "-" + String(i + 1).padStart(2, "0"));
  const groups = keys.map((key) => ({ key, in: 0, out: 0, ...flow[key] }));
  const selected = groups.find((g) => g.key === period);
  const totals = { key: period, in: 0, out: 0 };
  for (const group of groups) {
    totals.in += group.in;
    totals.out += group.out;
  }
  const numbers = el("div", { className: "flow-numbers", role: "group", ariaLabel: "Bouteilles sur la période" });
  function metric(label, type, glyph) {
    const value = el("strong");
    numbers.append(el("div", { className: type }, value, el("span", {}, glyph ? icon(glyph) : "", label)));
    return value;
  }
  const incoming = metric("Entrées", "flow-in", "arrow-top-right");
  const outgoing = metric("Sorties", "flow-out", "arrow-bottom-right");
  const balance = metric("Solde", "flow-net");
  const axis = el("div", {
    className: "flow-axis", role: "group",
    ariaLabel: "Entrées en haut et sorties en bas, par " + (annual ? "année" : "mois"),
  });
  axis.dataset.direction = direction;
  axis.classList.toggle("annual", annual);
  let current;
  function preview(group = selected || totals) {
    if (current === group) return;
    current = group;
    caption.textContent = group.key.length === 4 ? group.key : periodName(group.key);
    incoming.textContent = group.in;
    outgoing.textContent = group.out;
    balance.textContent = signed(group.in - group.out);
    groups.forEach((g, i) => axis.children[i].classList.toggle("chosen", g === group));
  }

  const max = Math.max(1, ...groups.map((g) => Math.max(g.in, g.out)));
  const steps = annual ? Math.max(5, 2 * Math.floor(30 / Math.max(1, groups.length)) + 1) : 5;
  groups.forEach((group, i) => {
    const { key } = group;
    const text = annual ? key : shortMonth.format(date(key + "-01"));
    const tick = el("button", {
      ariaLabel: [periodName(key), plural(group.in, "entrée"), plural(group.out, "sortie")].join(", "),
      ariaPressed: String(selected === group),
      onclick: () => select(selected === group ? year : key),
      onkeydown: (event) => {
        if (event.key === "Escape" && selected) select(year);
        if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
        event.preventDefault();
        const next = i + (event.key === "ArrowRight" ? 1 : -1);
        axis.children[next]?.focus();
        if (groups[next]) preview(groups[next]);
      },
      onblur: () => preview(),
    }, flowBars(groups, i, max, steps), el("span", {}, text));
    tick.dataset.period = key;
    axis.append(tick);
  });
  scrubWave(axis, groups, preview, (group) => select(group.key));
  host.replaceChildren(numbers, el("div", { className: "flow-chart" }, axis));
  preview();
}

export function historyPage(p) {
  const query = p.journal;
  const compact = p.clientWidth < 650;
  const size = compact ? 6 : 8;
  const dates = el("div", { className: "journal-dates" });
  const chart = el("div", { className: "journal-flow" });
  const count = el("span", { ariaLive: "polite" });
  const results = el("div");
  const direction = choices(
    "Sens du mouvement",
    [
      ["all", "Tous"],
      ["in", "Entrées"],
      ["out", "Sorties"],
    ],
    query.direction,
    (direction) => filter({ direction }),
  );
  p.main.append(
    el(
      "section",
      { className: "journal" },
      el("ha-card", { className: "report journal-header" }, heading("Mouvements", dates), chart),
      el("div", { className: "line report-filter" }, direction, count),
      results,
    ),
  );

  // Keep the focused control in place and discard any superseded response.
  function filter(changes) {
    Object.assign(query, { page: 0 }, changes);
    const list = el("div");
    // Keep the journal tall enough while the next page is in flight.
    results.style.minHeight = getComputedStyle(results).height;
    results.replaceChildren(list);
    count.textContent = "";
    return load(p, list, { ...query, size }, (data) => draw(list, data)).finally(() => {
      if (list.parentNode === results) results.style.minHeight = "";
    });
  }

  function draw(list, { period, available, year, total, page, items, flow }) {
    query.page = page;
    const years = [...new Set([year, ...available.map((m) => m.slice(0, 4)), period.slice(0, 4)])]
      .filter((y) => y !== "all")
      .sort()
      .reverse();
    const options = ["all", ...years];
    if (period.length === 7 && !available.includes(period)) options.push(period);
    options.push(...available);
    const pick = (period) => filter({ period });
    const caption = el("span");
    const dropdown = menu(options.map((k) => [k, periodName(k)]), period, pick, caption);
    dropdown.firstChild.prepend(icon("calendar-blank-outline", "start"));
    const focused = chart.querySelector("button:focus-visible")?.dataset.period;
    dates.replaceChildren(dropdown);
    if (period.length === 7)
      dates.prepend(iconButton("Revenir à l’année entière", "close", () => pick(period.slice(0, 4))));
    historyWave(chart, caption, period, flow, query.direction, pick);
    if (focused) chart.querySelector('[data-period="' + focused + '"]')?.focus({ preventScroll: true });
    count.textContent = plural(total, "mouvement");
    const actions = { add: "Entrée", drink: "Dégustation", out: "Cadeau", move: "Déplacement" };
    const movements = el("ha-list-nav", { ariaLabel: "Mouvements" });
    for (const item of items) {
      const wine = p.data.wines[item.wine];
      const rack = rackName(p.data.racks[item.rack]);
      const location = item.destination ? rack + " → " + rackName(p.data.racks[item.destination]) : rack;
      const price = item.price == null ? "" : euro.format(item.price) + " € l’unité";
      const day = journalDay.format(date(item.date)).replace(" " + period.slice(0, 4), "");
      const action = actions[item.action];
      const details = [wine.format === 75 && wine.producer && wine.wine, wine.format === 75 && (wine.vintage || "NM"), location, price];
      const brief = [action, day, item.destination && location, price];
      const caption = el("span", { className: "movement-info" },
        el("span", {}, details.filter(Boolean).join(" · ")),
        el("span", {}, brief.filter(Boolean).join(" · ")),
      );
      const columns = el("span", { className: "movement-columns" },
        el("span", {}, action), el("time", { dateTime: item.date }, day),
        item.destination
          ? el("b", {}, "×" + Math.abs(item.delta))
          : el("b", { className: item.delta > 0 ? "gain" : "loss" }, signed(item.delta)),
      );
      const row = wineRow(p, item.wine, caption, columns);
      row.classList.add("movement");
      if (wine.format === 75) row.headline = wine.producer || wine.wine;
      const line = el("div", { className: "journal-row" }, row);
      if (item.action === "drink" && (p.admin || item.tasting)) {
        const text = item.tasting ? item.tasting.rating.toLocaleString("fr-FR") + " / 5" : "Noter";
        const review = p.admin
          ? button(text, () => tastingDialog(p, item.wine, item.movement, item.tasting), "plain",
              item.tasting ? "pencil-outline" : "star-outline")
          : el("span", { className: "rating" }, icon("star"), text);
        if (p.admin && item.tasting) review.title = "Modifier la dégustation";
        if (item.tasting?.notes) {
          row.querySelector("[slot=supporting-text]").append(el("span", { className: "review-note" }, item.tasting.notes));
        }
        line.classList.add("review-row");
        line.append(review);
      }
      movements.append(line);
    }
    if (total) list.append(el("ha-card", { className: "report journal-list" }, movements));
    else list.append(el("p", { className: "no-report" }, "Aucun mouvement sur cette période."));
    const pages = Math.ceil(total / size);
    if (pages > 1) {
      const buttons = pageButtons(page, pages, (page) => filter({ page }));
      list.append(el("div", { className: "report-pages" }, ...buttons));
    }
  }
  return filter({ page: query.page });
}

// Stock reports always use the full snapshot, independently of Ma cave's filters.
const money = (cents) => euro.format(cents / 100) + " €";
const amount = (w) => w.price == null ? null : Math.round(w.price * 100) * quantity(w);
const byDeadline = ([, a], [, b]) => (a.end || Infinity) - (b.end || Infinity);

function totals(wines) {
  let count = 0, priced = 0, cents = 0;
  for (const [, w] of wines) {
    const n = quantity(w);
    count += n;
    if (w.price == null) continue;
    priced += n;
    cents += amount(w);
  }
  return { count, priced, cents };
}

function reportDrawer(p, title, summary, content, action) {
  p.drawer?.close();
  const close = iconButton("Fermer", "close", () => p.drawer.close());
  close.slot = "navigationIcon";
  const header = el("ha-dialog-header", {}, close, el("h2", { slot: "title" }, title));
  header.setAttribute("show-border", "");
  const card = el("ha-card", { className: "drawer report-details" },
    header,
    el("div", { className: "scroll" }, el("small", {}, summary), content));
  if (action) card.append(el("footer", {}, action));
  showDrawer(p, null, card, title);
}

function showWines(p, title, wines, mode = "stock", action) {
  const { count, priced, cents } = totals(wines);
  const summary = [bottles(count), plural(wines.length, "référence")];
  if (priced) summary.push(money(cents));
  if (priced < count) summary.push("Prix connus · " + priced + " / " + count);
  const value = mode === "value";
  const sorted = wines.toSorted(value ? ([, a], [, b]) => (amount(b) ?? -1) - (amount(a) ?? -1) : byDeadline);
  const content = el("div");
  const size = 12;
  function page(index) {
    const list = el("ha-list-nav", { ariaLabel: title });
    for (const [id, w] of sorted.slice(index * size, (index + 1) * size)) {
      const places = p.locations(w.stock).map((key) => rackName(p.data.racks[key])).join(", ");
      const price = w.price == null ? "Prix à préciser" : euro.format(w.price) + " € / btl";
      const end = w.end ? "Fin " + w.end : "À préciser";
      const total = w.price == null ? "—" : money(amount(w));
      const stock = quantity(w) + " btl";
      const primary = value ? total : mode === "dates" ? end : stock;
      const secondary = mode === "stock" ? end : mode === "deadline" ? total : stock;
      const badge = el("span", { className: "report-amount" },
        el("b", {}, primary), el("small", {}, secondary));
      const details = [w.producer && w.wine, w.vintage || "NM", w.format !== 75 && w.format.toLocaleString("fr-FR") + " cl"];
      const caption = el("span", {}, details.filter(Boolean).join(" · "), el("br"), value ? price : places);
      const row = wineRow(p, id, caption, badge);
      row.headline = w.producer || w.wine;
      list.append(row);
    }
    content.replaceChildren(list);
    const pages = Math.ceil(wines.length / size);
    if (pages > 1) content.append(el("div", { className: "report-pages" }, ...pageButtons(index, pages, page)));
    if (content.parentNode) content.parentNode.scrollTop = 0;
  }
  page(0);
  reportDrawer(p, title, summary.join(" · "), content, action);
}

function freePlaces(n) {
  return n === 1 ? "1 place libre" : n + " places libres";
}

function filling(p, max) {
  const list = el("div", { className: "rack-usage" });
  for (const key of p.shelfOrder) {
    const rack = p.data.racks[key], n = p.stock.byRack[key]?.count || 0;
    const free = rack.capacity ? freePlaces(rack.capacity - n) : "Capacité à préciser";
    list.append(el("div", { className: "line" },
      el("div", {}, el("b", {}, rackName(rack)), el("small", {}, free)),
      el("b", {}, rack.capacity ? n + " / " + rack.capacity : bottles(n))));
  }
  const total = p.stock.total;
  const summary = Number.isFinite(max) ? bottles(total) + " sur " + max + " · " + freePlaces(max - total) : bottles(total);
  reportDrawer(p, "Remplissage", summary, list);
}

function overview(p, wines) {
  const { count, priced, cents } = totals(wines);
  const max = capacity(p);
  const metric = (glyph, name, value, note, onclick) =>
    el("button", { className: "metric", onclick, disabled: !onclick },
      el("span", {}, icon(glyph), name), el("strong", {}, value), el("small", {}, note));
  const summary = el("div", { className: "overview" },
    metric("bottle-wine-outline", "En cave", String(count), plural(wines.length, "référence"),
      count ? () => showWines(p, "En cave", wines) : null),
    metric("wallet-outline", "Valeur", priced ? money(cents) : "—",
      priced ? money(cents / priced) + " / btl" : "Prix à préciser",
      count ? () => showWines(p, "Valeur de la cave", wines, "value") : null),
    metric("layers-outline", "Remplissage", Number.isFinite(max) ? Math.round(100 * count / max) + " %" : "—",
      Number.isFinite(max) ? freePlaces(max - count) : "Capacité à préciser",
      p.shelfOrder.length ? () => filling(p, max) : null));
  if (priced < count) summary.append(el("small", { className: "coverage" }, "Prix connus · " + priced + " / " + count));
  return summary;
}

function help(p, title, ...paragraphs) {
  const { form } = p.dialog(title, "Fermer");
  form.replaceWith(...paragraphs.map((text) => el("p", {}, text)));
}

// The stock and maturity axes share the same gestures as the journal.
function interactiveAxis(axis, groups, preview, choose, reset) {
  groups.forEach((g, i) => {
    const tick = axis.children[i];
    tick.onclick = () => choose(g, true);
    tick.onblur = () => preview();
    tick.onkeydown = (event) => {
      if (event.key === "Escape") reset();
      if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      const next = i + (event.key === "ArrowRight" ? 1 : -1);
      axis.children[next]?.focus();
      if (groups[next]) preview(groups[next]);
    };
  });
  scrubWave(axis, groups, preview, choose);
  preview();
}

function svg(tag, attrs, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}

// Stock is the centre line. Each month's central stroke scales with in + out,
// using the same twelve-month maximum even when zoomed to six months.
function stockCurve(series, peak) {
  const chart = svg("svg", { class: "stock-curve", "aria-hidden": true });
  const point = svg("g", { class: "stock-marker" }, svg("circle", { r: 6 }), svg("text", { "text-anchor": "middle" }));
  const wave = svg("g", { class: "stock-wave", "stroke-linecap": "round" });
  let active;
  chart.highlight = (g) => {
    active = g;
    const i = g ? series.indexOf(g) : series.length - 1;
    const target = wave.children[i];
    if (!target) return;
    wave.classList.toggle("inspecting", !!g);
    for (const strokes of wave.children) strokes.classList.toggle("chosen", !!g && strokes === target);
    point.setAttribute("transform", target.getAttribute("transform"));
    point.lastChild.setAttribute("y", -Number(target.dataset.amplitude) - 9);
    point.lastChild.textContent = series[i].stock;
    const x = Number(target.dataset.x);
    const pad = String(series[i].stock).length * 4 + 2;
    point.lastChild.setAttribute("x", Math.min(0, chart.clientWidth - x - pad));
  };
  chart.redraw = () => {
    const width = chart.clientWidth, height = chart.clientHeight;
    if (!width || !height) return;
    const max = Math.max(1, ...series.map((m) => m.stock));
    const min = Math.min(...series.map((m) => m.stock));
    const interval = Math.max(1, (max - min) / 3, max / 20);
    const power = 10 ** Math.floor(Math.log10(interval));
    const step = power * [1, 2, 5, 10].find((n) => n * power >= interval);
    const high = Math.ceil(max / step) * step;
    const low = Math.max(0, high - 4 * step);
    const left = 10 + String(high).length * 7;
    const gap = (width - left) / series.length;
    const radius = width < 500 ? 15 : 19;
    const y = (v) => height - radius - 4 - (height - 2 * radius - 27) * (v - low) / (high - low);
    const centres = series.map((m) => y(m.stock));
    const amplitudes = series.map((m) => radius * (m.in + m.out) / peak);
    const side = Math.max(2, Math.round((gap / 7.6 - 1) / 2));
    const dx = gap / (side * 2 + 1);
    chart.parentElement.style.setProperty("--axis-left", left + "px");
    chart.setAttribute("viewBox", "0 0 " + width + " " + height);
    chart.replaceChildren();
    for (let v = low; v <= high; v += step) {
      const top = y(v);
      chart.append(svg("line", { x1: left, x2: width, y1: top, y2: top }), svg("text", { x: 0, y: top + 4 }, String(v)));
    }
    wave.replaceChildren();
    wave.setAttribute("stroke-width", Math.min(4.5, dx * .54));
    let path = "";
    series.forEach((m, i) => {
      const x = left + gap * (i + .5), cy = centres[i];
      path += i ? ' C' + (x - 2 * gap / 3) + ' ' + centres[i - 1] + ' ' + (x - gap / 3) + ' ' + cy + ' ' + x + ' ' + cy
        : 'M' + x + ' ' + cy;
      const strokes = svg("g", { transform: "translate(" + x + " " + cy + ")", "data-x": x, "data-amplitude": amplitudes[i] });
      wave.append(strokes);
      if (!amplitudes[i]) return;
      for (let j = -side; j <= side; j++) {
        const neighbor = i + Math.sign(j);
        const t = Math.abs(j) / (side * 2 + 1);
        const mid = ((centres[neighbor] ?? cy) - cy) * t * t * (3 - 2 * t);
        const edge = Math.min(amplitudes[i], amplitudes[neighbor] || 0) * .62;
        const size = edge + (amplitudes[i] - edge) * Math.cos(Math.PI * t);
        strokes.append(svg("line", { x1: j * dx, x2: j * dx, y1: mid - size, y2: mid + size }));
      }
    });
    chart.append(wave, svg("path", { d: path }), ...centres.map((cy, i) => svg("circle", { cx: left + gap * (i + .5), cy, r: 3.2 })), point);
    chart.highlight(active);
  };
  return chart;
}

function trend(p, card, { months }) {
  const plot = el("div");
  const range = choices("Période", [["6", "6 mois"], ["12", "1 an"]], String(p.months), (n) => {
    p.months = Number(n);
    p.selectedMonth = null;
    drawTrend(p, plot, months);
  });
  const title = "Évolution du stock";
  const explain = iconButton("Comprendre l’évolution du stock", "information-outline", () => help(p, title,
    "Les points indiquent le stock à la fin de chaque mois. Le dernier point correspond au stock actuel.",
    "La longueur des traits représente le nombre de bouteilles entrées et sorties dans le mois, hors déplacements et annulations.",
    "Touchez un mois ou faites glisser le doigt sur la courbe pour consulter son bilan et son historique."));
  card.replaceChildren(heading(el("span", {}, title, explain), range), plot);
  drawTrend(p, plot, months);
}

function drawTrend(p, plot, months) {
  const series = months.slice(-p.months);
  const first = series[0].month, last = series.at(-1).month;
  const start = shortMonth.format(date(first + "-01"));
  const end = shortMonth.format(date(last + "-01"));
  const from = start[0].toUpperCase() + start.slice(1) + (first.slice(0, 4) === last.slice(0, 4) ? "" : " " + first.slice(0, 4));
  const period = from + " – " + end + " " + last.slice(0, 4);
  const chart = stockCurve(series, Math.max(1, ...months.map((m) => m.in + m.out)));
  const axis = el("div", { className: "stock-months", role: "group", ariaLabel: "Stock mensuel en bouteilles" });
  for (const m of series) {
    const label = shortMonth.format(date(m.month + "-01"));
    axis.append(el("button", {
      ariaLabel: [periodName(m.month), bottles(m.stock), plural(m.in, "entrée"), plural(m.out, "sortie")].join(", "),
    }, el("span", {}, label), el("span", {}, label[0].toUpperCase())));
  }
  let selected = series.find((m) => m.month === p.selectedMonth);
  const caption = el("span");
  const options = [["all", period], ...series.map((m) => [m.month, periodName(m.month)])];
  const dropdown = menu(options, "all", (key) => select(series.find((m) => m.month === key)), caption);
  dropdown.firstChild.appearance = "plain";
  const go = button("Voir l’historique", () => {
    p.journal = { period: selected.month, direction: "all", page: 0 };
    p.navigate("/historique");
  }, "plain", "history");
  const stock = el("span");
  const incoming = el("span", { className: "flow-in" }, icon("arrow-top-right"), "");
  const outgoing = el("span", { className: "flow-out" }, icon("arrow-bottom-right"), "");
  const net = el("b");
  const changes = el("div", { className: "changes" }, incoming, outgoing, net);
  const balance = el("div", { className: "balance", ariaLive: "polite" }, stock, changes);
  const footer = el("div", { className: "trend-footer" }, dropdown, balance, go);
  plot.replaceChildren(el("div", { className: "trend" }, chart, axis), footer);
  chart.redraw();

  const whole = { stock: series.at(-1).stock, in: 0, out: 0 };
  for (const m of series) {
    whole.in += m.in;
    whole.out += m.out;
  }
  let current;
  function preview(month = selected) {
    const m = month || whole;
    if (current === m) return;
    current = m;
    chart.highlight(month);
    caption.textContent = month ? periodName(m.month) : period;
    stock.textContent = (m.stock + m.out - m.in) + " → " + bottles(m.stock);
    stock.classList.toggle("wide", stock.textContent.length > 21 || caption.textContent.length > 19);
    incoming.lastChild.textContent = plural(m.in, "entrée");
    outgoing.lastChild.textContent = plural(m.out, "sortie");
    net.textContent = signed(m.in - m.out);
    net.className = m.in >= m.out ? "gain" : "loss";
    series.forEach((g, i) => axis.children[i].classList.toggle("chosen", g === month));
  }
  function select(month, toggle) {
    selected = toggle && month === selected ? undefined : month;
    p.selectedMonth = selected?.month;
    go.hidden = !selected;
    series.forEach((m, i) => axis.children[i].ariaPressed = String(m === selected));
    preview();
  }
  select(selected);
  interactiveAxis(axis, series, preview, select, () => select());
}

function maturityCard(p, wines) {
  const title = el("span");
  const info = el("button", {
    className: "projection-info",
    onclick: () => help(p, "Maturité à stock constant",
      "La projection conserve les bouteilles présentes aujourd’hui, sans nouvelle entrée ni sortie.",
      "Priorité inclut les vins dont la fin de garde estimée est atteinte ou dépassée. La ligne Fin de garde ne compte que l’année sélectionnée.",
      "Les vins sans dates sont comptés à part. Les fenêtres de dégustation restent indicatives."),
  }, "À stock constant", icon("information-outline"));
  const counters = el("div", { className: "maturity-counts" });
  const axis = el("div", { className: "projection", role: "group", ariaLabel: "Maturité à stock constant" });
  const deadlines = el("div", { className: "deadlines" });
  const card = el("ha-card", { className: "report maturity-card" }, heading(title, info), counters, axis, deadlines);
  const years = Array.from({ length: 7 }, (_, index) => {
    const year = p.year + index;
    const counts = maturityCounts(wines, year);
    const ends = wines.filter(([, w]) => w.end === year);
    const bars = el("span", { className: "stack", ariaHidden: "true" });
    const details = [year];
    for (let i = 1; i < counts.length; i++) {
      if (!counts[i]) continue;
      details.push(periods[i] + " " + counts[i]);
      const segment = el("i", { className: "stage" + i });
      segment.style.flexGrow = counts[i];
      bars.append(segment);
    }
    axis.append(el("button", { ariaLabel: details.join(", ") }, bars, String(year)));
    return { year, counts, ends, count: totals(ends).count };
  });
  let selected = years.find((g) => g.year === p.projectionYear) || years[0];
  let current;
  const showAll = () => showWines(p, "Fins de garde estimées", wines, "dates",
    button("Tout voir dans Ma cave", () => openCave(p, { order: "Fin de garde" })));
  for (let i = 1; i < periods.length; i++) {
    if (i === 4 && !selected.counts[i]) continue;
    const open = () => {
      const { year } = selected;
      const items = wines.filter(([, w]) => maturity(w, year) === i);
      const action = year === p.year ? button("Voir dans Ma cave", () => openCave(p, { period: periods[i] })) : null;
      showWines(p, periods[i] + " en " + year, items, "stock", action);
    };
    counters.append(el("button", { className: "maturity stage" + i, onclick: open },
      el("strong"), el("span", {}, el("i"), periods[i])));
  }
  const link = el("button", { onclick: () => {
    if (!selected.count) return showAll();
    showWines(p, "Fin de garde en " + selected.year, selected.ends, "deadline",
      button("Toutes les fins de garde", showAll, "plain", "calendar-outline"));
  } }, el("span"), el("span", {}, el("b"), icon("chevron-right")));
  deadlines.append(link);
  const missing = wines.filter(([, w]) => !w.end);
  if (missing.length) deadlines.append(el("button", {
    onclick: () => showWines(p, "Fin de garde à préciser", missing),
  }, "À préciser", el("span", {}, bottles(totals(missing).count), icon("chevron-right"))));
  function preview(group = selected) {
    if (group === current) return;
    current = group;
    title.textContent = "Maturité " + group.year;
    years.forEach((g, i) => axis.children[i].classList.toggle("chosen", group === g));
    Array.from(counters.children).forEach((item, index) => {
      const n = group.counts[index + 1];
      item.firstChild.textContent = n;
      item.ariaLabel = (index ? periods[index + 1] : "À ouvrir en priorité") + " · " + bottles(n) + " en " + group.year;
      item.disabled = !n;
    });
    link.firstChild.textContent = "Fin de garde en " + group.year;
    link.lastChild.firstChild.textContent = group.count ? bottles(group.count) : "0 · Tout voir";
    link.disabled = !wines.length;
  }
  function select(group) {
    selected = group;
    p.projectionYear = group === years[0] ? null : group.year;
    years.forEach((g, i) => axis.children[i].ariaPressed = String(g === group));
    preview();
  }
  select(selected);
  interactiveAxis(axis, years, preview, select, () => select(years[0]));
  return card;
}

const dimensions = [["color", "Par type"], ["region", "Par région"], ["vintage", "Par millésime"]];
const palette = ["#427cb4", "#54a592", "#dda83a", "#a96087", "#9f8bc1", "#d6855a", "#627890", "#82a553"];

function distribution(p, wines) {
  const card = el("ha-card", { className: "report groups" });
  const picker = el("div");
  function pick(key) {
    p.groupBy = key;
    picker.replaceChildren(menu(dimensions, key, pick));
    draw();
  }
  const mode = choices("Unité de la répartition", [["count", "Bouteilles"], ["value", "Valeur"]],
    p.byValue ? "value" : "count", (unit) => {
      p.byValue = unit === "value";
      draw();
    });
  const body = el("div");
  card.append(heading("Répartition", picker), mode, body);
  function draw() {
    // Build off-screen so the scroller never sees an empty chart.
    const top = body.querySelector(".breakdown")?.scrollTop || 0;
    body.replaceChildren(chart());
    const legend = body.querySelector(".breakdown");
    if (legend) legend.scrollTop = top;
  }
  function chart() {
    if (!wines.length) return el("p", { className: "no-report" }, "Aucune bouteille en cave.");
    const content = document.createDocumentFragment();
    const byValue = p.byValue;
    const groups = new Map();
    for (const pair of wines) {
      const w = pair[1];
      const name = String(w[p.groupBy] || (p.groupBy === "vintage" ? "Non millésimé" : "À préciser"));
      const key = norm(name);
      const color = p.groupBy === "color" ? tint[colors.indexOf(name)] : palette[groups.size % palette.length];
      const group = groups.get(key) || { name, color, value: 0, items: [] };
      group.items.push(pair);
      group.value += byValue ? amount(w) || 0 : quantity(w);
      groups.set(key, group);
    }
    const { count, priced, cents } = totals(wines);
    const total = byValue ? cents : count;
    if (byValue && priced < count) content.append(el("small", { className: "coverage" }, "Prix connus · " + priced + " / " + count));
    const label = (n) => byValue ? money(n) : String(n);
    const legend = el("div", { className: "breakdown" });
    const ring = svg("svg", { viewBox: "0 0 100 100" });
    const center = el("strong", {}, label(total));
    const unit = el("small", {}, byValue ? "en cave" : total === 1 ? "bouteille" : "bouteilles");
    const donut = el("div", { className: "donut" }, ring, el("div", {}, center, unit));
    if (label(total).length > 6) donut.classList.add("large-value");
    const sorted = [...groups.values()].sort((a, b) => b.value - a.value);
    let offset = 0;
    for (const [i, { name, color, value, items }] of sorted.entries()) {
      const known = !byValue || items.some(([, w]) => w.price != null);
      const share = total && known ? Math.round(value * 100 / total) + " %" : "—";
      const display = known ? label(value) : "—";
      const detail = " · " + (byValue ? display : bottles(value)) + " · " + share;
      const open = () => showWines(p, name, items, byValue ? "value" : "stock");
      const spot = el("i", { className: "dot" });
      spot.style.backgroundColor = color;
      const row = el("button", { onclick: open, ariaLabel: name + detail }, spot, el("span", {}, name),
        el("strong", {}, display), el("small", {}, share), icon("chevron-right"));
      legend.append(row);
      if (!value) continue;
      const id = "distribution-" + i;
      const gap = value === total ? 0 : Math.min(value / 5, total * .006);
      const arc = svg("circle", {
        id, cx: 50, cy: 50, r: 42, pathLength: total, stroke: color,
        "stroke-dasharray": (value - gap) + " " + total, "stroke-dashoffset": -offset - gap / 2,
        tabindex: 0, role: "button", "aria-label": name + detail,
      });
      offset += value;
      ring.append(arc);
      arc.onclick = open;
      arc.onkeydown = (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          open();
        }
      };
      const short = name.length > 72 ? name.slice(0, 71) + "…" : name;
      const tip = el("ha-tooltip", { for: id, trigger: "hover focus", showDelay: 60, hideDelay: 0 }, short + detail);
      donut.append(tip);
      function highlight(active) {
        arc.classList.toggle("highlight", active);
        center.textContent = label(active ? value : total);
        unit.textContent = active ? share : byValue ? "en cave" : total === 1 ? "bouteille" : "bouteilles";
      }
      for (const target of [arc, row]) {
        target.onpointerenter = (event) => { if (event.pointerType === "mouse") highlight(true); };
        target.onpointerleave = target.onblur = () => highlight(false);
        target.onfocus = () => highlight(true);
      }
    }
    if (total) content.append(el("div", { className: "distribution" }, donut, legend));
    else content.append(el("p", { className: "no-report" }, priced ? "Valeur connue de la cave · 0 €" : "Aucun prix renseigné."), legend);
    return content;
  }
  pick(p.groupBy);
  return card;
}

export function statistics(p) {
  const wines = Object.entries(p.data.wines).filter(([, w]) => quantity(w));
  const evolution = el("div");
  const header = el("ha-card", { className: "report evolution" }, overview(p, wines), evolution);
  p.main.append(el("div", { className: "stats" }, header, maturityCard(p, wines), distribution(p, wines)));
  return load(p, evolution, {}, (data) => trend(p, evolution, data));
}
