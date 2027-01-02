# Maquettes initiales

[← Wine Manager](../README.md#guides)

[Ma cave](#ma-cave) · [Sommelier](#sommelier) · [De l’étiquette à la cave](#de-létiquette-à-la-cave)

Les maquettes ci-dessous illustrent les parcours envisagés avec une cave fictive de 32 bouteilles. Les [captures de l’intégration](reglages.md#navigation) montrent la navigation actuelle. Dans ces maquettes, la lecture des étiquettes et les réponses du sommelier sont simulées.

## Ma cave

Ces maquettes historiques utilisent des photos. Toutes les vues de la cave affichent désormais des [étiquettes virtuelles](fiches.md#étiquettes-virtuelles). Les boutons **−** et **+** ajustent le stock. La pastille sur l’étiquette indique les clayettes du vin et ouvre le plan de la cave.

![Grille sur ordinateur avec les compteurs de stock et de maturité, les huit références et les commandes de stock](maquettes/ordinateur-cave.webp)

<p>
  <a href="maquettes/mobile-cave.webp"><img src="maquettes/mobile-cave.webp" width="31%" alt="Grille sur mobile avec deux vins par ligne"></a>
  <a href="maquettes/mobile-fiche.webp"><img src="maquettes/mobile-fiche.webp" width="31%" alt="Fiche du vin Les Terrasses 2022 avec six bouteilles réparties sur deux clayettes"></a>
  <a href="maquettes/mobile-plan.webp"><img src="maquettes/mobile-plan.webp" width="31%" alt="Les quatre bouteilles de la clayette 2 sont sélectionnées, les deux autres se trouvent sur la clayette 4"></a>
</p>

| Parcours | Mobile | Ordinateur |
| --- | --- | --- |
| Parcourir la cave | [Grille](maquettes/mobile-cave.webp) · [Liste](maquettes/mobile-liste.webp) · [Clayettes](maquettes/mobile-plan.webp) | [Grille](maquettes/ordinateur-cave.webp) · [Liste](maquettes/ordinateur-liste.webp) · [Clayettes](maquettes/ordinateur-plan.webp) |
| Changer la présentation | [Réglages](maquettes/mobile-reglages.webp) · [Thème sombre](maquettes/mobile-cave-sombre.webp) | [Réglages](maquettes/ordinateur-reglages.webp) · [Thème sombre](maquettes/ordinateur-cave-sombre.webp) |
| Retrouver un vin | [Filtres](maquettes/mobile-filtres.webp) · [Fiche](maquettes/mobile-fiche.webp) | [Filtres](maquettes/ordinateur-filtres.webp) · [Volet latéral](maquettes/ordinateur-fiche.webp) |
| Entrer ou sortir des bouteilles | [Ajout](maquettes/mobile-ajout.webp) · [Choix de la clayette](maquettes/mobile-clayette.webp) | [Ajout](maquettes/ordinateur-ajout.webp) · [Choix de la clayette](maquettes/ordinateur-clayette.webp) |
| Noter une dégustation (captures réelles) | [À l’ouverture](captures/degustation-mobile.png) | [À l’ouverture](captures/degustation-ordinateur.png) |
| Suivre la cave | [Historique](maquettes/mobile-historique.webp) · [Statistiques](maquettes/mobile-statistiques.webp) | [Historique](maquettes/ordinateur-historique.webp) · [Statistiques](maquettes/ordinateur-statistiques.webp) |

## Sommelier

Choisir un plat ou poser une question libre. Chaque proposition indique le vin disponible, la raison de l’accord et la température de service. Depuis la suggestion, on peut ouvrir la fiche ou localiser la bouteille.

![Accord entre un agneau rôti et Les Terrasses 2022, avec le champ de question libre](maquettes/ordinateur-sommelier.webp)

| Parcours | Mobile | Ordinateur |
| --- | --- | --- |
| Choisir un accord | [Suggestions](maquettes/mobile-sommelier.webp) | [Suggestions](maquettes/ordinateur-sommelier.webp) |
| Préciser le plat et le budget | [Discussion](maquettes/mobile-discussion.webp) | [Discussion](maquettes/ordinateur-discussion.webp) |

## De l’étiquette à la cave

L’appareil photo de l’en-tête et le bouton **Ajouter** donnent accès au scanner. Après le cadrage, vérifiez les informations, choisissez la quantité et la clayette, puis validez l’entrée en stock. La maquette de prise de vue est suivie de deux captures de Home Assistant avec une lecture simulée.

<p>
  <a href="maquettes/scan-photo.webp"><img src="maquettes/scan-photo.webp" width="31%" alt="Prise de vue de l’étiquette Les Roches 2021"></a>
  <a href="captures/lecture-mobile.png"><img src="captures/lecture-mobile.png" width="31%" alt="Fiche préremplie avec les sept mentions de l’étiquette"></a>
  <a href="captures/apres-lecture-mobile.png"><img src="captures/apres-lecture-mobile.png" width="31%" alt="Fiche des Roches avec une étiquette générée après ajout"></a>
</p>

Maquettes initiales du scanner · [Galerie](maquettes/scan-galerie.webp) · [Suggestions de l’IA](maquettes/scan-suggestions.webp) · [Vin déjà en cave](maquettes/scan-doublon.webp) · [Millésime incertain](maquettes/scan-millesime.webp)
