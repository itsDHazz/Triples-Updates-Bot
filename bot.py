import os
import time
import requests
import feedparser
import discord

FEED_URL = "https://fxtwitter.com/triplescosmos/rss"

UPDATE_CHANNEL_ID = 1575548561364357241
LYNN_CHANNEL_ID = 1575548596735189083

POLL_INTERVAL = 300

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")

def check_feed_and_send_to_discord(client):
    feed = feedparser.parse(FEED_URL)

    for entry in reversed(feed.entries):
        post_id = entry.get("id") or entry.get("link")

        if not post_id or post_id in seen_posts:
            continue

        title = entry.get("title", "New tripleS update")
        link = entry.get("link", "")
        summary = entry.get("summary", "")

        message = f"**{title}**\n{summary}\n{link}"

        update_channel = client.get_channel(UPDATE_CHANNEL_ID)

        if update_channel:
            client.loop.create_task(update_channel.send(message))

        post_text = f"{title} {summary}".lower()

        if "lynn" in post_text or "린" in post_text:
            lynn_channel = client.get_channel(LYNN_CHANNEL_ID)

            if lynn_channel:
                client.loop.create_task(lynn_channel.send(message))

        seen_posts.add(post_id)
seen_posts = set()
intents = discord.Intents.default()

client = discord.Client(intents=intents)


@client.event
async def on_ready():
    print(f"Logged in as {client.user}")
    check_feed_and_send_to_discord(client)

        feed = feedparser.parse(FEED_URL)

    for entry in reversed(feed.entries):
        post_id = entry.get("id") or entry.get("link")

        if not post_id or post_id in seen_posts:
            continue

        title = entry.get("title", "New tripleS update")
        link = entry.get("link", "")
        summary = entry.get("summary", "")

        message = f"**{title}**\n{summary}\n{link}"

        update_channel = client.get_channel(UPDATE_CHANNEL_ID)

        if update_channel:
            client.loop.create_task(update_channel.send(message))

        post_text = f"{title} {summary}".lower()

        if "lynn" in post_text or "린" in post_text:
            lynn_channel = client.get_channel(LYNN_CHANNEL_ID)

            if lynn_channel:
                client.loop.create_task(lynn_channel.send(message))

        seen_posts.add(post_id)
