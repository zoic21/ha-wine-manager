# Wine Manager

Projet d’intégration Home Assistant pour gérer une cave à vin, localiser les bouteilles et choisir un vin à partir du stock disponible.

**En conception.** Les écrans ci-dessous sont des maquettes avec des données fictives. La reconnaissance des étiquettes et le sommelier sont simulés. Aucune version n’est encore installable.

[Cahier des charges et jalons](docs/cahier-des-charges.md) · [Règles de contribution](AGENTS.md)

## Maquettes

### De l’étiquette à la cave

La photo prépare une fiche modifiable. L’utilisateur vérifie les informations, choisit la quantité et la clayette, puis valide l’entrée en stock.

<p>
  <a href="docs/maquettes/scan-photo.webp"><img src="docs/maquettes/scan-photo.webp" width="31%" alt="Prise de vue de l’étiquette Les Roches 2021"></a>
  <a href="docs/maquettes/scan-fiche.webp"><img src="docs/maquettes/scan-fiche.webp" width="31%" alt="Fiche préremplie avec les sept mentions de l’étiquette"></a>
  <a href="docs/maquettes/scan-resultat.webp"><img src="docs/maquettes/scan-resultat.webp" width="31%" alt="Deux bouteilles ajoutées sur la clayette 3"></a>
</p>

[Ajouter des bouteilles](docs/maquettes/mobile-ajout.webp) · [Galerie](docs/maquettes/scan-galerie.webp) · [Suggestions de l’IA](docs/maquettes/scan-suggestions.webp) · [Vin déjà en cave](docs/maquettes/scan-doublon.webp) · [Millésime incertain](docs/maquettes/scan-millesime.webp)

### Ma cave

![Ma cave sur ordinateur avec les huit références du jeu d’exemple](docs/maquettes/ordinateur-cave.webp)

| Parcours | Mobile | Ordinateur |
| --- | --- | --- |
| Parcourir la cave | [Clair](docs/maquettes/mobile-cave.webp) · [Sombre](docs/maquettes/mobile-cave-sombre.webp) · [Filtres](docs/maquettes/mobile-filtres.webp) | [Grille](docs/maquettes/ordinateur-cave.webp) |
| Retrouver un vin | [Fiche](docs/maquettes/mobile-fiche.webp) · [Choix de la clayette](docs/maquettes/mobile-clayette.webp) | [Volet latéral](docs/maquettes/ordinateur-fiche.webp) |
| Noter une dégustation | [Fenêtre mobile](docs/maquettes/mobile-edition.webp) | [Fenêtre centrée](docs/maquettes/ordinateur-edition.webp) |
| Demander un accord au sommelier | [Conversation](docs/maquettes/mobile-sommelier.webp) | [Discussions et suggestions](docs/maquettes/ordinateur-sommelier.webp) |
| Consulter l’historique | [Mouvements](docs/maquettes/mobile-historique.webp) | [Mouvements](docs/maquettes/ordinateur-historique.webp) |
| Suivre le stock et la maturité | [Statistiques](docs/maquettes/mobile-statistiques.webp) | [Statistiques](docs/maquettes/ordinateur-statistiques.webp) |
