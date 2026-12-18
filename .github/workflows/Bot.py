
import os
import json
import urllib.request
import urllib.parse
from pathlib import Path

API_URL = "https://danbooru.donmai.us/posts.json"
STATE_FILE = Path("last_post.json")

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def fetch_posts():
    params = {
        "tags": "rating:s",
        "limit": "20",
        "random": "true",
    }

    url = API_URL + "?" + urllib.parse.urlencode(params)

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "DanbooruTelegramAutopost/1.0"}
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def read_last_id():
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return int(data.get("last_id", 0))
    except (FileNotFoundError, ValueError, json.JSONDecodeError):
        return 0


def send_photo(post):
    image_url = post.get("file_url")
    post_id = post.get("id")

    if not image_url or not post_id:
        return False

    caption = f"Danbooru • Safe\nPost #{post_id}"

    endpoint = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"

    payload = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "photo": image_url,
        "caption": caption,
    }).encode("utf-8")

    req = urllib.request.Request(
        endpoint,
        data=payload,
        method="POST"
    )

    with urllib.request.urlopen(req, timeout=45) as response:
        result = json.loads(response.read().decode("utf-8"))

    return bool(result.get("ok"))


def main():
    last_id = read_last_id()
    posts = fetch_posts()

    candidates = [
        post for post in posts
        if int(post.get("id", 0)) != last_id
        and post.get("file_url")
    ]

    if not candidates:
        print("No suitable Safe-rated post found.")
        return

    post = candidates[0]

    if send_photo(post):
        STATE_FILE.write_text(
            json.dumps({"last_id": post["id"]}),
            encoding="utf-8"
        )
        print(f"Posted Safe-rated post #{post['id']}")
    else:
        raise RuntimeError("Telegram API failed.")


if __name__ == "__main__":
    main()
