# Wine Manager

Manage your wine cellar from the Home Assistant sidebar. Find a bottle on the shelf, see which wines to open first, and keep your tasting notes in one place. Inventory, reports, and food pairings work without AI or sensors.

[Installation](#installation) · [Your first bottle](#your-first-bottle) · [On mobile](#on-mobile) · [Guides](#guides) · [Latest stable release](https://github.com/zoic21/ha-wine-manager/releases/latest)

![Wine Manager on desktop showing the cellar, bottle counts and the end of each drinking window](docs/captures/onde-cave-ordinateur.webp)

## Installation

You need Home Assistant **2026.12.3 or later** and an administrator account. The Wine Manager panel currently uses French. The guides describe its controls in English and show their location in the original interface.

1. Open **HACS**, search for **Wine Manager**, and download the latest stable release.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration**. Search for **Wine Manager** and confirm.
4. Open **Wine Manager** in the sidebar.

**Already installed?** Update through HACS and restart Home Assistant. Keep the existing integration entry. Removing it and adding it again creates a new cellar.

<details>
<summary>Can't find Wine Manager in HACS? See alternative installation methods.</summary>

- **Custom repository** — In HACS, open **Custom repositories** and add `https://github.com/zoic21/ha-wine-manager` as an **Integration**. Return to step 1.
- **Manual installation** — Download **Source code (zip)** from the [latest stable release](https://github.com/zoic21/ha-wine-manager/releases/latest). Copy `custom_components/wine_manager` into your Home Assistant configuration directory. Check that `/config/custom_components/wine_manager/manifest.json` exists, then continue from step 2.

</details>

## Your first bottle

1. In the cellar, tap **+**. If you have no shelves yet, Wine Manager creates the first one when you save.
2. Enter the **producer**. The cuvée and vintage are optional. Check the bottle size (75 cl by default) and enter a price per bottle if you know it.
3. Choose the quantity and shelf, then confirm. To restock the same wine, select its existing record.

Tap the location badge on a wine to find it. Opening a bottle from the shelf removes one bottle from that location. If you made a mistake, undo the withdrawal in the tasting dialog.

**Can't see the + button?** Only administrators can change stock or settings. Other users can browse the cellar, filter wines, and use the sommelier.

## On mobile

<p align="center">
  <a href="docs/captures/onde-cave-sombre.webp"><img src="docs/captures/onde-cave-sombre.webp" width="31%" alt="Cellar in dark mode"></a>
  <a href="docs/captures/onde-fiche-mobile.webp"><img src="docs/captures/onde-fiche-mobile.webp" width="31%" alt="Wine details and drinking window"></a>
  <a href="docs/captures/accords-mobile.webp"><img src="docs/captures/accords-mobile.webp" width="31%" alt="Sommelier recommendation for red meat"></a>
</p>

*Browse the cellar, check when to drink a wine, and find a pairing for dinner.*

## Guides

- [Managing your cellar](docs/cave.md) — Organize shelves, move bottles, and correct a rating.
- [Wine records and labels](docs/fiches.md) — Scan a label, complete missing details, or edit YAML.
- [Sommelier and privacy](docs/sommelier.md) — Choose a wine for a dish or connect a conversation agent.
- [History and statistics](docs/statistiques.md) — Track stock, value, and drinking windows.
- [Settings and navigation](docs/reglages.md) — Customize the display and connect sensors.
- [Backup and restore](docs/sauvegardes.md) — Move your cellar or recover an earlier copy.

![Stock trends, projected maturity and a breakdown of the bottles in the cellar](docs/captures/statistiques-onde-ordinateur.webp)

**Before importing or restoring**, export your current cellar from the settings gear under **Cellar tools**. Restoring replaces the entire inventory and its history.

[Changelog](CHANGELOG.md) · [Report an issue](https://github.com/zoic21/ha-wine-manager/issues) · [Contributing](AGENTS.md) · [Requirements](docs/cahier-des-charges.md) · [Original mockups](docs/maquettes.md)
