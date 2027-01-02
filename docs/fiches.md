# Wine records and labels

[← Wine Manager](../README.md#guides)

[Scan a label](#scan-a-label) · [Find incomplete records](#find-incomplete-records) · [Remarks and serving advice](#remarks-and-serving-advice) · [Fill in missing details](#fill-in-missing-details) · [Virtual labels](#virtual-labels) · [Optional web search](#optional-web-search) · [Update several wines](#update-several-wines) · [Correct producers and regions](#correct-producers-and-regions) · [Edit a wine in YAML](#edit-a-wine-in-yaml)

## Scan a label

You can always [add a bottle manually](cave.md#adding-bottles). Scanning requires an administrator account and a Home Assistant [AI Task](https://www.home-assistant.io/integrations/ai_task/) that accepts image attachments and returns structured data. Select the task for label reading under the settings gear in the AI section and save. If the list is empty, check the capabilities of your AI integration.

1. Tap the camera in the header or open the scanner from **Add**. Take a picture or choose one from the gallery. Use the gallery if the camera is unavailable.
2. Zoom and drag to isolate the label. On desktop you can use the arrow keys. Check which service will receive [the cropped image](sommelier.md#privacy), then start the scan.
3. Check the producer, vintage, grapes, and size. An unreadable size defaults to 75 cl. Check other sizes already in your cellar. Review uncertain fields and optional AI suggestions before accepting them.
4. For a match, check the proposed total. If several records match, compare them before restocking. Correct the scan if necessary.
5. Choose the shelf and quantity. For a new wine, you can enter a unit price and a remark. When restocking, a new price applies to the movement only. The existing wine keeps its price and remark. Confirm the addition, then undo it if necessary or scan another label.

<p align="center">
  <a href="captures/lecture-mobile.png"><img src="captures/lecture-mobile.png" width="38%" alt="Seven fields read from a sample label"></a>
  <a href="captures/apres-lecture-mobile.png"><img src="captures/apres-lecture-mobile.png" width="38%" alt="Saved wine with a locally generated label"></a>
</p>

*Simulated recognition results and the saved record.*

## Find incomplete records

In the grid or list, open the filter menu, select **Incomplete**, and apply. This shows wines in stock that lack a producer, country, region, grape variety, or pairing. A written pairing or any individual score, including 0%, counts as pairing information. Cards and records identify missing fields. Complete and save the record to remove it from these results.

<p align="center">
  <a href="captures/a-completer-ordinateur.webp"><img src="captures/a-completer-ordinateur.webp" width="76%" alt="Incomplete wines in the desktop grid"></a>
  <a href="captures/filtre-mobile.webp"><img src="captures/filtre-mobile.webp" width="20%" alt="Incomplete filter on mobile"></a>
</p>

- **Bottle size** defaults to 75 cl. Select a size or enter a custom volume in centiliters. Saved sizes become suggestions.
- **Grapes** can include more than one variety. Add each variety in a blend separately. The cross removes only that selection.
- **Origin** starts with a country from Home Assistant. Choose a suggested region and appellation or add a custom value. Local suggestions also reuse producers, cuvées, classifications, grapes, and pairings.
- **Producer and cuvée** are separate fields. If the producer ends with the cuvée name, check the proposed correction before saving.

## Remarks and serving advice

Use the optional **Remark** for information such as where you bought a wine. All cellar users can read it below the stock count. Clear the field and save to remove it. Backups include remarks. Wine Manager excludes them from AI requests.

Enter the first and last drinking years and any pairing notes directly. Enter individual pairing scores in the food pairing section. Older purchase dates remain visible. Expand the serving section to enter a temperature and decanting advice in your own words.

<p align="center">
  <a href="captures/remarque-mobile.png"><img src="captures/remarque-mobile.png" width="31%" alt="Remark below the stock count"></a>
  <a href="captures/service-mobile.png"><img src="captures/service-mobile.png" width="31%" alt="Serving and decanting fields"></a>
  <a href="captures/fiche-profil-mobile.png"><img src="captures/fiche-profil-mobile.png" width="31%" alt="Taste profile and reviews"></a>
</p>

## Fill in missing details

In the add or edit form, enter the producer and what you already know. Ask AI to fill the gaps, review the proposed fields, and save. This also works for imported records. Removing suggestions keeps your manual corrections.

The AI estimates aromas, body, tannins, acidity, and sweetness. The last four use a 0–100 scale. Review these estimates separately from [your own tasting notes](cave.md#tasting-notes).

<p align="center">
  <a href="captures/edition-ordinateur.png"><img src="captures/edition-ordinateur.png" width="76%" alt="Editing a wine on desktop"></a>
  <a href="captures/edition-mobile.png"><img src="captures/edition-mobile.png" width="20%" alt="Editing a wine on mobile"></a>
</p>

## Virtual labels

Under **Settings → Display**, choose **Engraving** for an ivory label with an estate drawing, or **Monogram** for a gold initial. Engraving is the default. The producer's name selects one of eight drawings, shared across that producer's cuvées and vintages. The grid, list, detail panel, and sommelier use the same style.

The colored part of the drinking chart shows the wine's drinking window. The vertical line marks the current year in Home Assistant. Scroll down for shelf locations, grape varieties, taste profile, serving advice, and reviews. With at least two shelves, you can move a bottle directly from the record.

<p align="center">
  <a href="captures/onde-fiche-ordinateur.webp"><img src="captures/onde-fiche-ordinateur.webp" width="76%" alt="Wine details on desktop"></a>
  <a href="captures/onde-fiche-mobile.webp"><img src="captures/onde-fiche-mobile.webp" width="20%" alt="Drinking window and locations on mobile"></a>
</p>

*The same sample cellar in both styles, followed by the style selector.*

<p>
  <a href="captures/gravure-mobile.png"><img src="captures/gravure-mobile.png" width="31%" alt="Engraved labels"></a>
  <a href="captures/monogramme-mobile.png"><img src="captures/monogramme-mobile.png" width="31%" alt="Monogram labels"></a>
  <a href="captures/etiquettes-reglages.png"><img src="captures/etiquettes-reglages.png" width="31%" alt="Label style selector"></a>
</p>

## Optional web search

Wine details and pairings use the label task by default. You can select a separate task in AI settings. If you enable web search, the task favors producer information for the specific cuvée and vintage. Support and fees depend on your provider. Label recognition itself does not request a web search.

Requests include the wine description, existing advice, pairings, and taste profile. They exclude purchase dates, prices, quantities, locations, personal ratings, and comments. Enter vintage and bottle size manually or read them from a label.

## Update several wines

In **Settings → Cellar tools**, open the bulk completion tool. Only administrators can run it. Each run starts with no fields selected. Check the number of records before starting. The tool includes out-of-stock wines regardless of current filters and sends at most one request per wine. AI requests and web searches may incur charges.

To revise only drinking windows, select the date range. The task skips wines without a vintage and omits the previous dates from its request. Proposed years before the vintage are discarded. Changing the vintage after a scan clears dates suggested for the original year.

You can also recalculate serving temperature, decanting, grapes, pairings including scores, and the taste profile including aromas.

- **Recalculate selected fields** to review existing and missing values together. Compare the old and proposed values. Apply all pages at once or discard the proposals. If you also select missing fields, their changes appear in the same preview.
- **Fill empty fields only** to keep existing values. This mode saves automatically after every ten records and at the end.

<p align="center">
  <a href="captures/completion-ordinateur.webp"><img src="captures/completion-ordinateur.webp" width="76%" alt="Reviewing proposed drinking windows"></a>
  <a href="captures/completion-mobile.webp"><img src="captures/completion-mobile.webp" width="20%" alt="Selecting fields to recalculate"></a>
</p>

*Example with simulated AI responses.*

You can leave the panel and return. Stopping lets the current request finish. A failed request does not stop the next wine. Wine Manager skips duplicates and records changed during the run. Stock remains unchanged. Restarting Home Assistant or reloading the integration clears pending proposals and stops the job. Saved batches remain available.

## Correct producers and regions

Open the correction tool under **Settings → Cellar tools**. The local preview is free and includes all wines, even those hidden by filters or out of stock.

- Split the cuvée from a producer name when the separator is clear.
- Remove redundant country names from regions. For example, “Bordeaux, France” becomes “Bordeaux”.

For ambiguous names, the optional AI analysis sends only the affected names in batches of up to 20 distinct names. Your provider may charge for this. Review the producer and region changes separately, deselect any you disagree with, and apply. Corrections that would create a duplicate are excluded. If the cellar changes, reopen the preview. Corrections preserve stock, locations, and history.

<p align="center">
  <a href="captures/corrections-ordinateur.webp"><img src="captures/corrections-ordinateur.webp" width="76%" alt="Producer and region corrections on desktop"></a>
  <a href="captures/corrections-mobile.webp"><img src="captures/corrections-mobile.webp" width="20%" alt="Selecting corrections on mobile"></a>
</p>

## Edit a wine in YAML

Open **⋮** in the top right of the add or edit form and choose the YAML editor. Your current entries carry over. Save directly or use the same menu to return to the visual form and check your changes.

<p align="center">
  <a href="captures/edition-yaml-ordinateur.png"><img src="captures/edition-yaml-ordinateur.png" width="76%" alt="Wine record in the Home Assistant YAML editor"></a>
  <a href="captures/menu-yaml-mobile.png"><img src="captures/menu-yaml-mobile.png" width="20%" alt="Menu for switching editors"></a>
</p>

**YAML replaces the entire editable record.** Removing an optional key clears its value when you save. Stock, locations, tastings, and the taste profile are managed separately. Correct any errors in the editor or cancel to discard changes.

This example uses centiliters for bottle size and the stored color value `Rouge` for red wine. Keep the field names and accepted values as shown by the editor.

```yaml
producer: Domaine des Mûriers
wine: Les Terrasses
vintage: 2022
color: Rouge
format: 75
price: 18.5
country: FR
grapes: Syrah, Grenache
remark: |-
  First tasted at a wine fair in Lyon.
  A birthday gift from Camille.
```
