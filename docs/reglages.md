# Personnaliser Wine Manager

[← Wine Manager](../README.md#guides)

[Réglages](#réglages) · [Affichage et tri](#affichage-et-tri) · [Navigation](#navigation) · [Vérifier et remplacer des entités](#vérifier-et-remplacer-des-entités)

## Réglages

Avec un compte administrateur, ouvrez **Wine Manager** dans la barre latérale de Home Assistant, puis touchez la roue dentée du panneau. Tous les réglages sont regroupés ici. Chaque section repliée résume vos choix. Vous pouvez passer d’une section à l’autre avant d’appuyer sur **Enregistrer**.

- **Affichage** — choisissez la vue de démarrage du foyer (Grille, Liste ou Clayettes) et comparez les deux styles d’étiquettes. Changer de vue dans la cave reste temporaire.
- **Cave et capteurs** — indiquez la capacité en bouteilles et sélectionnez les capteurs de température et d’humidité. Vous pouvez masquer les mesures sans retirer les capteurs. Un appui sur une mesure ouvre sa fiche Home Assistant.
- **Intelligence artificielle** — configurez le sommelier, la lecture des étiquettes et, si nécessaire, une tâche distincte pour les fiches et les accords.
- **Outils de la cave** — complétez ou corrigez les fiches, consultez les [sauvegardes automatiques](sauvegardes.md#sauvegardes-automatiques) ou transférez la cave par fichier JSON. Enregistrez vos modifications avant de lancer un traitement ou une restauration.

<p align="center">
  <a href="captures/etiquettes-reglages.png"><img src="captures/etiquettes-reglages.png" width="31%" alt="Choix du style d’étiquette"></a>
  <a href="captures/cave-capteurs-mobile.png"><img src="captures/cave-capteurs-mobile.png" width="31%" alt="Capacité et sondes de la cave"></a>
  <a href="captures/sauvegarde-mobile.png"><img src="captures/sauvegarde-mobile.png" width="31%" alt="Outils de sauvegarde"></a>
</p>

*Affichage, sondes de la cave et outils de sauvegarde.*

## Affichage et tri

Après avoir consulté le plan des clayettes, revenez en grille ou en liste pour retrouver votre page. Une nouvelle recherche repart de la première page.

Dans **Ma cave**, ouvrez **Par page** sous la grille sur téléphone. En liste ou sur grand écran, ce menu se trouve près du sélecteur de vue. La grille propose **4, 8, 12, 24, 48 ou 96** vins et la liste **5, 10, 20, 50 ou 100**. Les deux vues proposent aussi **Tous les vins**. En mode **Auto**, la grille affiche deux rangées de 2, 3 ou 4 vins selon la largeur. Dans ce même mode, la liste affiche 5 vins sur petit écran et 10 sur grand écran.

Chaque utilisateur retrouve son choix dans le même navigateur, y compris en lecture seule. La grille et la liste mémorisent chacune leur réglage.

En liste, l’en-tête reste visible pendant le défilement. Les nombres de vins et de bouteilles tiennent compte de la recherche et des filtres sur l’ensemble des pages. Appuyez sur le nombre de vins pour trier par nom ou sur le nombre de bouteilles pour trier par quantité. Un second appui inverse le tri.

Sur ordinateur, vous pouvez aussi trier directement par **Millésime**, **Clayette**, **Maturité** ou **Note**. Sur téléphone, le millésime reste près du domaine et ces tris sont accessibles dans **Filtrer et trier**.

<p align="center">
  <a href="captures/liste-ordinateur.png"><img src="captures/liste-ordinateur.png" width="76%" alt="Cave en liste"></a>
  <a href="captures/liste-mobile.png"><img src="captures/liste-mobile.png" width="20%" alt="Choix du nombre de vins par page"></a>
</p>

*La vue Liste et le choix du nombre de vins par page.*

## Navigation

Avec un compte administrateur, le menu de Home Assistant apparaît quand la barre latérale est masquée. Pour les autres comptes, Home Assistant gère la flèche de retour. Après un changement d’onglet, cette flèche ramène à l’onglet précédent.

Le violet prune identifie l’onglet actif, les actions et les sélections de Wine Manager. Il s’adapte au thème clair et au thème sombre de Home Assistant. La maturité, le type de vin et le sens des mouvements conservent leurs couleurs. Pour chaque type de vin, l’étiquette, la pastille, l’onde **Quand boire ?** et les jauges du **Profil gustatif** déclinent une même teinte.

Les quatre onglets de Home Assistant restent en bas sur téléphone et en haut sur ordinateur. Dans **Ma cave**, choisissez **Grille**, **Liste** ou **Clayettes**. Touchez une étiquette pour ouvrir la fiche du vin.

La croix en haut à gauche ferme la fiche ou le détail d’une statistique. Sur mobile, vous pouvez aussi faire glisser le volet vers le bas. Sur ordinateur, un trait apparaît au survol du bord gauche du volet. Faites-le glisser pour ajuster la largeur ou sélectionnez-le avec **Tab** et utilisez les flèches **←** et **→**. Un double-clic rétablit la largeur initiale.

<p align="center">
  <a href="captures/onde-cave-mobile.webp"><img src="captures/onde-cave-mobile.webp" width="31%" alt="Cave sur téléphone en thème clair"></a>
  <a href="captures/onde-cave-sombre.webp"><img src="captures/onde-cave-sombre.webp" width="31%" alt="Cave sur téléphone en thème sombre"></a>
  <a href="captures/onde-fiche-mobile.webp"><img src="captures/onde-fiche-mobile.webp" width="31%" alt="Fiche du vin et période de dégustation"></a>
</p>

*La cave en thèmes clair et sombre, puis la fiche détaillée.*

## Vérifier et remplacer des entités

Avec Alert Manager 2.19.0-dev.15 ou ultérieur, lancez une analyse dans **Cohérence**. Vous pouvez vérifier les sondes de la cave, l’agent de conversation et les tâches IA. Sélectionnez une entité disponible et compatible avec le réglage, puis confirmez les utilisations à modifier. Wine Manager recharge ses options et conserve la cave et son historique. Alert Manager reste facultatif.
