# Hadas - RSS to Discord

Hadas checks five RSS feeds every 5 minutes through GitHub Actions and posts new articles to five Discord channels using webhooks. No server or always-on computer is needed.

| Discord channel | Feed |
|---|---|
| `#europol` | https://www.europol.europa.eu/cms/api/rss/news |
| `#sneaker-news` | https://sneakernews.com/feed/ |
| `#some-pics` | https://selah.some.pics/rss (shows real pictures) |
| `#nike` | https://investors.nike.com/news-events/press-releases/rss |
| `#wnba` | https://sports.yahoo.com/wnba/rss |

## Files

| File | What it does |
|---|---|
| `bot.py` | The Python program. Contains no secrets. |
| `config.json` | The five channels, their feed URLs and the name of the secret that holds each webhook. |
| `requirements.txt` | Python libraries the bot needs. |
| `seen.json` | Memory of what has already been posted. The workflow updates it automatically. |
| `.github/workflows/rss.yml` | The one and only GitHub Actions workflow. |

## Secrets (already created - do not create them again)

`DISCORD_WEBHOOK_EUROPOL`, `DISCORD_WEBHOOK_SNEAKER_NEWS`, `DISCORD_WEBHOOK_SOME_PICS`, `DISCORD_WEBHOOK_NIKE`, `DISCORD_WEBHOOK_WNBA`, `AVATAR_URL`

## Set up (in the browser)

**Important: make the repository Public.** GitHub Actions is free and unlimited for public repositories. A private repository only gets 2,000 free minutes a month, and running every 5 minutes uses roughly 8,000+. Your webhook URLs stay hidden either way because they live in Secrets, not in the files. (When you create the repository, choose **Public**. For an existing one: Settings > General > scroll to "Danger Zone" > Change visibility.)

### Step 1 - Put the files in the repository

Unzip `hadas-rss-bot.zip` on your computer first. GitHub's upload page does not open ZIP files.

1. Open your repository on github.com.
2. Click **Add file > Upload files**. Drag in these five files from the unzipped folder: `bot.py`, `config.json`, `requirements.txt`, `seen.json`, `README.md`.
3. Scroll down and click **Commit changes**.

### Step 2 - Add the workflow file (the hidden folder)

Folders that start with a dot are often hidden on your computer, so create this file directly on GitHub instead of uploading it:

1. Click **Add file > Create new file**.
2. In the name box type exactly: `.github/workflows/rss.yml`
   (when you type each `/`, GitHub turns the word before it into a folder)
3. Open `rss.yml` from the unzipped folder in any text editor, copy everything, and paste it into the big editor box on GitHub.
4. Click **Commit changes**, then **Commit changes** again.

### Step 3 - Allow the workflow to save its memory

1. Go to **Settings > Actions > General**.
2. Scroll to **Workflow permissions**.
3. Select **Read and write permissions** and click **Save**.

### Step 4 - Test in this order

Go to the **Actions** tab, click **Hadas RSS** in the left list, click the **Run workflow** button on the right, choose a mode and click the green **Run workflow** button. Refresh after a few seconds and click the new run to read its log.

1. **`test`** - sends a plain text message to all five channels. Check each Discord channel: you should see the name **Hadas** and the profile picture.
2. **`test-some-pics-latest`** - posts the newest Some.pics entry. In Discord the **picture itself** should appear inside the message, not code or a link. The log lists every image Hadas found and which one it sent.
3. **`initialize`** - records everything that is currently in the feeds so old articles are not posted. Run this **once**, before the schedule starts posting.
4. **`poll`** - checks for new articles right now. After `initialize`, the 5-minute schedule runs `poll` by itself. You do not need to do anything else.

A run is green when everything worked. A red run means something needs attention; the log says what.

## How it works

- Every run reads each feed and compares article IDs with `seen.json`.
- New articles are posted oldest first as Discord embeds (title, short clean description, link, picture).
- After a successful post the article is recorded in `seen.json`, and the workflow saves that file back to the repository, so articles are never posted twice.
- If a feed has never been recorded, Hadas records its current articles without posting them (so you never get a flood of old articles).
- At most 10 new articles per feed are posted per run. Any older extras are marked as seen.
- Discord rate limits are respected automatically: Hadas waits and retries.
- If a feed cannot be read, you get a yellow warning in the log and the other feeds carry on. The article is tried again on the next run.

## How pictures are found

For each article Hadas looks, in this order, at: Media RSS images, enclosures, `<img>` tags in the full content and in the description (including lazy-loaded images such as `data-src` and `srcset`), then Media RSS thumbnails. Relative image URLs are made absolute. For Some.pics, Sneaker News and WNBA, if the feed has no image at all, Hadas also reads the picture the article page advertises (`og:image`). HTML is always removed from descriptions, and image URLs are never printed as text.

## Troubleshooting

- **No picture in Discord:** run `test-some-pics-latest` and read the log. It shows the image address that was sent. If the log shows an address but Discord shows no picture, the image host is blocking Discord and the address is what to report.
- **`HTTP 404` or `401` for a channel:** that webhook was deleted or the secret has a typo. Create a new webhook in Discord and update the secret with the same name.
- **A feed shows `HTTP 403`:** the website blocks GitHub's servers. The other feeds are not affected. Tell your helper which feed.
- **Runs come late:** GitHub often starts scheduled runs a few minutes late. That is normal.
- **Schedule stopped:** GitHub pauses scheduled workflows in a repository with no activity for 60 days. Open the Actions tab and click **Enable workflow**.
- **Want to change a color, name or feed:** edit `config.json` (pencil icon on GitHub).

## Safety

Webhook URLs are only ever read from GitHub Secrets. Hadas hides them in its logs. If a webhook URL is ever shared by accident, delete the webhook in Discord (channel settings > Integrations > Webhooks), create a new one and update the matching secret.
