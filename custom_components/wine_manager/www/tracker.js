import { el, button, bottles, openCave, shortTitle } from "./inventory.js";

function preview(result) {
  const { count, bottles: total, photos, racks, duplicates, empty, missing, sample } = result;
  const stats = el("div", { className: "scan-stock" });
  for (const [label, value] of [
    ["Bouteilles", total],
    ["Références", count],
    ["Étiquettes", photos],
    ["Nouvelles clayettes", racks],
  ])
    stats.append(el("div", {}, label, el("strong", {}, String(value))));
  const notes = [];
  if (result.name_only) notes.push("Nom repris comme domaine · " + result.name_only);
  if (duplicates) notes.push("Déjà en cave · " + duplicates);
  if (empty) notes.push("Sans stock · " + empty);
  if (missing) notes.push("Photos indisponibles · " + missing);
  if (notes.length) stats.append(el("span", {}, notes.join("   •   ")));
  if (!count) return [stats, el("p", {}, "Aucune nouvelle référence à importer.")];
  const rows = el(
    "ha-expansion-panel",
    {
      className: "scan-suggestions",
      expanded: true,
      header: count > sample.length ? "Aperçu · " + sample.length + " sur " + count + " références" : "Aperçu de l’import",
    },
    ...sample.map(({ rack, quantity, ...wine }) =>
      el(
        "div",
        { className: "line" },
        el("span", {}, shortTitle(wine), el("small", {}, wine.color + " · " + rack)),
        el("b", {}, "× " + quantity),
      ),
    ),
  );
  return [stats, rows];
}

export function importTracker(p) {
  const { dialog, form, footer } = p.dialog("Importer Wine Tracker", "Annuler", true);
  const input = el("input", { type: "file", accept: ".zip,.csv", hidden: true });
  const choose = button("Choisir un fichier", () => input.click(), "outlined", "folder-open-outline");
  const name = el("small", {}, "ZIP de 100 Mo ou CSV de 8 Mo · 2 000 lignes max.");
  const summary = el("div", { ariaLive: "polite" });
  const sample = el("div", { className: "tracker-sample" });
  const close = footer.firstElementChild;
  const send = button("Importer", () => request(true), "accent");
  send.slot = "primaryAction";
  send.disabled = true;
  footer.append(send);
  form.schema = [{ name: "importPrices", selector: { boolean: {} } }];
  form.data = { importPrices: false };
  form.hidden = true;
  form.before(
    el(
      "div",
      { className: "file-import" },
      el(
        "p",
        {},
        "Choisissez le ZIP avec les étiquettes ou le CSV sans photos. Les vins déjà en cave seront ignorés.",
      ),
      choose,
      input,
      name,
      summary,
    ),
  );
  form.after(sample);
  let file, revision;
  input.onchange = () => {
    if (!input.files.length) return;
    file = input.files[0];
    input.value = "";
    revision = p.data.revision;
    name.textContent = file.name;
    form.data = { importPrices: false };
    request(false);
  };

  async function request(confirm) {
    if (choose.disabled || (confirm && send.disabled)) return;
    choose.disabled = send.disabled = true;
    form.hidden = true;
    dialog.querySelector("ha-alert[alert-type=error]")?.remove();
    if (confirm) close.textContent = "Fermer";
    sample.replaceChildren();
    summary.replaceChildren(confirm ? "Import en cours…" : "Lecture du fichier…");
    const query = new URLSearchParams({
      revision,
      confirm: confirm ? 1 : 0,
      prices: form.data.importPrices ? 1 : 0,
    });
    try {
      const response = await p._hass.fetchWithAuth("/api/wine_manager/import?" + query, {
        method: "POST",
        body: file,
        headers: { "Content-Type": "application/octet-stream" },
      });
      if (response.status === 413) {
        summary.replaceChildren();
        p.error(dialog, "Fichier trop volumineux. Essayez wines.csv sans les photos.");
        return;
      }
      const result = await response.json();
      if (confirm && response.ok) {
        if (dialog.open) {
          dialog.open = false;
          openCave(p);
        }
        p.notify(bottles(result.bottles) + " en plus dans la cave.");
      } else if (!dialog.open) {
        if (confirm) p.notify(result.message);
      } else if (!response.ok) {
        summary.replaceChildren();
        p.error(dialog, result.message || "Export illisible.");
      } else {
        const [stats, items] = preview(result);
        summary.replaceChildren(stats);
        sample.replaceChildren(items);
        form.hidden = send.disabled = !result.count;
      }
    } catch {
      summary.replaceChildren();
      p.error(
        dialog,
        confirm
          ? "Vérifiez le stock avant de réessayer."
          : "Lecture impossible. Vérifiez le fichier et la connexion.",
      );
    } finally {
      close.textContent = "Annuler";
      choose.disabled = false;
    }
  }
}
