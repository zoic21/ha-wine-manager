# Sommelier et confidentialité

[← Wine Manager](../README.md#guides)

[Choisir un accord sans IA](#choisir-un-accord-sans-ia) · [Poser une question au sommelier](#poser-une-question-au-sommelier) · [Retrouver une discussion](#retrouver-une-discussion) · [Comprendre les suggestions](#comprendre-les-suggestions) · [Données](#données)

## Choisir un accord sans IA

Le **Sommelier** propose huit accords locaux, même sans IA. Vous pouvez choisir entre **Viande rouge**, **Viande blanche**, **Poisson**, **Fruits de mer**, **Végétarien**, **Apéro**, **Fromage** et **Dessert**. Les références épuisées ou encore à garder sont écartées. Touchez une clayette pour localiser la bouteille. Seul un administrateur peut enregistrer une sortie avec **Ouvrir**.

<p align="center">
  <a href="captures/accords-ordinateur.webp"><img src="captures/accords-ordinateur.webp" width="76%" alt="Vins conseillés pour une viande rouge"></a>
  <a href="captures/accords-mobile.webp"><img src="captures/accords-mobile.webp" width="20%" alt="Accord viande rouge sur téléphone"></a>
</p>

*Sélectionnez un plat pour voir les vins disponibles qui lui correspondent.*

La lecture d’une étiquette peut proposer huit scores indépendants dans la même requête. Cochez **Ajouter ces suggestions à la fiche** pour les conserver. Dans **Modifier le vin → Accords par plat**, vous pouvez aussi saisir les valeurs ou demander **Estimer avec l’IA**. Comme **Compléter avec l’IA**, cette commande conserve les scores déjà saisis, y compris 0 %. Pour réestimer un accord, effacez sa valeur au préalable. L’estimation utilise la même tâche que le complément de fiche et demande uniquement les scores manquants. Vérifiez le résultat puis enregistrez.

Le pourcentage affiché est une appréciation de l’accord. Sous 50 %, le vin est écarté uniquement pour ce plat. Par exemple, un vin peut convenir au bœuf et être écarté pour une volaille. Sans score, le sommelier privilégie les accords écrits, puis le type de vin. Pour un dessert, en l’absence de score et d’accord écrit, il faut une sucrosité d’au moins 70 sur 100. La maturité et votre note affinent le classement, sans nouvel appel à l’IA.

## Poser une question au sommelier

Pour poser une question libre, choisissez dans **Réglages → Intelligence artificielle → Agent du sommelier** une entité de conversation Home Assistant capable de répondre en JSON, avec le contrôle de la maison désactivé. La tâche IA de lecture des étiquettes reste indépendante. Chaque compte doit avoir accès à l’agent pour l’interroger. Si votre assistant habituel pilote la maison, configurez un second agent chez le même fournisseur, avec le contrôle désactivé. Vous pourrez conserver votre assistant habituel pour la domotique.

1. Demandez par exemple « Quel rouge à moins de 20 € pour de l’agneau rôti ? ». Aucune catégorie n’est obligatoire. Le sommelier propose jusqu’à trois références. Touchez une réponse pour ouvrir la fiche.
2. Précisez le plat ou le budget. **Une autre idée** écarte les vins de la dernière réponse. Si la sélection est vide, élargissez le budget ou le choix de couleurs. **Nouvelle discussion** repart sans les contraintes précédentes. **Accords du jour** revient au choix du plat.
3. Si l’agent ne répond pas ou si la cave change pendant la demande, touchez **Réessayer**. Si les réponses restent illisibles, vérifiez que les consignes de votre agent autorisent les réponses JSON. Une discussion ne modifie jamais le stock.

## Retrouver une discussion

Dans **Discussions récentes**, retrouvez vos **20 dernières discussions** avec la date et l’heure du dernier échange. Ouvrez la liste depuis l’icône de discussion sur mobile ou dans la colonne de gauche sur ordinateur. Relire une discussion ne sollicite pas l’IA. Une nouvelle question la replace en tête. Les vins épuisés ou dont la fiche a changé sont écartés des anciennes suggestions.

<p align="center">
  <a href="captures/discussions-ordinateur.png"><img src="captures/discussions-ordinateur.png" width="76%" alt="Conversation et suggestions du sommelier"></a>
  <a href="captures/discussions-mobile.png"><img src="captures/discussions-mobile.png" width="20%" alt="Liste des discussions"></a>
</p>

*Discussion sur ordinateur et historique sur téléphone. Réponses simulées.*

## Comprendre les suggestions

Quand la question désigne un seul type de plat reconnu, Wine Manager écarte les scores inférieurs à 50 % pour ce plat et privilégie les meilleurs accords avant de sélectionner les 24 vins à soumettre à l’agent. Un score absent laisse le vin en lice. Si vous mentionnez plusieurs plats, l’agent reçoit les scores disponibles sans filtrage sur un seul plat.

Le filtre local reconnaît des formulations simples en français. Avec « moins de 20 € », il exclut les prix inconnus et les vins à 20 € ou plus. « Pas plus de 20 € » inclut aussi les vins à 20 €. Si vos fiches ne contiennent pas de prix, posez d’abord une question sans budget. Les demandes plus complexes et l’explication de l’accord dépendent du modèle choisi. Vérifiez la fiche avant d’ouvrir une bouteille.

## Données

À la demande de lecture, Wine Manager transmet à la tâche IA le cadrage affiché en JPEG sans métadonnées d’origine, les consignes et les champs attendus. Selon le fournisseur choisi, le traitement peut avoir lieu hors de votre réseau. La comparaison avec la cave reste locale. La lecture d’étiquette ne transmet ni le stock ni les fiches existantes. Vérifiez les informations proposées avant de les enregistrer.

Wine Manager utilise le cadrage uniquement pour la lecture. Il le fournit à la tâche IA en mémoire sous Linux, sans écrire de fichier dans le dossier média. La fiche de vérification affiche les champs lus. Une fois le vin enregistré, son étiquette est générée localement. Les règles de conservation du fournisseur IA restent applicables aux données qu’il reçoit.

Le sommelier n’interroge l’agent qu’à l’envoi d’une question ou d’une relance. Il lui communique jusqu’à huit questions de la discussion, les derniers choix encore disponibles et une sélection de 24 références au maximum. Les données utiles incluent les caractéristiques du vin, dont son origine, son classement et son profil gustatif, le prix, les quantités, la note, les accords écrits, les scores par plat renseignés et les années de garde. Les dates d’achat, les notes de dégustation, les clayettes et le journal des mouvements restent en dehors de la requête.

Chaque compte Home Assistant retrouve ses discussions après un redémarrage ou sur un autre appareil. Wine Manager conserve le premier échange et les sept derniers de chaque discussion dans un fichier JSON privé par compte, séparé de la cave. Les exports et les sauvegardes automatiques de Wine Manager excluent ces fichiers. Une sauvegarde complète de Home Assistant peut les inclure.

Home Assistant et le fournisseur de l’agent peuvent conserver leurs propres traces. Avec un agent distant, les requêtes sortent du réseau local.
