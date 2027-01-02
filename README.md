# Wine Manager

Wine Manager est une intégration Home Assistant pour gérer sa cave depuis la barre latérale.

Ajoutez un vin à la main ou à partir d’une étiquette. La grille, la liste et le plan des clayettes affichent le même stock. Seuls les administrateurs peuvent scanner une étiquette et modifier les fiches, les quantités, les clayettes et les réglages. Les autres comptes peuvent consulter la cave et utiliser les filtres.

**[Version stable 1.4.1](https://github.com/zoic21/ha-wine-manager/releases/tag/1.4.1)** · [Étiquettes virtuelles](#étiquettes-virtuelles) · [Export et import](#exporter-et-importer-la-cave) · [Sauvegardes automatiques](#sauvegardes-automatiques)

[Cahier des charges et jalons](docs/cahier-des-charges.md) · [Versions](CHANGELOG.md) · [Règles de contribution](AGENTS.md)

## Vérifier et remplacer des entités

Avec Alert Manager 2.19.0-dev.15 ou ultérieur, lancez une analyse dans **Cohérence**. Vous pouvez vérifier les sondes de la cave, l’agent de conversation et les tâches IA. Sélectionnez une entité disponible et compatible avec le réglage, puis confirmez les utilisations à modifier. Wine Manager recharge ses options et conserve la cave et son historique. Alert Manager reste facultatif.

## Installation

Home Assistant 2026.12.3 ou ultérieur. La gestion manuelle fonctionne sans sonde, compte externe ni service d’IA.

- **Avec HACS (recommandé)** — ouvrez **HACS** dans Home Assistant, recherchez **Wine Manager**, ouvrez sa fiche et téléchargez la dernière version stable.
- **Si Wine Manager n’apparaît pas dans HACS** — dans **Dépôts personnalisés**, ajoutez `https://github.com/zoic21/ha-wine-manager` comme **Intégration**, puis recherchez **Wine Manager** et téléchargez la dernière version stable.
- **Manuellement** — extrayez l’[archive de la version 1.4.1](https://github.com/zoic21/ha-wine-manager/archive/refs/tags/1.4.1.zip). Copiez le dossier `custom_components/wine_manager` dans le répertoire de configuration de Home Assistant en conservant cette arborescence. Vous devez obtenir `/config/custom_components/wine_manager/manifest.json`.

Redémarrez Home Assistant, puis ouvrez **Paramètres → Appareils et services → Ajouter une intégration → Wine Manager**. Validez et ouvrez **Wine Manager** depuis la barre latérale.

Si Wine Manager est déjà installé, mettez l’intégration à jour puis redémarrez Home Assistant. Conservez l’entrée existante pour retrouver vos réglages et vos bouteilles.

## Ma première bouteille

1. Dans **Clayettes**, créez vos rangées. Donnez à chacune un nom et, si vous le souhaitez, une capacité. Touchez son nom sur le plan pour la modifier. Si vous commencez directement par le bouton **+** en haut à droite, la première saisie crée la clayette 1.
2. Indiquez le **domaine**. La **cuvée** est facultative. Laissez le millésime vide pour un vin non millésimé. Le format proposé est **75 cl**. Le prix correspond à une bouteille.
3. Choisissez la quantité et l’emplacement. Pour répartir un vin sur deux clayettes, ajoutez-le sur la première, puis ouvrez sa fiche et utilisez **Ajouter** pour compléter le stock sur la seconde.
4. Appuyez sur la pastille de la tuile pour localiser le vin ou utilisez **Clayettes → Localiser**. La recherche porte sur tous les vins en stock et affiche 20 résultats par page. Le plan distingue la clayette sélectionnée des autres emplacements de la même référence. **Ouvrir ici** retire une bouteille à cet endroit.
5. Le bouton **−** ouvre une bouteille. Si vous vous êtes trompé, utilisez **Annuler la sortie** dans la fenêtre de dégustation pour remettre la bouteille sur sa clayette.

Si la référence saisie existe déjà avec le même millésime et le même format, vérifiez la quantité et la clayette. Choisissez **Ajouter au stock** pour conserver la fiche existante et enregistrer seulement le mouvement, ou **Retour** pour corriger votre saisie.

Captures de Home Assistant avec une cave fictive · [Réassort sur mobile](docs/captures/reassort-mobile.webp) · [Réassort sur ordinateur](docs/captures/reassort-ordinateur.webp)

Un vin épuisé reste disponible dans le sélecteur **Ajouter**. La fenêtre de garde sert à classer les vins. Avant la première année, le vin est **À garder**. Dès la dernière année, il passe en **Priorité**. Entre les deux, il est **À déguster**. Sans date, la maturité reste à préciser.

En grille et en liste, les quatre compteurs suivent la recherche, le type de vin et le filtre **À compléter** sur l’ensemble des pages. **En cave** inclut aussi les bouteilles sans date de garde.

Appuyez sur **Priorité**, **À déguster** ou **À garder** pour afficher les vins concernés. Les quatre compteurs restent visibles avec les mêmes valeurs. Le résumé des résultats indique combien de bouteilles correspondent à la maturité choisie. Appuyez sur **En cave** ou sur la maturité déjà sélectionnée pour retrouver les autres vins en conservant votre recherche et vos filtres.

L’onde **Fin de garde estimée** indique combien de bouteilles arrivent en fin de garde chaque année. La première année inclut les échéances dépassées et la dernière regroupe les années suivantes. Une bouteille sans date de fin reste dans la cave et les compteurs. Elle ne contribue pas à l’onde.

Touchez une année ou faites glisser le doigt sur l’onde pour filtrer les vins. Le bouton au-dessus de l’onde sélectionne l’année qui regroupe le plus de bouteilles. Touchez de nouveau l’année sélectionnée ou la croix pour retirer le filtre. Le bouton d’information ouvre le détail des quantités.

Captures de Home Assistant avec une cave fictive · [Ma cave sur mobile](docs/captures/onde-cave-mobile.webp) · [Ma cave sur ordinateur](docs/captures/onde-cave-ordinateur.webp)

## Compteurs dans Home Assistant

Dans **Paramètres → Appareils et services → Wine Manager**, ouvrez l’appareil **Wine Manager**. Ses quatre capteurs sont disponibles dans les tableaux de bord et les automatisations. Ils comptent les bouteilles de toutes les clayettes, quels que soient la recherche et les filtres du panneau.

| Capteur | Bouteilles comptées |
| --- | --- |
| Bouteilles en cave | Toutes les bouteilles en stock, même sans date de garde |
| Bouteilles prioritaires | La dernière année de garde est atteinte ou dépassée |
| Bouteilles à déguster | La période de dégustation est en cours, avant la dernière année de garde |
| Bouteilles à garder | La première année de garde est encore à venir |

Une seule date suffit pour classer un vin. Sans aucune date, il compte uniquement dans le total. Les capteurs se mettent à jour après chaque modification enregistrée et au changement d’année, à minuit dans le fuseau horaire de Home Assistant.

## Réglages

Avec un compte administrateur, ouvrez **Wine Manager** dans la barre latérale de Home Assistant, puis touchez la roue dentée du panneau. Tous les réglages sont regroupés ici. Chaque section repliée résume vos choix. Vous pouvez passer d’une section à l’autre avant d’appuyer sur **Enregistrer**.

- **Affichage** — choisissez la vue de démarrage du foyer (Grille, Liste ou Clayettes) et comparez les deux styles d’étiquettes. Changer de vue dans la cave reste temporaire.
- **Cave et capteurs** — indiquez la capacité en bouteilles et sélectionnez les capteurs de température et d’humidité. Vous pouvez masquer les mesures sans retirer les capteurs. Un appui sur une mesure ouvre sa fiche Home Assistant.
- **Intelligence artificielle** — configurez le sommelier, la lecture des étiquettes et, si nécessaire, une tâche distincte pour les fiches et les accords.
- **Outils de la cave** — complétez ou corrigez les fiches, consultez les [sauvegardes automatiques](#sauvegardes-automatiques) ou transférez la cave par fichier JSON. Enregistrez vos modifications avant de lancer un traitement ou une restauration.

Captures de Home Assistant avec une cave fictive · [Affichage sur mobile](docs/captures/etiquettes-reglages.png) · [Affichage sur ordinateur](docs/captures/reglages-ordinateur.png) · [Cave et capteurs](docs/captures/cave-capteurs-mobile.png) · [Outils sur mobile](docs/captures/sauvegarde-mobile.png)

## Choisir le nombre de vins par page

Après avoir consulté le plan des clayettes, revenez en grille ou en liste pour retrouver votre page. Une nouvelle recherche repart de la première page.

Dans **Ma cave**, ouvrez **Par page** sous la grille sur téléphone. En liste ou sur grand écran, ce menu se trouve près du sélecteur de vue. La grille propose **4, 8, 12, 24, 48 ou 96** vins et la liste **5, 10, 20, 50 ou 100**. Les deux vues proposent aussi **Tous les vins**. En mode **Auto**, la grille affiche deux rangées de 2, 3 ou 4 vins selon la largeur. Dans ce même mode, la liste affiche 5 vins sur petit écran et 10 sur grand écran.

Chaque utilisateur retrouve son choix dans le même navigateur, y compris en lecture seule. La grille et la liste mémorisent chacune leur réglage.

En liste, l’en-tête reste visible pendant le défilement. Les nombres de vins et de bouteilles tiennent compte de la recherche et des filtres sur l’ensemble des pages. Appuyez sur le nombre de vins pour trier par nom ou sur le nombre de bouteilles pour trier par quantité. Un second appui inverse le tri.

Sur ordinateur, vous pouvez aussi trier directement par **Millésime**, **Clayette**, **Maturité** ou **Note**. Sur téléphone, le millésime reste près du domaine et ces tris sont accessibles dans **Filtrer et trier**.

Captures de Home Assistant avec une cave fictive · [Menu sur mobile](docs/captures/liste-mobile.png) · [Liste sur ordinateur](docs/captures/liste-ordinateur.png)

## Noter un vin à l’ouverture

La bouteille est déjà déduite du stock quand la question **Qu’avez-vous pensé de ce vin ?** apparaît. Choisissez une à cinq étoiles, ajoutez un commentaire si vous le souhaitez puis enregistrez. Un deuxième appui sur la même étoile retire un demi-point.

Vous venez de déboucher la bouteille ? Touchez **Plus tard**. Dans **Historique**, utilisez **Noter** sur la ligne de la dégustation. Le crayon à côté de la note permet de corriger votre avis, même si le vin est épuisé.

En bas de la fiche du vin, retrouvez vos dégustations de la plus récente à la plus ancienne. Avec un compte administrateur, touchez **Modifier** à côté de la date pour corriger la note ou le texte. Pour retirer uniquement le texte, choisissez **Supprimer le commentaire** puis **Enregistrer**. La note, la sortie et le stock sont conservés. **Annuler** abandonne les changements.

La fiche indique la moyenne des dégustations notées. Une sortie de plusieurs bouteilles compte pour une dégustation. La note antérieure sert au classement tant qu’aucune dégustation n’a été notée.

**Une note apparaît sans sortie de bouteille ?** Avec un compte administrateur, touchez le [crayon dans **Ma dégustation**](docs/captures/avis-anterieur-mobile.png). Si la fiche affiche déjà une moyenne, utilisez **Modifier** sur la ligne de l’avis antérieur, sous les dégustations datées.

Dans [Modifier l’avis antérieur](docs/captures/modifier-avis-anterieur-mobile.png), choisissez les étoiles et modifiez le texte à votre convenance. **Supprimer la note** conserve le commentaire. **Supprimer le commentaire** conserve la note. Pour retirer l’avis entier, utilisez les deux boutons, puis **Enregistrer**. Le stock, l’historique, la moyenne des dégustations et la remarque du vin restent inchangés.

Captures de Home Assistant avec une cave fictive · [Dégustation sur mobile](docs/captures/degustation-mobile.png) · [Dégustation sur ordinateur](docs/captures/degustation-ordinateur.png) · [Avis sur la fiche](docs/captures/fiche-profil-mobile.png) · [Modifier un avis](docs/captures/modifier-degustation-mobile.png) · [Historique](docs/captures/avis-mobile.png)

## Organiser les racks et les clayettes

Dans **Ma cave → Clayettes → Organiser**, les flèches **↑** et **↓** changent la position d’une clayette. Pour remettre toute une série dans l’ordre, ouvrez le menu **⋮** du rack et choisissez **Trier les clayettes par nom**. La clayette 2 passe avant la 10. Ajustez ensuite l’ordre à la main si besoin.

Utilisez **Ajouter un rack**, donnez-lui un nom puis touchez **↔** sur une clayette pour la transférer avec ses bouteilles. Le menu **⋮** permet aussi de réordonner les racks et de supprimer un rack vide. Validez le plan avec **Enregistrer**. Les quantités, les capacités et l’historique restent inchangés.

Les anciennes caves gardent leur ordre dans un premier rack. Avec plusieurs racks, **Ajouter une clayette** permet de choisir le rack. Deux racks peuvent avoir chacun une « Clayette 1 ». Le nom du rack précise alors l’emplacement, par exemple « Gauche · Clayette 1 ».

À l’ajout d’une bouteille, les emplacements suivent l’ordre du plan. Avec plusieurs racks, choisissez le **Rack** puis la **Clayette**, y compris avec le bouton **+** d’un vin ou après un scan. Si vous partez d’une place libre du plan, les deux champs sont préremplis. Si la cave ne contient encore aucune clayette, le premier ajout crée la clayette 1 dans le rack choisi.

Captures de Home Assistant avec une cave fictive · [Organisation sur mobile](docs/captures/organiser-mobile.webp) · [Plan sur ordinateur](docs/captures/clayettes-ordinateur.webp) · [Choix du rack et de la clayette](docs/captures/ajout-rack-mobile.webp)

## Ranger et déplacer des bouteilles

Chaque rangée indique son nom et son stock. « 7 / 8 bouteilles » signifie qu’il reste une place. Le bouchon affiche le millésime en entier ou un tiret si l’année manque. Au-delà de 24 bouteilles sur une clayette, Wine Manager regroupe les bouteilles d’un même vin. « ×3 » représente alors trois bouteilles.

À partir de deux clayettes, sélectionnez une bouteille puis **Déplacer**. Wine Manager propose toutes les bouteilles de ce vin sur la clayette de départ. Vous pouvez réduire la quantité avec **−**. Si le vin occupe plusieurs clayettes, sa fiche affiche d’abord le total du vin. Dès que vous choisissez le départ, la quantité et son maximum s’ajustent au stock de cette clayette.

Sur ordinateur, faites glisser une bouteille sur une autre rangée pour la déplacer directement. Si le bouchon représente un groupe, confirmez la quantité. Le déplacement compte pour une seule opération dans **Historique → Tous** et laisse les entrées, les sorties et le stock total inchangés.

Captures de Home Assistant avec une cave fictive · [Mobile](docs/captures/clayettes-mobile.webp) · [Ordinateur](docs/captures/clayettes-ordinateur.webp) · [Déplacement](docs/captures/deplacer-mobile.webp)

## Étiquettes virtuelles

Dans **Wine Manager → Réglages → Affichage → Style des étiquettes**, choisissez **Gravure** (papier ivoire et dessin du domaine, par défaut) ou **Monogramme** (initiale dorée sur fond coloré), puis touchez **Enregistrer**. Ce choix s’applique à toute la cave et à tous les utilisateurs.

La grille, la liste, les fiches et le sommelier utilisent les mêmes étiquettes. Le nom du domaine détermine laquelle des huit gravures s’affiche pour toutes ses cuvées et tous ses millésimes. Plusieurs domaines peuvent partager le même dessin. Le monogramme ignore les articles en début de nom. Le rendu est local, sans IA ni création de fichier par vin.

Dans la fiche, l’étiquette occupe toute la largeur de l’en-tête. Le domaine apparaît en grand, suivi de la cuvée si elle est renseignée, puis du millésime. Les cépages apparaissent sous l’étiquette. Faites défiler la fiche pour consulter le profil gustatif, les conseils de service, les accords et vos notes de dégustation. En bas de la fiche, **Déplacer** apparaît à gauche d’**Ouvrir une bouteille** dès que la cave comporte au moins deux clayettes.

Dans **Quand boire ?**, la partie colorée de l’onde représente la période de dégustation indiquée sur la fiche. Le trait vertical repère l’année en cours dans Home Assistant. Si une seule date est connue, la fiche affiche uniquement cette indication.

Captures de Home Assistant avec une cave fictive · [Fiche sur mobile](docs/captures/onde-fiche-mobile.webp) · [Fiche sur ordinateur](docs/captures/onde-fiche-ordinateur.webp)

Ces captures de Home Assistant montrent les styles Gravure et Monogramme sur la même cave fictive, puis le réglage associé.

<p>
  <a href="docs/captures/gravure-mobile.png"><img src="docs/captures/gravure-mobile.png" width="31%" alt="Gravure dans la grille mobile"></a>
  <a href="docs/captures/monogramme-mobile.png"><img src="docs/captures/monogramme-mobile.png" width="31%" alt="Monogramme dans la même grille"></a>
  <a href="docs/captures/etiquettes-reglages.png"><img src="docs/captures/etiquettes-reglages.png" width="31%" alt="Sélecteur du style dans les réglages de Wine Manager"></a>
</p>

## Compléter une fiche

Dans **Ma cave**, ouvrez **Filtrer et trier** en grille ou en liste, activez **À compléter** puis touchez **Appliquer**. Le filtre affiche les vins en stock auxquels il manque le domaine, le pays, la région, les cépages ou les accords. Un accord écrit ou un seul score, même à 0 %, suffit pour les accords. Les champs manquants apparaissent sur la carte et dans la fiche. Une fois la fiche complétée et enregistrée, elle disparaît des résultats filtrés.

Captures de Home Assistant avec une cave fictive · [Filtre sur mobile](docs/captures/filtre-mobile.webp) · [Grille sur ordinateur](docs/captures/a-completer-ordinateur.webp)

- Vérifiez le **format**. Vous pouvez choisir une contenance dans la liste ou saisir une autre valeur en centilitres, par exemple `72,5`. Les formats enregistrés sont proposés lors des prochains ajouts.
- Dans **Cépages**, touchez **Ajouter** pour chercher un cépage puis recommencez pour chaque variété de l’assemblage. La croix retire uniquement le cépage choisi. Vous pouvez ajouter une variété absente de la liste.
- Choisissez le **pays** dans la liste de Home Assistant. La **région** et l’**appellation** proposent des valeurs pour ce pays. Vous pouvez saisir une autre valeur puis sélectionner **Ajouter un élément personnalisé**. Les suggestions locales réutilisent aussi les domaines, cuvées, classements, cépages et accords déjà enregistrés.
- Le domaine et la cuvée s’affichent en entier. Si la cuvée semble répétée à la fin du domaine, **Corriger** retire la répétition du champ Domaine. Vérifiez le résultat avant d’enregistrer.
- Dans **Remarque**, indiquez par exemple où vous avez découvert le vin ou qui vous l’a offert. Ce texte facultatif apparaît [sous le stock de la fiche](docs/captures/remarque-mobile.png), indépendamment des dégustations. Pour le retirer, videz le champ puis enregistrez. Tous les utilisateurs de la cave peuvent le lire. Wine Manager le conserve dans les sauvegardes et ne le transmet pas à l’IA.
- Les années de garde et les accords écrits sont directement accessibles. Les scores se règlent dans **Accords par plat (%)**. Les anciennes dates d’achat restent consultables sur la fiche.
- Dans **Service et carafage**, saisissez librement la température de service, puis les conseils de carafage dans le champ suivant. Le texte peut occuper plusieurs lignes. Chaque vin garde ses propres indications sans suggestion automatique à la saisie.
- Dans **Ajouter un vin** ou **Modifier le vin**, indiquez le domaine et les caractéristiques que vous connaissez. **Compléter avec l’IA** propose uniquement les informations manquantes, y compris sur une fiche importée. Ouvrez **À vérifier** pour voir les rubriques complétées. Le bouton **Retirer** annule les suggestions et conserve vos corrections manuelles.
- Le **profil gustatif** est une estimation de l’IA. Il décrit les arômes et indique la puissance, les tanins, l’acidité et la sucrosité sur 100. Consultez-le sur la fiche du vin ou dans **À vérifier** quand il vient d’être proposé. Vous pouvez [noter votre dégustation](#noter-un-vin-à-louverture) à l’ouverture de la bouteille.

### Modifier un vin en YAML

Dans **Modifier le vin** ou **Ajouter un vin**, ouvrez le [menu ⋮ en haut à droite](docs/captures/menu-yaml-mobile.png) puis choisissez **Modifier en YAML**. L’[éditeur de Home Assistant](docs/captures/edition-yaml-ordinateur.png) reprend vos saisies. Vous pouvez enregistrer directement ou choisir **⋮ → Modifier visuellement** pour vérifier le résultat avant de valider.

Le YAML représente la fiche entière. Si vous retirez une clé facultative, sa valeur sera effacée à l’enregistrement. Le stock, les emplacements, les dégustations et le profil gustatif restent séparés. En cas d’erreur, corrigez le texte dans l’éditeur ou fermez avec **Annuler** pour abandonner vos changements.

Exemple pour une nouvelle fiche avec un format en centilitres, un prix en euros et un pays sur deux lettres.

```yaml
producer: Domaine des Mûriers
wine: Les Terrasses
vintage: 2022
color: Rouge
format: 75
price: 18.5
country: FR
grapes: Syrah, Grenache
remark: |-
  Découvert au salon des vins de Lyon.
  Offert par Camille pour mon anniversaire.
```

### Recherche facultative par l’IA

Pour les fiches et les accords, Wine Manager utilise la tâche des étiquettes par défaut. Vous pouvez choisir une tâche distincte dans **Réglages → Intelligence artificielle**. Si vous y activez la recherche web, l’IA privilégie les informations du domaine pour la cuvée et le millésime choisis. Le fournisseur peut facturer les recherches. Vérifiez les propositions avant d’enregistrer.

La demande de complément utilise la description du vin, les conseils, les accords et le profil déjà disponibles. Elle exclut la date d’achat, le prix, les quantités, les emplacements, la note et les commentaires personnels. Le millésime et le format se renseignent à la main ou par lecture de l’étiquette.

Captures de Home Assistant avec une fiche fictive et des réponses IA simulées · [Service et carafage](docs/captures/service-mobile.png) · [Résumé après repli](docs/captures/service-replie-mobile.png) · [Édition mobile](docs/captures/edition-mobile.png) · [Profil et accords sur mobile](docs/captures/fiche-profil-mobile.png) · [Édition sur ordinateur](docs/captures/edition-ordinateur.png)

### Compléter tous les vins avec l’IA

Dans **Réglages → Outils de la cave → Compléter les fiches**, choisissez les champs à revoir. Les cases sont décochées à chaque nouvelle série. Vérifiez le nombre de fiches concernées avant d’appuyer sur **Lancer**. Cette commande réservée aux administrateurs inclut les vins sans stock, quels que soient les filtres actifs. Elle envoie au maximum une demande par référence à la tâche IA des fiches. Les demandes et les recherches web peuvent être facturées.

Pour la lecture d’une étiquette et le complément des fiches, Wine Manager écarte les dates proposées sans millésime ou antérieures à celui-ci. Si vous corrigez le millésime lu sur une étiquette, la période proposée pour l’année initiale disparaît.

Pour revoir uniquement les dates, cochez **Période de dégustation (début et fin)**. Wine Manager écarte les vins sans millésime et ne transmet pas les anciennes dates à l’IA. Il demande en priorité les indications du domaine pour le millésime concerné. Si la réponse est incomplète, si les années sont inversées ou si la période commence avant le millésime, les deux dates existantes sont conservées.

Vous pouvez aussi recalculer la température de service, le carafage, les cépages, les accords (texte et scores) et le profil gustatif (arômes compris). Chaque choix couvre les valeurs déjà saisies et celles qui manquent dans cette rubrique.

- **Avec au moins un champ à recalculer**, comparez les anciennes valeurs et les propositions. **Tout appliquer** enregistre les changements de toutes les pages en une fois. **Abandonner** les supprime. Si vous cochez **Compléter aussi les champs vides**, les autres informations manquantes passent par le même aperçu.
- **Avec seulement la case des champs vides**, les compléments sont enregistrés automatiquement toutes les dix fiches et à la fin. Toutes les valeurs renseignées sont conservées.

Vous pouvez fermer le panneau et revenir au même endroit. **Arrêter** laisse finir la demande en cours. Les réponses déjà obtenues suivent le mode choisi. Une erreur de l’IA sur un vin ne bloque pas les suivants. Wine Manager ignore les fiches modifiées entre-temps et les doublons. Le stock reste intact. Un redémarrage de Home Assistant ou un rechargement de l’intégration interrompt le traitement et efface les propositions en attente. Les lots enregistrés sont conservés.

Captures de Home Assistant avec des vins fictifs et une IA simulée · [Choix des champs sur mobile](docs/captures/completion-mobile.webp) · [Aperçu sur ordinateur](docs/captures/completion-ordinateur.webp)

### Corriger les domaines et les régions de toute la cave

Dans **Réglages → Outils de la cave → Corriger les fiches**, les administrateurs peuvent vérifier toute la cave en une fois, y compris les vins sans stock et les fiches masquées par un filtre. L’aperçu local est gratuit et fonctionne sans IA. Toutes les corrections proposées sont cochées. Décochez celles à écarter, puis appuyez sur **Appliquer** pour enregistrer la sélection de toutes les pages.

- **Domaine et cuvée** — « Domaine Desbois – Cuvée Les Roses » devient « Domaine Desbois » dans Domaine et « Les Roses » dans Cuvée. Si la cuvée est déjà renseignée, Wine Manager conserve sa graphie et peut retirer sa répétition du domaine.
- **Région et pays** — « Bordeaux, France » devient « Bordeaux » dans Région. Wine Manager ajoute la France dans Pays si ce champ est vide. En cas de pays contradictoire, la région reste intacte.

Pour les noms sans séparation claire, **Analyser avec l’IA** demande à la tâche des fiches de repérer le domaine dans le texte existant. Cette étape facultative peut être facturée. Seuls les noms concernés sont envoyés, par groupes de 20 noms distincts au maximum. Vérifiez les lignes **Suggestion de l’IA** avant d’appliquer les corrections.

Les propositions qui créeraient un doublon sont écartées. Si la cave a changé depuis l’aperçu, rouvrez la fenêtre. Aucune correction ne modifie les quantités, les emplacements ou les dégustations.

Captures de Home Assistant avec des vins fictifs et une IA simulée · [Aperçu sur mobile](docs/captures/corrections-mobile.webp) · [Aperçu sur ordinateur](docs/captures/corrections-ordinateur.webp)

## Exporter et importer la cave

Ces commandes sont réservées aux administrateurs. Dans **Wine Manager → Réglages → Outils de la cave → Exporter la cave**, téléchargez le fichier JSON daté. Il contient à lui seul les données de la cave.

1. Sur l’installation de destination, ouvrez **Réglages → Outils de la cave → Importer la cave** et choisissez le fichier JSON téléchargé.
2. Vérifiez la date, le nombre de bouteilles, les références, les clayettes et les mouvements. Vous pouvez encore annuler sans modifier la cave.
3. Dans une cave vide, appuyez sur **Importer**. Pour une cave existante, exportez-la au préalable si vous souhaitez la conserver. Activez **Remplacer ma cave et son historique**, puis appuyez sur **Remplacer**. **Cette opération remplace toute la cave et ne peut pas être annulée.**

Vous retrouvez les fiches, y compris les vins épuisés, les prix, les notes, les profils gustatifs, les racks, l’ordre des clayettes, les quantités et l’historique. Les capteurs, la capacité globale et les réglages des agents IA restent ceux de la destination. Si la cave change pendant l’aperçu, sélectionnez à nouveau le fichier pour vérifier les données avant de confirmer.

**Seul le format JSON v2 avec le journal actuel est accepté.** Même une cave sans plan personnalisé est exportée avec un rack et ses clayettes dans l’ordre. Les fichiers v1, les archives ZIP et les anciens journaux d’import ou de cadeaux sont refusés avant toute écriture.

La mise à jour reprend la cave installée et les sauvegardes automatiques depuis la version 1.1.1. Les anciens liens du domaine sont ignorés lors de la reprise ou de la restauration. Les anciens imports deviennent des entrées et les cadeaux restent des sorties sans dégustation. Les copies de fiches attachées aux anciens mouvements d’import sont retirées. Après la mise à jour, refaites un export pour disposer du format actuel.

Conservez le fichier en lieu sûr. Il contient les données de dégustation. Les comptes Home Assistant et les conversations sont exclus. Aucun appel à l’IA n’est nécessaire.

Le fichier JSON Wine Manager est limité à 32 Mo. Un stock incohérent ou un dépassement de capacité bloque la restauration.

### Sauvegardes automatiques

Chaque nuit à **3 h, heure locale de Home Assistant**, si l’intégration fonctionne et qu’il reste au moins une bouteille, Wine Manager enregistre une copie locale du JSON compressée avec gzip. Il vérifie la nouvelle copie avant de supprimer la plus ancienne et conserve les **trois dernières sauvegardes réussies**.

**À zéro bouteille, aucune copie n’est créée ni supprimée**, même s’il reste des fiches, des clayettes ou des mouvements. Les copies précédentes restent disponibles sans limite de durée. La rotation reprend la prochaine nuit où la cave contient des bouteilles.

Pour revenir à une date antérieure, ouvrez **Réglages → Outils de la cave → Sauvegardes automatiques** avec un compte administrateur.

1. La copie la plus récente est sélectionnée. Touchez une autre date pour afficher son contenu. Consulter une copie ne modifie pas la cave.
2. Vérifiez la date, le nombre de bouteilles, les références, les clayettes et les mouvements. Si une copie est illisible, choisissez une autre date.
3. Si la cave contient déjà des données, activez **Remplacer ma cave et son historique**. Appuyez sur **Restaurer**. Changer de date annule la confirmation.

**La restauration remplace la cave entière et son historique.** Toute modification postérieure à la copie choisie sera perdue. Vous pouvez d’abord exporter la cave actuelle au format JSON.

Pour vous protéger aussi d’une panne du disque, gardez un export JSON ou une sauvegarde complète de Home Assistant sur un autre support.

Captures de Home Assistant avec une cave fictive · [Réglages sur mobile](docs/captures/sauvegarde-mobile.png) · [Aperçu sur mobile](docs/captures/restauration-mobile.png) · [Aperçu sur ordinateur](docs/captures/restauration-ordinateur.png)

## Ajouter un vin par photo

Dans **Wine Manager → Réglages → Intelligence artificielle → Lecture des étiquettes**, sélectionnez une entité [AI Task](https://www.home-assistant.io/integrations/ai_task/) de Home Assistant. Choisissez un modèle capable de lire des images et de fournir des données structurées. Enregistrez. Si la liste est vide, vérifiez que votre intégration IA fournit une entité de génération de données compatible avec les pièces jointes.

1. Touchez l’appareil photo dans l’en-tête ou **Ajouter → Scanner une étiquette**. Prenez une photo ou choisissez **Galerie**. Si la caméra est inaccessible, essayez la galerie ou **Saisie manuelle**.
2. Zoomez et déplacez l’image pour isoler l’étiquette. Sur ordinateur, les flèches déplacent le cadrage. Vérifiez le service indiqué puis appuyez sur **Lire l’étiquette**.
3. Vérifiez le domaine, les cépages et le format. Quand la contenance est illisible, la fiche propose **75 cl** et affiche aussi les autres formats du vin présents en cave. Vérifiez le format avant de compléter un stock. La tâche IA relève le pays, la région et le classement lorsqu’ils figurent sur l’étiquette. Vous pouvez aussi les renseigner vous-même. Confirmez ou corrigez chaque mention signalée. Pour conserver le profil gustatif ou les conseils de garde, de service et d’accords, ouvrez **Suggestions de l’IA** et activez leur ajout.
4. Si le vin est déjà présent, vérifiez le total après ajout ou choisissez **Corriger la lecture**. En cas de doute, comparez les fiches proposées avant de compléter un stock. Si la couleur est absente ou incertaine, vérifiez-la avant de choisir la référence. Une couleur, un millésime ou un format différent crée une référence distincte.
5. Choisissez la quantité et la clayette. Pour une nouvelle référence, vous pouvez indiquer le prix unitaire et ajouter une **Remarque**. Lors d’un réassort, le prix s’applique au mouvement. La fiche conserve son prix et sa remarque. Validez avec **Ajouter**. Vous pouvez ensuite annuler le mouvement ou scanner un autre vin.

## Historique et statistiques

Tous les comptes peuvent consulter ces deux onglets. Dans **Historique**, choisissez une année, un mois ou **Toutes les dates**, puis filtrez les entrées ou les sorties. Un appui sur un mouvement ouvre la fiche, même si la dernière bouteille est sortie. Les mouvements annulés sont exclus de l’historique affiché et des calculs.

L’onde de l’historique indique le nombre de bouteilles entrées en vert au-dessus de la ligne et sorties en bordeaux en dessous. Une entrée de six bouteilles compte pour six dans le bilan et pour un mouvement dans la liste. Le solde correspond aux entrées moins les sorties. Les déplacements entre clayettes restent visibles dans **Tous** et ne changent pas le bilan.

Survolez l’onde ou faites glisser le doigt pour lire les quantités d’un mois. Touchez le mois ou relâchez le doigt pour afficher ses mouvements. Au clavier, utilisez les flèches gauche et droite puis **Entrée**. Un second appui sur le mois, la croix ou **Échap** depuis l’onde rétablit l’année entière. **Toutes les dates** regroupe les mouvements par année. Sélectionnez une année pour retrouver ses douze mois.

Les filtres **Entrées** et **Sorties** limitent la liste et atténuent l’autre moitié de l’onde. Le bilan reste celui de la période complète, quelle que soit la page affichée.

Captures de Home Assistant avec une cave fictive · [Historique sur mobile](docs/captures/historique-onde-mobile.webp) · [Sorties du mois](docs/captures/historique-sorties-mobile.webp) · [Historique sur ordinateur](docs/captures/historique-onde-ordinateur.webp)

Dans **Statistiques**, touchez **En cave**, **Valeur** ou **Remplissage** pour consulter les vins, les montants par référence ou les places libres par clayette.

- **Évolution du stock** affiche les six ou douze derniers mois. Chaque point indique le stock en fin de mois, le dernier correspond au stock actuel. Plus les traits de l’onde sont longs, plus il y a eu de bouteilles entrées et sorties ce mois-là. Les déplacements et les annulations sont exclus.
- Survolez la courbe, faites glisser le doigt ou utilisez les flèches du clavier pour lire le bilan. Sélectionnez un mois pour **Voir l’historique** correspondant. Un second appui sur le mois ou **Échap** depuis la courbe rétablit le bilan de la période.
- **Maturité** montre comment évolueraient les bouteilles présentes aujourd’hui, à stock constant, jusqu’à six ans à l’avance. Touchez une année puis un compteur pour voir les vins concernés. **Priorité** cumule les échéances atteintes ou dépassées. **Fin de garde** ne compte que les bouteilles arrivant à échéance pendant l’année choisie. Les dates manquantes restent à préciser.
- **Répartition** compare les types, les régions ou les millésimes en nombre de bouteilles ou en valeur. Touchez une part de l’anneau ou une ligne pour voir les vins du groupe. Les variantes telles que « Rhône » et « RHONE » sont regroupées sans modifier les fiches. Une appellation seule laisse la région **À préciser**.

La valeur utilise le prix actuel de chaque fiche multiplié par le nombre de bouteilles. Le prix moyen et les pourcentages en valeur portent uniquement sur les bouteilles dont le prix est renseigné, y compris à 0 €. Si des prix manquent, **Prix connus** indique combien de bouteilles entrent dans le calcul.

Le remplissage utilise la capacité globale ou la somme des capacités des clayettes si elles sont toutes renseignées. Si les deux limites existent, la plus basse s’applique.

Captures de Home Assistant avec une cave fictive · [Statistiques sur mobile](docs/captures/statistiques-onde-mobile.webp) · [Mois et année sélectionnés](docs/captures/statistiques-projection-mobile.webp) · [Statistiques sur ordinateur](docs/captures/statistiques-onde-ordinateur.webp)

## Utiliser le sommelier

Le **Sommelier** propose huit accords locaux, même sans IA. Vous pouvez choisir entre **Viande rouge**, **Viande blanche**, **Poisson**, **Fruits de mer**, **Végétarien**, **Apéro**, **Fromage** et **Dessert**. Les références épuisées ou encore à garder sont écartées. Touchez une clayette pour localiser la bouteille. Seul un administrateur peut enregistrer une sortie avec **Ouvrir**.

[Aperçu sur mobile](docs/captures/accords-mobile.webp) · [Aperçu sur ordinateur](docs/captures/accords-ordinateur.webp)

La lecture d’une étiquette peut proposer huit scores indépendants dans la même requête. Cochez **Ajouter ces suggestions à la fiche** pour les conserver. Dans **Modifier le vin → Accords par plat**, vous pouvez aussi saisir les valeurs ou demander **Estimer avec l’IA**. Comme **Compléter avec l’IA**, cette commande conserve les scores déjà saisis, y compris 0 %. Pour réestimer un accord, effacez sa valeur au préalable. L’estimation utilise la même tâche que le complément de fiche et demande uniquement les scores manquants. Vérifiez le résultat puis enregistrez.

Le pourcentage affiché est une appréciation de l’accord. Sous 50 %, le vin est écarté uniquement pour ce plat. Par exemple, un vin peut convenir au bœuf et être écarté pour une volaille. Sans score, le sommelier privilégie les accords écrits, puis le type de vin. Pour un dessert, en l’absence de score et d’accord écrit, il faut une sucrosité d’au moins 70 sur 100. La maturité et votre note affinent le classement, sans nouvel appel à l’IA.

Pour poser une question libre, choisissez dans **Réglages → Intelligence artificielle → Agent du sommelier** une entité de conversation Home Assistant capable de répondre en JSON, avec le contrôle de la maison désactivé. La tâche IA de lecture des étiquettes reste indépendante. Chaque compte doit avoir accès à l’agent pour l’interroger. Si votre assistant habituel pilote la maison, configurez un second agent chez le même fournisseur, avec le contrôle désactivé. Vous pourrez conserver votre assistant habituel pour la domotique.

1. Demandez par exemple « Quel rouge à moins de 20 € pour de l’agneau rôti ? ». Aucune catégorie n’est obligatoire. Le sommelier propose jusqu’à trois références. Touchez une réponse pour ouvrir la fiche.
2. Précisez le plat ou le budget. **Une autre idée** écarte les vins de la dernière réponse. Si la sélection est vide, élargissez le budget ou le choix de couleurs. **Nouvelle discussion** repart sans les contraintes précédentes. **Accords du jour** revient au choix du plat.
3. Si l’agent ne répond pas ou si la cave change pendant la demande, touchez **Réessayer**. Si les réponses restent illisibles, vérifiez que les consignes de votre agent autorisent les réponses JSON. Une discussion ne modifie jamais le stock.

Dans **Discussions récentes**, retrouvez vos **20 dernières discussions** avec la date et l’heure du dernier échange. Ouvrez la liste depuis l’icône de discussion [sur mobile](docs/captures/discussions-mobile.png) ou dans la colonne de gauche [sur ordinateur](docs/captures/discussions-ordinateur.png). Relire une discussion ne sollicite pas l’IA. Une nouvelle question la replace en tête. Les vins épuisés ou dont la fiche a changé sont écartés des anciennes suggestions.

Quand la question désigne un seul type de plat reconnu, Wine Manager écarte les scores inférieurs à 50 % pour ce plat et privilégie les meilleurs accords avant de sélectionner les 24 vins à soumettre à l’agent. Un score absent laisse le vin en lice. Si vous mentionnez plusieurs plats, l’agent reçoit les scores disponibles sans filtrage sur un seul plat.

Le filtre local reconnaît des formulations simples en français. Avec « moins de 20 € », il exclut les prix inconnus et les vins à 20 € ou plus. « Pas plus de 20 € » inclut aussi les vins à 20 €. Si vos fiches ne contiennent pas de prix, posez d’abord une question sans budget. Les demandes plus complexes et l’explication de l’accord dépendent du modèle choisi. Vérifiez la fiche avant d’ouvrir une bouteille.

## Données

À la demande de lecture, Wine Manager transmet à la tâche IA le cadrage affiché en JPEG sans métadonnées d’origine, les consignes et les champs attendus. Selon le fournisseur choisi, le traitement peut avoir lieu hors de votre réseau. La comparaison avec la cave reste locale. La lecture d’étiquette ne transmet ni le stock ni les fiches existantes. Vérifiez les informations proposées avant de les enregistrer.

Wine Manager utilise le cadrage uniquement pour la lecture. Il le fournit à la tâche IA en mémoire sous Linux, sans écrire de fichier dans le dossier média. La fiche de vérification affiche les champs lus. Une fois le vin enregistré, son étiquette est générée localement. Les règles de conservation du fournisseur IA restent applicables aux données qu’il reçoit.

Le stock et les mouvements datés sont enregistrés ensemble dans le stockage local de Home Assistant. Une modification concurrente impose de vérifier la cave avant de réessayer.

Le sommelier n’interroge l’agent qu’à l’envoi d’une question ou d’une relance. Il lui communique jusqu’à huit questions de la discussion, les derniers choix encore disponibles et une sélection de 24 références au maximum. Les données utiles incluent les caractéristiques du vin, dont son origine, son classement et son profil gustatif, le prix, les quantités, la note, les accords écrits, les scores par plat renseignés et les années de garde. Les dates d’achat, les notes de dégustation, les clayettes et le journal des mouvements restent en dehors de la requête.

Chaque compte Home Assistant retrouve ses discussions après un redémarrage ou sur un autre appareil. Wine Manager conserve le premier échange et les sept derniers de chaque discussion dans un fichier JSON privé par compte, séparé de la cave. Les exports et les sauvegardes automatiques de Wine Manager excluent ces fichiers. Une sauvegarde complète de Home Assistant peut les inclure.

Home Assistant et le fournisseur de l’agent peuvent conserver leurs propres traces. Avec un agent distant, les requêtes sortent du réseau local.

### Sauvegarde et récupération

Le [fichier JSON Wine Manager](#exporter-et-importer-la-cave) permet de transférer la cave vers une autre installation. Conservez aussi une sauvegarde de Home Assistant qui inclut la configuration pour pouvoir rétablir l’intégration si elle ne démarre plus. Pour une mise à jour, gardez l’entrée d’intégration existante. Supprimer puis ajouter Wine Manager crée une autre cave.

Au démarrage, Wine Manager compare les quantités de chaque vin sur chaque clayette avec le journal des mouvements. En cas d’incohérence, le chargement s’arrête en laissant le stockage intact.

Si un enregistrement ne peut pas être vérifié, les nouvelles écritures sont bloquées. Dans **Paramètres → Appareils et services → Wine Manager**, rechargez l’intégration. Vérifiez le dernier mouvement et le stock avant de répéter l’opération. Si le stockage est absent ou endommagé, restaurez une sauvegarde valide avant de recharger la cave.

Si le panneau ne s’ouvre plus, les [sauvegardes automatiques](#sauvegardes-automatiques) se trouvent dans `wine_manager/backups/<id_entrée>/AAAA-MM-JJ.json.gz` sous le dossier de configuration. Ces copies privées contiennent les identifiants internes de cette installation. Pour rétablir uniquement le stockage de cette même cave, arrêtez Home Assistant, gardez une copie du fichier actuel s’il existe, puis décompressez la sauvegarde choisie vers `.storage/wine_manager.<id_entrée>`. Redémarrez Home Assistant et vérifiez le stock et le journal.

## Navigation

Avec un compte administrateur, le menu de Home Assistant apparaît quand la barre latérale est masquée. Pour les autres comptes, Home Assistant gère la flèche de retour. Après un changement d’onglet, cette flèche ramène à l’onglet précédent.

Le violet prune identifie l’onglet actif, les actions et les sélections de Wine Manager. Il s’adapte au [thème clair](docs/captures/onde-cave-mobile.webp) et au [thème sombre](docs/captures/onde-cave-sombre.webp) de Home Assistant. La maturité, le type de vin et le sens des mouvements conservent leurs couleurs. Pour chaque type de vin, l’étiquette, la pastille, l’onde **Quand boire ?** et les jauges du **Profil gustatif** déclinent une même teinte.

Les quatre onglets de Home Assistant restent en bas sur téléphone et en haut sur ordinateur. Dans **Ma cave**, choisissez **Grille**, **Liste** ou **Clayettes**. Touchez une étiquette pour ouvrir la fiche du vin.

La croix en haut à gauche ferme la fiche ou le détail d’une statistique. Sur mobile, vous pouvez aussi faire glisser le volet vers le bas. Sur ordinateur, un trait apparaît au survol du bord gauche du volet. Faites-le glisser pour ajuster la largeur ou sélectionnez-le avec **Tab** et utilisez les flèches **←** et **→**. Un double-clic rétablit la largeur initiale.

Captures de Home Assistant avec une cave fictive · [Onglets sur mobile](docs/captures/onde-cave-mobile.webp) · [Fiche en Gravure sur mobile](docs/captures/onde-fiche-mobile.webp) · [Fiche en Monogramme sur ordinateur](docs/captures/volet-ordinateur.webp)

## Maquettes

Les maquettes ci-dessous illustrent les parcours envisagés avec une cave fictive de 32 bouteilles. Les [captures de l’intégration](#navigation) montrent la navigation actuelle. Dans ces maquettes, la lecture des étiquettes et les réponses du sommelier sont simulées.

### Ma cave

Ces maquettes historiques utilisent des photos. Toutes les vues de la cave affichent désormais des [étiquettes virtuelles](#étiquettes-virtuelles). Les boutons **−** et **+** ajustent le stock. La pastille sur l’étiquette indique les clayettes du vin et ouvre le plan de la cave.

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
| Noter une dégustation (captures réelles) | [À l’ouverture](docs/captures/degustation-mobile.png) | [À l’ouverture](docs/captures/degustation-ordinateur.png) |
| Suivre la cave | [Historique](docs/maquettes/mobile-historique.webp) · [Statistiques](docs/maquettes/mobile-statistiques.webp) | [Historique](docs/maquettes/ordinateur-historique.webp) · [Statistiques](docs/maquettes/ordinateur-statistiques.webp) |

### Sommelier

Choisir un plat ou poser une question libre. Chaque proposition indique le vin disponible, la raison de l’accord et la température de service. Depuis la suggestion, on peut ouvrir la fiche ou localiser la bouteille.

![Accord entre un agneau rôti et Les Terrasses 2022, avec le champ de question libre](docs/maquettes/ordinateur-sommelier.webp)

| Parcours | Mobile | Ordinateur |
| --- | --- | --- |
| Choisir un accord | [Suggestions](docs/maquettes/mobile-sommelier.webp) | [Suggestions](docs/maquettes/ordinateur-sommelier.webp) |
| Préciser le plat et le budget | [Discussion](docs/maquettes/mobile-discussion.webp) | [Discussion](docs/maquettes/ordinateur-discussion.webp) |

### De l’étiquette à la cave

L’appareil photo de l’en-tête et le bouton **Ajouter** donnent accès au scanner. Après le cadrage, vérifiez les informations, choisissez la quantité et la clayette, puis validez l’entrée en stock. La maquette de prise de vue est suivie de deux captures de Home Assistant avec une lecture simulée.

<p>
  <a href="docs/maquettes/scan-photo.webp"><img src="docs/maquettes/scan-photo.webp" width="31%" alt="Prise de vue de l’étiquette Les Roches 2021"></a>
  <a href="docs/captures/lecture-mobile.png"><img src="docs/captures/lecture-mobile.png" width="31%" alt="Fiche préremplie avec les sept mentions de l’étiquette"></a>
  <a href="docs/captures/apres-lecture-mobile.png"><img src="docs/captures/apres-lecture-mobile.png" width="31%" alt="Fiche des Roches avec une étiquette générée après ajout"></a>
</p>

Maquettes initiales du scanner · [Galerie](docs/maquettes/scan-galerie.webp) · [Suggestions de l’IA](docs/maquettes/scan-suggestions.webp) · [Vin déjà en cave](docs/maquettes/scan-doublon.webp) · [Millésime incertain](docs/maquettes/scan-millesime.webp)
