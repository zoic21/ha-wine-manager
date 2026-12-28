// Camera frames and gallery files stay in the browser until the user requests a reading.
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
  rackName,
  tasteProfile,
} from "./inventory.js";
import { wineFields, formValue, wineValue } from "./catalog.js";
import { fields, scores, taste, clean, number, select, remarkField } from "./forms.js";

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

async function cropBlob(canvas) {
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.9));
  if (!blob) throw Error();
  return blob;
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
    picker.click();
  }
  picker.onchange = async () => {
    const file = picker.files[0];
    picker.value = "";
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
    () => {
      if (!active()) return;
      stop();
      dialog.open = false;
      p.editor(null, rack);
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
        const blob = await cropBlob(canvas);
        const response = await p._hass.fetchWithAuth("/api/wine_manager/scan?entity=" + encodeURIComponent(task), {
          method: "POST",
          body: blob,
          signal: abort.signal,
        });
        const result = await response.json();
        if (!active()) return;
        if (!response.ok || !Object.keys(result.fields).length) {
          info.textContent = result.message || "Aucune mention lisible. Reprenez la photo ou saisissez le vin.";
          return;
        }
        dialog.open = false;
        review(p, rack, result);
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
          p.settings("ai");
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
export function signature(w) {
  const wine = normal(w.wine);
  return JSON.stringify([normal(w.producer), wine, w.color, wine ? null : normal(w.area), w.vintage, w.format]);
}
function same(a, b) {
  return signature(a) === signature(b);
}

// The editor defaults to 75 cl. Only the original reading can establish a certain match.
function exactReference(entries, values, pending) {
  if (pending.size || !values.producer || !values.wine || !values.color || !values.vintage || !values.format) return;
  return entries.find(([, wine]) => same(values, wine))?.[0];
}

function possibleReferences(entries, values, pending, formatKnown) {
  const producer = normal(values.producer);
  const cuvee = normal(values.wine);
  if (!producer && !cuvee) return [];
  return entries.filter(([, wine]) => {
    if (values.color && !pending.has("color") && values.color !== wine.color) return false;
    if (values.vintage && !pending.has("vintage") && values.vintage !== wine.vintage) return false;
    if (formatKnown && !pending.has("format") && values.format !== wine.format) return false;
    if (producer && wine.producer) {
      return producer === normal(wine.producer) && (!cuvee || !wine.wine || cuvee === normal(wine.wine));
    }
    return cuvee && cuvee === normal(wine.wine);
  });
}

function suggestionsFor(scanned, originalVintage, vintage) {
  const suggestions = { ...scanned };
  if (originalVintage !== vintage) {
    delete suggestions.start;
    delete suggestions.end;
  }
  return suggestions;
}

function scanCommand(entries, existing, args, values, suggestions, price, remark) {
  const cost = clean(price);
  if (existing) return { change: { action: "add", id: existing, ...args, ...cost } };
  const wine = clean({ ...values, ...suggestions, ...cost, ...remark });
  if (!wine.producer?.trim()) return { error: "Indiquez le domaine." };
  if (!wine.color) return { error: "Choisissez le type de vin." };
  if (!wine.format) return { error: "Indiquez un format entre 1 et 10 000 cl." };
  if (entries.some(([, w]) => same(wine, w)))
    return { error: "Ce vin existe déjà. Sélectionnez sa fiche pour compléter le stock." };
  return { change: { action: "create", wine, ...args } };
}

function review(p, rack, { fields: values, uncertain, suggestions: scanned }) {
  const box = p.dialog("Ajouter un vin", "Annuler", true);
  const { dialog, form } = box;
  form.remove();
  const { revision, wines, racks } = p.data;
  const entries = Object.entries(wines);
  const count = Object.keys(values).length;
  const pending = new Set(uncertain);
  let existing = exactReference(entries, values, pending);
  let formatKnown = values.format != null;
  values.format ??= 75;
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
  const editor = el("div", { className: "scan-fields" });
  const known = el("div", { className: "scan-known" });
  const attributes = el("div", { className: "scan-fields attributes" });
  const matches = el("div", { className: "scan-matches" });
  const summary = el("div", { className: "scan-stock" });
  const after = el("strong");
  const placement = el("div", { className: "scan-placement" });
  const price = p.form([number("price", 0, 1000000, 0.01)]);
  const remark = p.form([remarkField]);
  remark.className = "scan-remark";
  const optIn = p.form([{ name: "useSuggestions", selector: { boolean: {} } }], { useSuggestions: false });
  const vintage = values.vintage;
  let suggestions;
  const suggestionBox = el("ha-expansion-panel", { className: "scan-suggestions", header: "Suggestions de l’IA" });
  function showSuggestions() {
    suggestions = suggestionsFor(scanned, vintage, values.vintage);
    suggestionBox.hidden = Boolean(existing) || !Object.keys(suggestions).length;
    suggestionBox.replaceChildren(icon("creation", "leading-icon"));
    for (const [key, v] of Object.entries(suggestions)) {
      if (key in taste || key === "aromas") continue;
      suggestionBox.append(el("div", { className: "line" },
        el("span", {}, fields[key]), el("b", {}, key in scores ? v + " %" : String(v))));
    }
    suggestionBox.append(tasteProfile(suggestions), optIn);
  }
  dialog.append(
    header,
    editor,
    known,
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
    const { change, error } = scanCommand(
      entries, existing, args, values, optIn.data.useSuggestions ? suggestions : {}, price.data, remark.data,
    );
    if (error) return p.error(dialog, error);
    const updated = await p.save(change, revision, dialog);
    if (!updated || p.data.revision !== updated || !p.isConnected) return;
    const id = existing || Object.keys(p.data.wines).find((key) => !wines[key]);
    if (id) p.details(id, { revision: updated, quantity: args.quantity, rack: args.rack });
  });

  function candidates() {
    submit.disabled = pending.size > 0;
    matches.replaceChildren();
    if (existing) return;
    const likely = possibleReferences(entries, values, pending, formatKnown);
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
      if (key === "vintage") showSuggestions();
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
  placement.append(price, remark);

  function show(id) {
    existing = id;
    const w = wines[id];
    heading.textContent = w ? "Déjà dans votre cave" : count === 1 ? "1 champ lu" : count + " champs lus";
    editor.hidden = attributes.hidden = remark.hidden = Boolean(w);
    showSuggestions();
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
          p.locations(w.stock)
            .map((key) => rackName(racks[key]) + " × " + w.stock[key])
            .join(" · "),
        ),
      );
    }
    candidates();
    position.selectWine(id);
  }
  show(existing);
}
