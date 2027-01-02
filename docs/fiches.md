# Fiches et étiquettes

[← Wine Manager](../README.md#guides)

[Scanner une étiquette](#scanner-une-étiquette) · [Compléter une fiche](#compléter-une-fiche) · [Remarque et conseils de dégustation](#remarque-et-conseils-de-dégustation) · [Compléter avec l’IA](#compléter-avec-lia) · [Étiquettes virtuelles](#étiquettes-virtuelles) · [Activer la recherche web](#activer-la-recherche-web) · [Compléter tous les vins avec l’IA](#compléter-tous-les-vins-avec-lia) · [Corriger les domaines et les régions](#corriger-les-domaines-et-les-régions) · [Modifier un vin en YAML](#modifier-un-vin-en-yaml)

## Scanner une étiquette

Vous pouvez aussi [ajouter un vin à la main](cave.md#ajouter-des-bouteilles) sans configurer d’IA.

Dans **Wine Manager → Réglages → Intelligence artificielle → Lecture des étiquettes**, sélectionnez une entité [AI Task](https://www.home-assistant.io/integrations/ai_task/) de Home Assistant. Choisissez un modèle capable de lire des images et de fournir des données structurées. Enregistrez. Si la liste est vide, vérifiez que votre intégration IA fournit une entité de génération de données compatible avec les pièces jointes.

1. Touchez l’appareil photo dans l’en-tête ou **Ajouter → Scanner une étiquette**. Prenez une photo ou choisissez **Galerie**. Si la caméra est inaccessible, essayez la galerie ou **Saisie manuelle**.
2. Zoomez et déplacez l’image pour isoler l’étiquette. Sur ordinateur, les flèches déplacent le cadrage. Vérifiez le service indiqué puis appuyez sur **Lire l’étiquette**.
3. Vérifiez le domaine, les cépages et le format. Quand la contenance est illisible, la fiche propose **75 cl** et affiche aussi les autres formats du vin présents en cave. Vérifiez le format avant de compléter un stock. La tâche IA relève le pays, la région et le classement lorsqu’ils figurent sur l’étiquette. Vous pouvez aussi les renseigner vous-même. Confirmez ou corrigez chaque mention signalée. Pour conserver le profil gustatif ou les conseils de garde, de service et d’accords, ouvrez **Suggestions de l’IA** et activez leur ajout.
4. Si le vin est déjà présent, vérifiez le total après ajout ou choisissez **Corriger la lecture**. En cas de doute, comparez les fiches proposées avant de compléter un stock. Si la couleur est absente ou incertaine, vérifiez-la avant de choisir la référence. Une couleur, un millésime ou un format différent crée une référence distincte.
5. Choisissez la quantité et la clayette. Pour une nouvelle référence, vous pouvez indiquer le prix unitaire et ajouter une **Remarque**. Lors d’un réassort, le prix s’applique au mouvement. La fiche conserve son prix et sa remarque. Validez avec **Ajouter**. Vous pouvez ensuite annuler le mouvement ou scanner un autre vin.

Avant de scanner une bouteille, consultez les [données transmises au fournisseur IA](sommelier.md#données).

<p align="center">
  <a href="captures/lecture-mobile.png"><img src="captures/lecture-mobile.png" width="38%" alt="Informations lues sur une étiquette"></a>
  <a href="captures/apres-lecture-mobile.png"><img src="captures/apres-lecture-mobile.png" width="38%" alt="Fiche après lecture"></a>
</p>

*Lecture simulée d’une étiquette, puis fiche enregistrée dans la cave.*

## Compléter une fiche

Dans **Ma cave**, ouvrez **Filtrer et trier** en grille ou en liste, activez **À compléter** puis touchez **Appliquer**. Le filtre affiche les vins en stock auxquels il manque le domaine, le pays, la région, les cépages ou les accords. Un accord écrit ou un seul score, même à 0 %, suffit pour les accords. Les champs manquants apparaissent sur la carte et dans la fiche. Une fois la fiche complétée et enregistrée, elle disparaît des résultats filtrés.

<p align="center">
  <a href="captures/a-completer-ordinateur.webp"><img src="captures/a-completer-ordinateur.webp" width="76%" alt="Vins dont la fiche est à compléter"></a>
  <a href="captures/filtre-mobile.webp"><img src="captures/filtre-mobile.webp" width="20%" alt="Filtre À compléter"></a>
</p>

*Le filtre À compléter permet de retrouver les fiches incomplètes.*

- Vérifiez le **format**. Vous pouvez choisir une contenance dans la liste ou saisir une autre valeur en centilitres, par exemple `72,5`. Les formats enregistrés sont proposés lors des prochains ajouts.
- Dans **Cépages**, touchez **Ajouter** pour chercher un cépage puis recommencez pour chaque variété de l’assemblage. La croix retire uniquement le cépage choisi. Vous pouvez ajouter une variété absente de la liste.
- Choisissez le **pays** dans la liste de Home Assistant. La **région** et l’**appellation** proposent des valeurs pour ce pays. Vous pouvez saisir une autre valeur puis sélectionner **Ajouter un élément personnalisé**. Les suggestions locales réutilisent aussi les domaines, cuvées, classements, cépages et accords déjà enregistrés.
- Le domaine et la cuvée s’affichent en entier. Si la cuvée semble répétée à la fin du domaine, **Corriger** retire la répétition du champ Domaine. Vérifiez le résultat avant d’enregistrer.

## Remarque et conseils de dégustation

- Dans **Remarque**, indiquez par exemple où vous avez découvert le vin ou qui vous l’a offert. Ce texte facultatif apparaît sous le stock de la fiche, indépendamment des dégustations. Pour le retirer, videz le champ puis enregistrez. Tous les utilisateurs de la cave peuvent le lire. Wine Manager le conserve dans les sauvegardes et ne le transmet pas à l’IA.
- Les années de garde et les accords écrits sont directement accessibles. Les scores se règlent dans **Accords par plat (%)**. Les anciennes dates d’achat restent consultables sur la fiche.
- Dans **Service et carafage**, saisissez librement la température de service, puis les conseils de carafage dans le champ suivant. Le texte peut occuper plusieurs lignes. Chaque vin garde ses propres indications sans suggestion automatique à la saisie.

<p align="center">
  <a href="captures/remarque-mobile.png"><img src="captures/remarque-mobile.png" width="31%" alt="Remarque sur la fiche du vin"></a>
  <a href="captures/service-mobile.png"><img src="captures/service-mobile.png" width="31%" alt="Service et carafage"></a>
  <a href="captures/fiche-profil-mobile.png"><img src="captures/fiche-profil-mobile.png" width="31%" alt="Profil et dégustations"></a>
</p>

*Remarque, conseils de service et profil du vin.*

## Compléter avec l’IA

- Dans **Ajouter un vin** ou **Modifier le vin**, indiquez le domaine et les caractéristiques que vous connaissez. **Compléter avec l’IA** propose uniquement les informations manquantes, y compris sur une fiche importée. Ouvrez **À vérifier** pour voir les rubriques complétées. Le bouton **Retirer** annule les suggestions et conserve vos corrections manuelles.
- Le **profil gustatif** est une estimation de l’IA. Il décrit les arômes et indique la puissance, les tanins, l’acidité et la sucrosité sur 100. Consultez-le sur la fiche du vin ou dans **À vérifier** quand il vient d’être proposé. Vous pouvez [noter votre dégustation](cave.md#noter-un-vin-à-louverture) à l’ouverture de la bouteille.

<p align="center">
  <a href="captures/edition-ordinateur.png"><img src="captures/edition-ordinateur.png" width="76%" alt="Édition de la fiche sur ordinateur"></a>
  <a href="captures/edition-mobile.png"><img src="captures/edition-mobile.png" width="20%" alt="Édition des caractéristiques du vin"></a>
</p>

*Modification d’une fiche sur ordinateur et sur téléphone.*

## Étiquettes virtuelles

Dans **Wine Manager → Réglages → Affichage → Style des étiquettes**, choisissez **Gravure** (papier ivoire et dessin du domaine, par défaut) ou **Monogramme** (initiale dorée sur fond coloré), puis touchez **Enregistrer**. Ce choix s’applique à toute la cave et à tous les utilisateurs.

La grille, la liste, les fiches et le sommelier utilisent les mêmes étiquettes. Le nom du domaine détermine laquelle des huit gravures s’affiche pour toutes ses cuvées et tous ses millésimes. Plusieurs domaines peuvent partager le même dessin. Le monogramme ignore les articles en début de nom. Le rendu est local, sans IA ni création de fichier par vin.

Sous l’étiquette, faites défiler la fiche pour retrouver les cépages, le profil gustatif, les conseils de service et vos dégustations. Si la cave comporte au moins deux clayettes, **Déplacer** apparaît à côté d’**Ouvrir une bouteille**.

Dans **Quand boire ?**, la partie colorée de l’onde représente la période de dégustation indiquée sur la fiche. Le trait vertical repère l’année en cours dans Home Assistant. Si une seule date est connue, la fiche affiche uniquement cette indication.

<p align="center">
  <a href="captures/onde-fiche-ordinateur.webp"><img src="captures/onde-fiche-ordinateur.webp" width="76%" alt="Fiche du vin ouverte à côté de la cave"></a>
  <a href="captures/onde-fiche-mobile.webp"><img src="captures/onde-fiche-mobile.webp" width="20%" alt="Fiche du vin et période de dégustation"></a>
</p>

*La période de dégustation et les emplacements figurent sur la fiche du vin.*

Ces captures de Home Assistant montrent les styles Gravure et Monogramme sur la même cave fictive, puis le réglage associé.

<p>
  <a href="captures/gravure-mobile.png"><img src="captures/gravure-mobile.png" width="31%" alt="Gravure dans la grille mobile"></a>
  <a href="captures/monogramme-mobile.png"><img src="captures/monogramme-mobile.png" width="31%" alt="Monogramme dans la même grille"></a>
  <a href="captures/etiquettes-reglages.png"><img src="captures/etiquettes-reglages.png" width="31%" alt="Sélecteur du style dans les réglages de Wine Manager"></a>
</p>

## Activer la recherche web

Pour les fiches et les accords, Wine Manager utilise la tâche des étiquettes par défaut. Vous pouvez choisir une tâche distincte dans **Réglages → Intelligence artificielle**. Si vous y activez la recherche web, l’IA privilégie les informations du domaine pour la cuvée et le millésime choisis. Le fournisseur peut facturer les recherches. Vérifiez les propositions avant d’enregistrer.

La demande de complément utilise la description du vin, les conseils, les accords et le profil déjà disponibles. Elle exclut la date d’achat, le prix, les quantités, les emplacements, la note et les commentaires personnels. Le millésime et le format se renseignent à la main ou par lecture de l’étiquette.

## Compléter tous les vins avec l’IA

Dans **Réglages → Outils de la cave → Compléter les fiches**, choisissez les champs à revoir. Les cases sont décochées à chaque nouvelle série. Vérifiez le nombre de fiches concernées avant d’appuyer sur **Lancer**. Cette commande réservée aux administrateurs inclut les vins sans stock, quels que soient les filtres actifs. Elle envoie au maximum une demande par référence à la tâche IA des fiches. Les demandes et les recherches web peuvent être facturées.

Pour la lecture d’une étiquette et le complément des fiches, Wine Manager écarte les dates proposées sans millésime ou antérieures à celui-ci. Si vous corrigez le millésime lu sur une étiquette, la période proposée pour l’année initiale disparaît.

Pour revoir uniquement les dates, cochez **Période de dégustation (début et fin)**. Wine Manager écarte les vins sans millésime et ne transmet pas les anciennes dates à l’IA. Il demande en priorité les indications du domaine pour le millésime concerné. Si la réponse est incomplète, si les années sont inversées ou si la période commence avant le millésime, les deux dates existantes sont conservées.

Vous pouvez aussi recalculer la température de service, le carafage, les cépages, les accords (texte et scores) et le profil gustatif (arômes compris). Chaque choix couvre les valeurs déjà saisies et celles qui manquent dans cette rubrique.

- **Avec au moins un champ à recalculer**, comparez les anciennes valeurs et les propositions. **Tout appliquer** enregistre les changements de toutes les pages en une fois. **Abandonner** les supprime. Si vous cochez **Compléter aussi les champs vides**, les autres informations manquantes passent par le même aperçu.
- **Avec seulement la case des champs vides**, les compléments sont enregistrés automatiquement toutes les dix fiches et à la fin. Toutes les valeurs renseignées sont conservées.

Vous pouvez fermer le panneau et revenir au même endroit. **Arrêter** laisse finir la demande en cours. Les réponses déjà obtenues suivent le mode choisi. Une erreur de l’IA sur un vin ne bloque pas les suivants. Wine Manager ignore les fiches modifiées entre-temps et les doublons. Le stock reste intact. Un redémarrage de Home Assistant ou un rechargement de l’intégration interrompt le traitement et efface les propositions en attente. Les lots enregistrés sont conservés.

<p align="center">
  <a href="captures/completion-ordinateur.webp"><img src="captures/completion-ordinateur.webp" width="76%" alt="Vérification des modifications proposées"></a>
  <a href="captures/completion-mobile.webp"><img src="captures/completion-mobile.webp" width="20%" alt="Champs à compléter"></a>
</p>

*Exemple de sélection de champs et de vérification des propositions de l’IA. Réponses simulées.*

## Corriger les domaines et les régions

Dans **Réglages → Outils de la cave → Corriger les fiches**, les administrateurs peuvent vérifier toute la cave en une fois, y compris les vins sans stock et les fiches masquées par un filtre. L’aperçu local est gratuit et fonctionne sans IA. Toutes les corrections proposées sont cochées. Décochez celles à écarter, puis appuyez sur **Appliquer** pour enregistrer la sélection de toutes les pages.

- **Domaine et cuvée** — « Domaine Desbois – Cuvée Les Roses » devient « Domaine Desbois » dans Domaine et « Les Roses » dans Cuvée. Si la cuvée est déjà renseignée, Wine Manager conserve sa graphie et peut retirer sa répétition du domaine.
- **Région et pays** — « Bordeaux, France » devient « Bordeaux » dans Région. Wine Manager ajoute la France dans Pays si ce champ est vide. En cas de pays contradictoire, la région reste intacte.

Pour les noms sans séparation claire, **Analyser avec l’IA** demande à la tâche des fiches de repérer le domaine dans le texte existant. Cette étape facultative peut être facturée. Seuls les noms concernés sont envoyés, par groupes de 20 noms distincts au maximum. Vérifiez les lignes **Suggestion de l’IA** avant d’appliquer les corrections.

Les propositions qui créeraient un doublon sont écartées. Si la cave a changé depuis l’aperçu, rouvrez la fenêtre. Aucune correction ne modifie les quantités, les emplacements ou les dégustations.

<p align="center">
  <a href="captures/corrections-ordinateur.webp"><img src="captures/corrections-ordinateur.webp" width="76%" alt="Corrections des domaines et régions"></a>
  <a href="captures/corrections-mobile.webp"><img src="captures/corrections-mobile.webp" width="20%" alt="Sélection des corrections"></a>
</p>

*Vérifiez les corrections proposées avant de les appliquer. Réponses simulées.*

## Modifier un vin en YAML

Dans **Modifier le vin** ou **Ajouter un vin**, ouvrez le **menu ⋮** en haut à droite puis choisissez **Modifier en YAML**. L’éditeur de Home Assistant reprend vos saisies. Vous pouvez enregistrer directement ou choisir **⋮ → Modifier visuellement** pour vérifier le résultat avant de valider.

<p align="center">
  <a href="captures/edition-yaml-ordinateur.png"><img src="captures/edition-yaml-ordinateur.png" width="76%" alt="Fiche dans l’éditeur YAML"></a>
  <a href="captures/menu-yaml-mobile.png"><img src="captures/menu-yaml-mobile.png" width="20%" alt="Menu de modification en YAML"></a>
</p>

*Le menu ⋮ permet de basculer entre le formulaire et le YAML.*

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
