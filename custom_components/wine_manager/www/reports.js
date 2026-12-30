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
  maturityIcons,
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
  const row = listItem(shortTitle(w), () => p.details(id), label(w), badge, icon("chevron-right"));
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
    results.replaceChildren(list);
    count.textContent = "";
    load(p, list, { ...query, size }, (data) => draw(list, data));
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
  filter({ page: query.page });
}

function overview(p, wines) {
  const total = p.stock.total;
  const max = capacity(p);
  let priced = 0,
    cents = 0;
  for (const [, wine] of wines) {
    if (wine.price == null) continue;
    const n = quantity(wine);
    priced += n;
    cents += n * Math.round(wine.price * 100);
  }
  const metric = (glyph, name, value, note) =>
    el(
      "div",
      { className: "metric" },
      icon(glyph),
      el("div", {}, el("span", {}, name), el("strong", {}, value), el("small", {}, note)),
    );
  const value = metric(
    "wallet-outline",
    "Valeur d’achat",
    priced ? euro.format(cents / 100) + " €" : "—",
    priced ? euro.format(cents / 100 / priced) + " € par bouteille" : "Prix à préciser",
  );
  if (total) value.lastChild.append(el("small", {}, "Prix connus · " + priced + " / " + total));
  return el(
    "ha-card",
    { className: "report overview" },
    metric("bottle-wine-outline", "En cave", bottles(total), plural(wines.length, "référence")),
    value,
    metric(
      "layers-outline",
      "Remplissage",
      Number.isFinite(max) ? Math.round((100 * total) / max) + " %" : "—",
      Number.isFinite(max)
        ? max - total + (max - total === 1 ? " place libre sur " : " places libres sur ") + max
        : "Capacité à préciser",
    ),
  );
}

function trend(p, card, { months }) {
  const plot = el("div");
  const range = choices(
    "Période",
    [
      ["6", "6 mois"],
      ["12", "1 an"],
    ],
    String(p.months),
    (n) => {
      p.months = Number(n);
      p.selectedMonth = null;
      drawTrend(p, plot, months);
    },
  );
  card.replaceChildren(heading("Évolution du stock", range), plot);
  drawTrend(p, plot, months);
}

function drawTrend(p, plot, months) {
  const series = months.slice(-p.months);
  const first = series[0].month,
    last = series.at(-1).month;
  const period = periodName(first).replace(" " + last.slice(0, 4), "") + " – " + periodName(last).toLowerCase();
  const options = [["all", period], ...series.map((m) => [m.month, periodName(m.month)])];
  const accent = getComputedStyle(p).getPropertyValue("--primary-color").trim();
  const chart = el("ha-chart-base", {
    className: "trend",
    height: "186px",
    zoomSlider: false,
    options: {
      animation: false,
      dataZoom: [],
      grid: { left: 4, right: 20, top: 26, bottom: 4, containLabel: true },
      xAxis: {
        type: "category",
        boundaryGap: false,
        axisTick: { show: false },
        axisLine: { show: false },
        axisLabel: { hideOverlap: true, showMinLabel: true, showMaxLabel: true },
        data: series.map((m) => shortMonth.format(date(m.month + "-01"))),
      },
      yAxis: {
        type: "value",
        min: 0,
        minInterval: 1,
        splitNumber: 4,
        max: series.some((m) => m.stock) ? undefined : 1,
      },
    },
  });
  const footer = el("div", { className: "trend-footer" });
  function select(key) {
    const index = series.findIndex((m) => m.month === key);
    p.selectedMonth = index < 0 ? null : key;
    const selected = index < 0 ? series : [series[index]];
    const added = selected.reduce((sum, m) => sum + m.in, 0);
    const removed = selected.reduce((sum, m) => sum + m.out, 0);
    const end = selected.at(-1).stock;
    const start = end - added + removed;
    chart.data = [
      {
        name: "Stock",
        type: "line",
        symbol: "emptyCircle",
        showSymbol: true,
        showAllSymbol: true,
        symbolSize: 9,
        color: accent,
        lineStyle: { color: accent, width: 2.5 },
        areaStyle: { color: accent, opacity: 0.12 },
        data: series.map((m, i) =>
          i === (index < 0 ? series.length - 1 : index)
            ? {
                value: m.stock,
                symbolSize: 12,
                symbol: "circle",
                label: { show: true, position: "top", color: accent, fontWeight: "bold" },
              }
            : m.stock,
        ),
      },
    ];
    const go =
      index < 0
        ? ""
        : button(
            "Voir l’historique",
            () => {
              p.journal = { period: key, direction: "all", page: 0 };
              p.navigate("/historique");
            },
            "plain",
            "history",
          );
    footer.replaceChildren(
      el("div", { className: "line" }, menu(options, p.selectedMonth || "all", select), go),
      el(
        "div",
        { className: "line balance" },
        el("span", {}, String(start) + " → " + bottles(end)),
        el("span", {}, plural(added, "entrée")),
        el("span", {}, plural(removed, "sortie")),
        el("b", { className: added >= removed ? "gain" : "loss" }, signed(added - removed)),
      ),
    );
  }
  chart.addEventListener("chart-click", (e) => {
    const point = series[e.detail.dataIndex];
    if (point) select(point.month);
  });
  plot.replaceChildren(chart, footer);
  select(p.selectedMonth);
}

const dimensions = [
  ["color", "Par type"],
  ["region", "Par région"],
  ["vintage", "Par millésime"],
];
function distribution(p, card, wines) {
  const menuBy = menu(dimensions, p.groupBy, (key) => {
    p.groupBy = key;
    distribution(p, card, wines);
  });
  card.replaceChildren(heading("Répartition", menuBy));
  if (!wines.length) {
    card.append(el("p", { className: "no-report" }, "Aucune bouteille en cave."));
    return;
  }
  const groups = new Map();
  for (const [, wine] of wines) {
    const name = String(wine[p.groupBy] || (p.groupBy === "vintage" ? "Non millésimé" : "À préciser"));
    const key = norm(name);
    const group = groups.get(key) || { name, value: 0 };
    group.value += quantity(wine);
    groups.set(key, group);
  }
  const palette = ["#427cb4", "#54a592", "#dda83a", "#a96087", "#9f8bc1", "#d6855a", "#627890", "#82a553"];
  const legend = el("div", { className: "breakdown" });
  const total = p.stock.total;
  const ring = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  ring.setAttribute("viewBox", "0 0 100 100");
  const donut = el(
    "div",
    { className: "donut" },
    ring,
    el("div", {}, el("strong", {}, String(total)), el("small", {}, total === 1 ? "bouteille" : "bouteilles")),
  );
  // One unit of arc length per bottle. The browser handles hit testing on each arc.
  let offset = 0;
  const sorted = [...groups.values()].sort((a, b) => b.value - a.value);
  for (const [i, { name, value }] of sorted.entries()) {
    const color = p.groupBy === "color" ? tint[colors.indexOf(name)] : palette[i % palette.length];
    const share = Math.round((value * 100) / total) + " %";
    const spot = el("i", { className: "dot" });
    spot.style.backgroundColor = color;
    legend.append(el("div", {}, spot, el("span", {}, name), el("strong", {}, String(value)), el("small", {}, share)));

    const arc = document.createElementNS(ring.namespaceURI, "circle");
    arc.id = "distribution-" + i;
    arc.setAttribute("cx", "50");
    arc.setAttribute("cy", "50");
    arc.setAttribute("r", "42");
    arc.setAttribute("pathLength", total);
    arc.setAttribute("stroke", color);
    arc.setAttribute("stroke-dasharray", value + " " + total);
    arc.setAttribute("stroke-dashoffset", -offset);
    arc.setAttribute("tabindex", "0");
    offset += value;
    ring.append(arc);
    const detail = " · " + bottles(value) + " · " + share;
    arc.setAttribute("aria-label", name + detail);
    const label = name.length > 72 ? name.slice(0, 71) + "…" : name;
    const tip = el("ha-tooltip", { for: arc.id, showDelay: 60, hideDelay: 0 }, label + detail);
    // Touch generates a synthetic mouseout. Let only the tap toggle the tooltip.
    arc.onpointerenter = (event) => {
      tip.trigger = event.pointerType === "touch" ? "focus click" : "hover focus";
    };
    arc.onmousedown = (event) => event.preventDefault();
    donut.append(tip);
  }
  card.append(el("div", { className: "distribution" }, donut, legend));
}

function maturityCard(p, wines) {
  const card = el("ha-card", { className: "report" }, heading("Maturité", el("small", {}, "Bouteilles")));
  const counts = maturityCounts(wines, p.year);
  for (let i = 1; i < periods.length; i++) {
    if (i === 4 && !counts[i]) continue;
    const bar = el("i");
    bar.style.width = (100 * counts[i]) / (p.stock.total || 1) + "%";
    card.append(
      el(
        "button",
        { className: "maturity stage" + i, onclick: () => openCave(p, { period: periods[i] }) },
        icon(maturityIcons[i] || "help-circle-outline"),
        el("span", {}, i === 1 ? "À ouvrir en priorité" : periods[i]),
        el("strong", {}, String(counts[i])),
        el("span", { className: "track" }, bar),
        icon("chevron-right"),
      ),
    );
  }
  return card;
}

function deadlines(p, wines) {
  const card = el(
    "ha-card",
    { className: "report deadlines" },
    heading(
      "Fin de garde estimée",
      button("Tout voir", () => openCave(p, { order: "Fin de garde" })),
    ),
  );
  const soon = wines.toSorted(([, a], [, b]) => (a.end || Infinity) - (b.end || Infinity)).slice(0, 3);
  if (!soon.length) card.append(el("p", { className: "no-report" }, "Aucune bouteille en cave."));
  const deadlines = el("ha-list-nav", { ariaLabel: "Fin de garde estimée" });
  for (const [id, w] of soon)
    deadlines.append(
      wineRow(p, id, bottles(quantity(w)), el("span", { className: "stage" + maturity(w, p.year) }, w.end || "À préciser")),
    );
  if (soon.length) card.append(deadlines);
  return card;
}

export function statistics(p) {
  const wines = Object.entries(p.data.wines).filter(([, w]) => quantity(w));
  const evolution = el("ha-card", { className: "report evolution" });
  const groups = el("ha-card", { className: "report groups" });
  p.main.append(
    el(
      "div",
      { className: "stats" },
      overview(p, wines),
      evolution,
      groups,
      maturityCard(p, wines),
      deadlines(p, wines),
    ),
  );
  distribution(p, groups, wines);
  load(p, evolution, {}, (data) => trend(p, evolution, data));
}
