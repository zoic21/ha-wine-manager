# Stock, history, and statistics

[← Wine Manager](../README.md#guides)

[Which bottles to open first](#which-bottles-to-open-first) · [Home Assistant sensors](#home-assistant-sensors) · [Find a movement](#find-a-movement) · [Read the charts](#read-the-charts) · [Value and capacity](#value-and-capacity)

## Which bottles to open first

The drinking window determines maturity. A bottle is **Hold** before the first year, **Ready** during the window, and **Priority** from the final year onward. A single date is enough to classify a wine. Bottles with no dates appear only in the total.

In grid and list views, the four counts reflect your search, wine type, and incomplete-record filter across all pages. Tap a maturity count to see the matching wines. The counts stay visible and the results summary shows the selected quantity. Tap the same count again or tap **In stock** to clear just the maturity filter.

The **Estimated end of drinking window** chart groups bottles by their final year. The first year includes overdue bottles and the last includes later years. Bottles without an end year stay in stock but do not appear on the chart.

Tap or drag across the chart to select a year. The button above it selects the busiest year. Tap the selected year again or use **×** to clear it. Tap the information icon for exact quantities.

<p align="center">
  <a href="captures/onde-cave-ordinateur.webp"><img src="captures/onde-cave-ordinateur.webp" width="76%" alt="Desktop stock counts and drinking window chart"></a>
  <a href="captures/onde-cave-mobile.webp"><img src="captures/onde-cave-mobile.webp" width="20%" alt="Filtered cellar on a phone"></a>
</p>

## Home Assistant sensors

Open the **Wine Manager** device in **Settings → Devices & services → Wine Manager**. Use its four sensors in dashboards and automations. They count bottles across all shelves regardless of panel filters. They refresh after saved changes and at midnight on New Year’s Day in the Home Assistant time zone.

| Sensor | Bottles counted |
| --- | --- |
| In stock | All bottles, including those without dates |
| Priority | Final year reached or passed |
| Ready | Within the drinking window, before the final year |
| Hold | First year still to come |

## Find a movement

Everyone can view history and statistics. In **History**, select a year, a month, or **All dates**. Tap a movement to open the wine, even if it is out of stock. Undone movements are excluded from the list and calculations.

Green above the line shows additions. Burgundy below shows withdrawals. Adding six bottles creates one movement and increases stock by six. Net change equals additions minus withdrawals. Shelf transfers appear under **All** and leave the balance unchanged.

- Hover or drag to preview a month. Click or release to select it. With a keyboard, use **←** and **→**, then **Enter**.
- Tap the same month again, use **×**, or press **Esc** on the chart to return to the full year. **All dates** groups movements by year. Select a year to see its twelve months.
- **Additions** and **Withdrawals** filter the list and dim the other half of the chart. The summary still covers the full period across all pages.

<p align="center">
  <a href="captures/historique-onde-ordinateur.webp"><img src="captures/historique-onde-ordinateur.webp" width="76%" alt="Monthly history on desktop"></a>
  <a href="captures/historique-sorties-mobile.webp"><img src="captures/historique-sorties-mobile.webp" width="20%" alt="Withdrawals on a phone"></a>
</p>

## Read the charts

Under **Statistics**, tap **In stock**, **Value**, or **Capacity used** to see wines, amounts per wine, or available space by shelf.

- **Stock trend** covers six or twelve months. Each point shows month-end stock, with current stock at the end. Longer bars mean more bottles moved in or out that month. Transfers and undone movements are excluded. Hover, drag, or use the arrow keys to inspect a month. Select it to open its history. Select it again or press **Esc** to reset.
- **Maturity** projects today’s stock up to six years ahead. Select a year and a count to see the wines. **Priority** includes earlier deadlines. **End of drinking window** counts only bottles reaching their final year in the selected year. Missing dates remain unknown.
- **Breakdown** compares types, regions, or vintages by quantity or value. Tap a ring segment or row for details. Names such as Rhône and RHONE are grouped without editing records. An appellation alone leaves the region unknown.

<p align="center">
  <a href="captures/statistiques-onde-ordinateur.webp"><img src="captures/statistiques-onde-ordinateur.webp" width="76%" alt="Stock trend and breakdown on desktop"></a>
  <a href="captures/statistiques-projection-mobile.webp"><img src="captures/statistiques-projection-mobile.webp" width="20%" alt="Projected maturity on a phone"></a>
</p>

## Value and capacity

Value is the current price per bottle multiplied by the number in stock, summed across wines. Average price and value percentages include only bottles with known prices, including €0. **Known prices** shows how many bottles count when some prices are missing.

Capacity uses the overall limit or the sum of shelf limits if every shelf has one. If both are available, the lower limit applies.
