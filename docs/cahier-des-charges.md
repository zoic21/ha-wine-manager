# Wine Manager · Cahier des charges et jalons

Wine Manager doit permettre de retrouver une bouteille, de savoir sur quelle clayette elle se trouve et de mettre le stock à jour en quelques gestes depuis Home Assistant. La gestion de la cave reste utilisable sans appareil photo et sans IA.

**État initial** — Les [maquettes de référence](../README.md#maquettes) sont validées pour démarrer. Les données, la reconnaissance d’étiquettes et les réponses du sommelier y sont simulées. L’intégration reste à développer.

## Suivi

L’ordre ci-dessous est proposé pour construire d’abord une cave utilisable à la main. Le scanner réutilisera ensuite le même formulaire et les mêmes règles de stock. Cocher un jalon après avoir vérifié son scénario de recette.

- [x] J0 · Maquettes mobile et ordinateur, parcours d’ajout par photo
- [ ] J1 · Installation et panneau Home Assistant
- [ ] J2 · Cave, fiche du vin et mouvements de stock
- [ ] J3 · Ajout par photo et reconnaissance de l’étiquette
- [ ] J4 · Historique et statistiques
- [ ] J5 · Sommelier
- [ ] J6 · Validation avant diffusion

## J1 · Installation et panneau Home Assistant

- Installer l’intégration personnalisée `wine_manager` et la configurer depuis Home Assistant. Prévoir une installation manuelle et via un dépôt personnalisé HACS.
- Ouvrir le panneau depuis la barre latérale. Conserver un seul en-tête, une flèche de retour et les onglets **Ma cave**, **Sommelier**, **Historique** et **Statistiques**.
- Conserver les données de la cave localement. Prévoir des identifiants stables pour les références et les emplacements. Rendre facultatifs la capacité de la cave et les capteurs de température et d’humidité.

**Recette** — Partir d’une installation vierge sans IA ni capteur. Ouvrir la cave vide, accéder à l’ajout manuel puis revenir au panneau. Recharger l’intégration sans dupliquer le panneau ni ses écoutes.

## J2 · Cave, fiche du vin et mouvements de stock

- Afficher la cave en grille ou en liste, avec photo, cuvée, millésime, appellation, quantité, maturité et note lorsqu’elles sont connues. Rechercher, filtrer et trier. Retrouver les filtres au retour d’une fiche.
- Ouvrir la fiche en pleine page sur mobile et dans un volet à droite sur ordinateur. Afficher la répartition sur les clayettes, la garde estimée, le service, les accords et la dégustation personnelle.
- Ajouter manuellement une référence ou compléter le stock d’un vin existant. Distinguer une référence de ses emplacements. Un millésime ou un format différent constitue une référence distincte.
- Enregistrer les entrées, dégustations et cadeaux avec date, référence, quantité et emplacement. Si plusieurs clayettes contiennent ce vin, demander où retirer la bouteille. Permettre d’annuler le dernier mouvement proposé à l’écran.

**Recette** — Répartir six bouteilles de *Les Terrasses 2022* entre les clayettes 2 et 4, à raison de quatre et deux. En ouvrir une sur la clayette 2. Vérifier les trois restantes sur cette clayette, les cinq en cave et la sortie dans l’historique. Annuler puis redémarrer Home Assistant. Le total doit revenir à six et les statistiques doivent en tenir compte. Refuser toute sortie supérieure au stock de la clayette.

[Ma cave](maquettes/mobile-cave.webp) · [Fiche mobile](maquettes/mobile-fiche.webp) · [Volet sur ordinateur](maquettes/ordinateur-fiche.webp) · [Choix de la clayette](maquettes/mobile-clayette.webp)

## J3 · Ajout par photo et reconnaissance de l’étiquette

1. Depuis **Ma cave → Ajouter → Scanner une étiquette**, prendre une photo ou en choisir une dans la galerie. Permettre de reprendre la photo, de l’agrandir et de passer à la saisie manuelle.
2. Préremplir les champs lisibles dans une fiche modifiable. Rechercher la cuvée, le domaine, l’appellation, le millésime, la couleur, le cépage et le format. Laisser les informations absentes à compléter. Signaler les lectures incertaines à côté du champ concerné.
3. Comparer la fiche aux références existantes. Pour une correspondance fiable, proposer de compléter le stock et afficher le total avant et après ajout. En cas de doute, laisser l’utilisateur choisir ou corriger la fiche avant tout rapprochement.
4. Regrouper à part les suggestions de garde, température de service, carafage et accords. L’utilisateur choisit de les enregistrer. L’IA ne renseigne ni le prix d’achat ni les appréciations personnelles.
5. Proposer une bouteille par défaut, laisser choisir la quantité et la clayette, puis saisir éventuellement le prix unitaire. À la validation, enregistrer le mouvement et conserver l’étiquette recadrée comme illustration. Proposer de scanner le vin suivant.

| Cas de recette | Résultat attendu |
| --- | --- |
| [Les Roches 2021](maquettes/scan-fiche.webp) | Sept champs sont préremplis. Ajouter deux bouteilles sur la clayette 3 crée une fiche et une entrée de deux bouteilles. |
| [Les Terrasses 2022](maquettes/scan-doublon.webp) | Le stock passe de six à sept après validation. La note et la fiche existantes sont conservées. |
| [Sancerre 2023](maquettes/scan-millesime.webp) | L’année incertaine doit être confirmée ou corrigée. La correction vers 2024 crée une autre référence et préserve le stock de 2023. |
| Photo refusée, IA indisponible ou réponse incomplète | La saisie manuelle reste accessible. Aucun mouvement n’est créé sans validation. |
| Abandon, double appui ou nouvelle tentative après coupure | L’abandon laisse la cave intacte. Une seule entrée est comptée pour un ajout validé. |

[Prise de vue](maquettes/scan-photo.webp) · [Suggestions facultatives](maquettes/scan-suggestions.webp) · [Fiche après ajout](maquettes/scan-resultat.webp)

## J4 · Historique et statistiques

- Filtrer les mouvements par période et par sens. Ouvrir la fiche du vin depuis un mouvement. Conserver l’historique d’une référence épuisée.
- Afficher le nombre de bouteilles et de références, la valeur d’achat connue, le prix moyen et le remplissage si la capacité est renseignée. Exclure les prix inconnus du calcul du prix moyen et indiquer la couverture.
- Suivre le stock sur six ou douze mois. Sélectionner un mois pour voir ses entrées et sorties. Répartir les bouteilles par couleur ou type, région et millésime.
- Regrouper les vins par maturité et afficher les fins de garde estimées. Un appui sur une catégorie ouvre la cave filtrée. Laisser les dates inconnues à préciser.

**Recette** — Avec le jeu d’exemple, retrouver 32 bouteilles pour 8 références et 80 % de remplissage sur 40 places. Vérifier que les 40 entrées et 17 sorties expliquent le passage de 9 à 32 bouteilles. Le filtre **À ouvrir en priorité** doit retrouver les quatre bouteilles de *L’Estivale 2025*.

[Historique](maquettes/mobile-historique.webp) · [Statistiques mobiles](maquettes/mobile-statistiques.webp) · [Statistiques sur ordinateur](maquettes/ordinateur-statistiques.webp)

## J5 · Sommelier

- Poser une question libre à l’agent configuré dans Home Assistant, préciser la demande et reprendre une discussion récente. Les raccourcis complètent le champ de texte.
- Proposer des références réellement disponibles en tenant compte du plat, du budget, des préférences et de la maturité connue. Expliquer chaque accord, indiquer le stock et ouvrir directement la fiche.
- Si aucun vin ne convient, le dire clairement. Recontrôler le stock avant toute sortie. La conversation seule ne modifie jamais la cave.

**Recette** — Demander « Un rouge à moins de 20 € pour un gigot ? ». Vérifier le prix, la couleur et la disponibilité de chaque résultat. Épuiser une référence, répéter la demande et vérifier qu’elle n’est plus proposée.

[Sommelier mobile](maquettes/mobile-sommelier.webp) · [Discussions sur ordinateur](maquettes/ordinateur-sommelier.webp)

## J6 · Validation avant diffusion

- Rejouer les parcours précédents dans Home Assistant sur téléphone et ordinateur, en clair et en sombre. Vérifier le retour, le clavier, les marges, les champs longs et les fenêtres de dialogue.
- Tester la persistance, la restauration, les écritures concurrentes depuis deux appareils et les erreurs réseau. Vérifier les droits côté intégration et l’absence de données personnelles dans les journaux.
- Documenter l’installation, les fonctions facultatives, les données transmises aux agents IA et les limites constatées. Remplacer progressivement les maquettes par des captures de la version testée, en indiquant leur origine.

**Recette** — Sur une installation propre, ajouter une référence manuellement, la retrouver par photo, ouvrir une bouteille puis vérifier le stock et l’historique après redémarrage. Répéter la gestion manuelle avec les fonctions IA désactivées.

## Points à préciser avant leur mise en œuvre

- **Reprise de Wine Tracker** — examiner un export anonymisé, les champs disponibles et les photos avant de décider du périmètre de l’import.
- **IA** — vérifier séparément la prise en charge des images et de la conversation par les agents choisis dans Home Assistant.
- **Accès au foyer** — définir qui peut consulter la cave, modifier le stock et changer la configuration.
