# Wine Manager

Gérez votre cave depuis Home Assistant. Retrouvez une bouteille sur sa clayette, voyez quels vins boire en priorité et gardez une trace de vos dégustations. Le stock, les statistiques et les accords par type de plat fonctionnent sans IA ni sonde.

[Installation](#installation) · [Première bouteille](#ma-première-bouteille) · [Guides](#guides) · [Dernière version stable](https://github.com/zoic21/ha-wine-manager/releases/latest)

![Vue Ma cave avec les bouteilles en stock et les années de fin de garde](docs/captures/onde-cave-ordinateur.webp)

## Installation

**Home Assistant 2026.12.3 ou ultérieur** et un compte administrateur sont nécessaires pour l’installation.

1. Ouvrez **HACS**, recherchez **Wine Manager** et téléchargez la dernière version stable.
2. Redémarrez Home Assistant.
3. Dans **Paramètres → Appareils et services → Ajouter une intégration**, recherchez **Wine Manager** et validez.
4. Ouvrez **Wine Manager** dans la barre latérale.

**Déjà installé ?** Faites la mise à jour dans HACS et redémarrez Home Assistant. Conservez l’intégration existante pour retrouver votre cave.

<details>
<summary>Wine Manager est introuvable dans HACS ou vous préférez une installation manuelle ?</summary>

- **Dépôt personnalisé** — dans HACS, ouvrez **Dépôts personnalisés**, ajoutez `https://github.com/zoic21/ha-wine-manager` comme **Intégration**, puis reprenez à l’étape 1.
- **Installation manuelle** — téléchargez l’archive **Source code (zip)** de la [dernière version stable](https://github.com/zoic21/ha-wine-manager/releases/latest). Extrayez le dossier `custom_components/wine_manager` dans le répertoire de configuration de Home Assistant. Vérifiez la présence de `/config/custom_components/wine_manager/manifest.json`, puis reprenez à l’étape 2.

</details>

## Ma première bouteille

1. Dans **Ma cave**, touchez **+**. La première saisie crée la clayette 1 si vous n’en avez pas encore.
2. Saisissez le **domaine**. La cuvée et le millésime sont facultatifs. Vérifiez le format (75 cl par défaut) et le prix par bouteille si vous le renseignez.
3. Choisissez la quantité et la clayette, puis validez. Pour ajouter d’autres bouteilles du même vin, sélectionnez sa fiche existante.

Pour retrouver le vin, touchez la pastille de sa tuile. **Ouvrir ici** retire une bouteille de la clayette choisie. En cas d’erreur, touchez **Annuler la sortie** dans la fenêtre de dégustation.

**Vous ne voyez pas le bouton + ?** Seuls les administrateurs peuvent modifier le stock et les réglages. Les autres comptes peuvent consulter la cave, filtrer les vins et utiliser le sommelier.

## Guides

| Je veux… | Guide |
| --- | --- |
| Organiser les clayettes, déplacer des bouteilles ou corriger une note | [Gérer la cave](docs/cave.md) |
| Compléter une fiche, scanner une étiquette ou modifier le YAML | [Fiches et étiquettes](docs/fiches.md) |
| Choisir un vin pour un plat ou configurer un agent de conversation | [Sommelier et confidentialité](docs/sommelier.md) |
| Comprendre les compteurs, la valeur et les dates de garde | [Historique et statistiques](docs/statistiques.md) |
| Régler l’affichage ou connecter des sondes | [Réglages et navigation](docs/reglages.md) |
| Changer d’installation ou retrouver une ancienne copie | [Sauvegarde et restauration](docs/sauvegardes.md) |

**Avant un import ou une restauration**, exportez la cave actuelle dans **Réglages → Outils de la cave → Exporter la cave**. La restauration remplace tout le stock et son historique.

[Versions](CHANGELOG.md) · [Signaler un problème](https://github.com/zoic21/ha-wine-manager/issues) · [Contribution](AGENTS.md) · [Cahier des charges](docs/cahier-des-charges.md) · [Maquettes initiales](docs/maquettes.md)
