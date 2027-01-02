# Sommelier and privacy

[← Wine Manager](../README.md#guides)

[Find a pairing without AI](#find-a-pairing-without-ai) · [Ask the sommelier](#ask-the-sommelier) · [Recent conversations](#recent-conversations) · [How the shortlist works](#how-the-shortlist-works) · [Privacy](#privacy)

## Find a pairing without AI

Open **Sommelier** and choose red meat, white meat, fish, seafood, vegetarian food, appetizers, cheese, or dessert. Wine Manager ranks available wines locally and excludes bottles that still need time. Tap a shelf to locate the bottle. Only administrators can record a withdrawal.

<p align="center">
  <a href="captures/accords-ordinateur.webp"><img src="captures/accords-ordinateur.webp" width="76%" alt="Red meat pairing suggestions on desktop"></a>
  <a href="captures/accords-mobile.webp"><img src="captures/accords-mobile.webp" width="20%" alt="Suggested wine and serving advice on mobile"></a>
</p>

Each wine can have eight independent scores. Enter them yourself, accept suggestions when scanning, or ask AI to estimate missing scores in the pairing section. Review the result before saving. Existing scores, including zero, stay in place. Clear a score first to request a new estimate.

- **Below 50%** excludes a wine for that dish only. A poor poultry pairing can still be a good match for beef.
- **No score** means Wine Manager looks at written pairings, then wine type. For dessert, without a score or written pairing, sweetness must be at least 70 out of 100.
- Maturity and your rating help order the suggestions. Browsing these suggestions makes no AI calls.

## Ask the sommelier

In AI settings, select a Home Assistant conversation agent that can return JSON and **has home control disabled**. If your usual assistant controls devices, create a separate agent for wine. Everyone who asks questions needs access to that agent. The label scanner uses a separate AI Task.

1. Ask a question such as “Which red under €20 would go with roast lamb?” You can skip the dish buttons. Open any of the up to three suggestions to view its record.
2. Refine the dish or budget. Ask for another idea to exclude the previous selections.
3. Retry if the agent fails to respond or the cellar changes during a request. Check the wine record before opening a bottle.

## Recent conversations

Use the conversation icon on mobile or the left column on desktop. Each account keeps its 20 most recent conversations, ordered by the last exchange. Reading a conversation makes no AI calls. A follow-up moves it to the top. Old suggestions disappear if a wine has changed or run out.

<p align="center">
  <a href="captures/discussions-ordinateur.png"><img src="captures/discussions-ordinateur.png" width="76%" alt="Follow-up question and suggested wines"></a>
  <a href="captures/discussions-mobile.png"><img src="captures/discussions-mobile.png" width="20%" alt="Recent conversations on a phone"></a>
</p>

*Example with simulated replies.*

## How the shortlist works

For a single recognized dish, Wine Manager excludes scores below 50% and prioritizes stronger matches before sending up to 24 candidates to the agent. A missing score keeps the wine eligible. When you mention several dishes, the agent receives available scores without a single-dish cutoff.

Local parsing recognizes simple French expressions. An exclusive price limit excludes wines at the limit, while an inclusive one allows them. Both exclude unknown prices. Try a question without a budget if you have no prices. For English wording and complex requests, the result depends on the selected model.

## Privacy

**Scanning.** Only when you ask for a scan, Wine Manager sends the cropped JPEG, instructions, and expected fields to the label task. It strips original metadata and compares matches locally. On Linux the crop stays in memory during recognition. Wine Manager generates the saved label locally and keeps no photo in the media directory. See [wine record completion](fiches.md#optional-web-search) for the separate data shared when filling gaps.

**Conversation.** A question or follow-up sends up to eight questions, previous choices still available, and at most 24 wine records. These may include origin, classification, taste profile, price, quantities, rating, pairing text and scores, and drinking years. Purchase dates, tasting comments, shelf locations, and the movement log stay out of the request.

**Storage.** Each account has a private JSON file separate from the cellar. It keeps the first exchange and up to seven subsequent recent exchanges per conversation across restarts and devices. Wine Manager exports and nightly backups exclude chats. Full Home Assistant backups may include them.

Remote providers can process requests outside your network. Home Assistant and the selected provider may retain their own logs.
