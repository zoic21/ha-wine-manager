import { el, button, description, pageButtons, shortTitle, sourceURL } from "./inventory.js";
import { countryName, fields, scores, taste } from "./forms.js";

const count = (n, label) => n + " " + label + (n > 1 ? "s" : "");
const choices = {
  period: "Période de dégustation (début et fin)",
  service: fields.service,
  decant: fields.decant,
  grapes: fields.grapes,
  pairing: "Accords mets et vins",
  profile: "Profil gustatif",
  source: "Source et fiche technique",
  missing: "Compléter aussi les champs vides",
};

function display(key, value) {
  if (value == null || value === "") return "Non renseigné";
  if (key === "country") return countryName(value);
  if (key in scores) return value + " %";
  if (key in taste) return value + "/100";
  if (key === "source_url" && sourceURL(value))
    return el("a", { href: value, target: "_blank", rel: "noopener noreferrer" }, value);
  return String(value);
}

function changes({ wine, before, after }) {
  const section = el("section", {}, el("strong", {}, description(wine)));
  const period = "start" in after && "end" in after;
  const years = (values) => values.start || values.end
    ? (values.start ?? "…") + " – " + (values.end ?? "…") : "Non renseignée";
  for (const key of Object.keys(after)) {
    if (period && key === "end") continue;
    const pair = period && key === "start";
    const value = (values) => pair ? years(values) : display(key, values[key]);
    section.append(el("small", {}, pair ? "Période de dégustation" : fields[key]),
      el("div", {}, el("span", {}, value(before)), " → ", el("b", {}, value(after))));
  }
  return section;
}

export function completeAll(p) {
  const { dialog, form, footer } = p.dialog("Compléter avec l’IA", "Fermer", true);
  const body = el("div", { className: "completion", ariaLive: "polite" }, "Lecture de la cave…");
  form.replaceWith(body);
  const primary = button("", null, "accent");
  primary.slot = "primaryAction";
  const options = el("div", { className: "completion-options" });
  const summary = el("div", { className: "choice" });
  const checks = Object.entries(choices).map(([key, label]) => {
    const check = el("ha-checkbox", { value: key }, label);
    check.onchange = () => {
      primary.disabled = true;
      refresh("status", { groups: checks.filter((c) => c.checked).map((c) => c.value) }, true);
    };
    options.append(check);
    return check;
  });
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

  async function refresh(command = "status", params = {}, newRun = false) {
    clearTimeout(timer);
    const id = ++request;
    try {
      const state = await p._hass.callWS({ type: "wine_manager/complete_all", action: command, ...params });
      if (id !== request || !dialog.open || !dialog.isConnected) return;
      if (state.running) {
        running(state);
        timer = setTimeout(() => dialog.isConnected && dialog.open && refresh(), 1000);
      } else if (state.preview) {
        review(state);
      } else if (state.total && !newRun) {
        result(state);
      } else {
        confirm(state, params.groups || []);
      }
    } catch (err) {
      if (id !== request || !dialog.isConnected) return;
      lastProgress = undefined;
      const message = err.code === "invalid" ? err.message : "Suivi indisponible. Vérifiez la connexion.";
      body.replaceChildren(el("ha-alert", { alertType: "error" }, message));
      action("Actualiser", () => refresh());
    }
  }

  function confirm({ token, revision, configured, available, exhausted }, groups) {
    if (!configured) {
      primary.remove();
      return body.replaceChildren("Choisissez une tâche IA pour les fiches ou les étiquettes dans les réglages.");
    }
    if (!options.isConnected) {
      for (const check of checks) check.checked = check.disabled = false;
      body.replaceChildren(
        el("strong", {}, "Champs à recalculer même s’ils sont déjà renseignés"),
        options, summary,
        el("small", {}, "Une demande par fiche. Les demandes et recherches web peuvent être facturées."),
      );
    }
    const extra = exhausted ? " dont " + exhausted + " sans stock" : "";
    const title = available ? count(available, "fiche") + " à compléter" + extra
      : groups.length ? "Aucune fiche à compléter" : "Sélectionnez au moins une option";
    const hint = groups.some((key) => key !== "missing")
      ? "Vous validerez les changements après l’aperçu."
      : "Seuls les champs vides seront complétés et enregistrés automatiquement.";
    summary.replaceChildren(el("div", {}, el("strong", {}, title),
      groups.includes("period") ? el("small", {}, "Période réservée aux vins millésimés.") : "",
      available ? el("small", {}, hint) : ""));
    action("Lancer", () => {
      for (const check of checks) check.disabled = true;
      refresh("start", { token, revision, groups });
    }, !available);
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

  function review({ token, preview, stopped, failed, skipped, done, total }) {
    const list = el("div", { className: "correction-list" });
    const pager = el("div", { className: "pagination" });
    const size = 5, pages = Math.ceil(preview.length / size);
    function show(page) {
      list.replaceChildren(...preview.slice(page * size, (page + 1) * size).map(changes));
      if (pages > 1) pager.replaceChildren(...pageButtons(page, pages, (i) => {
        show(i);
        list.scrollIntoView({ block: "start" });
      }));
    }
    const discard = button("Abandonner", () => {
      discard.disabled = primary.disabled = true;
      refresh("discard", { token });
    });
    const status = stopped ? "Traitement arrêté" : "Fiches traitées";
    const info = [status + " · " + done + " / " + total];
    if (failed) info.push(count(failed, "erreur"));
    if (skipped) info.push(count(skipped, "fiche") + (skipped > 1 ? " ignorées" : " ignorée"));
    body.replaceChildren(
      el("div", { className: "line" }, el("strong", {}, "Propositions pour " + count(preview.length, "fiche")), discard),
      el("small", {}, info.join(" · ") + (pages > 1 ? ". La validation s’applique à toutes les pages." : "")),
      list, pages > 1 ? pager : "",
    );
    show(0);
    action("Tout appliquer", () => {
      discard.disabled = true;
      refresh("apply", { token });
    });
  }

  function result({ stopped, error, done, total, updated, failed, skipped }) {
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
    action("Nouvel aperçu", () => refresh("status", {}, true));
  }
}
