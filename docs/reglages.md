# Settings and navigation

[← Wine Manager](../README.md#guides)

[Settings](#settings) · [Display and sorting](#display-and-sorting) · [Navigation](#navigation) · [Entity checks with Alert Manager](#entity-checks-with-alert-manager)

## Settings

As an administrator, open **Wine Manager** from the Home Assistant sidebar and tap the gear. Each collapsed section summarizes your choices. You can edit several sections before tapping **Save**.

- **Display** sets the household’s starting view (grid, list, or shelves) and lets you compare the two [label styles](fiches.md#virtual-labels). Switching views in the cellar is temporary.
- **Cellar and sensors** sets the bottle capacity and connects temperature and humidity sensors. You can hide readings without removing the sensors. Tap a reading to open its Home Assistant details.
- **Artificial intelligence** configures the [sommelier](sommelier.md), label scanning, and an optional separate task for wine records and pairings.
- **Cellar tools** lets you [update several wines](fiches.md#update-several-wines), review [nightly backups](sauvegardes.md#automatic-backups), or transfer your cellar via JSON. Save pending changes before starting a batch or restoring a backup.

<p align="center">
  <a href="captures/etiquettes-reglages.png"><img src="captures/etiquettes-reglages.png" width="31%" alt="Label style previews"></a>
  <a href="captures/cave-capteurs-mobile.png"><img src="captures/cave-capteurs-mobile.png" width="31%" alt="Cellar capacity and sensors"></a>
  <a href="captures/sauvegarde-mobile.png"><img src="captures/sauvegarde-mobile.png" width="31%" alt="Backup and transfer tools"></a>
</p>

## Display and sorting

In the mobile grid, look for **Per page** below the wines. In list view or on a large screen, look beside the view selector.

| View | Page sizes | Auto |
| --- | --- | --- |
| Grid | 4, 8, 12, 24, 48, 96, or all | Two rows of 2, 3, or 4 wines depending on width |
| List | 5, 10, 20, 50, 100, or all | 5 wines on small screens and 10 on large screens |

The browser remembers each user’s choice separately for grid and list, including for read-only users. Returning from the shelf plan restores your page. A new search starts on page one.

The list header stays visible as you scroll. Counts include all matching pages. Tap the wine count to sort by name or the bottle count to sort by quantity. Tap again to reverse the order.

On desktop, you can also tap the **Vintage**, **Shelf**, **Maturity**, or **Rating** heading. On phones, the vintage appears beside the producer. Use **Filter and sort** for these options.

<p align="center">
  <a href="captures/liste-ordinateur.png"><img src="captures/liste-ordinateur.png" width="76%" alt="Desktop list with sortable columns"></a>
  <a href="captures/liste-mobile.png"><img src="captures/liste-mobile.png" width="20%" alt="Page size choices on a phone"></a>
</p>

## Navigation

The four tabs appear at the bottom on phones and at the top on desktop. In the cellar, switch between grid, list, and shelves. Tap a label to open its wine record.

Administrators see the Home Assistant menu when the sidebar is hidden. For other users, Home Assistant handles the back arrow. After switching tabs, use it to return to the previous tab.

Plum highlights the active tab, actions, and selections in light and dark themes. Maturity and stock movements have their own colors. Each wine type has a consistent hue across its label, badge, drinking window, and taste profile.

Use the **×** at the top left to close a wine record or statistics panel. On a phone, you can also swipe down. On desktop, hover over the left edge and drag the handle to resize the panel. You can also focus the handle with **Tab** and use **←** or **→**. Double-click to reset the width.

<p align="center">
  <a href="captures/onde-cave-mobile.webp"><img src="captures/onde-cave-mobile.webp" width="31%" alt="Cellar in light mode"></a>
  <a href="captures/onde-cave-sombre.webp"><img src="captures/onde-cave-sombre.webp" width="31%" alt="Cellar in dark mode"></a>
  <a href="captures/onde-fiche-mobile.webp"><img src="captures/onde-fiche-mobile.webp" width="31%" alt="Wine details and drinking window"></a>
</p>

## Entity checks with Alert Manager

If you use **Alert Manager 2.19.0-dev.15 or later**, open **Consistency** to find references to temperature and humidity sensors, the sommelier’s conversation agent, and AI tasks. Choose a replacement and confirm which uses to update. Wine Manager checks the target and reloads its settings. Your wine records, stock, and history stay intact.
