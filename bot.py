
import os
import json
import re
import subprocess
import requests
import feedparser
from html import unescape

# -----------------------------
# SETTINGS
# -----------------------------

FEED_URL = "https://fxtwitter.com/triplescosmos/feed.xml"

UPDATE_CHANNEL_ID = "1575548561364357241"
LYNN_CHANNEL_ID = "1575548596735189083"

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")

SEEN_FILE = "seen_posts.json"

DISCORD_API = "https://discord.com/api/v10"


# -----------------------------
# CHECK REQUIRED SETTINGS
# -----------------------------

if not DISCORD_BOT_TOKEN:
    raise RuntimeError("Missing DISCORD_BOT_TOKEN GitHub secret")


# -----------------------------
# LOAD PREVIOUSLY SENT POSTS
# -----------------------------

def load_seen_posts():
    if not os.path.exists(SEEN_FILE):
        return {}

    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return {}


seen_posts = load_seen_posts()


# -----------------------------
# CLEAN RSS TEXT
# -----------------------------

def clean_text(value):
    value = unescape(str(value or ""))
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


# -----------------------------
# SEND A DISCORD MESSAGE
# -----------------------------

def send_discord_message(channel_id, message):
    url = f"{DISCORD_API}/channels/{channel_id}/messages"

    headers = {
        "Authorization": f"Bot {DISCORD_BOT_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "content": message,
        "allowed_mentions": {"parse": []}
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=20
    )

    response.raise_for_status()


# -----------------------------
# FORMAT THE UPDATE
# -----------------------------

def make_message(title, summary, link):
    parts = ["**New tripleS Update**"]

    if title:
        parts.append(title)

    if summary and summary != title:
        parts.append(summary)

    if link:
        parts.append(link)

    message = "\n".join(parts)

    # Discord messages have a 2,000-character limit.
    if len(message) > 2000:
        message = message[:1900] + "\n..."

    return message


# -----------------------------
# CHECK THE RSS FEED
# -----------------------------

def check_feed():
    print("Checking the tripleS RSS feed...")

    response = requests.get(
        FEED_URL,
        headers={"User-Agent": "tripleS-Updates-Bot/1.0"},
        timeout=30
    )

    response.raise_for_status()

    feed = feedparser.parse(response.content)

    if feed.bozo and not feed.entries:
        raise RuntimeError("The RSS feed could not be read")

    if not feed.entries:
        print("No posts found in the feed.")
        return

    errors = []

    # Process older posts before newer posts.
    for entry in reversed(feed.entries):

        post_id = (
            entry.get("id")
            or entry.get("guid")
            or entry.get("link")
        )

        if not post_id:
            continue

        post_id = str(post_id)

        title = clean_text(entry.get("title", ""))
        summary = clean_text(entry.get("summary", ""))
        link = entry.get("link", "")

        message = make_message(title, summary, link)

        post_text = f"{title} {summary}".casefold()

        mentions_lynn = (
            "lynn" in post_text
            or "린" in post_text
        )

        sent_to = seen_posts.setdefault(post_id, [])

        # Send every new update to the main channel.
        if "updates" not in sent_to:
            try:
                send_discord_message(
                    UPDATE_CHANNEL_ID,
                    message
                )

                sent_to.append("updates")
                print(f"Posted update: {post_id}")

            except requests.RequestException as error:
                print(f"Could not post to updates channel: {error}")
                errors.append(str(error))

        # Also send Lynn-related updates to the Lynn channel.
        if mentions_lynn and "lynn" not in sent_to:
            try:
                send_discord_message(
                    LYNN_CHANNEL_ID,
                    message
                )

                sent_to.append("lynn")
                print(f"Posted Lynn update: {post_id}")

            except requests.RequestException as error:
                print(f"Could not post to Lynn channel: {error}")
                errors.append(str(error))

    # Keep the history from growing indefinitely.
    if len(seen_posts) > 500:
        recent_items = list(seen_posts.items())[-500:]
        seen_posts.clear()
        seen_posts.update(recent_items)

    with open(SEEN_FILE, "w", encoding="utf-8") as file:
        json.dump(seen_posts, file, indent=2)

    save_history()

    if errors:
        raise RuntimeError(
            f"{len(errors)} Discord message(s) could not be sent."
        )

    print("Finished checking the feed.")


# -----------------------------
# SAVE POST HISTORY TO GITHUB
# -----------------------------

def save_history():
    subprocess.run(
        ["git", "config", "user.name", "github-actions[bot]"],
        check=True
    )

    subprocess.run(
        [
            "git", "config", "user.email",
            "41898282+github-actions[bot]@users.noreply.github.com"
        ],
        check=True
    )

    subprocess.run(
        ["git", "add", SEEN_FILE],
        check=True
    )

    result = subprocess.run(
        ["git", "diff", "--cached", "--quiet"]
    )

    if result.returncode == 0:
        print("No new post history to save.")
        return

    if result.returncode != 1:
        raise RuntimeError("Could not check Git changes.")

    subprocess.run(
        ["git", "commit", "-m", "Update sent post history"],
        check=True
    )

    subprocess.run(
        ["git", "push"],
        check=True
    )

    print("Post history saved to GitHub.")


# -----------------------------
# START THE BOT
# -----------------------------

if __name__ == "__main__":
    check_feed()
