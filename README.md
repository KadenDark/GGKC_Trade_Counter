# GGKC Trade Counter

A web app that helps Gamers Getaway KC staff decide whether a customer's cards are worth taking in trade. Staff submit a list, and the app gives one verdict for the whole stack plus a suggested store credit amount.

Covers Magic, Pokémon and One Piece.

## How it judges a card

1. **Price trend leads.** The app compares today's market price with the price 30 days ago. A falling card drops one speed. A card that is falling fast only gets through if it is a fast seller.
2. **Sales are estimated from price history.** Market price only moves when cards sell, so the app counts how many of the last 30 days the price changed. The cutoffs are set per game, below. A rising price never rescues a card that hardly sells.
3. **Real solds are optional.** Staff can type in TCGplayer's Total Sold, or load a store sales report, and that replaces the estimate.
4. **Bulk is set aside.** Anything under the bulk price skips the sales estimate.

5. **Low volume alert.** A card that may sell fewer than 10 copies per 30 days gets a warning and a link to check it on TCGplayer by hand. For estimated cards this goes by the low end of the rating, so it covers every dud plus Slow Magic cards. Bulk is skipped, and the alert clears once real solds are typed in. These cards also show when the market price last moved, which is a hint that one sold, not a sale price. Staff can type in the last sold price from TCGplayer, for the same condition. If it is under market, the offer uses it. TCGCSV has no individual sales, so this cannot be filled in automatically.

TCG low (the cheapest listing) and TCG Direct low are shown next to market price for reference and do not change the offer. TCGCSV does not say what condition or shipping cost is behind either one, so a low far under market may be a played copy. Direct low is the price the seller typed in, which can be under TCGplayer's $0.40 Direct minimum, so the app shows it as at least $0.40. That minimum can be changed on the Rules tab.

TCGCSV has Direct low for about half of Magic and a quarter of Pokémon printings worth $1 or more, and none for One Piece. A single high Direct listing can sit far above market.

6. **Format staples.** Cards people play a lot get a star. A staple the app would call a dud goes to "Your call" instead, unless its price is falling fast. Taking one uses the Slow rate, and no more than 2 copies.

| Game | Where staples come from | Starred when |
|---|---|---|
| Magic | EDHREC popularity for Commander, from [Scryfall](https://scryfall.com) | Top 500 |
| Pokémon | Standard tournament decklists from [Limitless TCG](https://limitlesstcg.com), last 30 days | In 10% of decks |
| One Piece | Tournament decklists from Limitless TCG, last 30 days | In 10% of decks |

Being a staple is about the card, not the printing, so an expensive foil of a popular card can still sell slowly. Standard, Modern and Pioneer are not covered. Most One Piece lists come from one online tournament series. No player names are kept, only card counts.

Every card and every stack has a "How this was decided" section that shows the numbers and cutoffs behind the result.

Each game has its own cutoffs, because the same number of sales means different things in each. The first three columns are near mint copies sold on TCGplayer per 30 days. The last three are the share of days the price changed.

| Game | Slow from | Steady from | Fast from | Dud at or under | Steady from | Fast from |
|---|---|---|---|---|---|---|
| Magic | 5 | 15 | 50 | 20% | 40% | 70% |
| Pokémon | 10 | 40 | 100 | 20% | 60% | 85% |
| One Piece | 10 | 20 | 75 | 20% | 60% | 75% |

These come from 70 cards checked on TCGplayer in December 2026. The first cutoffs were set with 20 cards, then tested on 50 new ones (17 Magic, 15 Pokémon, 18 One Piece). They matched the rating from real sales on 23 of the 50, were too cautious on 22 and too generous on 5, so the price change cutoffs were reset using all 70.

The current cutoffs match 56 of the 70, but they were chosen with those cards in view. When each card is left out of the tuning and then rated, 48 of 70 match, 10 are too cautious and 12 are too generous. Expect about 7 in 10 to match, with most misses one step off.

The dud cutoff was checked separately on 24 cards the app calls duds, 8 per game. 20 really were duds. The other 4 sell: 3 slowly, and 1 Magic foil at a steady pace. Moving the cutoff lower to rescue those 4 would let more duds in than it saves, so it stays at 20%. Cards sitting just above the line have not been checked.

Staff can move the trade value in 5% steps, on one card or on the whole trade. Changing or locking a card holds its percentage while the rest of the trade moves. The trade log keeps the suggested total next to the agreed one. Bulk stays at its flat rate.

Every cutoff and percentage can be changed on the Rules tab. The numbers in the code are starter values, not store policy. Offers are store credit or product only, never cash.

## What is in here

| File | What it does |
|---|---|
| `index.html` | The whole app: page, styles and code in one file, with no build step |
| `tools/refresh_prices.py` | Builds the price lists from [TCGCSV](https://tcgcsv.com) |
| `tools/staples.py` | Works out which printings are format staples |
| `.github/workflows/publish.yml` | Builds the prices and publishes the site to GitHub Pages every day |

The price lists are about 14 MB and change daily, so they are not stored in the repo.

## The public proof of concept

A GitHub Actions job starts every day at 2:17 PM Central and waits up to 30 minutes for that day's TCGCSV prices. They post at about 2:05 PM Central in winter and 3:05 PM in summer. GitHub can start scheduled jobs hours late, so there are more starts at 3:23, 4:37 and 6:43 PM, which skip if that day's prices are already in. It builds fresh prices and publishes them with the app to GitHub Pages. It also saves the price lists to the `data` branch, which holds only the newest copy, so the Claude version can use the same files. TCGCSV limits how many past price files can be downloaded at once, so the job keeps the last month of them in the GitHub Actions cache and only fetches what is missing. It also runs on every push to `main`, and it can be started by hand from the Actions tab.

To turn it on, go to Settings, then Pages, and set the source to GitHub Actions.

If a run fails, the last good version stays up. GitHub pauses scheduled jobs in a public repo after 60 days with no activity, and they can be turned back on from the Actions tab.

Anyone with the link can open the page and see the starter percentages, so it is for trying the idea out and not for real store numbers.

## Run it on your computer

```bash
pip install py7zr requests
python3 tools/refresh_prices.py prices
python3 tools/staples.py prices
python3 -m http.server 8000
```

Then open http://localhost:8000. The first price build takes a few minutes. After that, card lookup, trends and stack checks all work.

## What needs the Claude version

The live app runs as a Claude artifact, which supplies the shared storage. Anywhere else, including GitHub Pages, these do not work until the app is connected to a database of its own:

* Saving trades and the shared trade log
* Saving changes to the rules
* Sharing sales numbers that staff look up
* The CSV export

## Where the numbers come from

* **Prices and 30 and 90 day trends:** TCGCSV, which republishes TCGplayer prices once a day. There is one price per printing, not per condition.
* **Units sold:** estimated from price history. Real numbers can be typed in from TCGplayer, or matched from a Shopify sales by product variant report loaded on the Rules tab.
* **Card lists:** pasted in, or loaded from a Roca or TCGplayer CSV.

The Roca and Shopify imports have only been tested with sample files, not real exports.

## Keep out of this repo

It is public. Do not commit sales reports, trade log exports, customer names or API keys. The `.gitignore` blocks CSV files for this reason.
