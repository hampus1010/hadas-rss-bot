import hashlib
import json
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import feedparser
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent
CONFIG_PATH = ROOT / "config.json"
STATE_PATH = ROOT / "seen.json"
USER_AGENT = "HadasRSSBot/1.0"


def load_json(path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_state(state):
    STATE_PATH.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def is_http_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def post_webhook(webhook, payload):
    for attempt in range(3):
        response = requests.post(webhook, json=payload, timeout=25)
        if response.status_code == 429:
            try:
                delay = float(response.json().get("retry_after", 2))
            except (ValueError, TypeError):
                delay = 2
            if attempt == 2:
                response.raise_for_status()
            time.sleep(min(max(delay, 1), 30))
            continue
        response.raise_for_status()
        return
    raise RuntimeError("Discord webhook retry limit reached")


def read_config():
    config = load_json(CONFIG_PATH, {})
    if config.get("username") != "Hadas":
        raise RuntimeError("config.json username must be Hadas.")
    if not is_http_url(config.get("avatar_url")):
        raise RuntimeError("config.json avatar_url must be a public HTTP(S) URL.")
    channels = config.get("channels", [])
    expected = ["europol", "sneaker-news", "some-pics", "nike", "wnba"]
    actual = [channel.get("name") for channel in channels]
    if actual != expected:
        raise RuntimeError(f"Expected channels {expected}, found {actual}.")
    for channel in channels:
        webhook = channel.get("webhook", "")
        if not webhook.startswith("https://discord.com/api/webhooks/"):
            raise RuntimeError(f"Webhook URL missing/invalid for #{channel['name']}.")
        if not channel.get("feeds"):
            raise RuntimeError(f"No RSS feeds configured for #{channel['name']}.")
    return config


def test_webhooks(config):
    failures = []
    for channel in config["channels"]:
        name = channel["name"]
        payload = {
            "username": config["username"],
            "avatar_url": config["avatar_url"],
            "content": f"✅ Test successful — Hadas can post in #{name}.",
            "allowed_mentions": {"parse": []},
        }
        try:
            post_webhook(channel["webhook"], payload)
            print(f"SUCCESS: text test sent to #{name}")
        except Exception as exc:
            print(f"FAILED: #{name}: {type(exc).__name__}: {exc}")
            failures.append(name)
    if failures:
        raise SystemExit("Webhook test failed in: " + ", ".join(failures))
    print("All five webhook endpoints accepted a test message.")


def item_id(entry):
    value = entry.get("id") or entry.get("guid") or entry.get("link")
    if value:
        return str(value).strip()
    fallback = "|".join([
        str(entry.get("title", "")),
        str(entry.get("published", "")),
        str(entry.get("summary", "")),
    ])
    return hashlib.sha256(fallback.encode("utf-8")).hexdigest()


def extract_content(entry, feed_url):
    fragments = []
    if entry.get("summary"):
        fragments.append(entry["summary"])
    for item in entry.get("content", []) or []:
        if isinstance(item, dict) and item.get("value"):
            fragments.append(item["value"])

    description = ""
    image_url = None
    base_url = entry.get("link") or feed_url

    for fragment in fragments:
        soup = BeautifulSoup(fragment, "html.parser")
        for element in soup(["script", "style", "noscript"]):
            element.decompose()
        if not description:
            description = soup.get_text(" ", strip=True)

        if not image_url:
            for img in soup.find_all("img"):
                candidate = (
                    img.get("src")
                    or img.get("data-src")
                    or img.get("data-original")
                    or img.get("data-lazy-src")
                )
                if candidate:
                    candidate = urljoin(base_url, candidate.strip())
                    if is_http_url(candidate):
                        image_url = candidate
                        break

    if not image_url:
        for key in ("media_thumbnail", "media_content"):
            for media in entry.get(key, []) or []:
                if isinstance(media, dict):
                    candidate = media.get("url")
                    if is_http_url(candidate):
                        image_url = urljoin(base_url, candidate)
                        break
            if image_url:
                break

    if not image_url:
        for enclosure in entry.get("enclosures", []) or []:
            if not isinstance(enclosure, dict):
                continue
            candidate = enclosure.get("href") or enclosure.get("url")
            media_type = enclosure.get("type", "")
            if is_http_url(candidate) and media_type.startswith("image/"):
                image_url = urljoin(base_url, candidate)
                break

    if not image_url:
        for link in entry.get("links", []) or []:
            if not isinstance(link, dict):
                continue
            candidate = link.get("href")
            if is_http_url(candidate) and link.get("type", "").startswith("image/"):
                image_url = urljoin(base_url, candidate)
                break

    description = " ".join(description.split())[:3500]
    return description, image_url


def make_embed_payload(config, channel_name, entry, feed_url):
    title = (entry.get("title") or "New RSS article").strip()[:256]
    link = (entry.get("link") or "").strip()
    description, image_url = extract_content(entry, feed_url)

    embed = {
        "title": title,
        "footer": {"text": f"Hadas RSS • {channel_name}"},
    }
    if is_http_url(link):
        embed["url"] = link
    if description:
        embed["description"] = description
    if is_http_url(image_url):
        embed["image"] = {"url": image_url}

    return {
        "username": config["username"],
        "avatar_url": config["avatar_url"],
        "embeds": [embed],
        "allowed_mentions": {"parse": []},
    }


def fetch_feed(url):
    response = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    response.raise_for_status()
    parsed = feedparser.parse(response.content)
    if parsed.bozo and not parsed.entries:
        raise RuntimeError(str(parsed.bozo_exception))
    return parsed


def poll_feeds(config, initialize_only=False):
    state = load_json(STATE_PATH, {"feeds": {}})
    state.setdefault("feeds", {})
    failures = []

    for channel in config["channels"]:
        channel_name = channel["name"]
        for feed_url in channel["feeds"]:
            key = f"{channel_name}|{feed_url}"
            feed_state = state["feeds"].setdefault(
                key, {"initialized": False, "seen": []}
            )
            seen = set(feed_state.get("seen", []))
            print(f"Checking #{channel_name}: {feed_url}")

            try:
                parsed = fetch_feed(feed_url)
                entries = list(reversed(parsed.entries))

                if not feed_state.get("initialized", False):
                    for entry in entries:
                        seen.add(item_id(entry))
                    feed_state["seen"] = list(seen)[-3000:]
                    feed_state["initialized"] = True
                    print(
                        f"Initialized #{channel_name}: saved {len(entries)} "
                        "existing item(s), no historical posts sent."
                    )
                    continue

                if initialize_only:
                    print(f"Already initialized: #{channel_name}; no posts sent.")
                    continue

                for entry in entries:
                    identity = item_id(entry)
                    if identity in seen:
                        continue
                    payload = make_embed_payload(
                        config, channel_name, entry, feed_url
                    )
                    try:
                        post_webhook(channel["webhook"], payload)
                        seen.add(identity)
                        print(
                            f"POSTED #{channel_name}: "
                            f"{entry.get('title', 'New RSS article')}"
                        )
                        time.sleep(1)
                    except Exception as exc:
                        print(
                            f"POST FAILED #{channel_name}: "
                            f"{type(exc).__name__}: {exc}"
                        )
                        failures.append(f"post #{channel_name}")
                        break

                feed_state["seen"] = list(seen)[-3000:]

            except Exception as exc:
                print(
                    f"FEED FAILED #{channel_name}: "
                    f"{type(exc).__name__}: {exc}"
                )
                failures.append(f"feed #{channel_name}")

    save_state(state)
    if failures:
        raise SystemExit("Some operations failed: " + ", ".join(failures))
    print("Hadas RSS run complete.")


def post_latest_some_pics(config):
    channel = next(c for c in config["channels"] if c["name"] == "some-pics")
    feed_url = channel["feeds"][0]
    parsed = fetch_feed(feed_url)
    if not parsed.entries:
        raise SystemExit("The Some.pics RSS feed returned no entries.")
    newest = parsed.entries[0]
    payload = make_embed_payload(config, "some-pics", newest, feed_url)
    post_webhook(channel["webhook"], payload)
    print(
        "SUCCESS: posted the latest Some.pics RSS entry as an embed: "
        + str(newest.get("title", "New RSS article"))
    )


def main():
    mode = sys.argv[1].lower() if len(sys.argv) > 1 else "poll"
    config = read_config()

    if mode == "test":
        test_webhooks(config)
    elif mode == "initialize":
        poll_feeds(config, initialize_only=True)
    elif mode == "poll":
        poll_feeds(config)
    elif mode == "test-some-pics-latest":
        post_latest_some_pics(config)
    else:
        raise SystemExit(
            "Mode must be: test, initialize, poll, or test-some-pics-latest"
        )


if __name__ == "__main__":
    main()
