# Suivre le stock et la valeur de la cave

[← Wine Manager](../README.md#guides)

[Vins à boire en priorité](#vins-à-boire-en-priorité) · [Compteurs dans Home Assistant](#compteurs-dans-home-assistant) · [Retrouver un mouvement](#retrouver-un-mouvement) · [Lire les statistiques](#lire-les-statistiques) · [Calculer la valeur et le remplissage](#calculer-la-valeur-et-le-remplissage)

## Vins à boire en priorité

La fenêtre de garde sert à classer les vins. Avant la première année, le vin est **À garder**. Dès la dernière année, il passe en **Priorité**. Entre les deux, il est **À déguster**. Sans date, la maturité reste à préciser.

En grille et en liste, les quatre compteurs suivent la recherche, le type de vin et le filtre **À compléter** sur l’ensemble des pages. **En cave** inclut aussi les bouteilles sans date de garde.

Appuyez sur **Priorité**, **À déguster** ou **À garder** pour afficher les vins concernés. Les quatre compteurs restent visibles avec les mêmes valeurs. Le résumé des résultats indique combien de bouteilles correspondent à la maturité choisie. Appuyez sur **En cave** ou sur la maturité déjà sélectionnée pour retrouver les autres vins en conservant votre recherche et vos filtres.

L’onde **Fin de garde estimée** indique combien de bouteilles arrivent en fin de garde chaque année. La première année inclut les échéances dépassées et la dernière regroupe les années suivantes. Une bouteille sans date de fin reste dans la cave et les compteurs. Elle ne contribue pas à l’onde.

Touchez une année ou faites glisser le doigt sur l’onde pour filtrer les vins. Le bouton au-dessus de l’onde sélectionne l’année qui regroupe le plus de bouteilles. Touchez de nouveau l’année sélectionnée ou la croix pour retirer le filtre. Le bouton d’information ouvre le détail des quantités.

<p align="center">
  <a href="captures/onde-cave-ordinateur.webp"><img src="captures/onde-cave-ordinateur.webp" width="76%" alt="Vue d’ensemble de la cave"></a>
  <a href="captures/onde-cave-mobile.webp"><img src="captures/onde-cave-mobile.webp" width="20%" alt="Cave sur téléphone en thème clair"></a>
</p>

*Les compteurs et la courbe de fin de garde suivent les filtres de la cave.*

## Compteurs dans Home Assistant

Dans **Paramètres → Appareils et services → Wine Manager**, ouvrez l’appareil **Wine Manager**. Ses quatre capteurs sont disponibles dans les tableaux de bord et les automatisations. Ils comptent les bouteilles de toutes les clayettes, quels que soient la recherche et les filtres du panneau.

| Capteur | Bouteilles comptées |
| --- | --- |
| Bouteilles en cave | Toutes les bouteilles en stock, même sans date de garde |
| Bouteilles prioritaires | La dernière année de garde est atteinte ou dépassée |
| Bouteilles à déguster | La période de dégustation est en cours, avant la dernière année de garde |
| Bouteilles à garder | La première année de garde est encore à venir |

Une seule date suffit pour classer un vin. Sans aucune date, il compte uniquement dans le total. Les capteurs se mettent à jour après chaque modification enregistrée et au changement d’année, à minuit dans le fuseau horaire de Home Assistant.

## Retrouver un mouvement

Tous les comptes peuvent consulter **Historique** et **Statistiques**. Dans **Historique**, choisissez une année, un mois ou **Toutes les dates**, puis filtrez les entrées ou les sorties. Un appui sur un mouvement ouvre la fiche, même si la dernière bouteille est sortie. Les mouvements annulés sont exclus de l’historique affiché et des calculs.

L’onde de l’historique indique le nombre de bouteilles entrées en vert au-dessus de la ligne et sorties en bordeaux en dessous. Une entrée de six bouteilles compte pour six dans le bilan et pour un mouvement dans la liste. Le solde correspond aux entrées moins les sorties. Les déplacements entre clayettes restent visibles dans **Tous** et ne changent pas le bilan.

Survolez l’onde ou faites glisser le doigt pour lire les quantités d’un mois. Touchez le mois ou relâchez le doigt pour afficher ses mouvements. Au clavier, utilisez les flèches gauche et droite puis **Entrée**. Un second appui sur le mois, la croix ou **Échap** depuis l’onde rétablit l’année entière. **Toutes les dates** regroupe les mouvements par année. Sélectionnez une année pour retrouver ses douze mois.

Les filtres **Entrées** et **Sorties** limitent la liste et atténuent l’autre moitié de l’onde. Le bilan reste celui de la période complète, quelle que soit la page affichée.

<p align="center">
  <a href="captures/historique-onde-ordinateur.webp"><img src="captures/historique-onde-ordinateur.webp" width="76%" alt="Entrées et sorties avec leur bilan"></a>
  <a href="captures/historique-sorties-mobile.webp"><img src="captures/historique-sorties-mobile.webp" width="20%" alt="Filtre des sorties"></a>
</p>

*Le bilan du mois sur ordinateur et les sorties seules sur téléphone.*

## Lire les statistiques

Dans **Statistiques**, touchez **En cave**, **Valeur** ou **Remplissage** pour consulter les vins, les montants par référence ou les places libres par clayette.

- **Évolution du stock** affiche les six ou douze derniers mois. Chaque point indique le stock en fin de mois, le dernier correspond au stock actuel. Plus les traits de l’onde sont longs, plus il y a eu de bouteilles entrées et sorties ce mois-là. Les déplacements et les annulations sont exclus.
- Survolez la courbe, faites glisser le doigt ou utilisez les flèches du clavier pour lire le bilan. Sélectionnez un mois pour **Voir l’historique** correspondant. Un second appui sur le mois ou **Échap** depuis la courbe rétablit le bilan de la période.
- **Maturité** montre comment évolueraient les bouteilles présentes aujourd’hui, à stock constant, jusqu’à six ans à l’avance. Touchez une année puis un compteur pour voir les vins concernés. **Priorité** cumule les échéances atteintes ou dépassées. **Fin de garde** ne compte que les bouteilles arrivant à échéance pendant l’année choisie. Les dates manquantes restent à préciser.
- **Répartition** compare les types, les régions ou les millésimes en nombre de bouteilles ou en valeur. Touchez une part de l’anneau ou une ligne pour voir les vins du groupe. Les variantes telles que « Rhône » et « RHONE » sont regroupées sans modifier les fiches. Une appellation seule laisse la région **À préciser**.

## Calculer la valeur et le remplissage

La valeur utilise le prix actuel de chaque fiche multiplié par le nombre de bouteilles. Le prix moyen et les pourcentages en valeur portent uniquement sur les bouteilles dont le prix est renseigné, y compris à 0 €. Si des prix manquent, **Prix connus** indique combien de bouteilles entrent dans le calcul.

Le remplissage utilise la capacité globale ou la somme des capacités des clayettes si elles sont toutes renseignées. Si les deux limites existent, la plus basse s’applique.

<p align="center">
  <a href="captures/statistiques-onde-ordinateur.webp"><img src="captures/statistiques-onde-ordinateur.webp" width="76%" alt="Évolution, maturité et répartition du stock"></a>
  <a href="captures/statistiques-projection-mobile.webp"><img src="captures/statistiques-projection-mobile.webp" width="20%" alt="Projection de la maturité"></a>
</p>

*Sélectionnez une année pour voir comment évoluera la maturité des bouteilles en stock.*
