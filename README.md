# Hadas RSS to Discord — complete test build

This project has one GitHub Actions workflow for five RSS feeds and five Discord webhook destinations.

## Important security note

For this test build, `config.json` contains the five webhook URLs supplied by the user, as requested. Anyone who receives this ZIP or can read the repository can use those URLs to post to the Discord channels. Use a **Private** GitHub repository. After testing, delete/recreate the webhooks and move the new URLs to GitHub Secrets before making the repository public or sharing the ZIP.

## Contents

- `bot.py` — webhook testing, RSS polling, HTML cleanup, and image embed extraction.
- `config.json` — Hadas name/avatar, all five webhook URLs, and all five RSS feeds.
- `requirements.txt` — Python packages.
- `seen.json` — duplicate history.
- `.github/workflows/rss.yml` — one workflow for scheduled RSS polling and manual test modes.

## Clean installation

1. Create a new **Private** GitHub repository called `hadas-rss-bot`.
2. Extract this ZIP.
3. Upload the contents of the `hadas-rss-bot` folder to the repository root.
4. Include the hidden `.github` folder. Confirm `.github/workflows/rss.yml` exists in GitHub.

If the upload picker hides `.github`, create it in GitHub:
- Add file → Create new file
- Filename: `.github/workflows/rss.yml`
- Paste the contents of the `rss.yml` file included in this ZIP.

## Run order

Open **Actions → Hadas RSS to Discord → Run workflow**.

Choose these manual modes:

1. `test` — sends a plain-text test message to all five channels.
2. `initialize` — reads all RSS feeds and records current articles without posting old articles.
3. `test-some-pics-latest` — sends the newest current Some.pics RSS entry as an embed, even if it is already in history. This verifies image rendering when the feed's newest entry contains an image.
4. `poll` — posts newly published items that are not already in history.

The scheduled run executes `poll` every five minutes.

## Channels and feeds

- #europol — Europol RSS
- #sneaker-news — Sneaker News RSS
- #some-pics — Some.pics RSS
- #nike — Nike investor press releases RSS
- #wnba — Yahoo WNBA RSS

## Image handling

RSS HTML is converted to clean text. Images are extracted from HTML `<img>` tags, Media RSS metadata, and image enclosures, then added as Discord embed images. The image server must allow Discord to fetch the image URL.

## Notes

GitHub scheduled jobs can be delayed and are not guaranteed to start at the exact minute. Keep the repository private while `config.json` contains live webhook URLs.
