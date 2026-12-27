import { el, button, bottles, openCave } from "./inventory.js";
import { select } from "./forms.js";

const endpoint = "/api/wine_manager/backup";

export async function exportCellar(p, download, error) {
  if (download.disabled) return;
  error.hidden = true;
  download.disabled = true;
  download.lastChild.textContent = "Export en cours…";
  try {
    const response = await p._hass.fetchWithAuth(endpoint);
    if (!response.ok) return failed((await response.json()).message);
    const filename = response.headers.get("Content-Disposition")?.match(/filename="([^"]+)"/)?.[1];
    const href = URL.createObjectURL(await response.blob());
    const link = el("a", { href, download: filename || "wine-manager.zip" });
    link.click();
    setTimeout(() => URL.revokeObjectURL(href), 60000);
  } catch {
    failed("Export impossible. Vérifiez la connexion.");
  } finally {
    download.disabled = false;
    download.lastChild.textContent = "Exporter la cave";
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
    ["Clayettes", data.racks],
    ["Photos", data.photos],
  ])
    stats.append(el("div", {}, label, el("strong", {}, String(value))));
  const when = data.date.length === 10
    ? localDate(data.date)
    : new Date(data.date).toLocaleString("fr-FR", { dateStyle: "medium", timeStyle: "short" });
  stats.append(el("span", {}, when + " · " + data.movements + (data.movements === 1 ? " mouvement" : " mouvements")));
  return stats;
}

export function importCellar(p) {
  const { dialog, form, footer } = p.dialog("Importer la cave", "Annuler", true);
  const input = el("input", { type: "file", accept: ".zip,application/zip", hidden: true });
  const choose = button("Choisir un fichier", () => input.click(), "outlined", "folder-open-outline");
  const zipHint = "ZIP Wine Manager · 512 Mo maximum";
  const name = el("small", {}, zipHint);
  const nights = el("div", { className: "nightly" });
  const summary = el("div", { ariaLive: "polite" });
  const send = button("Importer", () => request(true), "accent");
  send.slot = "primaryAction";
  send.disabled = true;
  footer.append(send);
  form.before(
    el(
      "div",
      { className: "file-import" },
      nights,
      input, choose, name, summary,
    ),
  );
  form.schema = [{ name: "replaceCellar", selector: { boolean: {} } }];
  form.hidden = true;
  form.addEventListener("value-changed", () => {
    send.disabled = choose.disabled || !form.data.replaceCellar;
  });
  let file, day, picker, revision, replace;
  showDates();

  async function showDates() {
    try {
      const response = await p._hass.fetchWithAuth(endpoint + "?nightly=1");
      const { dates } = await response.json();
      if (!dialog.open) return;
      if (!dates.length) {
        nights.append(el("p", {}, "La première sauvegarde automatique aura lieu à 3 h si la cave contient des bouteilles."));
        return;
      }
      const options = dates.map((value) => ({ value, label: localDate(value) }));
      picker = p.form([{ ...select("nightlyBackup", options), required: false }]);
      picker.addEventListener("value-changed", () => {
        if (choose.disabled) return;
        day = picker.data.nightlyBackup;
        file = undefined;
        name.textContent = zipHint;
        if (!day) {
          summary.replaceChildren();
          form.hidden = send.disabled = true;
          return;
        }
        request(false);
      });
      nights.append(picker, el("p", {}, "Sauvegarde chaque nuit à 3 h. Si la cave est vide, les trois dernières copies restent intactes."));
    } catch {
      nights.append(el("p", {}, "Sauvegardes automatiques indisponibles."));
    }
  }

  input.onchange = () => {
    if (!input.files.length) return;
    day = undefined;
    if (picker) picker.data = {};
    file = input.files[0];
    input.value = "";
    name.textContent = file.name;
    request(false);
  };

  async function request(confirm) {
    if (choose.disabled || (confirm && send.disabled)) return;
    if (!confirm) revision = p.data.revision;
    choose.disabled = send.disabled = nights.inert = true;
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
        headers: { "Content-Type": "application/octet-stream" },
      });
      const result = response.status === 413 ? { message: "Fichier trop volumineux." } : await response.json();
      if (!response.ok) {
        if (day) picker.data = {};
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
        summary.replaceChildren(preview(result));
        if (result.missing) summary.append(el("ha-alert", { alertType: "warning" },
          "Photos indisponibles · " + result.missing + ". Les fiches seront restaurées sans ces photos.",
        ));
        replace = result.replace;
        send.lastChild.textContent = replace ? "Remplacer" : "Importer";
        send.disabled = replace;
        form.hidden = !replace;
        if (replace) summary.append(el("ha-alert", { alertType: "warning" },
          "La cave actuelle (" + bottles(p.stock.total) + ") sera remplacée. Cette action est irréversible.",
        ));
      }
    } catch {
      if (day) picker.data = {};
      const message = confirm ? "Vérifiez le stock avant de réessayer." : "Lecture impossible. Vérifiez la sauvegarde et la connexion.";
      summary.replaceChildren();
      if (dialog.open) p.error(dialog, message);
      else if (confirm) p.notify(message);
    } finally {
      choose.disabled = nights.inert = false;
      footer.firstElementChild.textContent = "Annuler";
    }
  }
}
