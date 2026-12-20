# Hadas RSS to Discord

GitHub Actions RSS publisher for five Discord channels. Hadas posts using Discord webhooks, with the display name and avatar configured here. Webhook URLs are stored in GitHub Actions Secrets, not in this repository.

## Files

- `bot.py` — webhook testing, RSS polling, duplicate prevention, RSS HTML cleanup, and image extraction.
- `config.json` — five channels, RSS feeds, and secret names.
- `requirements.txt` — Python packages.
- `seen.json` — duplicate history.
- `.github/workflows/rss.yml` — single GitHub Actions workflow with manual test modes and a five-minute schedule.

## Create a Private GitHub repository

1. Create a repository named `hadas-rss-bot` and set it to **Private**.
2. Extract this ZIP.
3. Upload all contents from the extracted `hadas-rss-bot` folder to the repository root.
4. Include the hidden `.github` folder. Confirm `.github/workflows/rss.yml` exists in the repository.

If your upload picker hides `.github`, create the workflow manually:
- Add file → Create new file
- Filename: `.github/workflows/rss.yml`
- Paste the contents of the separate `rss.yml` file included with this ZIP.

## Add six GitHub Actions repository secrets

Open **Settings → Secrets and variables → Actions → New repository secret**. Add each separately:

| Secret name | Value |
|---|---|
| `DISCORD_WEBHOOK_EUROPOL` | New webhook URL for #europol |
| `DISCORD_WEBHOOK_SNEAKER_NEWS` | New webhook URL for #sneaker-news |
| `DISCORD_WEBHOOK_SOME_PICS` | New webhook URL for #some-pics |
| `DISCORD_WEBHOOK_NIKE` | New webhook URL for #nike |
| `DISCORD_WEBHOOK_WNBA` | New webhook URL for #wnba |
| `AVATAR_URL` | `https://cdn.some.pics/selah/6ad51710743ec.jpg` |

Use newly generated webhook URLs. The earlier URLs were shared in chat and should be treated as exposed.

## Run order

Open **Actions → Hadas RSS to Discord → Run workflow**.

Choose one of these manual modes:

1. `test` — sends a text test message to all five channels.
2. `initialize` — records current RSS entries without posting historical articles.
3. `test-some-pics-latest` — posts the latest Some.pics feed entry as a Discord embed, for image display testing.
4. `poll` — posts newly published items that are not in duplicate history.

After `initialize`, the scheduled workflow uses `poll` every five minutes.

## Image handling

The bot strips HTML from RSS descriptions and extracts images from HTML `<img>` tags, Media RSS metadata, and image enclosures. It adds found image URLs as Discord embed images. The image host must allow Discord to fetch the image URL.

## Important

- GitHub scheduled runs can be delayed; they are not guaranteed to start at the exact minute.
- Keep this repository private.
- Do not put webhook URLs in code, config files, commits, or screenshots. Store them only in GitHub Secrets.
