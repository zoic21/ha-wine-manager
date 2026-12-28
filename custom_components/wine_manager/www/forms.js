export const scores = {
  score_red_meat: "Viande rouge",
  score_white_meat: "Viande blanche",
  score_fish: "Poisson",
  score_seafood: "Fruits de mer",
  score_vegetarian: "Végétarien",
  score_apero: "Apéro",
  score_cheese: "Fromage",
  score_dessert: "Dessert",
};

export const taste = {
  power: "Puissance",
  tannins: "Tanins",
  acidity: "Acidité",
  sweetness: "Sucrosité",
};

const countries = new Intl.DisplayNames(["fr"], { type: "region" });
export const countryName = (code) => (code ? countries.of(code) : "");

export const fields = {
  ...taste,
  aromas: "Arômes",
  country: "Pays",
  classification: "Classement",
  ...scores,
  view: "Vue par défaut",
  label_style: "Style des étiquettes",
  show_conditions: "Afficher les mesures",
  capacity: "Capacité en bouteilles",
  temperature: "Température",
  humidity: "Humidité",
  replaceCellar: "Remplacer ma cave et son historique",
  useSuggestions: "Ajouter ces suggestions à la fiche",
  sommelier_agent: "Agent du sommelier",
  label_task: "Lecture des étiquettes",
  profile_task: "Fiches et accords",
  producer: "Domaine",
  wine: "Cuvée",
  vintage: "Millésime",
  format: "Format",
  area: "Appellation",
  region: "Région",
  color: "Type de vin",
  grapes: "Cépages",
  start: "Début de garde",
  end: "Fin de garde",
  service: "Température de service",
  decant: "Carafage",
  pairing: "Accords",
  remark: "Remarque",
  notes: "Commentaire (facultatif)",
  price: "Prix unitaire (€)",
  id: "Vin",
  rack: "Emplacement",
  cabinet: "Rack",
  name: "Nom de la clayette",
  query: "Domaine, cuvée ou année",
  incomplete: "À compléter",
  period: "Maturité",
  order: "Trier par",
};

export const remarkField = {
  name: "remark",
  default: "Offert par Camille pour mon anniversaire",
  selector: { text: { autocomplete: "off", multiline: true } },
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
