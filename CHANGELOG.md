# Versions de Wine Manager

## 1.5.0-dev.1

Préversion du 1er janvier 2027.

- Avec Alert Manager 2.19.0-dev.15 ou ultérieur, retrouvez et remplacez les sondes de température et d’humidité, l’agent du sommelier et les tâches IA directement dans **Cohérence**.
- Wine Manager vérifie chaque cible puis recharge ses réglages. Le stock, les fiches et les mouvements sont conservés.
- Les mises à jour de la cave et les reconnexions préservent mieux la position de défilement sur mobile. Les coins des étiquettes suivent le bord du volet.

## 1.4.0

**La cave, les fiches et les graphiques adoptent une palette commune**

- Le violet prune identifie les actions et les sélections en thème clair et sombre. La couleur du vin se retrouve sur l’étiquette, la pastille, l’onde **Quand boire ?** et les jauges du **Profil gustatif**. Les blancs prennent des tons dorés et les bulles une teinte champagne.
- Dans **Ma cave**, touchez une année sur l’onde pour retrouver les vins en fin de garde. La grille et la liste mémorisent chacune le nombre de vins par page. Vous pouvez trier la liste par colonne et les totaux tiennent compte de vos filtres.
- Dans **Historique**, sélectionnez un mois pour consulter les entrées et les sorties. Dans **Statistiques**, suivez votre stock sur six ou douze mois et passez de **Bouteilles** à **Valeur** sans perdre votre position dans la page ni dans la légende.
- Lors d’un ajout manuel, Wine Manager propose un réassort si une seule fiche correspond au vin, au millésime et au format.
- Ajoutez une **Remarque** à la fiche, modifiez le vin en YAML ou corrigez une ancienne note de dégustation sans ouvrir de bouteille.
- Le **Sommelier** conserve les 20 dernières conversations de chaque compte Home Assistant. Vous pouvez les relire sans solliciter l’IA.

Dans HACS, installez la version stable `1.4.0`, puis redémarrez Home Assistant et rechargez le panneau Wine Manager.

## 1.4.0-dev.8

**Profil gustatif et défilement**

- Sur la fiche du vin, les jauges du profil gustatif reprennent le dégradé de **Quand boire ?**. Les icônes de service et d’accords suivent la couleur du vin. Les bulles prennent une teinte champagne.
- Dans **Statistiques**, le passage de **Bouteilles** à **Valeur** conserve la position de la répartition et de sa légende.
- Dans **Historique**, la page conserve sa position pendant le chargement des mouvements. Les mises à jour du stock préservent aussi le défilement de la page en cours.

## 1.4.0-dev.7

**Une cave en violet prune et des graphiques interactifs**

- Wine Manager reprend les cartes et les commandes de Climate Manager. Les boutons **−** et **+** sont plus faciles à toucher. La croix en haut à gauche ferme les volets. Le violet prune suit le thème clair ou sombre de Home Assistant.
- Dans **Ma cave**, touchez une année sur l’onde de fin de garde pour retrouver les bouteilles concernées. Sur la fiche, **Quand boire ?** situe l’année en cours dans la période de dégustation.
- Dans **Historique**, sélectionnez un mois pour consulter les entrées et les sorties correspondantes.
- Dans **Statistiques**, suivez le stock sur six ou douze mois, explorez la maturité de vos vins à stock constant et consultez la répartition en bouteilles ou en valeur.

Dans HACS, sélectionnez la préversion `1.4.0-dev.7`, puis redémarrez Home Assistant et rechargez le panneau Wine Manager.

## 1.4.0-dev.6

**Choisir le nombre de vins par page dans la grille**

- Dans **Ma cave**, ouvrez **Par page** près du sélecteur de vue pour afficher 4, 8, 12, 24, 48, 96 vins ou tous les vins. Le mode **Auto** conserve deux rangées selon la largeur de l’écran.
- La grille et la liste mémorisent chacune votre choix dans le navigateur, même en lecture seule. Quand vous changez le nombre de vins par page, la nouvelle page contient toujours le premier vin que vous consultiez.

## 1.4.0-dev.5

**Retrouver sa page et réapprovisionner une fiche existante**

- Après consultation du plan, retrouvez votre page de départ dans la grille ou la liste. Une nouvelle recherche repart de la première page. Si le stock a changé, la pagination s’adapte.
- Lors d’un ajout manuel, si une seule fiche correspond au vin, au millésime et au format, vous pouvez confirmer un réassort. La quantité et l’emplacement saisis sont repris. La fiche existante est conservée.
- Le sommelier retrouve les 20 dernières discussions de chaque compte Home Assistant, même après redémarrage. Elles restent séparées des sauvegardes de la cave. Relire une discussion ne sollicite pas l’IA.
- Cette préversion améliore également la lecture des étiquettes, les actions sur le plan, la restauration des clayettes et la conservation des dégustations lors d’une annulation.

Dans HACS, sélectionnez la préversion `1.4.0-dev.5`, puis redémarrez Home Assistant et rechargez le panneau Wine Manager.

## 1.4.0-dev.4

**Modifier ou supprimer une ancienne note sans ouvrir de bouteille**

- En bas de la fiche du vin, touchez le crayon de **Ma dégustation**. Il apparaît même si l’ancienne note n’a aucun commentaire ni sortie associée.
- Pour conserver le commentaire, choisissez **Supprimer la note**, puis **Enregistrer**. Vous pouvez aussi modifier les étoiles, supprimer uniquement le commentaire ou retirer les deux. **Annuler** laisse l’avis intact.
- Si la fiche affiche une moyenne, utilisez **Modifier** sur la ligne de l’avis antérieur. Les dégustations datées, leur moyenne, le stock, l’historique et la remarque du vin restent inchangés.

Dans HACS, sélectionnez la préversion `1.4.0-dev.4`, puis redémarrez Home Assistant et rechargez le panneau Wine Manager.

## 1.4.0-dev.3

**Modifier une fiche de vin en YAML**

- Dans **Modifier le vin** ou **Ajouter un vin**, ouvrez le menu **⋮** en haut à droite et choisissez **Modifier en YAML**. Enregistrez directement ou revenez au formulaire avec **Modifier visuellement**. Les deux modes conservent les valeurs saisies, y compris la remarque.
- Le YAML décrit la fiche entière. Supprimer une clé facultative efface sa valeur à l’enregistrement. Le stock, les emplacements, les dégustations et le profil gustatif restent séparés.
- Si le YAML contient une erreur de syntaxe ou une clé inconnue, le texte reste disponible pour correction.

Dans HACS, sélectionnez la préversion `1.4.0-dev.3`, puis redémarrez Home Assistant et rechargez le panneau Wine Manager.

## 1.4.0-dev.2

**Une remarque sur chaque fiche de vin**

- Dans **Ajouter un vin** ou **Modifier le vin**, le champ **Remarque** se trouve sous les dates de garde. Notez par exemple où vous avez découvert le vin ou qui vous l’a offert. Après un scan, vous pouvez aussi le renseigner dans **Mise en cave** pour une nouvelle référence.
- La remarque apparaît sous le stock quand elle est renseignée. Elle est visible par tous les utilisateurs de la cave et reste distincte des commentaires de dégustation. Pour la supprimer, videz le champ puis enregistrez.
- Les réassorts et les sauvegardes conservent la remarque. Wine Manager ne la transmet pas à l’IA.

Dans HACS, sélectionnez la préversion `1.4.0-dev.2`, puis redémarrez Home Assistant et rechargez le panneau Wine Manager.

## 1.4.0-dev.1

**Une liste plus lisible et des dégustations modifiables**

- Dans **Ma cave → Liste**, l’en-tête reste visible pendant le défilement. Les totaux de vins et de bouteilles tiennent compte de la recherche et des filtres sur toutes les pages. Le menu **Par page** se trouve en haut, près du sélecteur de vue.
- Appuyez sur un titre pour trier les vins, puis une seconde fois pour inverser le tri. Le millésime occupe une colonne sur ordinateur et reste près du domaine sur téléphone.
- Sur la fiche du vin ou dans l’historique, vous pouvez corriger un commentaire de dégustation ou le supprimer en conservant la note et le mouvement de stock.
- Dans la fiche, **Déplacer** est à gauche et **Ouvrir une bouteille** à droite. Au survol, la surbrillance de **Filtrer et trier** et des autres boutons encadrés suit leur contour.

Dans HACS, sélectionnez la préversion `1.4.0-dev.1`, puis redémarrez Home Assistant.

## 1.3.0

**Les compteurs de la cave dans Home Assistant**

- L’appareil **Wine Manager** regroupe quatre capteurs utilisables dans vos tableaux de bord et automatisations. Vous retrouvez les **bouteilles en cave**, les **bouteilles prioritaires**, celles **à déguster** et celles **à garder**.
- Les capteurs comptent toutes les bouteilles, même si vous filtrez la liste dans le panneau. Les vins sans date de garde entrent uniquement dans le total.
- Les compteurs se mettent à jour après chaque modification enregistrée ou restauration. Au 1er janvier à minuit, heure locale de Home Assistant, la maturité des vins est recalculée automatiquement.
- Wine Manager dispose désormais d’une icône adaptée aux thèmes clair et sombre.

Dans HACS, installez la version stable `1.3.0`, puis redémarrez Home Assistant. Conservez l’entrée Wine Manager existante. Les quatre capteurs apparaissent automatiquement dans **Paramètres → Appareils et services → Wine Manager**.

## 1.2.1

**Réglages et fiches de vin**

- Pour régler la cave, ouvrez la roue dentée du panneau **Wine Manager**. L’accès en double sur la page de l’intégration Home Assistant disparaît. Vos réglages restent en place.
- Les champs **Source** et les liens **Fiche technique** disparaissent de l’édition, des fiches et du traitement par lot. La recherche web facultative reste disponible pour compléter les vins.
- La mise à jour et la restauration écartent les anciens liens. Pour les conserver à part, gardez un export antérieur à la mise à jour. Les autres informations des vins, les stocks et les dégustations sont conservés.

Si vous venez de la version 1.1.1, la cave et ses sauvegardes automatiques sont reprises. Les transferts manuels utilisent exclusivement le JSON v2 avec le journal actuel. Refaites un export après la mise à jour.

Dans HACS, installez la version stable `1.2.1`, puis redémarrez Home Assistant.

## 1.2.0

**Mise à jour et sauvegardes**

- Gardez l’entrée Wine Manager existante dans Home Assistant. La cave et les sauvegardes automatiques de la version 1.1.1 sont reprises. Les anciens imports deviennent des entrées de stock et les cadeaux restent des sorties sans dégustation.
- **Seul le JSON v2 avec le journal actuel est accepté pour les transferts.** Le plan est toujours inclus, même avec un seul rack. Les fichiers v1 et les journaux antérieurs ne sont plus importables. Après la mise à jour, refaites un export depuis **Réglages → Outils de la cave**.
- Au démarrage, l’intégration vérifie le journal et le stock de chaque clayette. En cas d’écart, elle laisse le stockage intact et suspend le chargement. Les annulations et la validation des fiches restaurées sont également renforcées.

**Saisie et affichage**

- Dans **Service et carafage**, la température et le carafage se saisissent librement dans deux champs superposés sans autocomplétion. Les conseils de carafage peuvent occuper plusieurs lignes.
- Les panneaux repliés ne gardent plus de fond gris derrière leur titre. Dans les réglages, un espace sépare le premier champ de son en-tête.
- Les formulaires restent dans leur section lorsqu’on la replie et la rouvre rapidement, y compris après le choix d’un capteur.
- La recherche réutilise le texte des fiches entre les frappes. Les exports sont plus compacts et les corrections en série laissent Home Assistant disponible.
- La lecture d’étiquette et le complément par IA écartent les dates de dégustation sans millésime ou antérieures à celui-ci. Si vous corrigez le millésime lu, la période proposée pour l’année initiale disparaît.

Dans HACS, installez la version stable `1.2.0`, puis redémarrez Home Assistant.

## 1.1.1

**Réglages et sauvegardes**

- Les réglages s’ouvrent avec tous leurs champs et se répartissent en quatre sections repliables. Comparez les étiquettes Gravure et Monogramme sur le même vin dans **Affichage**.
- Dans **Réglages → Outils de la cave → Sauvegardes automatiques**, choisissez l’une des trois dernières copies et vérifiez les bouteilles, les références, les clayettes et les mouvements avant de restaurer. Le remplacement de la cave et de son historique nécessite une confirmation. Changer de date annule cette confirmation.
- **Importer la cave** accepte les fichiers JSON de Wine Manager. L’ancien import externe ZIP/CSV a été retiré. Les vins déjà enregistrés et leur historique sont conservés.

**Ma cave et statistiques**

- Les filtres **Priorité**, **À déguster** et **À garder** conservent les quatre compteurs de la cave. Les compteurs suivent toujours la recherche, le type de vin et le filtre **À compléter**.
- Lors d’un ajout, choisissez le rack et retrouvez les clayettes dans l’ordre du plan. La fiche du vin reprend le style d’étiquette choisi.
- Dans **Statistiques → Répartition**, touchez ou survolez une part de l’anneau pour voir son libellé, le nombre de bouteilles et leur pourcentage. Au clavier, utilisez **Tab**.

**Si vous utilisez encore la version 1.0.0**, exportez la cave au format ZIP avant la mise à jour pour conserver une copie des photos. Depuis la version 1.1.0, Wine Manager supprime les anciennes photos de la cave et leurs miniatures au premier redémarrage.

Dans HACS, installez la version stable `1.1.1`, puis redémarrez Home Assistant en conservant l’intégration existante.

## 1.1.1-dev.3

**Sauvegardes automatiques**

- Dans **Réglages → Outils de la cave → Sauvegardes automatiques**, retrouvez les trois dernières copies disponibles. La plus récente s’affiche à l’ouverture. Choisissez une date pour vérifier les bouteilles, les références, les clayettes et les mouvements.
- Pour restaurer une copie sur une cave existante, activez **Remplacer ma cave et son historique**, puis appuyez sur **Restaurer**. Toute modification postérieure à la copie sera perdue. Changer de date annule la confirmation.
- **Importer la cave** est désormais réservé aux fichiers JSON. La sauvegarde nocturne à 3 h et la conservation des copies restent inchangées.

Dans HACS, sélectionnez la préversion `1.1.1-dev.3`, puis redémarrez Home Assistant en conservant l’intégration existante.

**Depuis la version 1.0.0**, exportez la cave au format ZIP avant la mise à jour si vous souhaitez conserver les anciennes photos. Comme en 1.1.0, elles sont supprimées au premier redémarrage.

## 1.1.1-dev.2

**Réglages de la cave**

- Retrouvez les réglages dans quatre sections repliables avec un résumé de vos choix. Les raccourcis du scanner et du sommelier ouvrent directement **Intelligence artificielle**.
- Dans **Affichage**, choisissez Grille, Liste ou Clayettes et comparez les étiquettes Monogramme et Gravure sur le même vin.
- Dans **Cave et capteurs**, réglez la capacité et l’affichage des mesures. Les sélections de capteurs et d’agents sont conservées même si vous changez de section pendant la fermeture du sélecteur. **Enregistrer** s’active dès qu’un réglage change.
- Dans **Outils de la cave**, retrouvez les traitements des fiches, l’export JSON et la restauration depuis un fichier ou une sauvegarde automatique. L’ancien import externe ZIP/CSV a été retiré. Les bouteilles déjà enregistrées et leur historique sont conservés.

Dans HACS, sélectionnez la préversion `1.1.1-dev.2`, puis redémarrez Home Assistant en conservant l’intégration existante.

**Depuis la version 1.0.0**, exportez la cave au format ZIP avant la mise à jour si vous souhaitez conserver les anciennes photos. Comme en 1.1.0, elles sont supprimées au premier redémarrage.

## 1.1.1-dev.1

**Ma cave**

- Un appui sur **Priorité**, **À déguster** ou **À garder** filtre les vins affichés sans changer les quatre compteurs. Ceux-ci suivent la recherche, le type de vin et le filtre **À compléter**.
- Lors d’un ajout, les clayettes suivent l’ordre du plan. Si vous avez plusieurs racks, choisissez le rack puis la clayette, y compris après un scan ou avec le bouton **+** d’un vin.
- La fiche reprend le style **Gravure** ou **Monogramme** de la cave. Son en-tête affiche le domaine, la cuvée éventuelle et le millésime. Le coin supérieur gauche reste arrondi et la fiche s’ouvre en haut.

**Statistiques et réglages**

- Dans **Statistiques → Répartition**, survolez ou touchez une part de l’anneau pour lire le type, la région ou le millésime, le nombre de bouteilles et leur pourcentage. Au clavier, utilisez **Tab**.
- Les champs et les boutons de la fenêtre **Réglages** apparaissent ensemble une fois les sélecteurs prêts.

**Si vous utilisez encore la version 1.0.0**, exportez la cave au format ZIP avant la mise à jour pour conserver une copie des photos. Comme en 1.1.0, Wine Manager supprime les anciennes photos de la cave et leurs miniatures au premier redémarrage.

Dans HACS, sélectionnez la préversion `1.1.1-dev.1` de Wine Manager, puis redémarrez Home Assistant.

## 1.1.0

**Avant la mise à jour depuis la version 1.0.0, exportez la cave au format ZIP si vous souhaitez conserver les photos des fiches.** Au premier redémarrage, Wine Manager supprime définitivement les anciennes photos identifiées comme appartenant à la cave et leurs miniatures. Les fiches, les stocks, les emplacements et l’historique sont conservés.

**Ma cave et rangement**

- Les compteurs **En cave**, **Priorité**, **À déguster** et **À garder** suivent la recherche et les filtres sur toutes les pages. En liste, vous pouvez choisir le nombre de vins par page.
- **Déplacer** présélectionne toutes les bouteilles du vin sur la clayette de départ et limite la quantité au stock disponible. Changer de destination conserve votre choix.
- Créez plusieurs racks, réordonnez les clayettes et déplacez vos bouteilles depuis le plan ou la fiche. Sur ordinateur, le glisser-déposer permet de déplacer une bouteille ou un groupe.
- La fiche se redimensionne sur ordinateur. Les étiquettes restent visibles lors de l’ouverture des menus.

**Fiches et sauvegardes**

- Notez une dégustation à l’ouverture d’une bouteille ou plus tard dans l’historique.
- Dans **Réglages**, vérifiez les corrections de domaine, de cuvée et de région pour toute la cave. Avec une tâche IA, complétez les fiches ou recalculez les champs de votre choix et consultez les sources proposées.
- Le scanner conserve la photo en mémoire le temps de la lecture. Les étiquettes sont générées localement. L’export tient dans un seul fichier JSON. Pour importer un ancien ZIP, extrayez et sélectionnez `cave.json`.

Dans HACS, installez la version stable `1.1.0`, puis redémarrez Home Assistant en conservant l’entrée Wine Manager existante.

## 1.1.0-dev.1

**Attention, au premier redémarrage après la mise à jour, Wine Manager supprime définitivement les anciennes photos identifiées comme appartenant à la cave et leurs miniatures dans Home Assistant.** Si vous souhaitez garder une copie des photos des fiches, exportez la cave au format ZIP avec la version 1.0.0 avant la mise à jour. Les stocks, les clayettes, les dégustations et l’historique sont conservés.

**Étiquettes et sauvegardes**

- Le scanner IA reste disponible depuis l’appareil photo et la galerie. Wine Manager transmet le cadrage en mémoire à la tâche IA et le libère à la fin de la lecture, même en cas d’erreur ou d’annulation. Le fournisseur IA applique ses propres règles de conservation.
- Toute la cave affiche les étiquettes générées localement, en style **Gravure** ou **Monogramme**. Le nettoyage inclut les anciens scans interrompus et préserve les images d’origine incertaine.
- L’export de la cave produit un seul fichier JSON. Pour restaurer un ancien ZIP Wine Manager, extrayez `cave.json` et importez ce fichier.

**Autres nouveautés depuis la version 1.0.0**

- Dans **Réglages**, complétez les fiches de toute la cave avec l’IA, y compris les liens vers les fiches techniques des domaines. Vérifiez et appliquez les corrections de domaine, de cuvée et de région en une fois.
- Choisissez le nombre de vins par page dans la liste. Déplacez les bouteilles entre clayettes depuis le plan ou la fiche du vin.
- La fiche d’édition est simplifiée. Notez une dégustation à l’ouverture ou retrouvez-la plus tard dans l’historique.

Dans HACS, sélectionnez la préversion `1.1.0-dev.1`, puis redémarrez Home Assistant en conservant l’entrée Wine Manager existante.

## 1.0.0

Première version stable de Wine Manager pour Home Assistant. La gestion de la cave, des clayettes et de l’historique fonctionne sans IA. La lecture des photos et les échanges avec un sommelier sont facultatifs.

**Nouveautés depuis la dernière préversion**

- Dans **Wine Manager → Réglages → Style des étiquettes**, choisissez **Gravure** (par défaut) ou **Monogramme** pour tout le foyer. Dans la grille, le domaine ressort en premier, suivi de la cuvée si elle existe, puis du millésime.
- La grille et la liste affichent les étiquettes virtuelles sans télécharger les photos de la cave. Les originaux restent visibles sur les fiches.
- L’export ZIP réunit la cave au format JSON et ses photos. L’import permet de contrôler le contenu avant de confirmer la restauration.
- Chaque nuit à 3 h, heure locale de Home Assistant, Wine Manager sauvegarde le JSON compressé et conserve les trois dernières copies. Si le stock est nul, aucune copie n’est créée ni supprimée. Les photos restent dans Home Assistant et ne sont pas dupliquées chaque nuit.
- La recherche et l’import sont plus rapides. Wine Manager conserve le stockage JSON et bloque les écritures si la cave ne peut pas être vérifiée.

**Installation et mise à jour**

Home Assistant 2026.12.3 ou ultérieur est requis. Dans HACS, téléchargez Wine Manager `1.0.0` et redémarrez Home Assistant. Si vous utilisiez la préversion, conservez l’entrée d’intégration existante. Aucune migration manuelle de la cave n’est nécessaire.

## 0.5.0-dev.6

**Menu et flèche de retour**

- Avec un compte administrateur, le menu de Home Assistant remplace la flèche permanente quand la barre latérale est masquée.
- Avec un compte standard, la flèche de retour de Home Assistant permet de revenir à l’onglet précédent. Essayez de passer de **Ma cave** à **Historique**, puis touchez la flèche.
- Sur les petits écrans, le titre et les boutons de l’en-tête restent séparés.

**Mise à jour** — Sélectionnez `0.5.0-dev.6` dans les préversions de Wine Manager sur HACS, puis redémarrez Home Assistant. Aucune migration de la cave n’est nécessaire.

## 0.5.0-dev.5

**Navigation et fiches**

- Sur téléphone, les onglets **Ma cave**, **Sommelier**, **Historique** et **Statistiques** restent en bas de l’écran. Sur ordinateur, ils restent en haut. Le bouton de retour du navigateur retrouve l’onglet précédent.
- Sur mobile, la fiche du vin s’ouvre dans le volet inférieur de Home Assistant. Sur ordinateur, faites glisser le bord gauche du volet pour ajuster sa largeur. Un double-clic rétablit la largeur initiale.

**Commandes Home Assistant**

- Les vues **Grille**, **Liste** et **Clayettes**, les filtres par couleur et les choix de plats utilisent les sélecteurs de Home Assistant.
- Dans les formulaires, la quantité se règle avec les boutons ou les flèches du clavier. Sur les cartes, **−** et **+** gardent leur action directe sur le stock.
- Les mouvements, les fins de garde, la localisation et les discussions récentes utilisent les listes de Home Assistant. Les suggestions de l’IA et les accords par plat se déplient dans des sections natives.

**Mise à jour** — Sélectionnez la préversion dans HACS puis redémarrez Home Assistant. Les données de la cave et les réglages sont conservés sans migration.

## 0.5.0-dev.4

**Ma cave**

- Dans **Filtrer et trier**, activez **À compléter** pour retrouver les vins en stock auxquels il manque le domaine, le pays, la région, les cépages ou les accords. Les cartes et la fiche indiquent quoi renseigner. Un accord écrit ou un score suffit pour les accords.
- La saisie manuelle et le scan distinguent les couleurs d’une même cuvée. Trois rouges et deux blancs gardent deux stocks distincts. Le réassort indique la couleur. Si le scan ne la lit pas, choisissez la référence avant de compléter le stock.

**Sommelier et IA**

- Les suggestions locales distinguent huit accords, même sans IA. Essayez **Viande rouge**, **Viande blanche**, **Poisson**, **Fruits de mer**, **Végétarien**, **Apéro**, **Fromage** et **Dessert**.
- Renseignez les scores par plat à la main, au scan ou sur demande. **Estimer avec l’IA** et **Compléter avec l’IA** préservent les valeurs saisies, y compris 0 %. Pour réestimer un accord, effacez son score.
- Quand la question identifie un seul plat, le sommelier écarte les scores inférieurs à 50 % pour ce plat et privilégie les meilleurs accords avant de sélectionner jusqu’à 24 références. Les vins sans score restent éligibles. L’agent de conversation reçoit les scores disponibles.

**Pour tester**

Dans HACS, affichez les préversions de Wine Manager, installez `0.5.0-dev.4` puis redémarrez Home Assistant en conservant l’intégration existante. Aucune migration à effectuer. Les essais automatisés utilisent un export fictif et des réponses IA simulées.

## 0.5.0-dev.3

**Fiches de vin et assemblages**

- Le domaine passe en premier et devient obligatoire à l’enregistrement. La cuvée reste facultative. Les fiches existantes restent consultables.
- Choisissez un format ou saisissez une contenance libre. Le formulaire propose 75 cl. Ajoutez les cépages d’un assemblage un par un avec la recherche.
- Renseignez le pays, la région, le classement et la date d’achat. Les suggestions de régions et d’appellations tiennent compte du pays. La saisie libre reste possible pour ces deux champs.
- **Compléter avec l’IA** propose les informations manquantes et un profil gustatif en lecture seule. Dépliez **À vérifier** pour consulter les rubriques complétées. **Retirer** conserve vos corrections. Seule la validation enregistre la fiche.

**Stock et affichage**

- Si le scan ne lit pas la contenance, les autres formats présents en cave restent proposés. Choisissez la bonne référence avant d’ajouter une bouteille.
- Les étiquettes sans photo affichent la cuvée quand elle existe. Les noms longs et les grands compteurs restent lisibles sur écran étroit.

**Pour tester** — Affichez les préversions dans HACS, installez `0.5.0-dev.3` et redémarrez Home Assistant en conservant l’intégration. La complétion utilise la tâche IA du scan. La discussion avec le sommelier utilise l’agent de conversation. Les tests utilisent un export fictif et des réponses IA simulées.

[Guide et captures](https://github.com/zoic21/ha-wine-manager/blob/0.5.0-dev.3/README.md#compléter-une-fiche)

## 0.5.0-dev.2

**J5 · Accords par plat**

- La lecture d’une étiquette peut proposer quatre scores d’accord. Sur une fiche, ouvrez **Modifier le vin → Accords par plat** pour les saisir à la main ou utiliser **Estimer avec l’IA** avec la tâche IA du scan.
- Le sommelier classe les accords localement. Un score inférieur à 50 % écarte le vin pour le plat. Un champ vide garde le choix automatique. La discussion libre utilise l’agent de conversation configuré sans contrôle de la maison.

**Pour tester** — affichez les préversions dans HACS, installez `0.5.0-dev.2` et redémarrez Home Assistant sans supprimer l’intégration.

[Configurer le sommelier](https://github.com/zoic21/ha-wine-manager/blob/0.5.0-dev.2/README.md#utiliser-le-sommelier)

## 0.5.0-dev.1

**J5 · Sommelier**

- Choisissez **Viande**, **Poisson**, **Apéro** ou **Fromage** pour retrouver un vin en cave. Les accords illustrés fonctionnent sans IA. Ouvrez la fiche ou localisez la bouteille sur le plan.
- Posez une question à votre agent, par exemple « Quel rouge à moins de 20 € pour de l’agneau rôti ? ». Précisez le budget ou demandez **Une autre idée** pour écarter les vins déjà proposés dans la dernière réponse.
- Reprenez une discussion du panneau ou touchez **Réessayer** si une réponse échoue. Les propositions devenues obsolètes après une modification de prix ou un épuisement du stock disparaissent.
- La discussion ne modifie jamais la cave. Seuls les administrateurs peuvent enregistrer une sortie.

**Pour tester** — dans HACS, affichez les préversions, installez `0.5.0-dev.1` et redémarrez Home Assistant sans supprimer l’intégration. Dans **Wine Manager → Réglages → Agent du sommelier**, choisissez un agent de conversation capable de répondre en JSON, avec le contrôle de la maison désactivé. La tâche IA de lecture des étiquettes reste indépendante.

À chaque demande, l’agent reçoit jusqu’à huit questions du fil et une sélection de 24 références au maximum. Selon le fournisseur, le traitement peut avoir lieu hors de votre réseau.

[Configuration et données transmises](https://github.com/zoic21/ha-wine-manager/blob/0.5.0-dev.1/README.md#utiliser-le-sommelier)

## 0.4.0-dev.1

**J4 · Historique et statistiques**

- Retrouvez les entrées, dégustations et cadeaux par mois ou par année. Chaque mouvement ouvre la fiche du vin, même épuisé. Les mouvements annulés sont exclus.
- Suivez le stock sur six mois ou un an. Sélectionnez un mois sur la courbe puis ouvrez son historique.
- Consultez le remplissage, la valeur d’achat et le prix moyen des bouteilles dont le prix est connu. Les calculs utilisent le prix actuel des fiches. Le prix d’un réassort reste associé au mouvement.
- Explorez la répartition par type, région ou millésime. Touchez une catégorie de maturité pour retrouver les bouteilles concernées.
- Renseignez la région sur la fiche ou lors du scan. Les variantes d’accents, de casse et d’espacement sont regroupées dans les statistiques.
- Les longs noms de clayettes restent lisibles sur la fiche et le plan. L’historique se charge par page pour limiter la mémoire utilisée.

**Mise à jour** — sélectionnez `0.4.0-dev.1` dans les préversions HACS, puis redémarrez Home Assistant en conservant l’intégration existante. Les fiches, les mouvements et les réglages sont conservés. Le sommelier est prévu au J5.

[Guide de l’historique et des statistiques](https://github.com/zoic21/ha-wine-manager/blob/0.4.0-dev.1/README.md#historique-et-statistiques)

## 0.3.0-dev.1

**J3 · Ajouter un vin par photo**

- Prenez une photo ou choisissez une image dans la galerie. Ajustez le cadrage avant d’appuyer sur **Lire l’étiquette**.
- Vérifiez la cuvée, le domaine, l’appellation, le millésime, la couleur, les cépages et le format. Corrigez ou confirmez les mentions signalées.
- Si le vin est déjà en cave, vérifiez le total après ajout avant de compléter son stock. Le prix, les notes et la photo de la fiche existante sont conservés.
- Les suggestions de garde, de service, de carafage et d’accords restent facultatives. Vous pouvez annuler l’ajout ou enchaîner avec une autre bouteille.

**Pour tester** — mettez Wine Manager à jour dans HACS et redémarrez Home Assistant sans supprimer l’intégration. Dans **Wine Manager → Réglages → Tâche IA pour lire les étiquettes**, sélectionnez une entité AI Task compatible avec les images et les données structurées.

La lecture est réservée aux administrateurs et utilise le dossier média local de Home Assistant. Le fournisseur choisi reçoit le cadrage lors de la demande de lecture. La saisie manuelle reste disponible sans IA.

[Configuration et premier scan](https://github.com/zoic21/ha-wine-manager/blob/0.3.0-dev.1/README.md#ajouter-un-vin-par-photo)

## 0.2.0-dev.2

**J2 · Correctifs de gestion du stock**

- Un double appui sur la dernière bouteille d’un vin ne retire plus de bouteille du vin suivant.
- Lors d’un réassort, Wine Manager propose la clayette du vin si elle est unique. Si le vin occupe plusieurs clayettes, vous choisissez l’emplacement. Si la clayette est pleine, le panneau propose une autre place disponible.
- La grille et la liste indiquent les formats différents de 75 cl pour distinguer, par exemple, une bouteille et un magnum de la même cuvée.
- Annuler pendant l’envoi de l’étiquette laisse la fiche et le stock intacts. Wine Manager demande à Home Assistant de supprimer la photo qui vient d’être envoyée.
- La vérification de la capacité tient compte des entrées en cours d’enregistrement. Les calculs par clayette et la préparation des mouvements sont allégés.

**Mise à jour depuis la dev.1** — téléchargez la version `0.2.0-dev.2` dans HACS puis redémarrez Home Assistant. Conservez l’intégration existante pour retrouver vos réglages, vos fiches et votre stock.

[Installation et premier essai](https://github.com/zoic21/ha-wine-manager/blob/0.2.0-dev.2/README.md#installation)

## 0.2.0-dev.1

**J2 · Ma cave et gestion du stock**

- Parcourez les bouteilles en grille, en liste ou sur le plan des clayettes. Recherchez un vin par cuvée, domaine ou année. Filtrez par type ou maturité et triez les résultats.
- Créez vos clayettes et indiquez leur capacité si elle est connue. La première saisie crée une clayette si la cave n’en contient aucune.
- Ajoutez une référence avec son millésime, son format, sa photo facultative, son prix et vos notes. Répartissez les bouteilles entre plusieurs clayettes.
- Ouvrez ou offrez une bouteille depuis la fiche. Pour retirer une bouteille à un endroit précis, utilisez **Ouvrir ici** sur le plan. La notification permet d’annuler le dernier mouvement.
- Les administrateurs gèrent la cave. Les autres comptes disposent de la consultation et de la recherche.

**Mise à jour depuis J1** — sélectionnez cette préversion dans HACS et redémarrez Home Assistant en conservant l’intégration. Les réglages restent en place. Chaque saisie validée modifie désormais le stock réel. La cave fictive reste réservée aux tests.

La lecture d’étiquette par IA est prévue en J3. Les mouvements sont enregistrés localement. Les écrans d’historique et de statistiques viendront en J4, le sommelier en J5.

[Installation et premier essai](https://github.com/zoic21/ha-wine-manager/blob/0.2.0-dev.1/README.md#installation)

## 0.1.0-dev.1

Première préversion pour tester le panneau dans Home Assistant 2026.12.3. La cave démarre vide, sans capteur ni IA.

- Ouvrez **Wine Manager** depuis la barre latérale. Essayez la navigation sur mobile et ordinateur, en thème clair ou sombre.
- Dans **Réglages**, choisissez **Liste**, enregistrez puis rouvrez le panneau. La vue choisie doit être conservée. La capacité, la température et l’humidité sont facultatives.
- Testez **Ajouter**, les boutons de quantité et la fermeture du formulaire.

**Limite de J1** — seuls les réglages sont enregistrés. La saisie manuelle est un essai. Le stock, la lecture des étiquettes, l’historique, les statistiques et le sommelier seront développés aux jalons suivants.

[Installation avec HACS ou manuellement](https://github.com/zoic21/ha-wine-manager/blob/0.1.0-dev.1/README.md#installation)
