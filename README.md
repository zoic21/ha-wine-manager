# Wine Manager

Wine Manager est un projet d’intégration Home Assistant pour gérer sa cave, retrouver une bouteille et choisir un vin pour un repas.

**En conception.** Les maquettes Signature ci-dessous sont la référence validée pour le développement. Elles utilisent une cave fictive de 32 bouteilles. La lecture des étiquettes et les réponses du sommelier sont simulées. Aucune version n’est encore installable.

[Cahier des charges et jalons](docs/cahier-des-charges.md) · [Règles de contribution](AGENTS.md)

## Maquettes

### Ma cave

La grille conserve les photos des étiquettes. Les boutons **−** et **+** ajustent le stock. La pastille sur la photo indique les clayettes du vin et ouvre le plan de la cave.

![Grille sur ordinateur avec les compteurs de stock et de maturité, les huit références et les commandes de stock](docs/maquettes/ordinateur-cave.webp)

<p>
  <a href="docs/maquettes/mobile-cave.webp"><img src="docs/maquettes/mobile-cave.webp" width="31%" alt="Grille sur mobile avec deux vins par ligne"></a>
  <a href="docs/maquettes/mobile-fiche.webp"><img src="docs/maquettes/mobile-fiche.webp" width="31%" alt="Fiche du vin Les Terrasses 2022 avec six bouteilles réparties sur deux clayettes"></a>
  <a href="docs/maquettes/mobile-plan.webp"><img src="docs/maquettes/mobile-plan.webp" width="31%" alt="Les quatre bouteilles de la clayette 2 sont sélectionnées, les deux autres se trouvent sur la clayette 4"></a>
</p>

| Parcours | Mobile | Ordinateur |
| --- | --- | --- |
| Parcourir la cave | [Grille](docs/maquettes/mobile-cave.webp) · [Liste](docs/maquettes/mobile-liste.webp) · [Clayettes](docs/maquettes/mobile-plan.webp) | [Grille](docs/maquettes/ordinateur-cave.webp) · [Liste](docs/maquettes/ordinateur-liste.webp) · [Clayettes](docs/maquettes/ordinateur-plan.webp) |
| Changer la présentation | [Réglages](docs/maquettes/mobile-reglages.webp) · [Thème sombre](docs/maquettes/mobile-cave-sombre.webp) | [Réglages](docs/maquettes/ordinateur-reglages.webp) · [Thème sombre](docs/maquettes/ordinateur-cave-sombre.webp) |
| Retrouver un vin | [Filtres](docs/maquettes/mobile-filtres.webp) · [Fiche](docs/maquettes/mobile-fiche.webp) | [Filtres](docs/maquettes/ordinateur-filtres.webp) · [Volet latéral](docs/maquettes/ordinateur-fiche.webp) |
| Entrer ou sortir des bouteilles | [Ajout](docs/maquettes/mobile-ajout.webp) · [Choix de la clayette](docs/maquettes/mobile-clayette.webp) | [Ajout](docs/maquettes/ordinateur-ajout.webp) · [Choix de la clayette](docs/maquettes/ordinateur-clayette.webp) |
| Noter une dégustation | [Modifier la fiche](docs/maquettes/mobile-edition.webp) | [Modifier la fiche](docs/maquettes/ordinateur-edition.webp) |
| Suivre la cave | [Historique](docs/maquettes/mobile-historique.webp) · [Statistiques](docs/maquettes/mobile-statistiques.webp) | [Historique](docs/maquettes/ordinateur-historique.webp) · [Statistiques](docs/maquettes/ordinateur-statistiques.webp) |

### Sommelier

Choisir un plat ou poser une question libre. Chaque proposition indique le vin disponible, la raison de l’accord et la température de service. Depuis la suggestion, on peut ouvrir la fiche ou localiser la bouteille.

![Accord entre un agneau rôti et Les Terrasses 2022, avec le champ de question libre](docs/maquettes/ordinateur-sommelier.webp)

| Parcours | Mobile | Ordinateur |
| --- | --- | --- |
| Choisir un accord | [Suggestions](docs/maquettes/mobile-sommelier.webp) | [Suggestions](docs/maquettes/ordinateur-sommelier.webp) |
| Préciser le plat et le budget | [Discussion](docs/maquettes/mobile-discussion.webp) | [Discussion](docs/maquettes/ordinateur-discussion.webp) |

### De l’étiquette à la cave

L’appareil photo de l’en-tête et le bouton **Ajouter** donnent accès au scanner. La photo prépare une fiche modifiable. L’utilisateur vérifie les informations, choisit la quantité et la clayette, puis valide l’entrée en stock.

<p>
  <a href="docs/maquettes/scan-photo.webp"><img src="docs/maquettes/scan-photo.webp" width="31%" alt="Prise de vue de l’étiquette Les Roches 2021"></a>
  <a href="docs/maquettes/scan-fiche.webp"><img src="docs/maquettes/scan-fiche.webp" width="31%" alt="Fiche préremplie avec les sept mentions de l’étiquette"></a>
  <a href="docs/maquettes/scan-resultat.webp"><img src="docs/maquettes/scan-resultat.webp" width="31%" alt="Deux bouteilles ajoutées sur la clayette 4"></a>
</p>

[Galerie](docs/maquettes/scan-galerie.webp) · [Suggestions de l’IA](docs/maquettes/scan-suggestions.webp) · [Vin déjà en cave](docs/maquettes/scan-doublon.webp) · [Millésime incertain](docs/maquettes/scan-millesime.webp)
