# Sauvegarde et restauration

[← Wine Manager](../README.md#guides)

[Exporter la cave](#exporter-la-cave) · [Importer une cave](#importer-une-cave) · [Sauvegardes automatiques](#sauvegardes-automatiques) · [Récupérer une cave après une mise à jour](#récupérer-une-cave-après-une-mise-à-jour)

**Avant de remplacer une cave, exportez son état actuel.** Un import ou une restauration remplace les données au lieu de fusionner les bouteilles des deux caves.

Le stock et les mouvements datés sont enregistrés ensemble dans le stockage local de Home Assistant. Si quelqu’un modifie la cave pendant une opération, vérifiez le stock avant de réessayer.

## Exporter la cave

Ces commandes sont réservées aux administrateurs. Dans **Wine Manager → Réglages → Outils de la cave → Exporter la cave**, téléchargez le fichier JSON daté. Il contient à lui seul les données de la cave.

## Importer une cave

1. Ouvrez **Réglages → Outils de la cave → Importer la cave** et choisissez le fichier JSON téléchargé.
2. Vérifiez la date, le nombre de bouteilles, les références, les clayettes et les mouvements. Vous pouvez encore annuler sans modifier la cave.
3. Dans une cave vide, appuyez sur **Importer**. Pour une cave existante, exportez-la au préalable si vous souhaitez la conserver. Activez **Remplacer ma cave et son historique**, puis appuyez sur **Remplacer**. **Cette opération remplace toute la cave et ne peut pas être annulée.**

Vous retrouvez les fiches, y compris les vins épuisés, les prix, les notes, les profils gustatifs, les racks, l’ordre des clayettes, les quantités et l’historique. Les capteurs, la capacité globale et les réglages des agents IA restent ceux de la destination. Si la cave change pendant l’aperçu, sélectionnez à nouveau le fichier pour vérifier les données avant de confirmer.

**Seul le format JSON v2 avec le journal actuel est accepté.** Même une cave sans plan personnalisé est exportée avec un rack et ses clayettes dans l’ordre. Les fichiers v1, les archives ZIP et les anciens journaux d’import ou de cadeaux sont refusés avant toute écriture.

Conservez le fichier en lieu sûr. Il contient les données de dégustation. Les comptes Home Assistant et les conversations sont exclus. Aucun appel à l’IA n’est nécessaire.

Le fichier JSON Wine Manager est limité à 32 Mo. Un stock incohérent ou un dépassement de capacité bloque la restauration.

## Sauvegardes automatiques

Chaque nuit à **3 h, heure locale de Home Assistant**, si l’intégration fonctionne et qu’il reste au moins une bouteille, Wine Manager enregistre une copie locale du JSON compressée avec gzip. Il vérifie la nouvelle copie avant de supprimer la plus ancienne et conserve les **trois dernières sauvegardes réussies**.

**À zéro bouteille, aucune copie n’est créée ni supprimée**, même s’il reste des fiches, des clayettes ou des mouvements. Les copies précédentes restent disponibles sans limite de durée. La rotation reprend la prochaine nuit où la cave contient des bouteilles.

Pour revenir à une date antérieure, ouvrez **Réglages → Outils de la cave → Sauvegardes automatiques** avec un compte administrateur.

1. La copie la plus récente est sélectionnée. Touchez une autre date pour afficher son contenu. Consulter une copie ne modifie pas la cave.
2. Vérifiez la date, le nombre de bouteilles, les références, les clayettes et les mouvements. Si une copie est illisible, choisissez une autre date.
3. Si la cave contient déjà des données, activez **Remplacer ma cave et son historique**. Appuyez sur **Restaurer**. Changer de date annule la confirmation.

**La restauration remplace la cave entière et son historique.** Toute modification postérieure à la copie choisie sera perdue. Vous pouvez d’abord exporter la cave actuelle au format JSON.

Pour vous protéger aussi d’une panne du disque, gardez un export JSON ou une sauvegarde complète de Home Assistant sur un autre support.

<p align="center">
  <a href="captures/restauration-ordinateur.png"><img src="captures/restauration-ordinateur.png" width="76%" alt="Aperçu de la sauvegarde avant restauration"></a>
  <a href="captures/restauration-mobile.png"><img src="captures/restauration-mobile.png" width="20%" alt="Choix de la sauvegarde"></a>
</p>

*Vérifiez la date et les quantités avant de restaurer une copie.*

## Récupérer une cave après une mise à jour

La mise à jour reprend la cave installée et les sauvegardes automatiques depuis la version 1.1.1. Les anciens liens du domaine sont ignorés lors de la reprise ou de la restauration. Les anciens imports deviennent des entrées et les cadeaux restent des sorties sans dégustation. Les copies de fiches attachées aux anciens mouvements d’import sont retirées. Après la mise à jour, refaites un export pour disposer du format actuel.

Le [fichier JSON Wine Manager](#exporter-la-cave) permet de transférer la cave vers une autre installation. Conservez aussi une sauvegarde de Home Assistant qui inclut la configuration pour pouvoir rétablir l’intégration si elle ne démarre plus. Pour une mise à jour, gardez l’entrée d’intégration existante. Supprimer puis ajouter Wine Manager crée une autre cave.

Au démarrage, Wine Manager compare les quantités de chaque vin sur chaque clayette avec le journal des mouvements. En cas d’incohérence, le chargement s’arrête en laissant le stockage intact.

Si un enregistrement ne peut pas être vérifié, les nouvelles écritures sont bloquées. Dans **Paramètres → Appareils et services → Wine Manager**, rechargez l’intégration. Vérifiez le dernier mouvement et le stock avant de répéter l’opération. Si le stockage est absent ou endommagé, restaurez une sauvegarde valide avant de recharger la cave.

Si le panneau ne s’ouvre plus, les [sauvegardes automatiques](sauvegardes.md#sauvegardes-automatiques) se trouvent dans `wine_manager/backups/<id_entrée>/AAAA-MM-JJ.json.gz` sous le dossier de configuration. Ces copies privées contiennent les identifiants internes de cette installation. Pour rétablir uniquement le stockage de cette même cave, arrêtez Home Assistant, gardez une copie du fichier actuel s’il existe, puis décompressez la sauvegarde choisie vers `.storage/wine_manager.<id_entrée>`. Redémarrez Home Assistant et vérifiez le stock et le journal.
