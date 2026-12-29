import { button, el, norm, pageButtons } from "./inventory.js";
import { countryName } from "./forms.js";
import { withoutCuvee } from "./editor.js";
import { signature } from "./catalog.js";

// Home Assistant may load DisplayNames for the active language only. Also
// recognize common wine imports in French, English and local spellings.
const aliases = {
  FR: ["France"],
  ES: ["Espagne", "Spain", "España"], IT: ["Italie", "Italy", "Italia"], DE: ["Allemagne", "Germany", "Deutschland"],
  AT: ["Autriche", "Austria", "Österreich"], CH: ["Suisse", "Switzerland", "Schweiz"], BE: ["Belgique", "Belgium"],
  GB: ["Royaume-Uni", "United Kingdom", "UK"], US: ["États-Unis", "United States", "USA"],
  GR: ["Grèce", "Greece"], GE: ["Géorgie", "Georgia"], HU: ["Hongrie", "Hungary"], LB: ["Liban", "Lebanon"],
  AR: ["Argentine", "Argentina"], CL: ["Chili", "Chile"], MA: ["Maroc", "Morocco"],
  ZA: ["Afrique du Sud", "South Africa"], AU: ["Australie", "Australia"], NZ: ["Nouvelle-Zélande", "New Zealand"],
};

function countryIndex(codes) {
  const english = new Intl.DisplayNames(["en"], { type: "region" });
  const names = new Map();
  for (const code of codes) {
    for (const name of [countryName(code), english.of(code), code, ...(aliases[code] || [])]) names.set(norm(name), code);
  }
  return names;
}

function origin(w, countries) {
  if (!w.region) return;
  const parts = w.region.trim().match(/^(.+?)(?:\s*[,;/|·]\s*|\s+[-–—]\s+|\s*\()([^,;/|·()]+?)\)?$/u);
  if (!parts) return;
  const left = parts[1].trim(), right = parts[2].trim();
  const a = countries.get(norm(left)), b = countries.get(norm(right));
  if (!left || !right || !!a === !!b) return;
  const country = a || b;
  if (w.country && w.country !== country) return;
  return { region: a ? right : left, country };
}

const estate = /^(?:domaine|ch[aâ]teau|maison|cave|vignobles?|clos|mas)\s/iu;
const marker = /^cuv[ée]e(?:\s*[:–—-]\s*|\s+)/iu;
const incomplete = /(?:^|\s)(?:domaine|ch[aâ]teau|maison|clos|mas|de|du|des|la|le|les|et|&|au|aux)$/iu;

function separate(w) {
  const name = w.producer?.trim();
  if (!name) return;
  if (w.wine) {
    const producer = withoutCuvee(name, "Cuvée " + w.wine) || withoutCuvee(name, w.wine)
      || withoutCuvee(name, w.wine.replace(marker, ""));
    if (producer && name[producer.length] !== "-" && !/[«“"(]$/.test(producer))
      return { producer, wine: w.wine };
  }
  // Never split the hyphen inside a proper name such as Château Haut-Brion.
  const parts = name.match(/^(.+?)(?:\s+[-–—/]\s+|\s*[,|:]\s*|\s+(?=cuv[ée]e[\s:]))(.+)$/iu)
    || name.match(/^(.+?)\s*[«“"](.+?)[»”"]$/u)
    || name.match(/^(.+?)\s*\((cuv[ée]e\s+.+)\)$/iu);
  let producer, wine;
  if (parts) {
    producer = parts[1].trim();
    wine = parts[2].trim();
    if (marker.test(producer) || (estate.test(wine) && !estate.test(producer))) [producer, wine] = [wine, producer];
  } else if (w.wine) {
    wine = w.wine.replace(marker, "");
    const n = wine.length;
    if (name[n] === " " && norm(name.slice(0, n)) === norm(wine))
      producer = name.slice(n).trim();
  }
  if (!producer || !wine) return;
  const cuvee = wine.replace(marker, "").replace(/^[«“"](.+)[»”"]$/u, "$1").trim();
  if (!cuvee || cuvee.length > 160) return;
  if (w.wine && norm(w.wine.replace(marker, "")) !== norm(cuvee)) return;
  return { producer, wine: w.wine || cuvee };
}

function proposals(wines, countries, suggestions) {
  const rows = [], pending = new Map(), existing = new Set(Object.values(wines).map(signature));
  const targets = new Map();
  for (const [id, w] of Object.entries(wines)) {
    const place = origin(w, countries);
    const ai = !w.wine && suggestions.get(w.producer);
    const name = ai || separate(w);
    const otherFields = [w.area, place?.region || w.region, w.grapes, w.color, w.classification];
    if (name && !incomplete.test(name.producer) && !/^\d{4}$/.test(name.wine)
        && !otherFields.some((value) => value && norm(name.wine) === norm(value))) {
      const key = signature({ ...w, ...name });
      targets.set(key, (targets.get(key) || 0) + 1);
      rows.push({ id, fields: name, key, ai: !!ai });
    } else if (!name && !w.wine && w.producer?.includes(" ")) pending.set(w.producer, id);
    if (place) rows.push({ id, fields: place });
  }
  // Reject both sides of a collision, but keep independent region corrections.
  const safe = rows.filter(({ key }) => !key || (!existing.has(key) && targets.get(key) === 1));
  return { rows: safe, duplicates: rows.length - safe.length, pending: [...pending.values()] };
}

export function correctAll(p) {
  const { revision, wines } = p.data;
  const countries = countryIndex(p.config.countries);
  const suggestions = new Map(), excluded = new Set();
  const box = p.dialog("Corriger tous les vins", "Annuler", true);
  const { dialog, form } = box;
  const summary = el("strong", { ariaLive: "polite" });
  const info = el("small");
  const list = el("div", { className: "correction-list" });
  const pages = el("div", { className: "pagination" });
  const select = el("ha-checkbox", {}, "Tout sélectionner");
  const ai = el("div", { className: "correction-ai" });
  const body = el("div", { className: "corrections" }, summary, info, ai, select, list, pages);
  form.replaceWith(body);
  const save = p.submit(box, "Appliquer", () => p.save({ action: "correct", changes: selection() }, revision, dialog));
  let rows, groups, busy = false;
  const key = (row) => row.id + (row.fields.region ? "region" : "producer");
  const selected = (row) => !excluded.has(key(row));

  function selection() {
    const changes = {};
    for (const row of rows) if (selected(row)) Object.assign(changes[row.id] ??= {}, row.fields);
    return changes;
  }

  function update() {
    const n = rows.filter(selected).length;
    const total = Object.keys(wines).length;
    const chosen = n ? n + (n > 1 ? " corrections sélectionnées" : " correction sélectionnée") : "Aucune correction sélectionnée";
    const analyzed = total + (total > 1 ? " vins analysés" : " vin analysé");
    summary.textContent = rows.length ? chosen + " · " + analyzed : "Aucune correction détectée";
    select.hidden = !rows.length;
    select.checked = !!rows.length && rows.every(selected);
    select.indeterminate = n > 0 && !select.checked;
    save.disabled = busy || !n;
  }

  function checkbox(row) {
    const { id, fields } = row;
    const labels = fields.region
      ? [["Région", fields.region], ["Pays", countryName(fields.country)]]
      : [["Domaine", fields.producer], ["Cuvée", fields.wine]];
    const details = el("div", { className: "correction-fields" });
    for (const [label, value] of labels) details.append(el("small", {}, label), el("strong", {}, value));
    const check = el("ha-checkbox", { checked: selected(row) },
      fields.region ? el("del", {}, wines[id].region) : "",
      row.ai ? el("small", {}, "Suggestion de l’IA") : "",
      details);
    check.onchange = () => {
      if (check.checked) excluded.delete(key(row));
      else excluded.add(key(row));
      update();
    };
    return check;
  }

  function show(page = 0) {
    list.replaceChildren();
    const size = 6, count = Math.ceil(groups.length / size);
    for (const [id, changes] of groups.slice(page * size, (page + 1) * size)) {
      const w = wines[id];
      const title = [w.producer, w.wine].filter(Boolean).join(" · ");
      const details = [w.vintage || "NM", w.color, w.format + " cl"].join(" · ");
      list.append(el("section", {}, el("div", {}, title, el("small", {}, details)), ...changes.map(checkbox)));
    }
    pages.replaceChildren(...(count > 1 ? pageButtons(page, count, (i) => {
      show(i);
      list.scrollIntoView({ block: "start" });
    }) : []));
    update();
  }

  select.onchange = () => {
    excluded.clear();
    if (!select.checked) for (const row of rows) excluded.add(key(row));
    show();
  };

  function preview() {
    const plan = proposals(wines, countries, suggestions);
    rows = plan.rows;
    groups = Object.entries(Object.groupBy(rows, (row) => row.id));
    info.textContent = plan.duplicates ? "Séparations ignorées pour éviter un doublon · " + plan.duplicates : "";
    show();
    return plan.pending;
  }

  const pending = preview();
  if (!pending.length || !(p.config.options.profile_task || p.config.options.label_task)) return;
  const analyze = button("Analyser avec l’IA", analyzeNames, "outlined", "creation");
  const requests = Math.ceil(pending.length / 20);
  const names = pending.length + (pending.length > 1 ? " autres noms" : " autre nom");
  const cost = requests + (requests > 1 ? " demandes potentiellement payantes" : " demande potentiellement payante");
  ai.append(el("small", {}, "Vérifier " + names + " en " + cost + "."), analyze);

  async function analyzeNames() {
    if (busy) return;
    busy = save.disabled = true;
    try {
      for (let i = 0; i < pending.length; i += 20) {
        ai.replaceChildren(el("small", { ariaLive: "polite" }, "Analyse IA · " + (1 + i / 20) + " / " + requests));
        const values = await p._hass.callWS({ type: "wine_manager/identify_producers", ids: pending.slice(i, i + 20), revision });
        if (!dialog.open || !dialog.isConnected) return;
        for (const [id, name] of Object.entries(values)) suggestions.set(wines[id].producer, name);
      }
      ai.replaceChildren(el("small", {}, suggestions.size ? "Analyse IA terminée" : "Aucune séparation proposée par l’IA."));
    } catch (error) {
      ai.replaceChildren(el("ha-alert", { alertType: "warning" }, error.message || "Analyse interrompue."));
    } finally {
      busy = false;
      if (dialog.isConnected) preview();
    }
  }
}
