// Camera frames and gallery files stay in the browser until the user chooses to read or save.
import { el, icon, button, iconButton, bottles, colors, description, quantity, detail } from "./inventory.js";
import { fields, scores, clean, number, select, text, grid } from "./forms.js";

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
const normal = (value) => (value || "").normalize("NFC").trim().replace(/\s+/g, " ").toLowerCase();
function same(a, b) {
  return (
    normal(a.wine) === normal(b.wine) &&
    normal(a.producer) === normal(b.producer) &&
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
  let existing;
  const pending = new Set(uncertain);
  const title = el("strong");
  const again = button(
    "Reprendre",
    () => {
      dialog.open = false;
      scan(p, rack);
    },
    "plain",
    "camera-outline",
  );
  const header = el("div", { className: "line scan-header" }, title, again);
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
  const optIn = p.form([{ name: "useSuggestions", selector: { boolean: {} } }], { useSuggestions: false });
  const suggestionBox = el(
    "details",
    { className: "scan-suggestions" },
    el("summary", {}, icon("creation"), "Suggestions de l’IA"),
    ...Object.entries(suggestions).map(([key, v]) =>
      el(
        "div",
        { className: "line" },
        el("span", {}, fields[key]),
        el("b", {}, key in scores ? v + " %" : String(v)),
      ),
    ),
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
    const wine = clean({ ...values, ...(optIn.data.useSuggestions ? suggestions : {}), ...cost });
    if (!existing) {
      if (!wine.wine?.trim() || !wine.color || !wine.format)
        return p.error(dialog, "Indiquez la cuvée, le type et le format.");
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
      detail(p, id, { revision: updated, quantity: args.quantity, rack: args.rack, uploaded: change.wine?.image });
    }
  });

  function candidates() {
    submit.disabled = pending.size > 0;
    matches.replaceChildren();
    if (existing || !values.wine?.trim()) return;
    const likely = entries.filter(
      ([, wine]) =>
        normal(wine.wine) === normal(values.wine) &&
        (!values.vintage || pending.has("vintage") || values.vintage === wine.vintage) &&
        (!values.format || pending.has("format") || values.format === wine.format),
    );
    if (!likely.length) return;
    matches.append(el("strong", {}, "Référence possible en cave"));
    for (const [id, w] of likely) {
      const use = button("Compléter ce stock", () => show(id), "outlined", "plus");
      use.disabled = !!pending.size;
      matches.append(el("div", {}, description(w) + " · " + bottles(quantity(w))), use);
    }
  }

  function field(schema) {
    const key = schema.name;
    const input = p.form([schema], clean({ [key]: values[key] }));
    if (key === "wine" || key === "format") input.computeLabel = () => fields[key] + " *";
    const wrap = el("div", {}, input);
    const check = () => {
      pending.delete(key);
      warn.remove();
      candidates();
    };
    const warn = el("div", { className: "scan-warning" }, fields[key] + " à vérifier", button("Confirmer", check));
    if (pending.has(key)) wrap.append(warn);
    input.addEventListener("value-changed", () => {
      values[key] = input.data[key];
      check();
    });
    return wrap;
  }
  editor.append(field(text("wine")), field(text("producer")));
  attributes.append(
    field(text("area")),
    field(text("region")),
    field(number("vintage", 1000, 9999)),
    field(select("color", colors)),
    field(number("format", 1, 10000, 0.5)),
    field(text("grapes")),
  );

  const position = p.position(placement, {
    rack,
    onQuantity: (n) => {
      submit.textContent = "Ajouter " + bottles(n);
      if (existing) after.textContent = bottles(quantity(wines[existing]) + n);
    },
  });
  placement.append(price);

  function show(id) {
    existing = id;
    const w = wines[id];
    const count = Object.keys(clean(values)).length;
    title.textContent = w ? "Déjà dans votre cave" : count === 1 ? "1 champ lu" : count + " champs lus";
    editor.hidden = attributes.hidden = Boolean(w);
    suggestionBox.hidden = Boolean(w) || !Object.keys(suggestions).length;
    known.hidden = summary.hidden = !w;
    if (w) {
      known.replaceChildren(
        el("small", {}, w.color + " · " + w.format + " cl"),
        el("b", {}, w.wine + " " + (w.vintage || "NM")),
        el("span", {}, w.area || ""),
        el("span", {}, w.producer || ""),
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
  const exact =
    !pending.size &&
    values.producer &&
    values.vintage &&
    values.format &&
    entries.find(([, w]) => same(values, w) && (!values.color || values.color === w.color));
  show(exact?.[0]);
}

// The same four optional values work for new wines and existing inventory.
export function scoreEditor(p, box, data, extra) {
  const values = {};
  for (const key of Object.keys(scores)) {
    if (data[key] != null) values[key] = data[key];
    delete data[key];
  }
  const form = p.form([grid(...Object.keys(scores).map((key) => number(key, 0, 100)))], values);
  const section = el(
    "details",
    { className: "scan-suggestions score-editor" },
    el("summary", {}, icon("silverware-fork-knife"), "Accords par plat (%)"),
    el("small", {}, "De 0 à 100. Sous 50, le vin est écarté pour ce plat. Laissez vide pour le choix automatique."),
    form,
  );
  if (p.config.options.label_task) {
    const status = el("small", { ariaLive: "polite" });
    const estimate = button(
      "Estimer avec l’IA",
      async () => {
        const profile = () => {
          const { wine, producer, vintage, color, area, region } = box.form.data;
          const { grapes, pairing } = extra.data;
          return clean({ wine, producer, vintage, color, area, region, grapes, pairing });
        };
        const wine = profile();
        if (!wine.wine?.trim()) {
          status.textContent = "Indiquez la cuvée.";
          return;
        }
        const before = JSON.stringify([wine, form.data]);
        estimate.disabled = true;
        status.textContent = "Estimation en cours…";
        try {
          const result = await p._hass.callWS({ type: "wine_manager/estimate_scores", profile: wine });
          if (before !== JSON.stringify([profile(), form.data])) {
            status.textContent = "Fiche modifiée. Relancez l’estimation.";
            return;
          }
          form.data = { ...form.data, ...result };
          status.textContent = "Vérifiez les scores avant d’enregistrer.";
        } catch {
          status.textContent = "Estimation indisponible. Saisissez les scores ou réessayez.";
        } finally {
          estimate.disabled = false;
        }
      },
      "outlined",
      "creation",
    );
    section.append(estimate, status);
  }
  box.dialog.append(section);
  return form;
}
