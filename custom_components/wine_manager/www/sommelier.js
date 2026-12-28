import { scores } from "./forms.js";
import {
  el,
  chip,
  listItem,
  icon,
  iconButton,
  button,
  quantity,
  rackName,
  maturity,
  norm,
  shortTitle,
  wineName,
  label,
  openCave,
  rating,
  dot,
} from "./inventory.js";

const meals = [
  {
    score: "score_red_meat",
    glyph: "food-steak",
    image: "viande",
    types: ["Rouge"],
    fallback: "Les tanins du rouge équilibrent le gras d’une viande grillée.",
  },
  {
    score: "score_white_meat",
    glyph: "food-drumstick",
    image: "volaille",
    types: ["Blanc", "Rosé"],
    fallback: "Pour une volaille rôtie, privilégiez la fraîcheur et peu de tanins.",
  },
  {
    score: "score_fish",
    glyph: "fish",
    image: "poisson",
    types: ["Blanc", "Bulles"],
    fallback: "Un vin frais souligne la finesse du poisson sans masquer ses saveurs.",
  },
  {
    score: "score_seafood",
    glyph: "waves",
    image: "fruits-de-mer",
    types: ["Blanc", "Bulles"],
    fallback: "Avec des coquillages, recherchez un vin vif et sec qui accompagne les notes iodées.",
  },
  {
    score: "score_vegetarian",
    glyph: "leaf",
    image: "vegetarien",
    types: ["Rosé", "Blanc", "Orange"],
    fallback: "Un vin frais et fruité accompagne les légumes rôtis sans dominer le plat.",
  },
  {
    score: "score_apero",
    glyph: "glass-cocktail",
    image: "apero",
    types: ["Rosé", "Bulles", "Blanc"],
    fallback: "Servi frais, ce vin apporte du contraste aux bouchées salées de l’apéritif.",
  },
  {
    score: "score_cheese",
    glyph: "cheese",
    image: "fromage",
    types: ["Blanc", "Rouge", "Bulles"],
    fallback: "Avec un fromage à pâte pressée, ce vin équilibre la richesse du lait.",
  },
  {
    score: "score_dessert",
    glyph: "cake-variant",
    image: "dessert",
    types: [],
    fallback: "La douceur de ce vin accompagne un dessert fruité.",
  },
];
const lastActivity = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "short" });
const threadPath = "/sommelier/discussion";
const euros = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR", minimumFractionDigits: 0 });

function pairings(p, meal) {
  const { types, fallback } = meal;
  const match = new RegExp(p.config.meal_patterns[meal.score]);
  const options = [];
  for (const [id, w] of Object.entries(p.data.wines)) {
    const stage = maturity(w, p.year);
    if (!quantity(w) || stage === 3) continue;
    const explicit = match.test(norm(w.pairing || ""));
    // Colour alone says nothing about a wine’s suitability for dessert.
    const index = meal.score === "score_dessert" && w.sweetness >= 70 ? 0 : types.indexOf(w.color);
    const score = w[meal.score];
    const affinity = score ?? (explicit ? 85 : index < 0 ? 0 : 75 - 5 * index);
    if (affinity < 50) continue;
    const priority = affinity + (stage === 1 ? 5 : stage === 2 ? 2 : 0) + (w.rating || 0);
    let reason = fallback;
    if (meal.score === "score_red_meat" && w.color === "Rouge" && norm(w.grapes || "").includes("syrah"))
      reason = "Les notes poivrées de la syrah soulignent les saveurs de la viande rôtie.";
    else if (explicit) reason = w.pairing;
    else if (index < 0) reason = "Suggestion basée sur la note d’accord de la fiche.";
    options.push({ id, reason, priority, score });
  }
  return options.sort((a, b) => b.priority - a.priority);
}

function facts(w) {
  return el(
    "span",
    { className: "wine-facts" },
    w.service ? el("span", {}, icon("thermometer"), el("span", {}, w.service)) : "",
    el("span", {}, icon("bottle-wine-outline"), quantity(w) + " en cave"),
  );
}

function subtitle(w) {
  return el(
    "span",
    { className: "wine-sub" },
    dot(w.color),
    [w.color, w.area, w.price != null && euros.format(w.price)].filter(Boolean).join(" · "),
  );
}

function suggestion(p, { id, reason, score }, compact = false) {
  const w = p.data.wines[id];
  const info = el("span", { className: "details" }, el("strong", {}, shortTitle(w)), subtitle(w));
  if (score != null) info.append(el("small", { className: "affinity" }, "Accord " + score + " %"));
  if (!compact) info.append(el("span", {}, reason), facts(w));
  return el(
    "button",
    { className: "identity pick", onclick: () => p.details(id) },
    label(w),
    info,
    icon("chevron-right"),
  );
}

function hero(p, meal, choice) {
  const image = el("img", { alt: "", src: new URL("./" + meal.image + ".webp", import.meta.url).href });
  if (!choice)
    return el(
      "ha-card",
      { className: "pairing unavailable" },
      image,
      el(
        "div",
        {},
        el("h3", {}, p.stock.total ? "Aucun accord pour ce choix" : "Votre cave est vide"),
        p.stock.total
          ? "Essayez un autre plat ou précisez votre demande."
          : "Les accords apparaîtront dès la première bouteille.",
      ),
    );
  const { id, reason, score } = choice;
  const w = p.data.wines[id];
  const places = p.locations(w.stock);
  const position = places.map((k) => rackName(p.data.racks[k])).join(", ");
  const where = el(
    "button",
    { onclick: () => p.locate(id, places[0]), ariaLabel: "Localiser sur " + position },
    icon("layers-outline"),
    el("span", {}, position.replace(/^Clayette (\d+), Clayette (\d+)$/, "Clayettes $1 et $2")),
  );
  const serving = facts(w);
  serving.append(where);
  const actions = el(
    "div",
    { className: "line" },
    button("Voir la fiche", () => p.details(id), "outlined", "arrow-top-right"),
  );
  if (p.admin) actions.append(button("Ouvrir", () => p.quick(id, "drink"), "accent", "glass-wine"));
  return el(
    "ha-card",
    { className: "pairing" },
    el("div", { className: "illustration" }, image, label(w)),
    el(
      "div",
      { className: "pairing-info" },
      el(
        "div",
        { className: "line" },
        el(
          "strong",
          {},
          [w.area || w.color, w.vintage || "NM", w.format !== 75 && w.format + " cl"].filter(Boolean).join(" · "),
        ),
        rating(w),
      ),
      el("h3", {}, wineName(w)),
      el("p", {}, score != null ? el("b", { className: "affinity" }, "Accord " + score + " %") : "", reason),
      serving,
      actions,
    ),
  );
}

function accords(p, state) {
  const meal = meals[state.meal];
  const choices = pairings(p, meal);
  const categories = el("ha-chip-set", { className: "types dishes", ariaLabel: "Accord par plat" });
  for (const [index, { score, glyph }] of meals.entries()) {
    categories.append(chip(p, scores[score], state.meal === index, () => (state.meal = index), icon(glyph)));
  }
  const header = el(
    "div",
    { className: "line" },
    el("h2", {}, "Que boire ce soir ?"),
    iconButton("Discussions récentes", "forum-outline", () => recentDialog(p, state)),
  );
  const section = el(
    "section",
    { className: "sommelier" },
    el("div", { className: "meal-title" }, header, categories),
    hero(p, meal, choices[0]),
    composer(p, state),
  );
  if (choices.length > 1)
    section.append(
      el(
        "div",
        { className: "line alternatives" },
        el("h3", {}, "À déguster aussi"),
        button("Toute la cave", () => openCave(p), "plain", "arrow-right"),
      ),
      el("div", { className: "also" }, ...choices.slice(1, 4).map((c) => suggestion(p, c, true))),
    );
  p.main.append(section);
}

async function loadRecent(p, state) {
  try {
    const { wines } = p.data;
    const threads = await p._hass.callWS({ type: "wine_manager/sommelier_history" });
    if (state !== p.sommelier) return;
    const merged = new Map(state.recent.map((thread) => [thread.id, thread]));
    for (const thread of threads) {
      const local = merged.get(thread.id);
      if (local && (local === state.pending || Date.parse(local.updated) >= Date.parse(thread.updated))) continue;
      for (const turn of thread.turns) {
        for (const choice of turn.choices || []) {
          if (!choice.stale) choice.key = wineKey(p, wines[choice.id]);
        }
      }
      // Never replace the open conversation until explicitly selected again.
      thread.draft = local?.draft;
      merged.set(thread.id, thread);
    }
    state.recent = [...merged.values()]
      .sort((a, b) => Date.parse(b.updated) - Date.parse(a.updated))
      .slice(0, p.config.sommelier.max_threads);
  } catch {
    // The local session still works if HA is temporarily unreachable.
  }
}

function recent(p, state, dialog, refresh = true) {
  function choose(thread) {
    if (dialog) dialog.open = false;
    const active = state.thread;
    if (active.id && active.draft !== undefined) {
      const saved = state.recent.find((t) => t.id === active.id);
      if (saved) saved.draft = active.draft;
    }
    state.thread = thread;
    p.navigate(threadPath);
  }
  const links = el(
    "div",
    { className: "recent" },
    button("Nouvelle discussion", () => choose({ turns: [] }), "outlined", "plus"),
  );
  if (refresh) state.loading ??= loadRecent(p, state).finally(() => { state.loading = undefined; });
  Promise.resolve(state.loading).then(() => {
    if (!links.isConnected || state !== p.sommelier || !state.recent.length) return;
    const list = el("ha-list-nav", { ariaLabel: "Discussions récentes" });
    for (const thread of state.recent) {
      const item = listItem(thread.turns[0].question, () => choose(thread), icon("message-outline"));
      const when = lastActivity.format(new Date(thread.updated));
      item.append(el("time", { slot: "supporting-text", dateTime: thread.updated }, when));
      if (thread.id === state.thread.id) {
        item.ariaCurrent = "true";
        // Keep a reopened discussion in view when the sidebar is rebuilt.
        if (!dialog) requestAnimationFrame(() => {
          list.scrollTop = item.getBoundingClientRect().bottom - list.getBoundingClientRect().bottom;
        });
      }
      list.append(item);
    }
    links.append(el("small", {}, "Discussions récentes"), list);
  });
  return links;
}

function recentDialog(p, state) {
  const { dialog, form } = p.dialog("Discussions", "Fermer");
  form.replaceWith(recent(p, state, dialog));
}

// A restock can update quantities, but a different wine or price invalidates the advice.
function wineKey(p, wine) {
  return wine && JSON.stringify(p.config.sommelier.fields.map((field) => wine[field]));
}

function currentChoices(p, turn) {
  return (turn?.choices || []).filter(({ id, key }) => {
    const w = p.data.wines[id];
    return w && quantity(w) && key === wineKey(p, w);
  });
}

async function ask(p, state, thread, question, retry = false) {
  if (state.pending || !question || !p.config.options.sommelier_agent) return;
  // getRandomValues is also available on local HTTP installations.
  thread.id ??= Array.from(crypto.getRandomValues(new Uint8Array(16)), (n) =>
    n.toString(16).padStart(2, "0"),
  ).join("");
  thread.updated = new Date().toISOString();
  if (retry) thread.turns.pop();
  const previous = currentChoices(p, thread.turns.at(-1)).map((choice) => choice.id);
  const turn = { question };
  thread.turns.push(turn);
  // Keep the original request and the latest refinements.
  if (thread.turns.length > p.config.sommelier.max_turns) thread.turns.splice(1, 1);
  state.pending = thread;
  state.thread = thread;
  state.recent = [thread, ...state.recent.filter((t) => t.id !== thread.id)].slice(0, p.config.sommelier.max_threads);
  p.navigate(threadPath);
  try {
    const { wines } = p.data;
    const choices = await p._hass.callWS({
      type: "wine_manager/sommelier",
      thread_id: thread.id,
      retry,
      questions: thread.turns.map((t) => t.question),
      previous,
    });
    turn.choices = choices.map((choice) => ({ ...choice, key: wineKey(p, wines[choice.id]) }));
  } catch (error) {
    turn.error = error.code === "sommelier" ? error.message : "Connexion interrompue. Réessayez.";
  } finally {
    state.pending = false;
    if (p.isConnected && p.main.querySelector(".sommelier") && state === p.sommelier) p.renderPage();
  }
}

function composer(p, state, thread) {
  const enabled = !!p.config.options.sommelier_agent;
  const target = thread || state;
  const submit = () => {
    if (!input.value.trim() || state.pending || !enabled) return;
    target.draft = "";
    ask(p, state, thread || { turns: [] }, input.value.trim());
  };
  const send = iconButton("Envoyer", "arrow-up", submit);
  const input = el("ha-input", {
    appearance: "outlined",
    accessibleLabel: "Question au sommelier",
    placeholder: thread ? "Votre question…" : "Question au sommelier…",
    value: target.draft || "",
    maxlength: 500,
    enterkeyhint: "send",
    disabled: !enabled || !!state.pending,
    oninput: () => {
      target.draft = input.value;
      send.disabled = !!state.pending || !input.value.trim();
    },
    onkeydown: (e) => {
      if (e.key === "Enter" && !e.isComposing) {
        e.preventDefault();
        submit();
      }
    },
  });
  send.disabled = !enabled || !!state.pending || !input.value.trim();
  const box = el("div", { className: "composer" });
  if (thread && enabled && !state.pending) {
    const last = thread.turns.at(-1);
    if (last?.error || (last?.choices?.length && !currentChoices(p, last).length)) {
      box.append(button("Réessayer", () => ask(p, state, thread, last.question, true), "outlined", "refresh"));
    } else {
      const prompts = el("div", { className: "types prompts" });
      let suggestions = ["Que servir avec une raclette ?", "Quel vin ouvrir en priorité ?"];
      if (last)
        suggestions = last.choices?.length
          ? ["Plutôt un rouge", "Moins de 20 €", "Une autre idée"]
          : ["Sans limite de prix", "Toutes les couleurs"];
      for (const text of suggestions) {
        prompts.append(el("button", { onclick: () => ask(p, state, thread, text) }, text));
      }
      box.append(prompts);
    }
  }
  box.append(el("div", { className: "ask" }, icon("creation"), input, send));
  if (!enabled)
    box.append(
      p.admin
        ? button("Configurer le sommelier", () => p.settings("ai"), "plain", "cog-outline")
        : el("small", {}, "Aucun agent de conversation configuré."),
    );
  return box;
}

function discussion(p, state, stockUpdate) {
  const thread = state.thread;
  const header = el(
    "div",
    { className: "line chat-head" },
    button("Accords du jour", () => p.navigate("/sommelier"), "plain", "arrow-left"),
    iconButton("Discussions récentes", "forum-outline", () => recentDialog(p, state)),
    iconButton("Nouvelle discussion", "square-edit-outline", () => {
      state.thread = { turns: [] };
      p.renderPage();
    }),
  );
  const content = el("div", { className: "conversation", ariaLive: "polite" });
  if (!thread.turns.length) content.append(el("h2", {}, "Que boire ce soir ?"));
  for (const turn of thread.turns) {
    const { question, choices, error } = turn;
    const row = el(
      "div",
      { className: "turn" },
      el("div", { className: "question" }, question),
      el("strong", { className: "agent" }, icon("creation"), "Sommelier"),
    );
    if (error) row.append(el("ha-alert", { alertType: "warning" }, error));
    else if (!choices) row.append(el("span", {}, "Je regarde les vins en cave…"));
    else {
      const current = currentChoices(p, turn);
      if (!current.length) {
        let message = "Aucun vin en cave ne correspond à cette demande.";
        if (choices.length) message = "Ces vins ont changé ou sont épuisés.";
        else if (question === "Une autre idée") message = "Aucun autre vin ne correspond à cette demande.";
        row.append(el("span", {}, message));
      }
      for (const choice of current) row.append(suggestion(p, choice));
    }
    content.append(row);
  }
  const input = composer(p, state, thread);
  p.main.append(
    el(
      "div",
      { className: "sommelier chat" },
      el("ha-card", {}, recent(p, state, null, !stockUpdate && p.clientWidth > 900)),
      el("ha-card", { className: "chat-body" }, header, content, input),
    ),
  );
  const showLatest = () => content.parentElement?.scrollIntoView({ block: "end" });
  if (!stockUpdate && thread.turns.length) requestAnimationFrame(showLatest);
  input.querySelector("ha-input").addEventListener("focusin", showLatest);
}

export function sommelier(p, { stockUpdate } = {}) {
  const state = (p.sommelier ??= { meal: 0, pending: false, recent: [], thread: { turns: [] } });
  if (p.discussing) discussion(p, state, stockUpdate);
  else accords(p, state);
}
