# Backup and restore

[← Wine Manager](../README.md#guides)

[Export your cellar](#export-your-cellar) · [Import a cellar](#import-a-cellar) · [Automatic backups](#automatic-backups) · [Recovery after an update](#recovery-after-an-update)

**Export your current cellar before importing or restoring.** Both operations replace the entire cellar and its history. You cannot undo the replacement. Only administrators can use these tools.

## Export your cellar

Open the gear in **Wine Manager → Cellar tools → Export cellar**. Download the dated JSON file and keep a copy outside Home Assistant in case the disk fails.

The file includes all wine records, even those out of stock, along with prices, notes, taste profiles, racks, shelf order, quantities, and movements. Keep it private. It contains tasting data. Home Assistant accounts and conversations are excluded. No AI service is involved.

## Import a cellar

1. On the destination system, go to **Settings → Cellar tools → Import cellar** and choose the JSON file.
2. Check the date and counts for bottles, wines, shelves, and movements. You can still cancel safely.
3. For an empty cellar, tap **Import**. For an existing cellar, confirm **Replace my cellar and its history**, then tap **Replace**.

The destination keeps its own sensors, overall capacity, and AI settings. If someone changes the cellar during the preview, select the file again and review the new totals.

Only **Wine Manager JSON v2** files with the current movement log are accepted, up to **32 MiB**. Even the default layout includes a rack and ordered shelves. Version 1 files, ZIP archives, legacy import or gift movements, inconsistent stock, and capacity violations are rejected before anything is written.

## Automatic backups

At **3 a.m. Home Assistant local time**, the running integration saves a local gzip-compressed JSON copy if the cellar has at least one bottle. It verifies the copy before rotating the **last three successful backups**.

At zero bottles, Wine Manager skips both backup and deletion, even if records or movements remain. Existing copies stay available until the cellar has stock again.

1. Open **Settings → Cellar tools → Automatic backups**. The latest copy is selected. Tap another date to preview it safely.
2. Check the date, bottles, wines, shelves, and movements. If a copy is unreadable, try another date.
3. If the cellar has data, confirm **Replace my cellar and its history**. Changing dates resets this confirmation. Tap **Restore** only if you are ready to lose changes made since the selected backup.

<p align="center">
  <a href="captures/restauration-ordinateur.png"><img src="captures/restauration-ordinateur.png" width="76%" alt="Desktop restore preview with inventory totals"></a>
  <a href="captures/restauration-mobile.png"><img src="captures/restauration-mobile.png" width="20%" alt="Available backup dates on a phone"></a>
</p>

## Recovery after an update

Keep the existing integration entry when updating. Removing it and adding it again creates a new cellar. Keep a full Home Assistant backup that includes configuration as well as a [portable JSON export](#export-your-cellar).

Wine Manager can upgrade installed data and automatic backups from 1.1.1 onward. It ignores old producer links, converts imports to stock entries, removes old record snapshots attached to imports, and treats gifts as withdrawals without tastings. Export again after updating to get the current format.

At startup, Wine Manager compares the stock of each wine on each shelf with its movement log. A mismatch stops loading and leaves storage intact. If a save cannot be verified, further writes are blocked. Reload the integration under **Settings → Devices & services → Wine Manager**. Check the latest movement and stock before retrying. Restore a valid backup first if storage is missing or damaged.

### If the panel will not open

Local backups under the Home Assistant configuration directory use internal IDs specific to that cellar. Use the export feature for transfers to another installation.

1. Locate `wine_manager/backups/<entry_id>/YYYY-MM-DD.json.gz` for the affected entry.
2. Stop Home Assistant and copy the existing `.storage/wine_manager.<entry_id>` file somewhere safe if it exists.
3. Decompress the selected backup to `.storage/wine_manager.<entry_id>` for that same cellar.
4. Restart Home Assistant and verify stock and history.
