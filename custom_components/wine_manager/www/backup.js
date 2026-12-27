import { el, button, bottles, openCave } from "./inventory.js";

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

function preview(data) {
  const stats = el("div", { className: "scan-stock" });
  for (const [label, value] of [
    ["Bouteilles", data.bottles],
    ["Références", data.wines],
    ["Clayettes", data.racks],
    ["Photos", data.photos],
  ])
    stats.append(el("div", {}, label, el("strong", {}, String(value))));
  const when = new Date(data.date).toLocaleString("fr-FR", { dateStyle: "medium", timeStyle: "short" });
  stats.append(el("span", {}, when + " · " + data.movements + (data.movements === 1 ? " mouvement" : " mouvements")));
  return stats;
}

export function importCellar(p) {
  const { dialog, form, footer } = p.dialog("Importer la cave", "Annuler", true);
  const input = el("input", { type: "file", accept: ".zip,application/zip", hidden: true });
  const choose = button("Choisir un fichier", () => input.click(), "outlined", "folder-open-outline");
  const name = el("small", {}, "ZIP Wine Manager · 512 Mo maximum");
  const summary = el("div", { ariaLive: "polite" });
  const send = button("Importer", () => request(true), "accent");
  send.slot = "primaryAction";
  send.disabled = true;
  footer.append(send);
  form.before(
    el(
      "div",
      { className: "file-import" },
      el("p", {}, "Restaurez les fiches, les clayettes, les photos et l’historique. Vos réglages Home Assistant restent inchangés."),
      input, choose, name, summary,
    ),
  );
  form.schema = [{ name: "replaceCellar", selector: { boolean: {} } }];
  form.hidden = true;
  form.addEventListener("value-changed", () => {
    send.disabled = choose.disabled || !form.data.replaceCellar;
  });
  let file, revision, replace;
  input.onchange = () => {
    if (!input.files.length) return;
    file = input.files[0];
    input.value = "";
    revision = p.data.revision;
    name.textContent = file.name;
    request(false);
  };

  async function request(confirm) {
    if (choose.disabled || (confirm && send.disabled)) return;
    choose.disabled = send.disabled = true;
    form.hidden = true;
    form.data = { replaceCellar: false };
    dialog.querySelector("ha-alert[alert-type=error]")?.remove();
    const action = confirm ? (replace ? "replace" : "restore") : "preview";
    summary.replaceChildren(confirm ? "Import en cours…" : "Vérification du ZIP…");
    footer.firstElementChild.textContent = confirm ? "Fermer" : "Annuler";
    try {
      const response = await p._hass.fetchWithAuth(endpoint + "?" + new URLSearchParams({ revision, action }), {
        method: "POST",
        body: file,
        headers: { "Content-Type": "application/octet-stream" },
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
        summary.replaceChildren(preview(result));
        replace = result.replace;
        send.lastChild.textContent = replace ? "Remplacer" : "Importer";
        send.disabled = replace;
        form.hidden = !replace;
        if (replace) summary.append(el("ha-alert", { alertType: "warning" },
          "La cave actuelle (" + bottles(p.stock.total) + ") sera remplacée. Cette action est irréversible.",
        ));
      }
    } catch {
      const message = confirm ? "Vérifiez le stock avant de réessayer." : "Lecture impossible. Vérifiez le ZIP et la connexion.";
      summary.replaceChildren();
      if (dialog.open) p.error(dialog, message);
      else if (confirm) p.notify(message);
    } finally {
      choose.disabled = false;
      footer.firstElementChild.textContent = "Annuler";
    }
  }
}
