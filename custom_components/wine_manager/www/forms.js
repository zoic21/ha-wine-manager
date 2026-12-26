export const scores = {
  score_meat: "Viande",
  score_fish: "Poisson",
  score_apero: "Apéro",
  score_cheese: "Fromage",
};

export const fields = {
  ...scores,
  view: "Affichage par défaut",
  show_conditions: "Afficher les mesures disponibles",
  capacity: "Capacité en bouteilles",
  temperature: "Température",
  humidity: "Humidité",
  importPrices: "Reprendre les prix en euros (sans conversion)",
  useSuggestions: "Ajouter ces suggestions à la fiche",
  sommelier_agent: "Agent du sommelier (sans contrôle de la maison)",
  label_task: "Tâche IA pour lire les étiquettes",
  wine: "Cuvée",
  producer: "Domaine",
  vintage: "Millésime",
  format: "Format (cl)",
  area: "Appellation",
  region: "Région",
  color: "Type de vin",
  grapes: "Cépages",
  start: "Début de garde",
  end: "Fin de garde",
  service: "Température de service",
  decant: "Carafage",
  pairing: "Accords",
  notes: "Dégustation",
  price: "Prix unitaire (€)",
  rating: "Note sur 5",
  id: "Vin",
  rack: "Emplacement",
  name: "Nom de la clayette",
  query: "Vin, domaine ou année",
  period: "Maturité",
  order: "Trier par",
};

export function clean(data) {
  return Object.fromEntries(Object.entries(data).filter(([, v]) => v != null && v !== ""));
}
export function text(name) {
  return { name, selector: { text: {} } };
}
export function number(name, min, max, step = 1) {
  return { name, selector: { number: { mode: "box", min, max, step } } };
}
export function select(name, options) {
  return { name, required: true, selector: { select: { mode: "dropdown", options } } };
}
export function grid(...schema) {
  return { type: "grid", column_min_width: "116px", schema };
}
export function group(title, ...schema) {
  return { type: "expandable", title, schema };
}
