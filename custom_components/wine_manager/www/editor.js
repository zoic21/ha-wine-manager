import { el, icon, iconButton, button, colors, norm, sourceLink, sourceURL, tasteProfile } from "./inventory.js";
import { fields, scores, taste, clean, number, select, grid } from "./forms.js";
import { wineFields, formValue, wineValue } from "./catalog.js";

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

export function wineEditor(p, box, id, rack, label) {
  const { dialog, form } = box;
  form.remove();
  dialog.classList.add("wine-editor");
  const { wines, revision } = p.data;
  const data = wines[id] || { format: 75, color: "Rouge" };
  const suggest = wineFields(wines);
  const file = el("input", { type: "file", accept: "image/jpeg,image/png", hidden: true });
  const photoText = label ? "Étiquette sélectionnée" : data.image ? "Changer l’étiquette" : "Choisir une étiquette";
  const caption = el("span", {}, photoText);
  const photo = button(caption, () => file.click(), "plain", "image-outline");
  photo.slot = "headerActionItems";
  photo.ariaLabel = photo.title = photoText;
  file.onchange = () => {
    caption.textContent = photo.ariaLabel = photo.title = file.files.length ? "Étiquette sélectionnée" : photoText;
  };
  dialog.append(photo, file);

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
  const source = el("div", { className: "source-preview" });
  const scoreForm = p.form([grid(...scoreKeys.map((key) => number(key, 0, 100)))]);
  const status = el("small", { ariaLive: "polite" },
    "Sous 50 %, le vin est écarté pour ce plat. Laissez vide pour le choix automatique.");
  const service = el("ha-expansion-panel", { header: "Service et carafage", outlined: true },
    icon("thermometer", "leading-icon"), row(suggest("service"), suggest("decant")));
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
    section("Garde", "clock-outline",
      row(number("start", 1000, 9999), number("end", 1000, 9999)),
      field({ name: "source_url", selector: { text: { type: "url" } } }), source),
    section("Service et accords", "bottle-wine-outline", field(suggest("pairing")), service, meals),
  );
  forms.pairing.computeLabel = () => "Accords mets et vin";
  dialog.append(editor);
  const position = id ? null : p.position(dialog, { rack });
  let profile = {};
  const read = () => {
    const values = { producer: producer.input.value?.trim(), wine: wine.input.value?.trim(),
      ...profile, ...scoreForm.data, image: data.image };
    for (const [key, input] of Object.entries(forms)) values[key] = wineValue(key, input.data[key]);
    values.source_url = values.source_url?.trim();
    return clean(values);
  };
  function updateOrigin() {
    const country = forms.country.data.country;
    for (const name of ["region", "area"]) forms[name].schema = [suggest(name, country)];
  }
  const showSource = () => source.replaceChildren(sourceLink(forms.source_url.data.source_url?.trim()));
  function showService() {
    service.secondary = [forms.service.data.service, forms.decant.data.decant].filter(Boolean).join(" · ");
  }
  forms.country.addEventListener("value-changed", updateOrigin);
  forms.source_url.addEventListener("value-changed", showSource);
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
    showSource();
  }
  fill(data);
  suggestions(p, box, { editor, meals, status, scoreForm, read, fill });
  p.submit(box, id ? "Enregistrer" : "Ajouter", async () => {
    const args = position?.read();
    if (position && !args) return;
    const wine = read();
    if (!wine.producer) return p.error(dialog, "Indiquez le domaine.");
    if (wine.source_url && !sourceURL(wine.source_url))
      return p.error(dialog, "Indiquez un lien HTTP ou HTTPS valide dans Source, ou laissez ce champ vide.");
    if (!wine.format) return p.error(dialog, "Indiquez un format entre 1 et 10 000 cl.");
    return p.save(id ? { action: "edit", id, wine } : { action: "create", wine, ...args },
      revision, dialog, file.files[0] || label);
  });
}

const scoreKeys = Object.keys(scores);
const profileKeys = [...Object.keys(taste), "aromas"];
const descriptors = [
  "producer",
  "wine",
  "vintage",
  "color",
  "country",
  "region",
  "area",
  "classification",
  "source_url",
  "grapes",
  "start",
  "end",
  "service",
  "decant",
  "pairing",
  ...scoreKeys,
  ...profileKeys,
];

function suggestions(p, { dialog, footer }, { editor, meals, status, scoreForm, read, fill }) {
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
    complete.disabled = estimate.disabled = true;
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
      complete.disabled = estimate.disabled = false;
    }
  }
}
