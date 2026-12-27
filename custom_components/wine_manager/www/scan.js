// Camera frames and gallery files stay in the browser until the user chooses to read or save.
import {
  el,
  icon,
  button,
  iconButton,
  bottles,
  colors,
  description,
  title,
  quantity,
  detail,
  sourceLink,
  tasteProfile,
} from "./inventory.js";
import { wineFields, formValue, wineValue } from "./catalog.js";
import { fields, scores, taste, clean, number, select, grid, purchaseDate } from "./forms.js";

function crop(source) {
  const width = source.naturalWidth || source.width;
  const height = source.naturalHeight || source.height;
  const canvas = el("canvas", { tabIndex: 0, ariaLabel: "Étiquette. Déplacez le cadrage avec les flèches." });
  const ctx = canvas.getContext("2d", { alpha: false });
  let zoom = 1,
    x = 0,
    y = 0,
    drag;
  function draw(delta = 0, dx = 0, dy = 0) {
    zoom = Math.min(5, Math.max(1, zoom + delta));
    const w = width / zoom,
      h = height / zoom;
    const scale = Math.min(1, 1440 / Math.max(w, h));
    canvas.width = Math.max(1, Math.round(w * scale));
    canvas.height = Math.max(1, Math.round(h * scale));
    const clamp = (v, max) => Math.min(max, Math.max(-max, v));
    x = clamp(x + w * dx, (width - w) / 2);
    y = clamp(y + h * dy, (height - h) / 2);
    ctx.drawImage(source, (width - w) / 2 + x, (height - h) / 2 + y, w, h, 0, 0, canvas.width, canvas.height);
    less.disabled = zoom === 1;
    more.disabled = zoom === 5;
    percent.textContent = Math.round(zoom * 100) + " %";
  }
  canvas.onpointerdown = (event) => {
    canvas.setPointerCapture(event.pointerId);
    drag = event;
  };
  canvas.onpointermove = (event) => {
    if (!drag || !canvas.hasPointerCapture(event.pointerId)) return;
    draw(
      0,
      (drag.clientX - event.clientX) / canvas.clientWidth,
      (drag.clientY - event.clientY) / canvas.clientHeight,
    );
    drag = event;
  };
  canvas.onkeydown = (event) => {
    const move = { ArrowLeft: [-0.05, 0], ArrowRight: [0.05, 0], ArrowUp: [0, -0.05], ArrowDown: [0, 0.05] }[
      event.key
    ];
    if (move) {
      event.preventDefault();
      draw(0, ...move);
    }
  };
  const less = iconButton("Réduire", "magnify-minus-outline", () => draw(-0.25));
  const more = iconButton("Agrandir", "magnify-plus-outline", () => draw(0.25));
  const percent = el("span", { ariaLive: "polite" });
  draw();
  return { canvas, controls: el("div", { className: "scan-controls" }, less, percent, more) };
}

async function labelFile(canvas) {
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.9));
  if (!blob) throw Error();
  return new File([blob], "etiquette.jpg", { type: "image/jpeg" });
}

export function scan(p, rack) {
  const { dialog, form, footer } = p.dialog("Scanner l’étiquette", "Fermer", true);
  form.remove();
  const task = p.config.options.label_task;
  const stage = el("div", { className: "scan-stage" });
  const controls = el("div", { className: "scan-controls" });
  const actions = el("div", { className: "scan-actions" });
  const info = el("p", { className: "scan-info", ariaLive: "polite" });
  const picker = el("input", { type: "file", accept: "image/*", hidden: true });
  const video = el("video", { muted: true, playsInline: true, autoplay: true });
  const frame = el("span", { className: "scan-frame" });
  const abort = new AbortController();
  let stream,
    canvas,
    generation = 0;
  const active = () => dialog.isConnected && dialog.open && !abort.signal.aborted;
  function stopCamera() {
    stream?.getTracks().forEach((track) => track.stop());
    stream = video.srcObject = null;
  }
  const stop = () => {
    stopCamera();
    abort.abort();
    if (p.stopScan === stop) p.stopScan = undefined;
  };
  p.stopScan = stop;
  dialog.addEventListener("closed", stop, { once: true });
  function message() {
    info.textContent = task
      ? "Seul le cadrage affiché sera transmis à " +
        (p._hass.states[task]?.attributes.friendly_name || task) +
        " pour la lecture."
      : "La lecture d’étiquette nécessite une tâche IA dans les réglages. La saisie manuelle reste disponible.";
  }
  function reset() {
    stopCamera();
    canvas = null;
    read.hidden = true;
    camera.lastChild.textContent = "Prendre une photo";
    stage.replaceChildren(
      icon("bottle-wine-outline"),
      el("span", {}, "Photographiez l’étiquette ou choisissez une image"),
    );
    controls.replaceChildren();
    message();
  }
  function show(source) {
    const cropper = crop(source);
    canvas = cropper.canvas;
    stopCamera();
    stage.replaceChildren(canvas);
    controls.replaceChildren(...cropper.controls.childNodes);
    camera.lastChild.textContent = "Reprendre";
    read.hidden = !task;
    message();
  }
  function choose(capture) {
    if (capture) picker.setAttribute("capture", "environment");
    else picker.removeAttribute("capture");
    picker.value = "";
    picker.click();
  }
  picker.onchange = async () => {
    const file = picker.files[0];
    if (!file) return;
    const current = ++generation;
    reset();
    const image = new Image();
    image.src = URL.createObjectURL(file);
    try {
      await image.decode();
      if (active() && generation === current) show(image);
    } catch {
      if (active() && generation === current)
        info.textContent = "Photo illisible. Choisissez une autre image ou saisissez le vin.";
    } finally {
      URL.revokeObjectURL(image.src);
    }
  };
  function suspend() {
    if (canvas) return;
    generation++;
    if (stream) reset();
  }
  window.addEventListener("pagehide", suspend, { signal: abort.signal });
  document.addEventListener(
    "visibilitychange",
    () => {
      if (document.hidden) suspend();
    },
    { signal: abort.signal },
  );
  async function startCamera() {
    const current = ++generation;
    if (!navigator.mediaDevices?.getUserMedia) return choose(true);
    reset();
    try {
      const feed = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 } },
        audio: false,
      });
      if (!active() || generation !== current) {
        feed.getTracks().forEach((track) => track.stop());
        return;
      }
      stream = video.srcObject = feed;
      stage.replaceChildren(el("div", { className: "scan-live" }, video, frame));
      camera.lastChild.textContent = "Capturer";
      info.textContent = "Cadrez l’étiquette puis prenez la photo.";
    } catch {
      if (active() && generation === current) {
        info.textContent = "Caméra indisponible. Choisissez une image ou saisissez le vin.";
        choose(true);
      }
    }
  }
  const camera = button(
    "Prendre une photo",
    () => {
      if (!stream) return startCamera();
      if (video.videoWidth) {
        // Only capture what fits inside the guide, including in landscape mode.
        const view = video.getBoundingClientRect();
        const guide = frame.getBoundingClientRect();
        const scale = video.videoWidth / view.width;
        const still = el("canvas", { width: guide.width * scale, height: guide.height * scale });
        still.getContext("2d").drawImage(video, (view.left - guide.left) * scale, (view.top - guide.top) * scale);
        show(still);
      }
    },
    "accent",
    "camera-outline",
  );
  const gallery = button("Galerie", () => choose(false), "outlined", "image-outline");
  const manual = button(
    "Saisie manuelle",
    async () => {
      const file = canvas ? await labelFile(canvas).catch(() => undefined) : undefined;
      if (!active()) return;
      stop();
      dialog.open = false;
      p.editor(null, rack, file);
    },
    "plain",
    "pencil-outline",
  );
  function reading(busy) {
    stage.inert = controls.inert = busy;
    read.disabled = gallery.disabled = camera.disabled = busy;
  }
  const read = button(
    "Lire l’étiquette",
    async () => {
      if (!canvas || read.disabled || !task) return;
      reading(true);
      info.textContent = "Lecture de l’étiquette en cours…";
      try {
        const file = await labelFile(canvas);
        const response = await p._hass.fetchWithAuth("/api/wine_manager/scan?entity=" + encodeURIComponent(task), {
          method: "POST",
          body: file,
          signal: abort.signal,
        });
        const result = await response.json();
        if (!active()) return;
        if (!response.ok || !Object.keys(result.fields).length) {
          info.textContent = result.message || "Aucune mention lisible. Reprenez la photo ou saisissez le vin.";
          return;
        }
        dialog.open = false;
        review(p, rack, file, result);
      } catch {
        if (active()) info.textContent = "Lecture impossible. Réessayez ou saisissez le vin.";
      } finally {
        reading(false);
      }
    },
    "accent",
    "text-recognition",
  );
  read.slot = "primaryAction";
  footer.append(read);
  actions.append(camera, gallery, manual);
  if (!task)
    actions.append(
      button(
        "Configurer la lecture",
        () => {
          dialog.open = false;
          p.settings();
        },
        "plain",
        "cog-outline",
      ),
    );
  dialog.append(stage, controls, actions, info, picker);
  reset();
}

// Missing or uncertain identity fields never imply a restock.
// Match Python's caseless comparison (ß = SS, ς = σ), keeping dotless ı distinct.
function normal(value) {
  const text = (value || "").normalize("NFC").trim().replace(/\s+/g, " ").toLowerCase();
  return text.replace(/[^ı]+/gu, (word) => word.toUpperCase());
}
function same(a, b) {
  return (
    normal(a.producer) === normal(b.producer) &&
    normal(a.wine) === normal(b.wine) &&
    a.color === b.color &&
    (Boolean(normal(a.wine)) || normal(a.area) === normal(b.area)) &&
    a.vintage === b.vintage &&
    a.format === b.format
  );
}

function review(p, rack, file, { fields: values, uncertain, suggestions }) {
  const box = p.dialog("Ajouter un vin", "Annuler", true);
  const { dialog, form } = box;
  form.remove();
  const { revision, wines, racks } = p.data;
  const entries = Object.entries(wines);
  const count = Object.keys(values).length;
  // A default bottle size is not evidence that the label matches an existing wine.
  const identified = Boolean(values.producer && values.wine && values.color && values.vintage && values.format);
  let formatKnown = values.format != null;
  values.format ??= 75;
  let existing;
  const pending = new Set(uncertain);
  const heading = el("strong");
  const again = button(
    "Reprendre",
    () => {
      dialog.open = false;
      scan(p, rack);
    },
    "plain",
    "camera-outline",
  );
  const header = el("div", { className: "line scan-header" }, heading, again);
  const image = el("img", { src: URL.createObjectURL(file), alt: "Étiquette recadrée" });
  image.onload = image.onerror = () => URL.revokeObjectURL(image.src);
  const zoom = el(
    "button",
    { className: "scan-thumb", ariaLabel: "Agrandir l’étiquette" },
    image,
    icon("arrow-expand"),
  );
  zoom.onclick = () => {
    const large = zoom.classList.toggle("large");
    zoom.ariaLabel = large ? "Réduire l’étiquette" : "Agrandir l’étiquette";
  };
  const editor = el("div", { className: "scan-fields" });
  const known = el("div", { className: "scan-known" });
  const identity = el("div", { className: "scan-identity" }, zoom, editor, known);
  const attributes = el("div", { className: "scan-fields attributes" });
  const matches = el("div", { className: "scan-matches" });
  const summary = el("div", { className: "scan-stock" });
  const after = el("strong");
  const placement = el("div", { className: "scan-placement" });
  const price = p.form([number("price", 0, 1000000, 0.01)]);
  const purchased = p.form([purchaseDate]);
  const optIn = p.form([{ name: "useSuggestions", selector: { boolean: {} } }], { useSuggestions: false });
  const suggestionBox = el(
    "ha-expansion-panel",
    { className: "scan-suggestions", header: "Suggestions de l’IA" },
    icon("creation", "leading-icon"),
    ...Object.entries(suggestions)
      .filter(([key]) => !(key in taste) && key !== "aromas")
      .map(([key, v]) =>
        el(
          "div",
          { className: "line" },
          el("span", {}, fields[key]),
          el("b", {}, key in scores ? v + " %" : String(v)),
        ),
      ),
    tasteProfile(suggestions),
    optIn,
  );
  dialog.append(
    header,
    identity,
    attributes,
    matches,
    suggestionBox,
    summary,
    el("h3", { className: "scan-heading" }, icon("layers-outline"), "Mise en cave"),
    placement,
  );

  const submit = p.submit(box, "Ajouter", async () => {
    if (pending.size) return;
    const args = position.read();
    if (!args) return;
    const cost = clean(price.data);
    const wine = clean({
      ...values,
      ...purchased.data,
      ...(optIn.data.useSuggestions ? suggestions : {}),
      ...cost,
    });
    if (!existing) {
      if (!wine.producer?.trim()) return p.error(dialog, "Indiquez le domaine.");
      if (!wine.color) return p.error(dialog, "Choisissez le type de vin.");
      if (!wine.format) return p.error(dialog, "Indiquez un format entre 1 et 10 000 cl.");
      if (entries.some(([, w]) => same(wine, w)))
        return p.error(dialog, "Ce vin existe déjà. Sélectionnez sa fiche pour compléter le stock.");
    }
    const change = existing
      ? { action: "add", id: existing, ...args, ...cost }
      : { action: "create", wine, ...args };
    const updated = await p.save(change, revision, dialog, existing ? undefined : file);
    if (!updated || p.data.revision !== updated || !p.isConnected) return;
    const id = existing || Object.keys(p.data.wines).find((key) => !wines[key]);
    if (id) {
      p.notify("");
      detail(p, id, { revision: updated, quantity: args.quantity, rack: args.rack });
    }
  });

  function candidates() {
    submit.disabled = pending.size > 0;
    matches.replaceChildren();
    const producer = normal(values.producer);
    const cuvee = normal(values.wine);
    if (existing || (!producer && !cuvee)) return;
    const likely = entries.filter(([, wine]) => {
      if (values.color && !pending.has("color") && values.color !== wine.color) return false;
      if (values.vintage && !pending.has("vintage") && values.vintage !== wine.vintage) return false;
      if (formatKnown && !pending.has("format") && values.format !== wine.format) return false;
      if (producer && wine.producer) {
        return producer === normal(wine.producer) && (!cuvee || !wine.wine || cuvee === normal(wine.wine));
      }
      return cuvee && cuvee === normal(wine.wine);
    });
    if (!likely.length) return;
    matches.append(el("strong", {}, "Référence possible en cave"));
    for (const [id, w] of likely) {
      const use = button("Compléter ce stock", () => show(id), "outlined", "plus");
      use.disabled = !!pending.size;
      matches.append(el("div", {}, description(w) + " · " + bottles(quantity(w))), use);
    }
  }

  const suggest = wineFields(wines);
  const inputs = {};
  function field(schema) {
    const key = schema.name;
    const input = p.form([schema], clean({ [key]: formValue(key, values[key]) }));
    inputs[key] = input;
    const wrap = el(
      "div",
      { className: key === "grapes" ? "blend" : key === "format" || key === "vintage" ? "" : "wide" },
      input,
    );
    const check = () => {
      pending.delete(key);
      warn.remove();
      candidates();
    };
    const warn = el("div", { className: "scan-warning" }, fields[key] + " à vérifier", button("Confirmer", check));
    if (pending.has(key)) wrap.append(warn);
    input.addEventListener("value-changed", () => {
      values[key] = wineValue(key, input.data[key]);
      if (key === "format") formatKnown = Boolean(values.format);
      if (key === "country") {
        for (const name of ["region", "area"]) inputs[name].schema = [suggest(name, values.country)];
      }
      check();
    });
    return wrap;
  }
  editor.append(field({ ...suggest("producer"), required: true }), field(suggest("wine")));
  attributes.append(
    field(number("vintage", 1000, 9999)),
    field(suggest("format")),
    field(suggest("grapes")),
    field(select("color", colors)),
    field(suggest("classification")),
    field(suggest("country")),
    field(suggest("region", values.country)),
    field(suggest("area", values.country)),
  );

  const position = p.position(placement, {
    rack,
    onQuantity: (n) => {
      submit.textContent = "Ajouter " + bottles(n);
      if (existing) after.textContent = bottles(quantity(wines[existing]) + n);
    },
  });
  placement.append(price, purchased);

  function show(id) {
    existing = id;
    const w = wines[id];
    heading.textContent = w ? "Déjà dans votre cave" : count === 1 ? "1 champ lu" : count + " champs lus";
    purchased.hidden = editor.hidden = attributes.hidden = Boolean(w);
    suggestionBox.hidden = Boolean(w) || !Object.keys(suggestions).length;
    known.hidden = summary.hidden = !w;
    if (w) {
      known.replaceChildren(
        el("small", {}, w.color + " · " + w.format + " cl"),
        el("b", {}, title(w)),
        el("span", {}, w.area || ""),
        button("Corriger la lecture", () => show(), "plain", "pencil-outline"),
      );
      summary.replaceChildren(
        el("div", {}, "En cave", el("strong", {}, bottles(quantity(w)))),
        el("div", {}, "Après ajout", after),
        el(
          "span",
          {},
          Object.entries(w.stock)
            .map(([key, n]) => racks[key].name + " × " + n)
            .join(" · "),
        ),
      );
    }
    candidates();
    position.selectWine(id);
  }
  const exact = !pending.size && identified && entries.find(([, w]) => same(values, w));
  show(exact?.[0]);
}

const extraKeys = ["start", "end", "service", "decant", "pairing", "rating", "notes"];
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

// Split the original wine and each proposal across the same groups of fields.
export function suggestionEditor(p, { dialog, form }, data, extra, origin) {
  const scoreForm = p.form([grid(...scoreKeys.map((key) => number(key, 0, 100)))]);
  const preview = el("div");
  const source = el("div");
  form.after(source);
  const showSource = () => source.replaceChildren(sourceLink(form.data.source_url?.trim()));
  form.addEventListener("value-changed", showSource);
  let profile = {};
  const read = () =>
    clean({
      ...form.data,
      ...extra.data,
      ...scoreForm.data,
      ...profile,
      source_url: form.data.source_url?.trim(),
      format: wineValue("format", form.data.format),
      grapes: wineValue("grapes", form.data.grapes),
    });
  function fill(values) {
    const rest = { ...values };
    const take = (keys) => {
      const result = {};
      for (const key of keys) {
        if (key in rest) result[key] = rest[key];
        delete rest[key];
      }
      return result;
    };
    extra.data = take(extraKeys);
    scoreForm.data = take(scoreKeys);
    profile = take(profileKeys);
    preview.replaceChildren(tasteProfile(profile));
    form.data = { ...rest, format: formValue("format", rest.format), grapes: formValue("grapes", rest.grapes) };
    origin();
    showSource();
  }
  fill(data);
  const status = el(
    "small",
    { ariaLive: "polite" },
    "Sous 50 %, le vin est écarté pour ce plat. Laissez vide pour le choix automatique.",
  );
  const section = el(
    "ha-expansion-panel",
    { className: "scan-suggestions score-editor", header: "Accords par plat (%)" },
    icon("silverware-fork-knife", "leading-icon"),
    status,
    scoreForm,
  );
  dialog.append(section, preview);

  const info = el("small", { ariaLive: "polite" });
  const complete = button("Compléter avec l’IA", () => request(true, info), "outlined", "creation");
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
    },
    "plain",
    "undo",
  );
  undo.ariaLabel = "Retirer les suggestions";
  undo.hidden = true;
  form.before(el("div", { className: "complete-wine" }, complete, info, review, undo));
  if (p.config.options.profile_task || p.config.options.label_task) section.append(estimate);
  else {
    complete.disabled = true;
    info.textContent = "Sélectionnez une tâche IA dans les réglages.";
  }
  const description = () => {
    const values = read();
    return Object.fromEntries(descriptors.filter((key) => key in values).map((key) => [key, values[key]]));
  };
  async function request(missing, message) {
    const wine = description();
    if (!wine.producer?.trim() && !(missing && wine.wine?.trim())) {
      message.textContent = "Indiquez le domaine.";
      return;
    }
    if (!missing && scoreKeys.every((key) => key in wine)) {
      message.textContent = "Tous les scores sont renseignés. Effacez un score pour le réestimer.";
      return;
    }
    complete.disabled = estimate.disabled = true;
    message.textContent = "Estimation en cours…";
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
    } catch {
      message.textContent = "Estimation indisponible. Réessayez ou continuez la saisie.";
    } finally {
      complete.disabled = estimate.disabled = false;
    }
  }
  return read;
}
