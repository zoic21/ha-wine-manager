import { clean, fields } from "./forms.js";
import { bottles, el, icon, label, listItem } from "./inventory.js";
import { exportCellar, importCellar, nightlyBackups } from "./backup.js";
import { completeAll } from "./completion.js";
import { correctAll } from "./corrections.js";

const styles = { monogram: "Monogramme", engraving: "Gravure" };

function appearance(views, initial) {
  const view = el("ha-control-select", {
    label: fields.view,
    value: initial.view,
    options: Object.entries(views).map(([value, [label]]) => ({ value, label })),
  });
  const samples = el("div", { className: "label-samples", role: "radiogroup", ariaLabel: fields.label_style });
  for (const [value, name] of Object.entries(styles)) {
    const radio = el("input", { type: "radio", name: "label_style", value, checked: value === initial.label_style });
    const sample = label({ producer: "Clos Martin", color: "Rouge", vintage: 2022 });
    sample.classList.add(value);
    samples.append(el("label", {}, radio, sample, icon("check-circle"), name));
  }
  const content = el("div", { className: "appearance" }, fields.view, view, fields.label_style, samples);
  const read = () => ({ view: view.value, label_style: samples.querySelector(":checked").value });
  return { content, view, samples, read };
}

function tools(p, dialog, error) {
  const open = (show) => () => {
    if (!dialog.open) return;
    dialog.addEventListener("closed", () => show(p), { once: true });
    dialog.open = false;
  };
  const action = (name, hint, glyph, click) => {
    const item = listItem(name, () => { if (!item.disabled) click(); }, icon(glyph), icon("chevron-right"));
    item.wrapSupportingText = true;
    item.append(el("span", { slot: "supporting-text" }, hint));
    return item;
  };
  const complete = action("Compléter les fiches", "Choisir les champs à enrichir par IA", "creation", open(completeAll));
  const correct = action("Corriger les fiches", "Domaine, cuvée et région", "text-box-check-outline", open(correctAll));
  const backups = action("Sauvegardes automatiques", "Consulter et restaurer une copie", "backup-restore", open(nightlyBackups));
  const download = action("Exporter la cave", "Télécharger un fichier JSON", "download-outline", () => exportCellar(p, download, error));
  const restore = action("Importer la cave", "Choisir un fichier JSON", "upload-outline", open(importCellar));
  const notice = el("small", { hidden: true }, "Enregistrez les réglages avant de modifier la cave.");
  const content = el("div", { className: "cellar-tools" }, notice,
    el("h3", {}, "Traitement des vins"),
    el("ha-list-nav", { ariaLabel: "Traitement des vins" }, complete, correct),
    el("h3", {}, "Données de la cave"),
    el("ha-list-nav", { ariaLabel: "Données de la cave" }, backups, download, restore));
  const lock = (changed) => {
    complete.disabled = correct.disabled = backups.disabled = restore.disabled = changed;
    notice.hidden = !changed;
  };
  return { content, lock };
}

function settingsSections(p, dialog, schema, start, save, error) {
  const initial = { view: "grid", label_style: "engraving", show_conditions: true, ...p.config.options };
  const display = appearance(p.views, initial);
  const form = (names) => p.form(
    names.map((name) => schema.find((field) => field.name === name)),
    clean(Object.fromEntries(names.map((name) => [name, initial[name]]))),
  );
  const cave = form(["capacity", "temperature", "humidity", "show_conditions"]);
  const ai = form(["sommelier_agent", "label_task", "profile_task"]);
  ai.computeHelper = ({ name }) => ({
    sommelier_agent: "Choisissez un agent sans contrôle de la maison.",
    profile_task: "Si ce champ est vide, la tâche des étiquettes prend le relais.",
  })[name];
  const actions = tools(p, dialog, error);
  const group = el("div", { className: "settings-sections", hidden: true });
  const section = (header, glyph, content) => {
    const title = el("span", { slot: "header" }, header, el("small"));
    const panel = el("ha-expansion-panel", { outlined: true },
      icon(glyph, "leading-icon"), title, content);
    group.append(panel);
    return panel;
  };
  const appearancePanel = section("Affichage", "view-grid-outline", display.content);
  const cavePanel = section("Cave et capteurs", "thermometer", cave);
  const aiPanel = section("Intelligence artificielle", "creation", ai);
  const toolsPanel = section("Outils de la cave", "layers-outline", actions.content);
  const summarize = (panel, text) => { panel.querySelector("[slot=header] small").textContent = text; };
  summarize(toolsPanel, "Fiches · Sauvegardes · Import et export");
  // HA commits an entity only when its picker finishes closing. Collapsing
  // its section sooner removes the picker from view and cancels that event.
  let current;
  const expand = (selected) => {
    current = selected;
    for (const panel of group.children) {
      if (!panel.noCollapse) panel.expanded = panel === selected;
    }
  };
  expand(start === "ai" ? aiPanel : appearancePanel);
  group.addEventListener("expanded-changed", ({ target, detail }) => {
    if (detail.expanded && target.parentNode === group) expand(target);
  });
  for (const panel of [cavePanel, aiPanel]) {
    panel.addEventListener("picker-opened", () => {
      panel.noCollapse = true;
      refresh();
    });
    panel.addEventListener("picker-closed", () => {
      panel.noCollapse = false;
      if (panel !== current) panel.expanded = false;
      refresh();
    });
  }
  const read = () => clean({ ...display.read(), ...cave.data, ...ai.data });
  const refresh = () => {
    const data = read();
    const changed = schema.some(({ name }) => data[name] !== initial[name]);
    const picking = cavePanel.noCollapse || aiPanel.noCollapse;
    save.disabled = picking || !changed;
    actions.lock(picking || changed);
    error.hidden = true;
    summarize(appearancePanel, p.views[data.view][0] + " · " + styles[data.label_style]);
    summarize(cavePanel, [
      data.capacity && bottles(data.capacity),
      data.temperature && "Température",
      data.humidity && "Humidité",
    ].filter(Boolean).join(" · ") || "Aucun capteur configuré");
    summarize(aiPanel, [
      data.sommelier_agent && "Sommelier",
      data.label_task && "Lecture des étiquettes",
      data.profile_task && "Fiches et accords",
    ].filter(Boolean).join(" · ") || "Aucun service configuré");
  };
  for (const control of [cave, ai, display.view]) control.addEventListener("value-changed", refresh);
  display.samples.addEventListener("change", refresh);
  refresh();
  return { group, read, showCapacity: () => expand(cavePanel) };
}

export async function settingsDialog(p, start = "display") {
  const { dialog, form, footer } = p.dialog("Réglages", "Annuler");
  dialog.classList.add("settings-dialog");
  const loading = el("div", { className: "settings-loading", role: "status" },
    el("ha-spinner", { size: "medium" }), "Chargement des réglages…");
  const error = el("ha-alert", { alertType: "error", hidden: true });
  const save = el("ha-button", { appearance: "accent", slot: "primaryAction", disabled: true }, "Enregistrer");
  form.replaceWith(error, loading);
  footer.append(save);
  const endpoint = "config/config_entries/options/flow";
  let timeout;
  try {
    const step = await p._hass.callApi("POST", endpoint, { handler: p.config.entry_id });
    const url = endpoint + "/" + step.flow_id;
    const cancel = () => {
      if (p.cancelFlow === cancel) p.cancelFlow = undefined;
      p._hass.callApi("DELETE", url).catch(() => {});
    };
    if (!dialog.isConnected || !dialog.open) return cancel();
    p.cancelFlow = cancel;
    dialog.addEventListener("closed", cancel, { once: true });
    const { group, read, showCapacity } = settingsSections(p, dialog, step.data_schema, start, save, error);
    loading.after(group);
    // Let Home Assistant load the native selectors before showing the sheet.
    await Promise.race([
      Promise.all(["number", "entity", "boolean"].map((type) => customElements.whenDefined("ha-selector-" + type))),
      new Promise((_, reject) => { timeout = setTimeout(reject, 15000); }),
    ]);
    if (!dialog.isConnected || !dialog.open) return;
    group.hidden = false;
    save.onclick = async () => {
      if (save.disabled) return;
      save.disabled = true;
      group.inert = true;
      try {
        const result = await p._hass.callApi("POST", url, read());
        if (result.type === "create_entry") {
          dialog.removeEventListener("closed", cancel);
          if (p.cancelFlow === cancel) p.cancelFlow = undefined;
          dialog.open = false;
          return;
        }
        showCapacity();
        const issue = result.errors?.capacity;
        error.textContent = issue === "stock_unconfirmed"
          ? "Rechargez Wine Manager et vérifiez le stock avant de modifier la capacité."
          : issue === "capacity_below_stock"
            ? "La capacité est inférieure au stock actuel."
            : "Indiquez un nombre entier positif pour la capacité.";
      } catch {
        error.textContent = "Enregistrement impossible. Vérifiez les réglages et la connexion.";
      }
      group.inert = false;
      error.hidden = false;
      error.scrollIntoView({ block: "nearest" });
      save.disabled = false;
    };
  } catch {
    error.textContent = "Impossible de charger les réglages. Fermez puis réessayez.";
    error.hidden = false;
  } finally {
    clearTimeout(timeout);
    loading.remove();
  }
}
