# Wine Manager · Règles de contribution

Ces règles s’appliquent à tout le dépôt. Wine Manager est une intégration Home Assistant avec un panneau utilisable sur téléphone et ordinateur. Lire le [jalon concerné](docs/cahier-des-charges.md) et ses [maquettes](README.md#maquettes) avant de modifier un parcours.

## Garder le code simple

- Résoudre le besoin demandé avec le moins de code spécifique possible. Préférer des fonctions courtes, des noms explicites et un chemin de traitement facile à suivre.
- Chercher d’abord ce qui existe dans Home Assistant et dans le dépôt. Réutiliser la logique commune. Éviter les dépendances, couches d’abstraction et options créées pour un usage hypothétique.
- Limiter chaque changement au sujet traité. Séparer les refontes sans rapport, les changements de version et les publications de release.

## Privilégier les composants natifs de Home Assistant

- Utiliser en priorité les composants disponibles dans le contexte du panneau pour les boutons, champs, sélecteurs d’entités, dates, dialogues, menus, icônes et notifications. Vérifier leur fonctionnement dans Home Assistant.
- Réutiliser la navigation, le retour arrière, les thèmes, les traductions et les conventions d’accessibilité de Home Assistant. Conserver un seul en-tête sur mobile.
- Réserver le code sur mesure aux besoins que les composants natifs ne couvrent pas. Expliquer brièvement tout écart significatif dans le compte rendu du changement. Éviter de copier un composant ou de manipuler son DOM interne.
- Les maquettes fixent la hiérarchie, les actions et les informations attendues. Adapter les détails visuels aux composants natifs. Garder les marges et alignements cohérents, les libellés courts et les actions accessibles au toucher.
- Côté Python, privilégier les mécanismes Home Assistant pour la configuration, le stockage, les événements et les échanges avec le panneau. Libérer les ressources au déchargement. Garder les opérations lentes hors de la boucle événementielle.

## Protéger la cave

- Centraliser les règles de stock côté intégration. Valider les droits, les quantités et l’emplacement à chaque écriture. Une action validée met à jour le stock et son historique ensemble. Éviter tout double comptage après un double appui ou une reconnexion.
- Distinguer les millésimes et les formats. Cumuler les quantités d’une même référence sur plusieurs clayettes. Préserver les données existantes lors d’une évolution du stockage.
- Garder la gestion manuelle disponible sans IA. La photo prépare une fiche modifiable. Seule la validation de l’utilisateur déclenche l’ajout. Séparer les mentions lues, les données déjà connues et les suggestions de l’IA.
- Limiter les données transmises au service choisi à ce qui est utile à la demande. Ne jamais journaliser de photo, de secret ou de conversation complète. Utiliser des données fictives pour les captures et les tests.

## Vérifier avant de livrer

- Tester le comportement modifié et ses cas d’échec. Pour une correction, ajouter un test de non-régression ciblé lorsque c’est possible. Ne pas assouplir un test pour contourner une erreur.
- Pour toute évolution visuelle, vérifier le parcours sur mobile et ordinateur, en clair et en sombre. Contrôler notamment le clavier, les textes longs, le défilement, le retour, la fermeture des fenêtres et l’absence de débordement horizontal.
- Mettre à jour le jalon et les références visuelles si le comportement attendu évolue. Distinguer les maquettes des captures de l’intégration réelle.
- Indiquer les vérifications effectuées et les points non testés. Ne déclarer un jalon terminé qu’après validation de ses critères.
