import { el, iconButton, button, shelfName } from "./inventory.js";

function actions(label, glyph, choices) {
  const trigger = iconButton(label, glyph);
  trigger.slot = "trigger";
  const menu = el("ha-dropdown", { placement: "bottom-end" }, trigger);
  let items;
  menu.addEventListener("wa-show", () => {
    items = choices();
    menu.replaceChildren(trigger, ...items.map(([text], i) => el("ha-dropdown-item", { value: String(i) }, text)));
  });
  menu.addEventListener("wa-select", (e) => items[e.detail.item.value][1]());
  return menu;
}

// Edit an isolated plan. Only Enregistrer submits the complete order at this revision.
export function organize(p) {
  const { racks, revision } = p.data;
  const original = p.data.cabinets;
  const cabinets = structuredClone(original);
  const name = (key) => shelfName(racks[key].name);
  const box = p.dialog("Organiser les clayettes", "Annuler", true);
  const list = el("div", { className: "organize" });
  const add = button("Ajouter un rack", () => {
    let n = cabinets.length + 1;
    while (cabinets.some((c) => c.name === "Rack " + n)) n++;
    const group = { name: "Rack " + n, shelves: [] };
    cabinets.push(group);
    render(group);
  }, "plain", "plus");
  box.form.replaceWith(list, add);
  p.submit(box, "Enregistrer", () => {
    if (cabinets.some((c) => !c.name.trim())) return p.error(box.dialog, "Donnez un nom à chaque rack.");
    if (JSON.stringify(original) === JSON.stringify(cabinets)) {
      box.dialog.open = false;
      return;
    }
    return p.save({ action: "layout", cabinets }, revision, box.dialog);
  });

  function move(items, index, step) {
    const [item] = items.splice(index, 1);
    items.splice(index + step, 0, item);
    render(item, step);
  }

  function rackOptions(group, i) {
    const { shelves } = group;
    const options = [];
    if (shelves.length > 1) options.push(["Trier les clayettes par nom", () => {
      const collator = new Intl.Collator("fr", { numeric: true, sensitivity: "base" });
      shelves.sort((a, b) => collator.compare(name(a), name(b)));
      render(group);
    }]);
    if (i) options.push(["Monter le rack", () => move(cabinets, i, -1)]);
    if (i < cabinets.length - 1) options.push(["Descendre le rack", () => move(cabinets, i, 1)]);
    if (!shelves.length && cabinets.length > 1) options.push(["Supprimer le rack vide", () => {
      cabinets.splice(i, 1);
      render(cabinets[Math.max(0, i - 1)]);
    }]);
    return options;
  }

  function shelfRow(group, key, j) {
    const { shelves } = group;
    const label = name(key);
    const row = el("div", { className: "line" }, el("span", {}, label));
    if (cabinets.length > 1) {
      row.append(actions("Changer de rack pour " + label, "swap-horizontal", () =>
        cabinets.filter((c) => c !== group).map((destination) => [
          "Déplacer vers " + destination.name,
          () => {
            shelves.splice(j, 1);
            destination.shelves.push(key);
            render(key);
          },
        ]),
      ));
    }
    const up = iconButton("Monter " + label, "chevron-up", () => move(shelves, j, -1));
    const down = iconButton("Descendre " + label, "chevron-down", () => move(shelves, j, 1));
    up.disabled = !j;
    down.disabled = j === shelves.length - 1;
    row.append(up, down);
    return { row, up, down };
  }

  function render(focus, step) {
    let target;
    const sections = cabinets.map((group, i) => {
      const input = el("ha-input", {
        label: "Nom du rack", value: group.name, maxlength: 160, required: true,
        oninput: () => { group.name = input.value; },
      });
      if (focus === group) target = input;
      const head = el("div", { className: "line" }, input);
      const options = rackOptions(group, i);
      if (options.length) head.append(actions("Options du rack", "dots-vertical", () => options));
      const section = el("ha-card", {}, head);
      if (!group.shelves.length) section.append(el("small", {}, "Aucune clayette"));
      group.shelves.forEach((key, j) => {
        const { row, up, down } = shelfRow(group, key, j);
        if (focus === key) {
          target = step === 1 ? down : up;
          if (target.disabled) target = row.querySelector("ha-dropdown ha-icon-button") || (step === 1 ? up : down);
        }
        section.append(row);
      });
      return section;
    });
    list.replaceChildren(...sections);
    if (target) target.updateComplete.then(() => {
      target.focus({ preventScroll: true });
      target.scrollIntoView({ block: "nearest" });
    });
  }
  render();
}
