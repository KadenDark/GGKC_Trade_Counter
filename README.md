# GGKC Trade Counter

A web app that helps Gamers Getaway KC staff decide whether a customer's cards are worth taking in trade. Staff submit a list, and the app gives one verdict for the whole stack plus a suggested store credit amount.

Covers Magic, Pokémon and One Piece.

## How it judges a card

1. **Price trend leads.** The app compares today's market price with the price 30 days ago. A falling card drops one speed. A card that is falling fast only gets through if it is a fast seller.
2. **Recent solds confirm it.** Units sold are turned into a 30 day pace: Fast, Steady, Slow or Niche. A rising price never rescues a card that hardly sells.
3. **Price activity fills in when nobody has checked solds.** Market price only moves when cards sell, so the app counts how many recent days the price changed. At 20% of days or less a card is a likely dud. At 50% or more it counts as a Steady seller, never Fast. Anything in between, or worth $20 or more, waits for a real check.
4. **Bulk is set aside.** Anything under the bulk price skips the sales check.

Every card and every stack has a "How this was decided" section that shows the numbers and cutoffs behind the result.

The activity cutoffs were set against 7 cards checked on TCGplayer on December 28, 2026, ranging from 10 to 557 near mint copies sold in 3 months. All 7 lined up, but that is a small sample.

Every cutoff and percentage can be changed on the Rules tab. The numbers in the code are starter values, not store policy. Offers are store credit or product only, never cash.

## What is in here

| File | What it does |
|---|---|
| `index.html` | The whole app: page, styles and code in one file, with no build step |
| `tools/refresh_prices.py` | Builds the price lists from [TCGCSV](https://tcgcsv.com) |
| `.github/workflows/publish.yml` | Builds the prices and publishes the site to GitHub Pages every day |

The price lists are about 14 MB and change daily, so they are not stored in the repo.

## The public proof of concept

A GitHub Actions job starts every day at 2:17 PM Central and waits until that day's TCGCSV prices are up. They post at about 2:05 PM Central in winter and 3:05 PM in summer. It builds fresh prices and publishes them with the app to GitHub Pages. It also saves the price lists to the `data` branch, which holds only the newest copy, so the Claude version can use the same files. TCGCSV limits how many past price files can be downloaded at once, so the job keeps the last month of them in the GitHub Actions cache and only fetches what is missing. It also runs on every push to `main`, and it can be started by hand from the Actions tab.

To turn it on, go to Settings, then Pages, and set the source to GitHub Actions.

If a run fails, the last good version stays up. GitHub pauses scheduled jobs in a public repo after 60 days with no activity, and they can be turned back on from the Actions tab.

Anyone with the link can open the page and see the starter percentages, so it is for trying the idea out and not for real store numbers.

## Run it on your computer

```bash
pip install py7zr requests
python3 tools/refresh_prices.py prices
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
* **Units sold:** typed in by staff from TCGplayer, or matched from a Shopify sales by product variant report loaded on the Rules tab.
* **Card lists:** pasted in, or loaded from a Roca or TCGplayer CSV.

The Roca and Shopify imports have only been tested with sample files, not real exports.

## Keep out of this repo

It is public. Do not commit sales reports, trade log exports, customer names or API keys. The `.gitignore` blocks CSV files for this reason.
