import { text } from "./forms.js";

// Match Python's caseless comparison (ß = SS, ς = σ), keeping dotless ı distinct.
export function normal(value) {
  const text = (value || "").normalize("NFC").trim().replace(/\s+/g, " ").toLowerCase();
  return text.replace(/[^ı]+/gu, (word) => word.toUpperCase());
}
export function signature(w) {
  const wine = normal(w.wine);
  return JSON.stringify([normal(w.producer), wine, w.color, wine ? null : normal(w.area), w.vintage, w.format]);
}

// Local suggestions only. A country without a preset still accepts any region.
const regions = {
  FR: [
    "Alsace",
    "Beaujolais",
    "Bordeaux",
    "Bourgogne",
    "Bugey",
    "Champagne",
    "Corse",
    "Jura",
    "Languedoc",
    "Lorraine",
    "Provence",
    "Roussillon",
    "Savoie",
    "Sud-Ouest",
    "Val de Loire",
    "Vallée du Rhône",
  ],
  IT: [
    "Abruzzes",
    "Basilicate",
    "Calabre",
    "Campanie",
    "Émilie-Romagne",
    "Frioul-Vénétie Julienne",
    "Latium",
    "Ligurie",
    "Lombardie",
    "Marches",
    "Molise",
    "Ombrie",
    "Piémont",
    "Pouilles",
    "Sardaigne",
    "Sicile",
    "Toscane",
    "Trentin-Haut-Adige",
    "Vallée d’Aoste",
    "Vénétie",
  ],
  ES: [
    "Andalousie",
    "Aragon",
    "Catalogne",
    "Castille-et-León",
    "Castille-La Manche",
    "Galice",
    "Navarre",
    "Pays basque",
    "Priorat",
    "Ribera del Duero",
    "Rioja",
    "Valence",
  ],
  PT: ["Alentejo", "Algarve", "Bairrada", "Dão", "Douro", "Lisbonne", "Madère", "Minho", "Setúbal", "Tejo"],
  DE: ["Ahr", "Bade", "Franconie", "Hesse rhénane", "Moselle", "Nahe", "Palatinat", "Rheingau", "Wurtemberg"],
  AT: ["Burgenland", "Basse-Autriche", "Styrie", "Vienne", "Wachau"],
  CH: ["Genève", "Suisse alémanique", "Tessin", "Trois-Lacs", "Valais", "Vaud"],
  BE: ["Flandre", "Wallonie"],
  LU: ["Moselle luxembourgeoise"],
  GB: ["Cornouailles", "Hampshire", "Kent", "Sussex"],
  GR: ["Crète", "Îles Égéennes", "Macédoine", "Péloponnèse", "Santorin"],
  HU: ["Balaton", "Eger", "Tokaj", "Villány"],
  GE: ["Iméréthie", "Kakhétie", "Kartlie"],
  LB: ["Bekaa", "Mont-Liban"],
  MA: ["Benslimane", "Essaouira", "Meknès"],
  US: ["Californie", "Napa Valley", "New York", "Oregon", "Sonoma", "Washington"],
  CA: ["Colombie-Britannique", "Nouvelle-Écosse", "Ontario", "Québec"],
  AR: ["Mendoza", "Patagonie", "Salta", "San Juan"],
  CL: ["Aconcagua", "Casablanca", "Colchagua", "Maipo", "Maule", "Vallée centrale"],
  UY: ["Canelones", "Maldonado"],
  ZA: ["Constantia", "Franschhoek", "Paarl", "Stellenbosch", "Swartland"],
  AU: [
    "Australie-Méridionale",
    "Australie-Occidentale",
    "Barossa Valley",
    "Nouvelle-Galles du Sud",
    "Tasmanie",
    "Victoria",
  ],
  NZ: ["Central Otago", "Hawke’s Bay", "Marlborough", "Martinborough", "Nelson"],
};

const appellations = {
  FR: [
    "Alsace",
    "Bandol",
    "Beaujolais",
    "Bordeaux",
    "Bourgogne",
    "Cahors",
    "Chablis",
    "Champagne",
    "Châteauneuf-du-Pape",
    "Chinon",
    "Condrieu",
    "Côte-Rôtie",
    "Côtes de Provence",
    "Côtes du Rhône",
    "Crozes-Hermitage",
    "Fleurie",
    "Gevrey-Chambertin",
    "Gigondas",
    "Hermitage",
    "Margaux",
    "Meursault",
    "Morgon",
    "Pauillac",
    "Pomerol",
    "Pouilly-Fuissé",
    "Pouilly-Fumé",
    "Saint-Émilion",
    "Saint-Joseph",
    "Saint-Julien",
    "Sancerre",
    "Saumur-Champigny",
    "Sauternes",
    "Vacqueyras",
    "Vouvray",
  ],
  IT: ["Barbaresco", "Barolo", "Brunello di Montalcino", "Chianti", "Chianti Classico", "Prosecco", "Valpolicella"],
  ES: ["Cava", "Priorat", "Rías Baixas", "Ribera del Duero", "Rioja", "Rueda"],
  PT: ["Douro", "Porto", "Vinho Verde"],
  US: ["Napa Valley", "Sonoma Coast", "Willamette Valley"],
};

const presets = {
  classification: [
    "Premier Cru",
    "Grand Cru",
    "Grand Cru Classé",
    "Premier Grand Cru Classé",
    "Deuxième Grand Cru Classé",
    "Troisième Grand Cru Classé",
    "Quatrième Grand Cru Classé",
    "Cinquième Grand Cru Classé",
    "Cru Bourgeois",
    "Cru Bourgeois Supérieur",
    "Cru Bourgeois Exceptionnel",
    "Cru Classé",
  ],
  grapes: [
    "Aligoté",
    "Cabernet franc",
    "Cabernet sauvignon",
    "Carignan",
    "Chardonnay",
    "Chenin",
    "Cinsault",
    "Gamay",
    "Gewurztraminer",
    "Grenache",
    "Malbec",
    "Marsanne",
    "Merlot",
    "Mourvèdre",
    "Muscat",
    "Nebbiolo",
    "Pinot blanc",
    "Pinot gris",
    "Pinot noir",
    "Riesling",
    "Roussanne",
    "Sangiovese",
    "Sauvignon blanc",
    "Sémillon",
    "Syrah",
    "Tempranillo",
    "Viognier",
  ],
  pairing: [
    "Apéritif",
    "Charcuterie",
    "Dessert",
    "Fromages",
    "Fruits de mer",
    "Gibier",
    "Poisson",
    "Végétarien",
    "Viande blanche",
    "Viande rouge",
    "Volaille",
  ],
};

const formats = [18.75, 20, 25, 37.5, 50, 62, 75, 100, 150, 300, 450, 600, 900, 1200, 1500];
const collator = new Intl.Collator("fr", { sensitivity: "base", numeric: true });

// HA's selector uses strings and arrays. Keep numeric cl and the existing
// comma-separated grape field in the cellar, including for older references.
const formatLabel = (volume) => String(volume).replace(".", ",") + " cl";
function volume(value) {
  const match = String(value)
    .trim()
    .match(/^(\d+(?:[.,]\d+)?)\s*(?:cl)?$/i);
  const cl = match && Number(match[1].replace(",", "."));
  return cl >= 1 && cl <= 10000 ? cl : null;
}

function grapeList(value) {
  const names = (value || "").split(/[,;\/+&\n]|\s+et\s+/i);
  const grapes = [];
  for (const name of names.map((s) => s.trim())) {
    if (name && !grapes.some((g) => collator.compare(g, name) === 0)) grapes.push(name);
  }
  return grapes;
}

export function formValue(name, value) {
  if (name === "grapes") return grapeList(value);
  if (name === "format" && value != null) return formatLabel(value);
  return value;
}

export function wineValue(name, value) {
  if (name === "grapes") return grapeList((value || []).join(", ")).join(", ");
  if (name === "format") return volume(value);
  return value;
}

// Reuse the cellar's spelling, including free values from previous vintages.
export function wineFields(wines) {
  const references = Object.values(wines);
  const sizes = new Set([...formats, ...references.map((w) => w.format)]);
  return (name, country) => {
    if (name === "format") {
      const options = [...sizes].sort((a, b) => a - b).map(formatLabel);
      return { name, required: true, selector: { select: { mode: "dropdown", options, custom_value: true } } };
    }
    if (name === "country") return { name, selector: { country: {} } };
    const byCountry = name === "region" ? regions : name === "area" ? appellations : null;
    const choices = references
      .filter((w) => w[name] && (!byCountry || !country || w.country === country))
      .flatMap((w) => (name === "grapes" ? grapeList(w.grapes) : w[name]));
    if (byCountry) choices.push(...(country ? byCountry[country] || [] : Object.values(byCountry).flat()));
    else if (presets[name]) choices.push(...presets[name]);
    if (!choices.length) return text(name);
    choices.sort(collator.compare);
    const options = choices.filter((v, i) => !i || collator.compare(v, choices[i - 1]));
    return {
      name,
      selector: { select: { mode: "dropdown", options, custom_value: true, multiple: name === "grapes" } },
    };
  };
}
