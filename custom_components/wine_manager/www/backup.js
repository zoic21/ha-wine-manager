import { el, button, bottles, icon, listItem, openCave } from "./inventory.js";

const endpoint = "/api/wine_manager/backup";

export async function exportCellar(p, download, error) {
  if (download.disabled) return;
  error.hidden = true;
  download.disabled = true;
  download.headline = "Export en cours…";
  try {
    const response = await p._hass.fetchWithAuth(endpoint);
    if (!response.ok) return failed((await response.json()).message);
    const filename = response.headers.get("Content-Disposition")?.match(/filename="([^"]+)"/)?.[1];
    const href = URL.createObjectURL(await response.blob());
    const link = el("a", { href, download: filename || "wine-manager.json" });
    link.click();
    setTimeout(() => URL.revokeObjectURL(href), 60000);
  } catch {
    failed("Export impossible. Vérifiez la connexion.");
  } finally {
    download.disabled = false;
    download.headline = "Exporter la cave";
  }

  function failed(message) {
    if (!error.isConnected) return p.notify(message);
    error.textContent = message;
    error.hidden = false;
    error.scrollIntoView({ block: "nearest" });
  }
}

const localDate = (day) =>
  new Date(day + "T12:00:00").toLocaleDateString("fr-FR", { dateStyle: "long" });

function preview(data) {
  const stats = el("div", { className: "scan-stock" });
  for (const [label, value] of [
    ["Bouteilles", data.bottles],
    ["Références", data.wines],
    [data.cabinets > 1 ? "Clayettes (" + data.cabinets + " racks)" : "Clayettes", data.racks],
    ["Mouvements", data.movements],
  ])
    stats.append(el("div", {}, label, el("strong", {}, String(value))));
  if (data.date.length > 10) {
    const when = new Date(data.date).toLocaleString("fr-FR", { dateStyle: "medium", timeStyle: "short" });
    stats.append(el("span", {}, when));
  }
  return stats;
}

export function importCellar(p) {
  const { source, inspect } = restoreDialog(p, "Importer la cave", "Importer");
  const input = el("input", { type: "file", accept: ".json,application/json", hidden: true });
  const choose = button("Choisir un fichier", () => input.click(), "outlined", "folder-open-outline");
  const name = el("small", {}, "JSON Wine Manager v2 · 32 Mo maximum");
  source.append(input, choose, name);
  input.onchange = () => {
    const file = input.files[0];
    if (!file) return;
    input.value = "";
    name.textContent = file.name;
    inspect({ file });
  };
}

export function nightlyBackups(p) {
  const { source, inspect } = restoreDialog(p, "Sauvegardes automatiques", "Restaurer");
  const dates = el("div", { ariaLive: "polite" });
  source.append(
    el("p", {}, "Chaque nuit à 3 h si la cave contient des bouteilles. Les trois dernières copies sont conservées."),
    dates,
  );
  load();

  async function load() {
    dates.replaceChildren("Chargement des sauvegardes…");
    try {
      const response = await p._hass.fetchWithAuth(endpoint + "?nightly=1");
      if (!response.ok) throw new Error();
      const { dates: days } = await response.json();
      if (!source.isConnected) return;
      if (!days.length) {
        dates.replaceChildren(el("ha-alert", { alertType: "info" }, "Aucune sauvegarde disponible pour le moment."));
        return;
      }
      const list = el("ha-list-nav", { className: "nightly", ariaLabel: "Copies disponibles" });
      const select = (day) => {
        if (source.inert) return;
        for (const item of list.children) item.ariaCurrent = String(item.dataset.day === day);
        inspect({ day });
      };
      for (const day of days) {
        const item = listItem(localDate(day), () => select(day), icon("calendar-outline"), icon("check-circle"));
        item.dataset.day = day;
        list.append(item);
      }
      dates.replaceChildren(list);
      select(days[0]);
    } catch {
      dates.replaceChildren(
        el("ha-alert", { alertType: "error" }, "Impossible de charger les sauvegardes."),
        button("Réessayer", load, "outlined", "refresh"),
      );
    }
  }
}

// A file and a local copy share the same preview, revision check and confirmation.
function restoreDialog(p, title, actionLabel) {
  const { dialog, form, footer } = p.dialog(title, "Annuler", true);
  const source = el("div");
  const summary = el("div", { ariaLive: "polite" });
  const send = button(actionLabel, () => request(true), "accent");
  send.slot = "primaryAction";
  send.disabled = true;
  footer.append(send);
  form.before(el("div", { className: "file-import" }, source, summary));
  form.schema = [{ name: "replaceCellar", selector: { boolean: {} } }];
  form.hidden = true;
  form.addEventListener("value-changed", () => {
    send.disabled = source.inert || form.hidden || !form.data.replaceCellar;
  });
  let selection, replace;
  function inspect(value) {
    if (source.inert || !dialog.open) return;
    selection = { ...value, revision: p.data.revision };
    request(false);
  }

  async function request(confirm) {
    if (source.inert || !dialog.open || (confirm && send.disabled)) return;
    const { day, file, revision } = selection;
    source.inert = send.disabled = true;
    form.hidden = true;
    form.data = { replaceCellar: false };
    dialog.querySelector("ha-alert[alert-type=error]")?.remove();
    const action = confirm ? (replace ? "replace" : "restore") : "preview";
    summary.replaceChildren(confirm ? "Restauration en cours…" : "Vérification de la sauvegarde…");
    footer.firstElementChild.textContent = confirm ? "Fermer" : "Annuler";
    try {
      const params = new URLSearchParams({ revision, action });
      if (day) params.set("day", day);
      const response = await p._hass.fetchWithAuth(endpoint + "?" + params, {
        method: "POST",
        body: file,
        headers: file ? { "Content-Type": "application/json" } : {},
      });
      const result = response.status === 413 ? { message: "Fichier trop volumineux." } : await response.json();
      if (!response.ok) {
        summary.replaceChildren();
        if (dialog.open) p.error(dialog, result.message || "Sauvegarde invalide.");
        else if (confirm) p.notify(result.message);
      } else if (confirm) {
        if (dialog.open) {
          dialog.open = false;
          openCave(p);
        }
        p.notify("Cave restaurée · " + bottles(result.bottles));
      } else if (dialog.open) {
        summary.replaceChildren();
        if (day) summary.append(el("h3", {}, "Copie du " + localDate(day)));
        summary.append(preview(result));
        replace = result.replace;
        send.lastChild.textContent = file && replace ? "Remplacer" : actionLabel;
        send.disabled = replace;
        form.hidden = !replace;
        if (replace) summary.append(el("ha-alert", { alertType: "warning" },
          "La cave actuelle (" + bottles(p.stock.total) + ") et son historique seront remplacés. Cette action est irréversible.",
        ));
      }
    } catch {
      const message = confirm ? "Vérifiez le stock avant de réessayer." : "Lecture impossible. Vérifiez la sauvegarde et la connexion.";
      summary.replaceChildren();
      if (dialog.open) p.error(dialog, message);
      else if (confirm) p.notify(message);
    } finally {
      source.inert = false;
      footer.firstElementChild.textContent = "Annuler";
    }
  }
  return { source, inspect };
}
