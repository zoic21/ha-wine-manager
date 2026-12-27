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
  purchase_date: "Date d’achat",
  ...scores,
  view: "Affichage par défaut",
  label_style: "Style des étiquettes",
  show_conditions: "Afficher les mesures disponibles",
  capacity: "Capacité en bouteilles",
  temperature: "Température",
  humidity: "Humidité",
  importPrices: "Reprendre les prix en euros (sans conversion)",
  replaceCellar: "Remplacer ma cave et son historique",
  nightlyBackup: "Sauvegarde automatique",
  useSuggestions: "Ajouter ces suggestions à la fiche",
  sommelier_agent: "Agent du sommelier (sans contrôle de la maison)",
  label_task: "Tâche IA pour lire les étiquettes",
  profile_task: "Tâche IA pour les fiches et les accords (facultatif)",
  producer: "Domaine",
  wine: "Cuvée",
  vintage: "Millésime",
  format: "Format",
  area: "Appellation",
  region: "Région",
  color: "Type de vin",
  grapes: "Cépages",
  source_url: "Source",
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
  query: "Domaine, cuvée ou année",
  incomplete: "À compléter",
  period: "Maturité",
  order: "Trier par",
};

export function clean(data) {
  return Object.fromEntries(Object.entries(data).filter(([, v]) => v != null && v !== ""));
}
export function text(name) {
  return { name, selector: { text: {} } };
}
export const purchaseDate = { name: "purchase_date", selector: { date: {} } };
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
