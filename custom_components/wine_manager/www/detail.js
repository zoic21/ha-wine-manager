import { fields, scores } from "./forms.js";
import {
  el,
  icon,
  iconButton,
  button,
  inventory,
  label,
  rackName,
  bottles,
  quantity,
  missingFields,
  badge,
  colors,
  tint,
  wave,
  tasteProfile,
} from "./inventory.js";

const euro = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR", trailingZeroDisplay: "stripIfInteger" });

function setupResize(panel, drawer, handle) {
  let max;
  const resize = (width) => {
    const value = Math.max(360, Math.min(Math.round(width), max));
    // Keep layout work inside the drawer while the pointer moves.
    drawer.style.setProperty("--drawer-width", value + "px");
    handle.ariaValueNow = String(value);
    return value;
  };
  const fit = () => {
    // Alert Manager leaves room for the page on wide screens.
    const available = window.innerWidth > 1000 ? panel.clientWidth - 384 : window.innerWidth - 64;
    max = Math.max(360, Math.min(800, available));
    handle.ariaValueMax = String(max);
    resize(panel.drawerWidth ?? 560);
  };
  handle.ariaValueMin = "360";
  handle.onpointerdown = (event) => {
    if (!event.isPrimary || event.button !== 0) return;
    event.preventDefault();
    handle.setPointerCapture(event.pointerId);
    handle.classList.add("is-resizing");
    const start = drawer.getBoundingClientRect().width + event.clientX;
    handle.onpointermove = (move) => {
      if (move.pointerId === event.pointerId) panel.drawerWidth = resize(start - move.clientX);
    };
  };
  handle.onlostpointercapture = () => {
    handle.classList.remove("is-resizing");
    handle.onpointermove = null;
  };
  handle.onkeydown = (event) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    panel.drawerWidth = resize(drawer.offsetWidth + (event.key === "ArrowLeft" ? 16 : -16));
  };
  handle.ondblclick = () => {
    panel.drawerWidth = 560;
    fit();
  };
  fit();
  const observer = new ResizeObserver(fit);
  observer.observe(panel);
  return observer;
}

export function showDrawer(p, id, card, title = "Fiche du vin") {
  const opener = p.shadowRoot.activeElement;
  let host, resize;
  const close = () => {
    if (p.drawer?.card !== card) return;
    p.drawer = undefined;
    resize?.disconnect();
    host.remove();
    opener?.focus({ preventScroll: true });
  };
  const place = () => {
    resize?.disconnect();
    host?.remove();
    card.querySelector(".resize")?.remove();
    if (p.narrow) {
      host = el("ha-bottom-sheet", { accessibleLabel: title, flexContent: true, open: true }, card);
      host.addEventListener("closed", (event) => {
        if (event.target === host) close();
      });
      p.shadowRoot.append(host);
    } else {
      // Focusing the first link can scroll a long label out of view in WebKit.
      host = el("dialog", { className: "drawer-frame", ariaLabel: title, autofocus: true }, card);
      host.oncancel = close;
      host.onclick = (event) => {
        if (event.target === host) close();
      };
      p.shadowRoot.append(host);
      host.showModal();
      const handle = el("div", {
        className: "resize", role: "separator", ariaLabel: "Largeur de la fiche", ariaOrientation: "vertical", tabIndex: 0,
      });
      card.prepend(handle);
      resize = setupResize(p, host, handle);
    }
  };
  p.drawer = { id, card, place, close };
  place();
}

function detailHeader(p, id, close) {
  const header = label(p.data.wines[id], true);
  const back = p.page.render === inventory ? "Retour à la cave" : "Retour aux résultats";
  header.prepend(iconButton(back, "arrow-left", close));
  if (p.admin) {
    header.append(iconButton("Modifier le vin", "pencil-outline", () => {
      close();
      p.editor(id);
    }));
  }
  return header;
}

function wineInfo(p, w) {
  const info = el("section", { className: "wine-info" });
  if (w.grapes) info.append(el("span", { className: "grapes" }, icon("fruit-grapes-outline"), w.grapes));
  if (p.filters.incomplete && p.page.render === inventory && p.view !== "racks") {
    const missing = missingFields(w);
    if (missing.length)
      info.append(el("small", { className: "missing" }, [fields.incomplete, ...missing].join(" · ")));
  }
  return info.childElementCount ? info : "";
}

function wineStock(p, id, count, close) {
  const w = p.data.wines[id];
  const stock = el("div", { className: "line" }, el("strong", {}, bottles(count) + " en cave"));
  if (p.admin)
    stock.append(
      button(
        "Ajouter",
        () => {
          close();
          p.movement(id, "add");
        },
        "plain",
        "plus",
      ),
    );
  const places = el("div", { className: "places" });
  for (const rack of p.locations(w.stock)) {
    places.append(
      button(
        el("span", {}, rackName(p.data.racks[rack]) + " × " + w.stock[rack]),
        () => {
          close();
          p.locate(id, rack);
        },
        "filled",
        "layers-outline",
      ),
    );
  }
  const holding = el("section", { className: "stock" }, stock);
  if (w.price != null) {
    places.append(el("span", { className: "value" }, "Valeur en cave", el("strong", {}, euro.format(w.price * count))));
  }
  if (places.childElementCount) holding.append(places);
  if (w.purchase_date)
    holding.append(
      el(
        "div",
        { className: "line" },
        "Date d’achat",
        el("strong", {}, w.purchase_date.split("-").reverse().join("/")),
      ),
    );
  return holding;
}

function drinkingWindow(w, year) {
  const range = el("section", { className: "aging" },
    el("div", { className: "line" }, el("strong", {}, "Quand boire ?"), badge(w, year)));
  if (!w.start || !w.end) {
    if (w.start || w.end)
      range.append(el("span", { className: "dates" }, w.start ? "À partir de " + w.start : "Jusqu’en " + w.end));
    return range;
  }

  // Include today even when the wine's entire window is in the past or future.
  const low = Math.min(w.start, year), high = Math.max(w.end, year);
  const pad = Math.max(1, (high - low) * .16);
  const span = high - low + 2 * pad;
  const x = (date) => (date - low + pad) / span;
  const start = x(w.start), end = x(w.end), current = x(year);
  const bars = wave(61, (u) => {
    // At least one stroke for a single year or a narrow window.
    if (u < start - 1 / 120 || u > end + 1 / 120) return [0, 0];
    const f = start === end ? .5 : Math.min(1, Math.max(0, (u - start) / (end - start)));
    const phase = Math.PI * f;
    return [45 + 32 * Math.sin(phase) + 10 * Math.sin(phase * 4 + .26), 8 * Math.sin(phase * 2.15)];
  });
  const now = el("i", { ariaHidden: "true" });
  now.dataset.year = year;
  now.style.left = 100 * current + "%";
  const scale = el("div", {
    className: "scale", role: "img",
    ariaLabel: "Dégustation estimée de " + w.start + " à " + w.end + ". Année actuelle " + year,
  }, bars, now);
  scale.style.setProperty("--wine-color", tint[colors.indexOf(w.color)] || tint[0]);
  range.append(scale);
  if (end - start < .2) {
    range.append(el("span", { className: "dates" }, w.start === w.end ? w.start : w.start + " – " + w.end));
  } else {
    for (const date of [w.start, w.end]) {
      const label = el("time", {}, date);
      label.style.left = 100 * x(date) + "%";
      scale.append(label);
    }
  }
  return range;
}

function wineService(w) {
  const serving = el(
    "section",
    { className: "serving" },
    el("div", { className: "line" },
      el("strong", {}, "Service et accords"),
      w.service ? el("span", {}, icon("thermometer"), w.service) : "",
    ),
    w.decant ? el("span", {}, icon("timer-outline"), w.decant) : "",
    w.pairing ? el("span", {}, icon("silverware-fork-knife"), w.pairing) : "",
  );
  const affinities = Object.entries(scores).filter(([key]) => w[key] != null);
  if (affinities.length) {
    const grid = el("div", { className: "meal-scores" });
    for (const [key, name] of affinities) {
      grid.append(el("div", { className: "line" }, name, el("b", {}, w[key] + " %")));
    }
    serving.append(grid);
  } else if (!w.service && !w.decant && !w.pairing) {
    serving.append(el("small", {}, "Service non renseigné"));
  }
  return serving;
}

export function detail(p, id, receipt) {
  const w = p.data.wines[id];
  const count = quantity(w);
  const close = () => p.drawer?.close();
  const note = el("section");
  const card = el(
    "ha-card", { className: "drawer wine-detail" },
    el("div", { className: "scroll" },
      detailHeader(p, id, close), wineInfo(p, w), drinkingWindow(w, p.year),
      wineStock(p, id, count, close),
      w.remark ? el("section", {}, el("strong", {}, fields.remark), el("div", {}, w.remark)) : "",
      tasteProfile(w), wineService(w), note,
    ),
  );
  if (receipt) {
    const where = rackName(p.data.racks[receipt.rack || Object.keys(w.stock)[0]]);
    const text = bottles(receipt.quantity) + (receipt.quantity === 1 ? " ajoutée" : " ajoutées") + " · " + where;
    const undo = button("Annuler", () => p.undo(receipt.revision));
    card.append(
      el("div", { className: "scan-receipt" }, icon("check-circle-outline"), el("span", {}, text), undo),
      el(
        "footer",
        { className: "scan-next" },
        button("Ma cave", close, "outlined"),
        button(
          "Scanner un autre vin",
          () => {
            close();
            p.addWine(true);
          },
          "accent",
          "camera-outline",
        ),
      ),
    );
  } else if (p.admin && count) {
    const actions = el(
      "footer",
      {},
      button(
        "Ouvrir une bouteille",
        () => {
          close();
          p.quick(id, "drink");
        },
        "accent",
        "glass-wine",
      ),
    );
    if (Object.keys(p.data.racks).length > 1) {
      const [selected, rack] = p.selection;
      const here = p.page.render === inventory && p.view === "racks" && selected === id && w.stock[rack];
      actions.prepend(button("Déplacer", () => {
        close();
        p.moveWine(id, here ? rack : undefined);
      }, "plain", "swap-vertical"));
    }
    card.append(actions);
  }
  showDrawer(p, id, card);
  p.drawer.refreshWindow = () => card.querySelector(".aging").replaceWith(drinkingWindow(w, p.year));
  return note;
}
