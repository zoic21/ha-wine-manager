# Wine Manager changelog

See the [installation guide](README.md#installation) for current HACS instructions. Before upgrading an older cellar, check the notes on [file formats](#120) and [photo removal](#110).

## 1.5.0

- In Alert Manager 2.19.0-dev.15 or later, use **Consistency** to find and replace references to temperature and humidity sensors, the sommelier agent, and AI tasks. Wine Manager validates each replacement and keeps your stock and history intact.
- On mobile, switching between bottle counts and value or reconnecting to Home Assistant now preserves your scroll position more reliably.
- Wine labels follow the panel corners, and maturity indicators and cellar counters stay aligned when data is missing.

## 1.5.0-dev.1

Preview released January 1, 2027. Alert Manager 2.19.0-dev.15 or later can check and replace temperature and humidity sensors, the sommelier agent, and AI tasks. Wine Manager validates each replacement and reloads settings while preserving inventory and history. Improved mobile scroll retention after updates and reconnections. Label corners now follow the panel edge.

## 1.4.1

Adopted the MIT license and declared the HTTP dependency for panel views and assets. Releases require Hassfest, full HACS validation, and integration tests to pass. This update prepared the catalog submission and left cellar data and settings unchanged.

## 1.4.0

Plum highlights actions in light and dark themes. Labels, badges, drinking windows, and taste profiles share wine-specific colors. Select years and months on charts, sort list columns, and save page sizes per view. You can restock existing wines, edit tasting notes and older ratings, add remarks, edit YAML, and revisit your last 20 sommelier conversations.

## 1.4.0-dev.8

Matched taste gauges to each wine’s label and improved scroll retention in history and statistics.

## 1.4.0-dev.7

Introduced plum accents and interactive charts for drinking windows, monthly movements, and six- or twelve-month stock trends.

## 1.4.0-dev.6

Added grid page sizes, including automatic sizing and all wines.

## 1.4.0-dev.5

Returning from the shelf plan restores the page. Restock an existing record from the add flow and revisit the last 20 sommelier conversations per account.

## 1.4.0-dev.4

Edit or remove an older rating without opening another bottle.

## 1.4.0-dev.3

Edit an entire wine record in YAML from the editor menu.

## 1.4.0-dev.2

Added an optional remark to each wine record.

## 1.4.0-dev.1

Added a sticky, sortable list header with filtered totals. Updated the order of wine actions and made tasting comments editable.

## 1.3.0

Added a Wine Manager device with sensors for total, priority, ready, and hold counts across all shelves. They refresh after changes and at the start of each year. Added the integration icon.

## 1.2.1

Moved settings into the panel and retired producer source and technical sheet links.

## 1.2.0

Keep the existing integration entry. Installed cellars and local backups from 1.1.1 migrate automatically. Old imports become additions and gifts become withdrawals without tastings. **Transfer files must use JSON v2 with the current movement log.** Export a fresh copy after upgrading. The layout is included even for a single rack. Startup checks each shelf against the log and stops safely on discrepancies. Improved undo, restore validation, serving and decanting fields, collapsed sections, search, and AI date handling.

## 1.1.1

Improved settings reliability, nightly backup previews and restoration, maturity filtering, rack ordering, wine headers, and statistics.

## 1.1.1-dev.3

Preview and restore automatic backups in the panel. File import accepts JSON.

## 1.1.1-dev.2

Grouped display, sensors, AI, and cellar tools into four settings sections.

## 1.1.1-dev.1

Added maturity filtering, rack ordering, adaptive wine headers, and statistics improvements.

## 1.1.0

**Before upgrading from 1.0.0, export a ZIP in 1.0.0 if you want to keep your photos.** The first restart permanently deletes old cellar photos and thumbnails. Wine records, quantities, locations, and history are preserved.

Virtual labels replace saved photos. Scans use temporary images and transfers use JSON. Added multiple racks, shelf ordering, desktop drag and drop, filtered counts, list page sizes, tasting controls, and batch tools. Moves default to all available bottles on the source shelf.

## 1.1.0-dev.1

**Before upgrading from 1.0.0, export a ZIP in 1.0.0 if you want to keep your photos.** The first restart permanently deletes old cellar photos and thumbnails. Wine records, quantities, locations, and history are preserved.

Previewed virtual labels throughout the cellar, temporary photo recognition, and single-file JSON exports.

## 1.0.0

First stable release. Choose engraved or monogram labels. This version supported photo ZIP exports and automatic backups at 3 a.m.

## 0.5.0-dev.6

Aligned the mobile sidebar menu and back arrow with Home Assistant navigation.

## 0.5.0-dev.5

Updated responsive tabs, mobile sheets, and desktop detail panels.

## 0.5.0-dev.4

Added the incomplete-record filter and expanded food pairing scores to eight categories.

## 0.5.0-dev.3

Made the producer required and the cuvée optional. Added grape blends, custom bottle sizes, and AI-assisted wine details.

[Archived guide for 0.5.0-dev.3](https://github.com/zoic21/ha-wine-manager/blob/0.5.0-dev.3/README.md#compléter-une-fiche)

## 0.5.0-dev.2

Added four dish-specific pairing scores.

[Archived guide for 0.5.0-dev.2](https://github.com/zoic21/ha-wine-manager/blob/0.5.0-dev.2/README.md#utiliser-le-sommelier)

## 0.5.0-dev.1

Introduced local food pairings and optional sommelier chat.

[Archived guide for 0.5.0-dev.1](https://github.com/zoic21/ha-wine-manager/blob/0.5.0-dev.1/README.md#utiliser-le-sommelier)

## 0.4.0-dev.1

Added history and statistics with stock movements and cellar totals.

[Archived guide for 0.4.0-dev.1](https://github.com/zoic21/ha-wine-manager/blob/0.4.0-dev.1/README.md#historique-et-statistiques)

## 0.3.0-dev.1

Added label photography, editable review, and duplicate detection before adding stock.

[Archived guide for 0.3.0-dev.1](https://github.com/zoic21/ha-wine-manager/blob/0.3.0-dev.1/README.md#ajouter-un-vin-par-photo)

## 0.2.0-dev.2

Fixed duplicate stock actions on double taps and tightened capacity checks.

[Archived guide for 0.2.0-dev.2](https://github.com/zoic21/ha-wine-manager/blob/0.2.0-dev.2/README.md#installation)

## 0.2.0-dev.1

Added grid, list, and shelf views with administrator-only inventory changes.

[Archived guide for 0.2.0-dev.1](https://github.com/zoic21/ha-wine-manager/blob/0.2.0-dev.1/README.md#installation)

## 0.1.0-dev.1

First panel preview for Home Assistant 2026.12.3.

[Archived guide for 0.1.0-dev.1](https://github.com/zoic21/ha-wine-manager/blob/0.1.0-dev.1/README.md#installation)
