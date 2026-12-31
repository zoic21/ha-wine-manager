# Wine Manager · Cahier des charges et jalons

Wine Manager doit permettre de choisir un vin, de retrouver la bouteille et de mettre le stock à jour en quelques gestes depuis Home Assistant. La gestion manuelle reste utilisable sans appareil photo et sans IA.

**Référence validée le 26 décembre 2026** — Les [maquettes Signature sur mobile et ordinateur](../README.md#maquettes) définissent les parcours à développer. Elles conservent la grille d’étiquettes et la fiche initiales, reprennent les commandes d’Inventaire, intègrent le plan dans **Ma cave** et les accords dans **Sommelier**. Les données, la lecture des étiquettes et les réponses du sommelier sont simulées.

## Suivi

Cocher chaque jalon après validation de ses critères dans Home Assistant. J0 porte uniquement sur la conception.

- [x] J0 · Maquettes Signature validées sur mobile et ordinateur
- [x] J1 · Installation, navigation et réglages du panneau
- [x] J2 · Grille, liste, plan des clayettes, fiche et mouvements de stock
- [x] J3 · Ajout par photo, vérification de la fiche et détection des doublons
- [x] J4 · Historique et statistiques reliés aux filtres de la cave
- [x] J5 · Accords illustrés et discussion libre avec le sommelier
- [ ] J6 · Validation des parcours dans Home Assistant avant diffusion

Les scénarios de recette repartent chacun de la même cave fictive. Elle contient **32 bouteilles de 8 références**, réparties sur six clayettes de 8, 10, 6, 4, 6 et 6 places. Ces nombres servent uniquement aux tests.

## J1 · Installation, navigation et réglages

- Installer l’intégration personnalisée `wine_manager` manuellement ou via un dépôt personnalisé HACS. La configurer dans Home Assistant et conserver les données localement. Utiliser des identifiants stables pour les références et les emplacements.
- Ouvrir le panneau depuis la barre latérale. Garder un seul en-tête. Pour les administrateurs, utiliser le menu natif de Home Assistant et afficher les réglages, l’appareil photo et un **+** sur fond prune avec le nom accessible « Ajouter ». Pour les autres comptes, laisser Home Assistant gérer la flèche de retour selon le contexte de navigation.
- Utiliser les onglets de Home Assistant pour **Ma cave**, **Sommelier**, **Historique** et **Statistiques**. Sur [mobile](captures/onde-cave-mobile.webp), ils restent en bas de l’écran, au-dessus de la zone réservée aux gestes. Sur ordinateur, ils restent en haut. Le retour du navigateur et la flèche, lorsqu’elle est visible, retrouvent l’onglet précédent.
- Réserver le violet prune au panneau Wine Manager et à ses [composants natifs](../AGENTS.md). L’utiliser pour les onglets actifs, les actions, les sélections et les ondes de la cave et du stock. En [thème clair](captures/onde-cave-mobile.webp), utiliser `#784098`. En [thème sombre](captures/onde-cave-sombre.webp), utiliser `#CDA0EA` pour les accents et `#8C51AC` pour les boutons à texte blanc. Suivre les changements de thème de Home Assistant sans rechargement.
- Utiliser les mêmes commandes de stock en grille et en liste. Les boutons **−** et **+** ont un fond prune léger, des angles arrondis et une zone tactile plus grande que le carré visible. Garder les libellés de maturité et les couleurs des types de vin, des maturités, des entrées et sorties et des messages d’erreur.
- Reprendre les variables du thème Signature pour les angles, les bordures, les ombres et la taille des noms. Prévoir des valeurs par défaut sans thème personnalisé. Ajuster les angles des étiquettes à ceux des cartes et conserver leurs polices de gravure et de monogramme. Décliner la teinte du type de vin sur l’étiquette, la pastille, l’onde de dégustation et les jauges du profil. Garder la même teinte dans les statistiques et sur les clayettes.
- Placer la croix de fermeture en haut à gauche des volets de fiche et de statistiques. Conserver les actions visibles pendant le défilement, avec l’action principale à droite et les mêmes marges de contenu dans les deux volets.
- Faire suivre à la surbrillance le contour des boutons **Filtrer et trier**, **Localiser**, des flèches de pagination encadrées et du bouton **Envoyer** du Sommelier.
- Ouvrir **Ma cave** en grille par défaut. Les réglages permettent de choisir **Grille**, **Liste** ou **Clayettes** au démarrage et d’afficher les mesures disponibles. La capacité et les capteurs de température et d’humidité sont facultatifs. Ne jamais afficher de valeur fictive si une mesure manque.
- Regrouper les réglages dans le panneau Wine Manager. Sur la page de l’intégration Home Assistant, conserver le menu de gestion sans second bouton de configuration. Ouvrir les réglages à leur taille finale. Pendant le [chargement dans Home Assistant](captures/chargement-reglages-mobile.webp), laisser **Annuler** accessible et **Enregistrer** désactivé. Signaler un échec de chargement.
- Regrouper les réglages dans quatre sections natives. Ouvrir **Affichage** par défaut ou **Intelligence artificielle** depuis les raccourcis du scanner et du sommelier. Afficher un résumé des choix dans chaque section repliée. Laisser 12 px avant le premier champ dans [les réglages](captures/cave-capteurs-mobile.png). Après repli, garder un en-tête sans fond gris et conserver le repère du clavier sur le chevron. Garder le formulaire dans les limites du panneau, même après plusieurs appuis rapides ou la sélection d’un capteur. Conserver les saisies lors du passage d’une section à l’autre. Activer **Enregistrer** uniquement en cas de modification.
- Réunir la capacité, les capteurs et l’affichage des mesures dans **Cave et capteurs**. Dans **Outils de la cave**, distinguer les traitements des fiches de l’import et de l’export JSON. Si des modifications sont en attente, seul l’export reste disponible.
- Dans les [réglages](captures/etiquettes-reglages.png), présenter les deux styles avec les mêmes étiquettes générées que dans la cave. Conserver le choix pour tout le foyer après enregistrement et rechargement. Annuler laisse le style précédent en place.

**Recette** — Partir d’une installation vierge sans IA ni capteur. Ouvrir la cave vide, accéder à l’ajout manuel puis revenir au panneau. Choisir la liste dans les réglages, enregistrer et rouvrir le panneau. Le choix doit être conservé. Recharger l’intégration sans dupliquer le panneau ni ses écoutes.

**Recette validée sur Home Assistant Core 2026.12.3** — Chargement depuis `custom_components`, tests dans Chromium de 320 à 1 440 px en clair et sombre, annulation et persistance des réglages, mesures indisponibles et rechargement du panneau.

**Implémentation J1** — L’entrée de configuration identifie la cave. Home Assistant conserve les réglages communs au foyer. Seuls les administrateurs les modifient. Les vues restent accessibles aux autres utilisateurs. Les essais de saisie de J1 ne sont pas repris en J2.

[Réglages mobiles](captures/etiquettes-reglages.png) · [Réglages sur ordinateur](captures/reglages-ordinateur.png) · [Thème sombre sur mobile](maquettes/mobile-cave-sombre.webp) · [Thème sombre sur ordinateur](maquettes/ordinateur-cave-sombre.webp)

## J2 · Ma cave, fiche et stock

**Accès validé** — Toute modification est réservée aux administrateurs et contrôlée par l’intégration. Les autres comptes consultent la cave, recherchent, filtrent et localisent les bouteilles.

**Données** — Les références et les clayettes ont des identifiants stables, indépendants du nom et de la position. Le domaine est obligatoire à la création et à la modification. Il précède la cuvée, facultative. Distinguer les références par domaine, cuvée, couleur, millésime et format. Sans cuvée, tenir également compte de l’appellation. Une référence épuisée reste disponible pour un réassort.

Afficher directement les **cépages** avec l’origine du vin. Permettre de rechercher, ajouter et retirer chaque cépage d’un assemblage indépendamment. Les valeurs personnalisées complètent les suggestions de la cave. Présélectionner **75 cl** et accepter un autre format de la liste ou une contenance libre entre 1 et 10 000 cl.

Le pays, la région, l’appellation et le classement sont facultatifs. Conserver les anciennes dates d’achat sans les demander à la saisie ou au scan. Le pays utilise la liste native Home Assistant. Les régions et appellations proposées dépendent du pays choisi. Accepter une valeur libre et la proposer aux prochaines saisies. Réutiliser les données de la cave pour les cuvées, domaines, classements, cépages et accords. Les listes et la saisie manuelle fonctionnent sans IA.

### Trois vues du même stock

La grille et la liste affichent des étiquettes virtuelles en [Gravure](captures/gravure-mobile.png) par défaut ou en [Monogramme](captures/monogramme-mobile.png). Ces captures proviennent de Home Assistant avec des données fictives. Dans la grille, donner la priorité au domaine, puis afficher la cuvée si elle existe et le millésime ou « NM ». Réduire le décor quand le domaine passe sur deux lignes. Réutiliser le même rendu sur toutes les fiches, dans les sélecteurs et chez le sommelier. Générer chaque étiquette dans le navigateur, sans fichier par vin. Choisir l’une des huit gravures selon le seul nom normalisé du domaine.

À l’ouverture et à la fermeture des menus, conserver les étiquettes des vins qui restent visibles, même si la grille change de nombre de colonnes. Lors du redimensionnement de la fiche sur ordinateur, adapter la largeur de l’en-tête au volet et conserver la taille du dessin.

| Vue | Comportement attendu | Maquettes |
| --- | --- | --- |
| Grille | Deux tuiles par ligne sur téléphone et jusqu’à quatre sur grand écran. Afficher l’étiquette, le domaine, la cuvée éventuelle, le millésime, l’appellation, la couleur, la maturité, la note connue et la quantité. La pastille sur l’image ouvre le plan à l’emplacement du vin. | [Mobile](maquettes/mobile-cave.webp) · [Ordinateur](maquettes/ordinateur-cave.webp) |
| Liste | Une ligne par référence. Sur téléphone, garder le millésime près du domaine et les boutons de stock accessibles. Dès 950 px de largeur du panneau, séparer les colonnes Millésime, Clayette, Maturité et Note. Afficher un tiret en l’absence de note. | Captures [mobile](captures/liste-mobile.png) · [ordinateur](captures/liste-ordinateur.png) |
| Clayettes | Afficher le nom et le stock de chaque rangée, ainsi que les places libres si la capacité est connue. Afficher l’année complète, un tiret si elle manque ou la quantité précédée de × pour les groupes. Conserver la position du plan lors de la sélection. **Localiser** recherche dans tout le stock et présente 20 résultats par page. Une nouvelle saisie revient à la première page. La sélection distingue la clayette active et les autres emplacements de la même référence. Un appui sur une place libre prépare l’ajout sur cette clayette. | Captures [mobile](captures/clayettes-mobile.webp) · [ordinateur](captures/clayettes-ordinateur.webp) |

En liste, garder l’en-tête visible pendant le défilement. Intégrer le nombre de vins à gauche et le nombre de bouteilles au-dessus des quantités, après recherche et filtres et avant pagination. Chaque titre trie la colonne correspondante et revient à la première page. Indiquer le sens du tri par une flèche et l’inverser au second appui. Garder les valeurs manquantes à la fin.

Placer **Par page** sous la grille lorsque le panneau mesure moins de 650 px. Dans les autres cas, conserver le menu avant le sélecteur de vue. En grille, proposer **4, 8, 12, 24, 48, 96** ou **Tous les vins**. **Auto** affiche 4 vins sous 650 px, 6 sous 950 px et 8 au-delà. En liste, proposer **5, 10, 20, 50, 100** vins ou **Tous les vins**. Par défaut, **Auto** affiche 5 références sous 650 px de largeur du panneau et 10 dès 650 px. Conserver le premier vin de la page actuelle parmi les vins affichés lors d’un changement de taille. Mémoriser ce choix par vue, par utilisateur et par navigateur, y compris en lecture seule. Respecter les filtres et la recherche sans modifier les autres vues.

En grille et en liste, recalculer **En cave**, **Priorité**, **À déguster** et **À garder** après la recherche, le type de vin et le filtre **À compléter**, avant la sélection de maturité et la pagination. Les mouvements actualisent ces compteurs. Inclure les maturités inconnues dans **En cave**. Afficher quatre zéros si la recherche et les filtres communs ne trouvent aucun vin. La maturité filtre les résultats, leur résumé et les fins de garde. **En cave** ou un second appui sur la même maturité retire cette sélection en conservant les autres critères. Conserver le stock global pour le plan, les capacités et les statistiques.

Afficher une seule onde **Fin de garde estimée** sous les compteurs sur [mobile](captures/onde-cave-mobile.webp) et à leur droite sur [ordinateur](captures/onde-cave-ordinateur.webp). Calculer sept années avant pagination. Compter une fois chaque bouteille à son année de fin, toutes clayettes confondues. Regrouper les dates passées avec l’année courante et les dates plus lointaines avec la dernière année. Exclure les fins inconnues de l’onde et indiquer leur nombre dans le détail. Masquer l’onde sans échéance connue, sauf si un filtre annuel reste à retirer.

Permettre de choisir une année au toucher, par glissement, à la souris ou au clavier. Filtrer la grille et la liste au relâchement, conserver la répartition des autres années et revenir à la première page. Retirer le filtre au second appui, à la fermeture de la sélection, au changement de maturité ou au passage à la nouvelle année dans Home Assistant. Dans les tuiles, afficher la période de dégustation près de la maturité sans répéter l’onde.

Regrouper les [quatre capteurs de stock](../README.md#compteurs-dans-home-assistant) sur un seul appareil **Wine Manager**. Compter les bouteilles de toutes les clayettes selon les mêmes règles que dans **Ma cave**, indépendamment des filtres. Recalculer les valeurs après chaque écriture confirmée, après restauration et au 1er janvier à minuit, heure locale de Home Assistant. Conserver l’appareil et les identifiants des entités au rechargement.

Ajouter la recherche par vin, domaine, année, origine, classement, cépage ou arôme, les filtres par type et maturité et le tri par nom, millésime, clayette, maturité, note, quantité ou fin de garde. Pour un vin réparti sur plusieurs clayettes, retenir la première dans l’ordre du plan. Conserver la recherche, les filtres et la page au retour d’une fiche ou du plan des clayettes vers la vue d’origine. Si la page a disparu après un mouvement de stock, afficher la dernière page disponible. Une nouvelle recherche repart de la première page.

Dans **Filtrer et trier**, proposer **À compléter** pour les références en stock sans domaine, pays, région, cépages ou accords. Un accord écrit ou au moins un score renseigné, même à 0 %, suffit pour les accords. Afficher les champs manquants sur la carte et la fiche. Combiner avec la recherche, le type, la maturité et le tri. Retirer le filtre seul doit préserver ces critères. Ne pas exiger de cuvée, de millésime, de données d’achat ni de profil IA.

Captures de Home Assistant avec une cave fictive · [Filtre sur mobile](captures/filtre-mobile.webp) · [Résultats sur ordinateur](captures/a-completer-ordinateur.webp)

### Organisation des clayettes

- Dans **Clayettes → Organiser**, permettre à un administrateur de nommer, ajouter et ordonner les racks, puis de supprimer un rack vide. Conserver au moins un rack. Reprendre les anciennes clayettes dans leur ordre d’origine.
- Déplacer une clayette avec les flèches ou trier les noms dans l’ordre naturel (0, 2, 10). Autoriser le transfert d’une clayette entière entre racks. Enregistrer en une fois, sans modifier les références, les quantités, les capacités ni le journal. Refuser un plan périmé, incomplet ou contenant deux fois la même clayette.
- Présenter les emplacements dans l’ordre des racks et des clayettes du plan. Distinguer les clayettes homonymes par leur rack dans les sélecteurs et les fiches. Afficher les racks côte à côte quand la place le permet et les empiler sur téléphone. Préserver la localisation d’un vin et son déplacement entre racks.

Captures de Home Assistant avec une cave fictive · [Organisation sur mobile](captures/organiser-mobile.webp) · [Plan sur ordinateur](captures/clayettes-ordinateur.webp)

### Fiche et mouvements

- Sur [mobile](captures/onde-fiche-mobile.webp), ouvrir la fiche dans le volet inférieur de Home Assistant en position haute. Sur [ordinateur](captures/onde-fiche-ordinateur.webp), ouvrir le volet à droite. Utiliser l’étiquette comme en-tête, selon le style choisi pour la cave. Donner la priorité au domaine, puis à la cuvée éventuelle et au millésime. Afficher les cépages sous l’étiquette lorsqu’ils sont renseignés.
- Sous l’étiquette et les cépages, afficher **Quand boire ?** avec la maturité. Colorer la période de dégustation selon le type de vin et placer un repère sur l’année de Home Assistant, y compris en dehors de la période. Avec une seule borne connue, afficher cette date en texte. Vérifier la lisibilité sur [mobile](captures/onde-fiche-mobile.webp) et [ordinateur](captures/onde-fiche-ordinateur.webp) avec des vins fictifs.
- Dans la fiche complète, regrouper les clayettes et la valeur en cave. Chaque clayette ouvre le plan sur le vin sélectionné. Afficher le profil gustatif et les arômes disponibles, les conseils de service, les [accords et les dégustations](captures/fiche-profil-mobile.png). Garder les actions disponibles en bas du volet pendant le défilement, avec **Déplacer** à gauche et **Ouvrir une bouteille** à droite.
- Proposer une **Remarque** facultative de 4 000 caractères maximum à la création et à la [modification du vin](captures/edition-ordinateur.png). L’afficher [sous le stock](captures/remarque-mobile.png) uniquement si elle est renseignée, en conservant les sauts de ligne. Elle appartient à la référence et reste indépendante des avis de dégustation. L’inclure dans les sauvegardes et l’exclure des demandes à l’IA.
- Dans le [menu ⋮ en haut à droite](captures/menu-yaml-mobile.png) de la création manuelle et de la modification, proposer **Modifier en YAML** puis **Modifier visuellement**. Conserver les saisies lors du changement de mode et permettre la validation depuis l’[éditeur YAML natif](captures/edition-yaml-ordinateur.png). Signaler les erreurs de syntaxe et les clés inconnues sans perdre le brouillon. Exclure du YAML le stock, les emplacements, les dégustations et le profil gustatif.
- Comme dans Alert Manager, afficher un trait le long du bord gauche au survol, au focus clavier et pendant le glissement. Suivre le pointeur sans délai. Ajuster la largeur par pas de 16 px avec les flèches et rétablir les 560 px par double-clic, dans la limite de la place disponible.
- **Ajouter** crée une référence ou complète un stock existant. Une référence peut occuper plusieurs clayettes. Une couleur, un millésime ou un format différent constitue une référence distincte. Permettre de corriger les informations et le prix. Afficher le domaine et la cuvée sur plusieurs lignes si nécessaire. Si le domaine se termine par la cuvée, proposer une correction explicite. Annuler une modification laisse la fiche intacte.
- En création manuelle, proposer **Ajouter au stock** uniquement si une seule fiche possède la même identité, millésime et format compris. Montrer la fiche existante, la quantité, la clayette et le stock après ajout. **Retour** conserve le brouillon. Seule la confirmation crée le mouvement avec son éventuel prix unitaire. Préserver la fiche et ses dégustations.
- En grille et en liste, **−** ouvre une bouteille et **+** ajoute une bouteille. Si l’emplacement est ambigu, demander la clayette. Avec plusieurs racks, proposer le [choix du rack puis de la clayette](captures/ajout-rack-mobile.webp) pour tout ajout manuel ou par scan, y compris via **+**. Changer de rack écarte la clayette précédente. Préremplir l’emplacement choisi sur le plan. Si aucune clayette n’existe, créer la première dans le rack sélectionné à la validation. Sur le plan, **Ouvrir ici** ne retire une bouteille que de la clayette sélectionnée. Conserver les anciens cadeaux dans l’historique.
- À partir de deux clayettes, proposer [**Déplacer**](captures/deplacer-mobile.webp) sur le plan et sur la fiche. Le glisser-déposer change une bouteille de rangée et demande la quantité pour un groupe. Présélectionner le stock total du vin et plafonner la quantité à ce stock. Au choix ou au changement du départ, appliquer ces deux règles au stock de la clayette choisie. Conserver la quantité choisie si seule la destination change. Vérifier le stock de départ et les places à destination, même lorsque la capacité globale est atteinte. Enregistrer et annuler les deux changements de stock ensemble.
- Après chaque ouverture réussie, proposer une note sur cinq et un commentaire facultatif. **Annuler la sortie** remet le stock à son emplacement. **Plus tard** ferme la question sans annuler la sortie. **Historique** permet de noter la dégustation ou de corriger son avis, y compris pour un vin épuisé. Une même sortie ne compte qu’une fois dans la moyenne, même pour plusieurs bouteilles. Préserver les anciennes notes et les utiliser tant qu’il n’y a pas de dégustation notée.
- Garder les champs principaux, la garde et les accords écrits directement accessibles. Replier **Service et carafage** et **Accords par plat (%)** à l’ouverture. Afficher la température et le carafage dans deux champs texte superposés de pleine largeur, sans autocomplétion. Le carafage accepte plusieurs lignes. Afficher le [résumé](captures/service-replie-mobile.png) uniquement après repli. Garder la commande IA en bas à gauche, avec **Annuler** et **Enregistrer** à droite. Afficher le profil gustatif en consultation et dans la vérification d’une nouvelle proposition IA.
- Vérifier le stock et, si elle est renseignée, la capacité de la clayette avant chaque écriture. Si la place manque, proposer un autre emplacement disponible sans déplacer de bouteille automatiquement.
- Enregistrer ensemble le mouvement daté et le stock de la référence à cet emplacement. Actualiser les trois vues et les compteurs. Proposer **Annuler** après l’opération et répercuter l’annulation dans l’historique et les statistiques.

**Captures réelles avec données fictives** · [Dégustation sur mobile](captures/degustation-mobile.png) · [Dégustation sur ordinateur](captures/degustation-ordinateur.png) · [Modification du commentaire](captures/modifier-degustation-mobile.png) · [Historique](captures/avis-mobile.png)

**Recette** — *Les Terrasses 2022* compte quatre bouteilles sur la clayette 2 et deux sur la 4. Depuis la grille, utiliser **−** puis choisir la 2. Vérifier trois bouteilles sur cette clayette, cinq pour cette référence, 31 dans la cave et une seule sortie. Annuler, puis redémarrer Home Assistant. Vérifier que le vin retrouve ses six bouteilles et la cave son total de 32. Refaire le test avec **Ouvrir ici** sur la 4. Refuser toute sortie supérieure au stock local.

**Recette validée sur Home Assistant Core 2026.12.3** — La cave de test passe de 32 à 31 bouteilles. L’annulation et le redémarrage complet rétablissent 32 bouteilles, dont 4 sur la clayette 2 et 2 sur la 4 pour Les Terrasses. Le plan permet une sortie limitée à la clayette 4. Les tests couvrent aussi les doubles demandes, le refus d’une écriture en lecture seule et les limites de capacité. Les mouvements annulés restent marqués dans le journal. Les écrans d’historique et de statistiques relèvent de J4.

[Filtres](maquettes/mobile-filtres.webp) · [Ajout manuel](maquettes/mobile-ajout.webp) · [Choix de la clayette](maquettes/mobile-clayette.webp) · [Modification de la fiche](maquettes/ordinateur-edition.webp)

## J3 · Ajout par photo et reconnaissance de l’étiquette

1. Depuis l’appareil photo de l’en-tête ou **Ajouter → Scanner une étiquette**, prendre une photo ou en choisir une dans la galerie. Permettre de reprendre la photo, de l’agrandir pendant le cadrage et de passer à la saisie manuelle. Réserver le cadrage à la lecture IA, le garder en mémoire et libérer la pièce jointe à la fin de la lecture, y compris en cas d’erreur ou d’annulation.
2. Préremplir les champs lisibles dans une fiche modifiable. Rechercher le domaine, la cuvée éventuelle, l’appellation, le millésime, la couleur, tous les cépages et le format. Si le format manque, proposer 75 cl sans le compter comme une mention lue. Présenter les autres formats compatibles de la cave jusqu’au choix explicite de la contenance. Un format par défaut ou une cuvée absente nécessite une confirmation avant de compléter un stock. Reprendre le pays, la région viticole et le classement uniquement s’ils sont inscrits sur l’étiquette. Laisser les informations absentes à compléter. Signaler les lectures incertaines à côté du champ concerné.
3. Comparer la fiche aux références existantes. Pour une correspondance fiable, proposer de compléter le stock et afficher le total avant et après ajout. Si la couleur manque ou reste incertaine, proposer les références compatibles et laisser l’utilisateur choisir ou corriger la fiche. Une couleur confirmée exclut les autres couleurs.
4. Regrouper à part le profil gustatif et les suggestions de garde, température de service, carafage et accords. L’utilisateur choisit de les enregistrer. L’IA ne renseigne ni le prix, ni la date d’achat, ni les appréciations personnelles.
5. Proposer une bouteille par défaut, laisser choisir la quantité et la clayette, puis saisir éventuellement le prix unitaire. Proposer **Remarque** pour une nouvelle référence et préserver le texte existant lors d’un réassort. Réutiliser les contrôles de J2. À la validation, enregistrer le mouvement et afficher la même étiquette générée que pour un ajout manuel. Proposer d’annuler ou de scanner le vin suivant.

| Cas de recette | Résultat attendu |
| --- | --- |
| [Les Roches 2021](captures/lecture-mobile.png) | Sept champs sont préremplis. Deux bouteilles ne tiennent pas sur la clayette 3, qui n’a qu’une place libre. Vérifier le refus sans écriture. Choisir la 4 et valider. Une fiche et une entrée de deux bouteilles portent le total à 34. |
| [Les Terrasses 2022](maquettes/scan-doublon.webp) | Ajouter une bouteille sur la clayette 4 fait passer le stock du vin de six à sept. La note et la fiche existantes sont conservées. |
| [Sancerre 2023](maquettes/scan-millesime.webp) | L’année incertaine doit être confirmée ou corrigée. La correction vers 2024 crée une autre référence et préserve le stock de 2023. |
| Photo refusée, IA indisponible ou réponse incomplète | La saisie manuelle reste accessible. Aucun mouvement n’est créé sans validation. |
| Abandon, double appui ou nouvelle tentative après coupure | L’abandon laisse la cave intacte. Une seule entrée est comptée pour un ajout validé. |

Captures de Home Assistant avec des données fictives · [Vérification après lecture](captures/lecture-mobile.png) · [Fiche après ajout](captures/apres-lecture-mobile.png)

Maquettes initiales du scanner · [Prise de vue](maquettes/scan-photo.webp) · [Galerie](maquettes/scan-galerie.webp) · [Suggestions facultatives](maquettes/scan-suggestions.webp). Les miniatures photographiques de ces maquettes sont abandonnées après le cadrage.

### Compléter une fiche à la demande

- **Compléter avec l’IA** est réservé aux administrateurs. Utiliser la tâche IA pour les fiches et les accords si elle est configurée, sinon celle des étiquettes. La demande se fait sans photo. Le domaine suffit pour lancer la demande. Une cuvée connue peut aussi servir à retrouver un domaine manquant. Seul un domaine renseigné permet de valider la fiche. Elle ne contient aucune donnée d’achat, de dégustation personnelle ou de stock. Une référence importée suit le même parcours.
- Demander une lecture de la photo sans recherche web. Pour les compléments et les accords, si le fournisseur le permet, privilégier les informations du domaine qui correspondent à la cuvée, à la couleur et au millésime. Écarter les informations propres à une autre année. Deux tâches distinctes permettent de désactiver la recherche web sur le scan.
- Proposer uniquement les champs manquants de description, garde, service, accords et profil. Conserver toute valeur déjà saisie, y compris un accord à 0 %. Ne pas deviner le millésime ni le format. Ignorer une réponse devenue obsolète ou une garde incohérente. Au scan et lors du complément individuel ou groupé, écarter les dates proposées sans millésime ou antérieures au millésime. Retirer les dates de la lecture initiale si le millésime est corrigé. **À vérifier** déplie les rubriques complétées. **Retirer** supprime les suggestions en préservant les corrections manuelles. Seule la validation de la fiche enregistre les données.
- Le profil gustatif présente les arômes et quatre estimations de 0 à 100 en lecture seule (puissance, tanins, acidité, sucrosité). Les champs absents restent vides. Les scores par plat restent modifiables. **Estimer avec l’IA** demande uniquement les scores absents. Préserver les valeurs saisies, y compris 0 %. Quand tous les scores sont renseignés, expliquer comment en effacer un sans appeler l’IA.

**Captures réelles avec données fictives** · [Service et carafage sur mobile](captures/service-mobile.png) · [Édition mobile](captures/edition-mobile.png) · [Édition sur ordinateur](captures/edition-ordinateur.png) · [Fiche mobile](captures/fiche-profil-mobile.png)

### Compléter toute la cave

- Dans **Réglages → Outils de la cave → Compléter les fiches**, afficher le nombre de références concernées, dont celles sans stock, et prévenir du coût éventuel. Réserver la commande et son suivi aux administrateurs. Attendre la confirmation **Lancer** avant toute demande.
- Commencer chaque série sans sélection. Autoriser le recalcul des périodes de dégustation, températures de service, carafages, cépages, accords et scores, et profils gustatifs. Traiter aussi les fiches déjà complètes. Proposer séparément de remplir les autres champs vides.
- Utiliser la tâche et les règles de confidentialité du complément individuel. Ne demander et n’accepter que les champs visés. Privilégier les indications du producteur pour le millésime concerné. Pour le recalcul de la période, exclure les vins sans millésime, masquer les anciennes années et exiger deux années ordonnées à partir du millésime.
- Afficher les changements avant et après pour tout recalcul. Attendre **Tout appliquer** pour enregistrer l’ensemble des pages en une seule écriture, y compris les éventuels champs vides. **Abandonner** écarte le lot. Garder les propositions en mémoire jusqu’au choix, au rechargement ou au redémarrage. Conserver l’enregistrement automatique par lots uniquement si les champs vides sont sélectionnés seuls.
- Parcourir les fiches identifiables sans tenir compte des filtres, une seule série à la fois et au maximum une demande par référence, l’une après l’autre. Poursuivre après fermeture du panneau et après une erreur du fournisseur sur une fiche. Afficher l’avancement et le bilan. **Arrêter** termine la demande en cours et conserve le mode de validation choisi. Vérifier les doublons et ignorer les fiches modifiées entre-temps. Préserver les champs hors sélection, les stocks et les mouvements.

**Captures réelles avec données fictives** · [Choix des champs sur mobile](captures/completion-mobile.webp) · [Aperçu sur ordinateur](captures/completion-ordinateur.webp)

### Corriger les domaines et les régions

- Dans **Réglages → Outils de la cave → Corriger les fiches**, examiner toutes les références sans appel IA, sans tenir compte des filtres ni des quantités. Distinguer une cuvée du domaine et retirer une cuvée répétée sans remplacer celle déjà renseignée. Séparer le pays de la région uniquement si le pays est reconnu et compatible avec la fiche.
- Proposer aux administrateurs une analyse IA facultative des noms ambigus, par groupes de 20 noms distincts. Afficher le nombre de demandes et le coût éventuel. N’accepter que des fragments du nom initial. Signaler les propositions IA.
- Montrer un aperçu avec des cases indépendantes pour le nom et la région. Valider toutes les pages en une seule écriture. Écarter les doublons, refuser un aperçu obsolète et préserver le stock et les dégustations.

**Captures réelles avec données fictives** · [Mobile](captures/corrections-mobile.webp) · [Ordinateur](captures/corrections-ordinateur.webp)

**Implémentation J3** — Le choix d’une entité AI Task acceptant les pièces jointes est facultatif. Seuls les administrateurs peuvent lancer la lecture. Le navigateur prépare le cadrage et le serveur retire les métadonnées avant transmission. La comparaison avec les références est locale. La validation réutilise les règles de stock et le journal de J2. Le prix d’un réassort reste associé au mouvement. Les conseils sont facultatifs et désactivés par défaut.

**Recette sur Home Assistant Core 2026.12.3** — Les trois scénarios ci-dessus passent dans Chromium avec une entité AI Task de test et des réponses contrôlées. La prise de vue utilise une caméra virtuelle. Les essais couvrent aussi les champs incomplets, les erreurs, les droits, la concurrence, le double appui et l’annulation. Le rendu a été contrôlé en clair et sombre, sur mobile et ordinateur. Les tests ne mesurent pas la précision du modèle choisi par l’utilisateur. La caméra physique et l’application mobile restent à essayer sur l’installation cible.

## J4 · Historique et statistiques

- Présenter les dégustations notées du vin par date décroissante, six par page dans la fiche. Pour les administrateurs, afficher **Modifier** sur la fiche et un crayon près de la note dans l’historique. Pour une dégustation datée, la note reste obligatoire et **Supprimer le commentaire** vide uniquement le texte.
- Si un avis sans date contient une note ou un commentaire, proposer aux administrateurs le [crayon dans **Ma dégustation**](captures/avis-anterieur-mobile.png). En présence de dégustations notées, afficher **Modifier** sur la ligne de l’avis antérieur et garder la moyenne en lecture seule. Dans [l’éditeur de cet avis](captures/modifier-avis-anterieur-mobile.png), permettre de modifier ou de supprimer la note et le commentaire indépendamment. **Annuler** abandonne les changements. **Enregistrer** préserve la remarque, le stock, l’historique et la moyenne. Après suppression des deux champs, retirer le crayon de l’avis antérieur.
- Filtrer les mouvements par période et par sens. Afficher chaque déplacement dans **Tous** avec le départ, la destination et la quantité. L’exclure des entrées, des sorties et du calcul des soldes. Ouvrir la fiche du vin depuis un mouvement. Conserver l’historique d’une référence épuisée.
- Afficher en tête de l’historique les entrées, les sorties et leur différence en bouteilles. Compter les quantités dans le fuseau de Home Assistant avant filtrage par sens et pagination. Ignorer les annulations et les déplacements. Maintenir le nombre de mouvements de la liste séparé du bilan.
- Représenter les douze mois de l’année sur une onde en miroir, entrées vertes au-dessus et sorties bordeaux en dessous, à la même échelle. Garder les mois vides. Dans **Toutes les dates**, regrouper par année et permettre de sélectionner une année. Placer l’onde sous les compteurs sur [mobile](captures/historique-onde-mobile.webp) et à droite sur [ordinateur](captures/historique-onde-ordinateur.webp).
- Prévisualiser les quantités au survol, au glissement ou avec les flèches. Filtrer la liste à l’appui, au relâchement du geste ou avec **Entrée**. Revenir à l’année avec un second appui sur le mois, la croix ou **Échap**. Conserver le sens du mouvement, atténuer la série opposée et revenir à la première page à chaque [sélection](captures/historique-sorties-mobile.webp).
- Regrouper les trois compteurs et la courbe dans une même carte sur [mobile](captures/statistiques-onde-mobile.webp) et [ordinateur](captures/statistiques-onde-ordinateur.webp). Afficher le stock, le nombre de références, la valeur connue, le prix moyen et le remplissage selon les capacités renseignées. Indiquer la couverture des prix partiels et inclure les prix à 0 €. Chaque compteur donne accès au détail par vin ou par clayette.
- Suivre le stock sur six ou douze mois. Centrer l’onde sur le stock en fin de mois et dimensionner ses traits selon la somme des entrées et sorties, à la même échelle sur les deux périodes. Prévisualiser le bilan au survol, au glissement ou au clavier. Sélectionner un mois pour ouvrir son historique.
- Projeter la [maturité à stock constant](captures/statistiques-projection-mobile.webp) de l’année en cours aux six suivantes. Réutiliser les catégories de **Ma cave**. Distinguer les échéances cumulées, celles de l’année sélectionnée et les dates manquantes. Ouvrir les références concernées depuis chaque compteur et proposer le filtre de **Ma cave** pour l’année en cours.
- Répartir le stock par type, région ou millésime, en bouteilles ou en valeur connue. Afficher la quantité ou le montant et la part du total. Ouvrir la liste des références depuis l’anneau ou la légende. Distinguer un prix inconnu d’un prix nul et masquer l’anneau si le total est nul.

**Recette** — Retrouver 32 bouteilles pour 8 références, 687 € de valeur d’achat et 80 % de remplissage sur 40 places. Vérifier que les 40 entrées et 17 sorties expliquent le passage de 9 à 32 bouteilles. Les compteurs de maturité indiquent 4 bouteilles prioritaires, 20 à déguster et 8 à garder. **Priorité** et **À ouvrir en priorité** doivent tous deux retrouver les quatre bouteilles de *L’Estivale 2025*.

[Historique mobile](maquettes/mobile-historique.webp) · [Historique sur ordinateur](maquettes/ordinateur-historique.webp) · [Statistiques mobiles](maquettes/mobile-statistiques.webp) · [Statistiques sur ordinateur](maquettes/ordinateur-statistiques.webp)

**Implémentation J4** — Le panneau demande à Home Assistant une page de mouvements ou les douze bilans mensuels. Le calcul utilise le fuseau de Home Assistant et exclut les annulations. La valeur et le prix moyen pondéré utilisent le prix actuel des fiches, même après un réassort à un prix différent. La région est facultative et distincte de l’appellation. Les écarts de casse, d’accents ou d’espacement ne séparent pas une même région dans le graphique. Les comptes non administrateurs conservent un accès en lecture seule.

**Recette sur Home Assistant Core 2026.12.3** — Les totaux, les deux périodes, les filtres et les quatre bouteilles prioritaires ont été vérifiés avec la cave de référence. Les tests couvrent aussi la cave vide, les données manquantes, les références épuisées, les annulations, le changement de mois en heure locale et la reprise de la cave J3 après redémarrage. Le rendu a été contrôlé dans Chromium de 320 à 1 440 px en clair et sombre. L’application mobile sur téléphone physique reste à essayer.

## J5 · Sommelier

- Ouvrir l’onglet sur **Que boire ce soir ?**. Les choix **Viande rouge**, **Viande blanche**, **Poisson**, **Fruits de mer**, **Végétarien**, **Apéro**, **Fromage** et **Dessert** actualisent l’accord illustré. Garder le champ de question libre visible sans obliger à choisir une catégorie.
- Expliquer l’accord et afficher le vin, son millésime, sa note si disponible, la température de service, les quantités et les emplacements. Permettre d’ouvrir la fiche, de localiser le vin ou d’ouvrir une bouteille selon les règles de J2.
- Envoyer la question à l’agent configuré dans Home Assistant. Proposer des références disponibles en tenant compte du plat, du budget, des préférences et de la maturité connue. Permettre de préciser la demande, de reprendre une discussion récente et de revenir aux accords.
- Si aucun vin ne convient, le dire clairement. Recontrôler le stock avant toute sortie. La conversation seule ne modifie jamais la cave. Une indisponibilité de l’agent ne bloque pas la gestion manuelle.

**Recette** — Vérifier qu’un 0 % pour la viande blanche n’exclut pas le vin pour la viande rouge. Sans score, distinguer la volaille du bœuf et les huîtres du poisson. Sans indication pour un dessert, afficher qu’aucun accord ne convient. Demander « Quel rouge à moins de 20 € pour de l’agneau rôti ? ». Vérifier le prix, la couleur et la disponibilité de chaque résultat. Épuiser une référence, répéter la demande et vérifier qu’elle n’est plus proposée.

[Accords sur mobile](maquettes/mobile-sommelier.webp) · [Accords sur ordinateur](maquettes/ordinateur-sommelier.webp) · [Discussion mobile](maquettes/mobile-discussion.webp) · [Discussion sur ordinateur](maquettes/ordinateur-discussion.webp)

**Implémentation J5** — L’onglet calcule les huit accords localement sur la cave à jour. Chaque fiche accepte huit scores facultatifs de 0 à 100, proposés avec la lecture d’étiquette, estimés sur demande ou saisis à la main. Un score inférieur à 50 exclut le vin pour le plat concerné. Sans score, privilégier les accords écrits, puis le type de vin. Pour un dessert, remplacer le critère de couleur par une sucrosité d’au moins 70 sur 100. La maturité et la note complètent le classement. L’illustration associe le plat sélectionné à l’étiquette de la fiche.

Le champ libre utilise un agent de conversation sans contrôle de la maison, réglé séparément de la tâche IA du scan. Le sommelier peut tenir compte du pays, du classement et du profil gustatif, sans recevoir la date d’achat. Pour un plat reconnu sans ambiguïté, écarter les scores inférieurs à 50 % et classer les vins par affinité avant la limite de 24 références. Les vins sans score restent éligibles. Pour plusieurs plats, éviter de filtrer la cave sur un seul accord. Transmettre à l’agent les scores renseignés et demander jusqu’à trois propositions. Wine Manager contrôle les identifiants et affiche le prix, le millésime et les quantités d’après la cave.

**Discussions récentes** — Conserver les 20 dernières discussions de chaque compte Home Assistant dans un stockage privé distinct de la cave. Afficher la date et l’heure du dernier échange. Une relance replace la discussion en tête. Garder le premier échange et les sept derniers. Rouvrir la discussion sans appel à l’agent, vérifier les suggestions avec la cave actuelle et remplacer le dernier échange lors d’un nouvel essai. Exclure les discussions des exports et des sauvegardes automatiques de Wine Manager. Une erreur de lecture ou d’écriture de cet historique doit laisser la cave et le sommelier utilisables.

Captures de Home Assistant avec une cave fictive · [Viande blanche sur mobile](captures/accords-mobile.webp) · [Viande rouge sur ordinateur](captures/accords-ordinateur.webp) · [Discussions sur mobile](captures/discussions-mobile.png) · [Discussions sur ordinateur](captures/discussions-ordinateur.png)

**Recette sur Home Assistant Core 2026.12.3** — Le passage de **Viande rouge** à **Poisson** remplace *Les Terrasses* par *Sancerre*. Pour l’agneau, seules les deux références rouges à 18 € et 14 € sont retenues. Après épuisement de la première, il ne reste que le *Gamay*. La recette couvre aussi les prix absents, la borne stricte à 20 €, les droits, la reprise de discussion, les réponses invalides et le changement de stock pendant une demande. **Une autre idée** écarte les vins de la dernière réponse. Si le prix ou les caractéristiques de la fiche changent, l’ancienne proposition est retirée. **Réessayer** permet de relancer une demande en erreur sans la dupliquer. Le panneau a été vérifié dans Chromium de 320 à 1 440 px, en clair et sombre. L’agent de test simule la réponse du modèle. La qualité des conseils avec le fournisseur choisi et le rendu sur téléphone physique restent à vérifier.

## J6 · Validation avant diffusion

- Rejouer les parcours précédents dans Home Assistant sur téléphone et ordinateur, en clair et en sombre. Vérifier le retour, le clavier, les marges, les champs longs et les fenêtres de dialogue. Contrôler qu’aucune commande de stock ni aucun champ du sommelier ne demande un défilement horizontal.
- Tester la persistance, la restauration, les écritures concurrentes depuis deux appareils et les erreurs réseau. Vérifier les droits côté intégration et l’absence de données personnelles dans les journaux.
- Documenter l’installation, les fonctions facultatives, les données transmises aux agents IA et les limites constatées. Remplacer progressivement les maquettes par des captures de la version testée, en indiquant leur origine.

**Recette** — Sur une installation propre, ajouter une référence manuellement, la retrouver par photo, ouvrir une bouteille depuis le plan puis vérifier la grille, la liste, l’historique et les statistiques après redémarrage. Répéter la gestion manuelle avec les fonctions IA désactivées.

**Contrôles de récupération sur une instance de test**

- Partir de six bouteilles, en ouvrir une et interrompre la vérification de l’écriture. Refuser les modifications jusqu’au rechargement. Retrouver cinq bouteilles, en ajouter deux et vérifier les sept bouteilles et les trois mouvements.
- Recharger une cave dont le stockage est endommagé, puis absent. Éviter la création d’une cave vide. Après restauration, retrouver l’entrée d’intégration, les fiches, les quantités et le journal.
- Au chargement, appliquer les mêmes contrôles de stock par clayette et de journal que lors d’une restauration. Laisser le fichier intact si ces contrôles échouent.
- À la mise à jour de la cave installée ou à la restauration d’une copie locale 1.1.1, créer le rack par défaut si le plan manque. Convertir les anciens imports en entrées et les cadeaux en sorties sans dégustation. Garder les dates, les annulations et les quantités. Ne jamais enregistrer une conversion qui échoue au contrôle du stock.

### Transfert de la cave Wine Manager

Depuis les réglages, un administrateur peut exporter un unique fichier JSON daté de 32 Mo maximum et le restaurer sur une autre installation. Le fichier contient le format `wine_manager`, sa version, la date d’export, les fiches, les clayettes et le journal. Utiliser uniquement le JSON v2 avec ses racks et la liste ordonnée des clayettes, même sans plan personnalisé. Les références épuisées, les annulations, les dégustations et les prix sont conservés. Les utilisateurs, les révisions techniques, les conversations et les réglages Home Assistant restent locaux.

**Recette** — Vérifier l’aperçu sans écriture sur une cave vide et une cave remplie. Exiger une confirmation explicite pour remplacer cette dernière. Refuser les comptes non administrateurs, les données incohérentes, une capacité insuffisante et une confirmation devenue obsolète. Comparer les stocks par clayette, l’historique et les statistiques après rechargement. Refuser les archives ZIP, les anciens journaux, les photos et tout fichier sans plan ou de version autre que 2. Une erreur de stockage ne doit pas effacer l’ancienne cave.

### Sauvegardes automatiques de la cave

À 3 h, heure locale de Home Assistant, enregistrer au plus une copie du stockage JSON compressée par date. Conserver les trois dernières copies vérifiées. Si le stock total est nul, ne créer et ne supprimer aucune copie, quelle que soit son ancienneté. Dans **Réglages → Outils de la cave → Sauvegardes automatiques**, afficher les dates de la plus récente à la plus ancienne et prévisualiser la dernière copie. Réserver **Importer la cave** aux fichiers JSON. Ne charger les dates qu’à l’ouverture des sauvegardes.

Permettre à un administrateur de vérifier le stock et le journal avant de choisir **Restaurer**. Pour une cave contenant déjà des données, exiger la confirmation du remplacement et la réinitialiser à chaque changement de date. Distinguer une liste vide d’un échec de chargement et permettre de réessayer.

**Recette**

- Créer quatre sauvegardes successives puis perdre tout le stock. Vérifier après sept nuits à vide et plusieurs rechargements que les trois dernières copies sont identiques octet par octet. Répéter avec des fiches épuisées et avec un JSON entièrement réinitialisé.
- Restaurer une date antérieure, retrouver les bouteilles et le journal puis vérifier la reprise de la rotation. Simuler une écriture interrompue, un stockage absent ou différent de la cave en mémoire et vérifier que les copies précédentes restent intactes.
- Restaurer une ancienne copie en ignorant les références aux images. Vérifier aussi le changement de date après confirmation et le refus d’une restauration si le stock a changé pendant l’aperçu.

Captures dans Home Assistant avec une cave fictive · [Commandes mobiles](captures/sauvegarde-mobile.png) · [Restauration mobile](captures/restauration-mobile.png) · [Restauration sur ordinateur](captures/restauration-ordinateur.png)
