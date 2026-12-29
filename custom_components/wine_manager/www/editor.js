import {
  el, icon, iconButton, button, colors, norm, tasteProfile, winePreview, rackName, bottles, quantity,
} from "./inventory.js";
import { fields, scores, taste, clean, number, select, grid, remarkField } from "./forms.js";
import { wineFields, formValue, wineValue, signature } from "./catalog.js";

// Compare whole trailing words only. Never change a name without confirmation.
export function withoutCuvee(producer, cuvee) {
  const tokens = (s) => norm(s).replace(/\bn(?:o\.?|°|º|umero)\s*(?=\d)/g, "n").replace(/[^\p{L}\d]+/gu, " ").trim();
  const suffix = tokens(cuvee);
  if (!suffix || !tokens(producer).endsWith(" " + suffix)) return;
  for (const match of producer.matchAll(/[\s,;:/–—-]+/g)) {
    if (tokens(producer.slice(match.index)) === suffix) return producer.slice(0, match.index).trim();
  }
}

// The standard single-line selector cuts off long names. Keep the suggestions
// from the local catalog alongside a growing native textarea.
function nameField(schema, changed) {
  const key = schema.name;
  const input = el("ha-textarea", {
    label: fields[key], required: key === "producer", rows: 1, resize: "auto",
    maxlength: key === "producer" ? 500 : 160,
  });
  const control = el("div", { className: "wine-name" }, input);
  const choices = schema.selector.select?.options || [];
  const matches = el("div", { className: "name-options" });
  const set = (value) => {
    input.value = value || "";
    matches.replaceChildren();
  };
  const choose = (value) => {
    set(value);
    changed();
  };
  if (choices.length) {
    const trigger = iconButton("Choisir · " + fields[key], "menu-down");
    trigger.slot = "trigger";
    const list = el("ha-dropdown", { placement: "bottom-end" }, trigger);
    list.addEventListener("wa-show", () => {
      if (list.childElementCount === 1)
        list.append(...choices.map((value) => el("ha-dropdown-item", { value }, value)));
    });
    list.addEventListener("wa-select", (e) => choose(e.detail.item.value));
    control.append(el("span", { className: "name-menu" }, list));
  }
  input.addEventListener("input", () => {
    const query = norm(input.value);
    const options = query ? choices.filter((v) => norm(v).includes(query) && norm(v) !== query).slice(0, 4) : [];
    matches.replaceChildren(...options.map((v) => button(v, () => choose(v))));
    changed();
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") e.preventDefault();
  });
  control.append(matches);
  return { control, input, choose, set };
}

export function wineEditor(p, box, id, rack) {
  const { dialog, form } = box;
  form.remove();
  dialog.classList.add("wine-editor");
  const { wines, revision } = p.data;
  const data = wines[id] || { format: 75, color: "Rouge" };
  const suggest = wineFields(wines);
  const warning = el("div", { className: "scan-warning duplicate" });
  const producer = nameField(suggest("producer"), checkName);
  const wine = nameField(suggest("wine"), checkName);
  function checkName() {
    const name = withoutCuvee(producer.input.value || "", wine.input.value || "");
    warning.replaceChildren();
    if (!name) return;
    const keep = "Garder « " + name + " »";
    const correct = button("Corriger", () => producer.choose(name));
    correct.title = keep;
    if (name.length <= 24) {
      correct.replaceChildren(el("span", { className: "compact" }, "Corriger"), el("span", {}, keep));
      correct.ariaLabel = "Corriger le domaine · " + keep;
    }
    warning.append(icon("alert-outline"), el("span", {}, "La cuvée semble répétée."), correct);
  }

  const forms = {};
  const field = (schema) => (forms[schema.name] = p.form([schema]));
  const row = (...items) => el("div", { className: "editor-row" }, ...items.map(field));
  const section = (name, glyph, ...items) =>
    el("section", {}, el("h3", {}, icon(glyph), name), ...items);
  const scoreForm = p.form([grid(...scoreKeys.map((key) => number(key, 0, 100)))]);
  const status = el("small", { ariaLive: "polite" },
    "Sous 50 %, le vin est écarté pour ce plat. Laissez vide pour le choix automatique.");
  const summary = el("span", { slot: "secondary" });
  const service = el("ha-expansion-panel", { header: "Service et carafage", outlined: true },
    icon("thermometer", "leading-icon"), summary,
    el("div", { className: "service-fields" },
      field({ name: "service", selector: { text: { autocomplete: "off" } } }),
      field({ name: "decant", selector: { text: { autocomplete: "off", multiline: true } } })));
  const meals = el("ha-expansion-panel", { className: "score-editor", header: "Accords par plat (%)", outlined: true },
    icon("silverware-fork-knife", "leading-icon"), status, scoreForm);
  const origin = section("Origine et cépages", "map-marker-outline",
    row(suggest("country"), suggest("region", data.country)),
    row(suggest("area", data.country), suggest("classification")),
    field(suggest("grapes")));
  origin.className = "editor-origin";
  const editor = el("div", { className: "wine-fields" },
    section("Le vin", "glass-wine", producer.control, warning, wine.control,
      row(number("vintage", 1000, 9999), select("color", colors)),
      row(suggest("format"), number("price", 0, 1000000, 0.01))),
    origin,
    el("div", { className: "editor-column" },
      section("Garde", "clock-outline",
        row(number("start", 1000, 9999), number("end", 1000, 9999))),
      field(remarkField)),
    section("Service et accords", "bottle-wine-outline", field(suggest("pairing")), service, meals),
  );
  forms.pairing.computeLabel = () => "Accords mets et vin";
  dialog.append(editor);
  const position = id ? null : p.position(dialog, { rack });
  let profile = {};
  const read = () => {
    const values = { producer: producer.input.value?.trim(), wine: wine.input.value?.trim(),
      ...profile, ...scoreForm.data };
    for (const [key, input] of Object.entries(forms)) values[key] = wineValue(key, input.data[key]);
    return clean(values);
  };
  function updateOrigin() {
    const country = forms.country.data.country;
    for (const name of ["region", "area"]) forms[name].schema = [suggest(name, country)];
  }
  function showService() {
    summary.textContent = [forms.service.data.service, forms.decant.data.decant].filter(Boolean).join(" · ");
  }
  forms.country.addEventListener("value-changed", updateOrigin);
  for (const input of [forms.service, forms.decant]) input.addEventListener("value-changed", showService);
  function fill(values) {
    const pick = (keys) => clean(Object.fromEntries(keys.map((key) => [key, values[key]])));
    profile = pick(profileKeys);
    scoreForm.data = pick(scoreKeys);
    producer.set(values.producer);
    wine.set(values.wine);
    for (const [key, input] of Object.entries(forms))
      input.data = clean({ [key]: formValue(key, values[key]) });
    checkName();
    updateOrigin();
    showService();
  }
  fill(data);
  const trigger = iconButton("Options du vin", "dots-vertical");
  trigger.slot = "trigger";
  const label = el("span", {}, "Modifier en YAML");
  const menu = el("ha-dropdown", { slot: "headerActionItems", placement: "bottom-end" }, trigger,
    el("ha-dropdown-item", { value: "mode" }, icon("playlist-edit", "icon"), label));
  dialog.append(menu);
  let yaml, parseError;
  function draft() {
    if (!yaml) return read();
    const error = parseError || yamlError(yaml.value, forms, p.config.countries);
    if (error) return p.error(dialog, error);
    return { ...profile, ...clean(yaml.value) };
  }
  const clearError = () => dialog.querySelector("ha-alert[alert-type=error]")?.remove();
  menu.addEventListener("wa-select", () => {
    const values = draft();
    if (!values) return;
    clearError();
    if (yaml) {
      fill(values);
      yaml.remove();
      yaml = null;
    } else {
      const value = { producer: "" };
      for (const key of yamlKeys) if (key in values) value[key] = values[key];
      yaml = el("ha-yaml-editor", { defaultValue: value, value, inDialog: true });
      yaml.addEventListener("value-changed", (event) => {
        parseError = event.detail.errorMsg;
        clearError();
      });
      yaml.addEventListener("editor-save", () => save.click());
      editor.after(yaml);
    }
    dialog.classList.toggle("yaml-mode", !!yaml);
    label.textContent = yaml ? "Modifier visuellement" : "Modifier en YAML";
    (yaml || editor).scrollIntoView({ block: "start" });
  });
  suggestions(p, box, { editor, meals, status, scoreForm, read, fill, trigger });
  const save = p.submit(box, id ? "Enregistrer" : "Ajouter", async () => {
    const wine = draft();
    if (!wine) return;
    const args = position?.read();
    if (position && !args) return;
    if (!wine.producer?.trim()) return p.error(dialog, "Indiquez le domaine.");
    if (!wine.format) return p.error(dialog, "Indiquez un format entre 1 et 10 000 cl.");
    if (!wine.color) return p.error(dialog, "Indiquez le type de vin.");
    if (id) return p.save({ action: "edit", id, wine }, revision, dialog);
    const identity = signature(wine);
    const matches = Object.keys(wines).filter((key) => signature(wines[key]) === identity);
    if (matches.length > 1)
      return p.error(dialog, "Plusieurs références correspondent. Choisissez la fiche à réapprovisionner.");
    if (matches.length === 1 && revision === p.data.revision)
      return confirmRestock(p, dialog, revision, matches[0], args, wine.price);
    return p.save({ action: "create", wine, ...args }, revision, dialog);
  });
}

// Keep the editor and its draft intact while the user checks the existing reference.
// Only the movement (including its optional purchase price) can be committed.
function confirmRestock(p, editor, revision, id, args, price) {
  if (!args.rack) return p.error(editor, "Créez une clayette avant de compléter le stock.");
  const wine = p.data.wines[id];
  const box = p.dialog("Ce vin existe déjà", "Retour");
  const { dialog, form } = box;
  form.remove();
  dialog.append(
    winePreview(wine),
    el("p", { className: "restock" },
      el("strong", {}, bottles(args.quantity) + " à ajouter · " + rackName(p.data.racks[args.rack])),
      el("span", {}, "Après ajout · " + bottles(quantity(wine) + args.quantity)),
      el("span", {}, "La fiche existante sera conservée.")),
  );
  const confirm = p.submit(box, "Ajouter au stock", async () => {
    const change = clean({ action: "add", id, ...args, price });
    if (await p.save(change, revision, dialog)) editor.open = false;
  });
  // On a phone both actions can appear under the same finger. A queued
  // second click may arrive after the button is enabled, so check its timestamp.
  let enabledAt = Infinity;
  confirm.disabled = true;
  setTimeout(() => {
    enabledAt = performance.now();
    confirm.disabled = false;
  }, 350);
  confirm.addEventListener("click", (event) => {
    if (event.detail > 1 || event.timeStamp < enabledAt) event.stopImmediatePropagation();
  }, true);
  return new Promise((resolve) => dialog.addEventListener("closed", resolve, { once: true }));
}

const scoreKeys = Object.keys(scores);
const profileKeys = [...Object.keys(taste), "aromas"];
const identityKeys = ["producer", "wine", "vintage", "color"];
const details = [
  "country", "region", "area", "classification", "grapes", "start", "end",
  "service", "decant", "pairing", ...scoreKeys,
];
const descriptors = [...identityKeys, ...details, ...profileKeys];
const yamlKeys = [...identityKeys, "format", "price", ...details, "remark"];

// Check the editable fields before handing YAML values to HA's visual selectors.
function yamlError(value, forms, countries) {
  if (!value || Object.getPrototypeOf(value) !== Object.prototype || !Object.keys(value).length)
    return "Indiquez les champs du vin dans un document YAML valide.";
  for (const [key, v] of Object.entries(value)) {
    if (!yamlKeys.includes(key)) return "Champ inconnu ou non modifiable en YAML « " + key + " ».";
    if (v == null || v === "") continue;
    const range = scoreKeys.includes(key) ? { min: 0, max: 100, step: 1 } : forms[key]?.schema[0].selector.number;
    if (key === "format") {
      if (typeof v !== "number" || !wineValue(key, v)) return "Indiquez un format entre 1 et 10 000 cl.";
    } else if (range) {
      if (!Number.isFinite(v) || v < range.min || v > range.max || (range.step === 1 && !Number.isInteger(v)))
        return "Valeur incorrecte pour « " + key + " » (entre " + range.min + " et " + range.max + ").";
    } else if (typeof v !== "string") return "Texte attendu pour « " + key + " ».";
    else if (key === "color" && !colors.includes(v))
      return "Type de vin inconnu. Choisissez parmi " + colors.join(", ") + ".";
    else if (key === "country" && !countries.includes(v))
      return "Indiquez un code pays à deux lettres, par exemple FR.";
  }
}

function suggestions(p, { dialog, footer }, { editor, meals, status, scoreForm, read, fill, trigger }) {
  const info = el("small", { ariaLive: "polite" });
  const complete = button(el("span", {}, "Compléter avec l’IA"), () => request(true, info), "plain", "creation");
  const estimate = button("Estimer avec l’IA", () => request(false, status), "outlined", "creation");
  const review = el("ha-expansion-panel", { hidden: true, ariaLive: "polite" });
  let proposed = {};
  const undo = button(
    "Retirer",
    () => {
      const current = read();
      for (const [key, value] of Object.entries(proposed)) {
        if (current[key] === value) delete current[key];
      }
      fill(current);
      proposed = {};
      info.textContent = "";
      review.hidden = undo.hidden = true;
      review.replaceChildren();
    },
    "plain",
    "undo",
  );
  undo.ariaLabel = "Retirer les suggestions";
  undo.hidden = true;
  complete.slot = "secondaryAction";
  complete.className = "editor-ai";
  complete.ariaLabel = complete.title = "Compléter avec l’IA";
  footer.prepend(complete);
  const feedback = el("div", { className: "complete-wine" }, info, review, undo);
  editor.before(feedback);
  if (p.config.options.profile_task || p.config.options.label_task) meals.append(estimate);
  else {
    complete.disabled = true;
    complete.title = "Sélectionnez une tâche IA dans les réglages.";
  }
  const description = () => {
    const values = read();
    return Object.fromEntries(descriptors.filter((key) => key in values).map((key) => [key, values[key]]));
  };
  async function request(missing, message) {
    const wine = description();
    if (!wine.producer?.trim() && !(missing && wine.wine?.trim())) {
      message.textContent = "Indiquez le domaine.";
      if (missing) feedback.scrollIntoView({ block: "start" });
      return;
    }
    if (!missing && scoreKeys.every((key) => key in wine)) {
      message.textContent = "Tous les scores sont renseignés. Effacez un score pour le réestimer.";
      return;
    }
    complete.disabled = estimate.disabled = trigger.disabled = true;
    message.textContent = "Estimation en cours…";
    if (missing) feedback.scrollIntoView({ block: "start" });
    try {
      const result = await p._hass.callWS({
        type: "wine_manager/estimate_scores",
        profile: wine,
        complete: missing,
      });
      if (!dialog.open || !dialog.isConnected) return;
      if (JSON.stringify(wine) !== JSON.stringify(description())) {
        message.textContent = "Fiche modifiée. Relancez l’estimation.";
        return;
      }
      const additions = Object.entries(result).filter(([key]) => !(key in wine));
      if (!additions.length) {
        message.textContent = "Aucun complément fiable à proposer.";
        return;
      }
      const values = Object.fromEntries(additions);
      if (!missing) {
        scoreForm.data = { ...scoreForm.data, ...values };
        message.textContent = "Vérifiez les scores avant d’enregistrer.";
        return;
      }
      fill({ ...read(), ...values });
      const applied = read();
      for (const [key] of additions) proposed[key] = applied[key];
      const groups = new Set(
        Object.keys(proposed).map((k) =>
          profileKeys.includes(k) ? "Profil gustatif" : scoreKeys.includes(k) ? "Accords par plat" : fields[k],
        ),
      );
      message.textContent = "";
      review.hidden = undo.hidden = false;
      review.header = "À vérifier · " + groups.size + (groups.size === 1 ? " rubrique" : " rubriques");
      review.replaceChildren(el("small", {}, [...groups].join(", ")));
      if (profileKeys.some((key) => key in proposed)) review.append(tasteProfile(applied));
      feedback.scrollIntoView({ block: "nearest" });
    } catch {
      message.textContent = "Estimation indisponible. Réessayez ou continuez la saisie.";
    } finally {
      complete.disabled = estimate.disabled = trigger.disabled = false;
    }
  }
}
