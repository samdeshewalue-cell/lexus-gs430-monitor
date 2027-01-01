
import os
import json
import html
import time
import hashlib
import requests
import xml.etree.ElementTree as ET
from urllib.parse import urlencode

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

SEEN_FILE = "seen.json"
MAX_SEEN = 5000

QUERIES = [
 'site:drom.ru "Lexus GS430"',
    'site:drom.ru "Lexus GS 430"',
    'site:drom.ru "Lexus GS" "3UZ"',
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; LexusMonitor/1.0)"
}


def load_seen():
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def save_seen(seen):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen)[-MAX_SEEN:], f, ensure_ascii=False, indent=2)


def send_telegram(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    response = requests.post(
        url,
        data={
            "chat_id": CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        },
        timeout=30
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(f"Telegram error: {result}")


def search_bing(query):
    params = {
        "q": query,
        "format": "rss",
        "count": 30,
        "setlang": "ru",
        "cc": "ru"
    }
    url = "https://www.bing.com/search?" + urlencode(params)

    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()

    root = ET.fromstring(response.content)
    results = []

    for item in root.findall(".//item"):
        title = item.findtext("title", default="").strip()
        link = item.findtext("link", default="").strip()
        description = item.findtext("description", default="").strip()

        if not link:
            continue

        results.append({
            "title": title,
            "link": link,
            "description": description
        })

    return results


def main():
    seen = load_seen()
    new_seen = set(seen)
    found = []

    for query in QUERIES:
        try:
            results = search_bing(query)
            for item in results:
                link = item["link"]
                key = hashlib.sha256(link.encode("utf-8")).hexdigest()

                if key in new_seen:
                    continue

                new_seen.add(key)
                found.append(item)

            time.sleep(2)

        except Exception as error:
            print(f"Ошибка поиска [{query}]: {error}")

    for item in found:
        title = html.escape(item["title"])
        link = html.escape(item["link"], quote=True)
        description = html.escape(item["description"][:500])

        message = (
            "🚘 <b>Новое объявление Lexus GS / GS430</b>\n\n"
            f"<b>{title}</b>\n\n"
            f"{description}\n\n"
            f'<a href="{link}">Открыть объявление</a>'
        )

        try:
            send_telegram(message)
            print(f"Отправлено: {item['title']}")
            time.sleep(1)
        except Exception as error:
            print(f"Ошибка отправки: {error}")

    save_seen(new_seen)
    print(f"Найдено новых объявлений: {len(found)}")


if __name__ == "__main__":
    main()

