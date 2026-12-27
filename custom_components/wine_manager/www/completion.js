import { el, button, icon, shortTitle } from "./inventory.js";

const count = (n, label) => n + " " + label + (n > 1 ? "s" : "");

export function completeAll(p) {
  const { dialog, form, footer } = p.dialog("Compléter avec l’IA", "Fermer");
  const body = el("div", { className: "completion", ariaLive: "polite" }, "Lecture de la cave…");
  form.replaceWith(body);
  const primary = button("", null, "accent");
  primary.slot = "primaryAction";
  let timer, lastProgress, request = 0;
  dialog.addEventListener("closed", () => clearTimeout(timer));
  refresh();

  function action(label, onclick, disabled = false) {
    primary.textContent = label;
    primary.disabled = disabled;
    primary.onclick = (event) => {
      if (primary.disabled || event.detail > 1) return;
      primary.disabled = true;
      onclick();
    };
    if (!primary.isConnected) footer.append(primary);
  }

  async function refresh(command = "status", params = {}, preview = false) {
    clearTimeout(timer);
    const id = ++request;
    try {
      const state = await p._hass.callWS({ type: "wine_manager/complete_all", action: command, ...params });
      if (id !== request || !dialog.open || !dialog.isConnected) return;
      if (state.running) {
        running(state);
        timer = setTimeout(() => dialog.isConnected && dialog.open && refresh(), 1000);
      } else if (state.total && !preview) {
        result(state);
      } else {
        confirm(state);
      }
    } catch (err) {
      if (id !== request || !dialog.isConnected) return;
      lastProgress = undefined;
      const message = err.code === "invalid" ? err.message : "Suivi indisponible. Vérifiez la connexion.";
      body.replaceChildren(el("ha-alert", { alertType: "error" }, message));
      action("Actualiser", () => refresh());
    }
  }

  function confirm({ token, revision, configured, available, exhausted }) {
    primary.remove();
    if (!configured) return body.replaceChildren("Choisissez une tâche IA pour les fiches ou les étiquettes dans les réglages.");
    if (!available) return body.replaceChildren("Aucune fiche à compléter.");
    const extra = exhausted ? " dont " + exhausted + " sans stock" : "";
    body.replaceChildren(
      el("div", { className: "choice" }, icon("creation"), el("strong", {}, count(available, "fiche") + " à compléter" + extra)),
      el("div", {}, "L’IA remplira uniquement les champs vides. Les résultats seront enregistrés automatiquement, sans modifier le stock."),
      el("small", {}, "Une demande par fiche, même pour plusieurs bouteilles. Le fournisseur peut facturer les demandes et les recherches web."),
    );
    action("Lancer", () => refresh("start", { token, revision }));
  }

  function running({ token, total, current, done, stopped }) {
    // Keep the live region and focused button in place while the same request runs.
    const progress = [token, current, done, stopped].join("/");
    if (progress === lastProgress) return;
    lastProgress = progress;
    const wine = p.data.wines[current];
    body.replaceChildren(
      el("strong", {}, (stopped ? "Arrêt après la fiche en cours" : "Fiches traitées") + " · " + done + " / " + total),
      el("progress", { value: done, max: total, ariaLabel: "Fiches traitées" }),
      el("span", {}, done === total ? "Enregistrement…" : wine ? shortTitle(wine) : "Préparation…"),
      el("small", {}, "Vous pouvez fermer cette fenêtre et revenir ici pour suivre l’avancement."),
    );
    action("Arrêter", () => refresh("stop", { token }), stopped);
  }

  function result({ stopped, error, done, total, updated, failed, skipped, available }) {
    const status = error ? "Traitement interrompu" : stopped ? "Traitement arrêté" : "Traitement terminé";
    body.replaceChildren(
      el("strong", {}, status + " · " + done + " / " + total),
      el("div", {}, count(updated, "fiche") + (updated > 1 ? " enrichies" : " enrichie")),
    );
    if (failed) body.append(el("small", {}, count(failed, "erreur") + " de la tâche IA."));
    if (skipped) {
      const label = count(skipped, "fiche") + (skipped > 1 ? " ignorées" : " ignorée");
      body.append(el("small", {}, label + " (modification, doublon ou domaine manquant)."));
    }
    if (error) body.append(el("ha-alert", { alertType: "error" }, error));
    else if (done > updated + failed + skipped)
      body.append(el("small", {}, "Aucun complément proposé pour " + count(done - updated - failed - skipped, "fiche") + "."));
    if (available) action("Nouvel aperçu", () => refresh("status", {}, true));
    else primary.remove();
  }
}
