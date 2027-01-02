# Original mockups

[← Wine Manager](../README.md#guides)

[Cellar](#cellar) · [Sommelier](#sommelier) · [From label to cellar](#from-label-to-cellar)

These designs use a fictional 32-bottle cellar. Label recognition and sommelier responses are simulated. See [current screenshots](reglages.md#navigation) for the interface in Home Assistant.

## Cellar

The early designs used photos. Today the cellar displays [virtual labels](fiches.md#virtual-labels). Use **−** and **+** to adjust stock. The location badge shows the shelves and opens the plan.

![Desktop cellar grid](maquettes/ordinateur-cave.webp)

<p>
  <a href="maquettes/mobile-cave.webp"><img src="maquettes/mobile-cave.webp" width="31%" alt="Mobile grid"></a>
  <a href="maquettes/mobile-fiche.webp"><img src="maquettes/mobile-fiche.webp" width="31%" alt="Wine record"></a>
  <a href="maquettes/mobile-plan.webp"><img src="maquettes/mobile-plan.webp" width="31%" alt="Shelf plan"></a>
</p>

| Task | Mobile | Desktop |
| --- | --- | --- |
| Browse | [Grid](maquettes/mobile-cave.webp) · [List](maquettes/mobile-liste.webp) · [Shelves](maquettes/mobile-plan.webp) | [Grid](maquettes/ordinateur-cave.webp) · [List](maquettes/ordinateur-liste.webp) · [Shelves](maquettes/ordinateur-plan.webp) |
| Change display | [Settings](maquettes/mobile-reglages.webp) · [Dark mode](maquettes/mobile-cave-sombre.webp) | [Settings](maquettes/ordinateur-reglages.webp) · [Dark mode](maquettes/ordinateur-cave-sombre.webp) |
| Find a wine | [Filters](maquettes/mobile-filtres.webp) · [Wine record](maquettes/mobile-fiche.webp) | [Filters](maquettes/ordinateur-filtres.webp) · [Side panel](maquettes/ordinateur-fiche.webp) |
| Adjust stock | [Add](maquettes/mobile-ajout.webp) · [Choose shelf](maquettes/mobile-clayette.webp) | [Add](maquettes/ordinateur-ajout.webp) · [Choose shelf](maquettes/ordinateur-clayette.webp) |
| Record a tasting (actual screenshots) | [When opening a bottle](captures/degustation-mobile.png) | [When opening a bottle](captures/degustation-ordinateur.png) |
| Track stock | [History](maquettes/mobile-historique.webp) · [Statistics](maquettes/mobile-statistiques.webp) | [History](maquettes/ordinateur-historique.webp) · [Statistics](maquettes/ordinateur-statistiques.webp) |

## Sommelier

Choose a dish or ask a question. Each recommendation shows an available wine, the reason for the pairing, and a serving temperature. Open the record or locate the bottle from the suggestion.

![Sommelier pairing for lamb](maquettes/ordinateur-sommelier.webp)

| Task | Mobile | Desktop |
| --- | --- | --- |
| Find a pairing | [Suggestions](maquettes/mobile-sommelier.webp) | [Suggestions](maquettes/ordinateur-sommelier.webp) |
| Refine the dish and budget | [Chat](maquettes/mobile-discussion.webp) | [Chat](maquettes/ordinateur-discussion.webp) |

## From label to cellar

Open the scanner with the camera icon or **Add**. Frame the label, review the details, select a quantity and shelf, then confirm. The camera mockup is followed by two Home Assistant screenshots using simulated recognition.

<p>
  <a href="maquettes/scan-photo.webp"><img src="maquettes/scan-photo.webp" width="31%" alt="Camera mockup"></a>
  <a href="captures/lecture-mobile.png"><img src="captures/lecture-mobile.png" width="31%" alt="Review of simulated label data"></a>
  <a href="captures/apres-lecture-mobile.png"><img src="captures/apres-lecture-mobile.png" width="31%" alt="Saved wine label"></a>
</p>

Other scanner designs · [Gallery](maquettes/scan-galerie.webp) · [AI suggestions](maquettes/scan-suggestions.webp) · [Existing wine](maquettes/scan-doublon.webp) · [Uncertain vintage](maquettes/scan-millesime.webp)
