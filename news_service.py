import json
import os

import feedparser
from bs4 import BeautifulSoup
from huggingface_hub import InferenceClient

import config


NEWS_FEED_URL = "https://osu.ppy.sh/home/news?format=atom"


def get_latest_osu_news():
    feed = feedparser.parse(NEWS_FEED_URL)

    print("FEED STATUS:", getattr(feed, "status", "no_status"))
    print("FEED ENTRIES:", len(feed.entries))

    if not feed.entries:
        return []

    news_list = []

    for entry in feed.entries:
        title = entry.get("title", "").strip()
        url = entry.get("link", "").strip()
        summary = entry.get("summary", "").strip()

        if not title or not url:
            continue

        news_list.append({
            "title": title,
            "url": url,
            "summary": summary,
        })

    return news_list


def clean_html_summary(html_text):
    if not html_text:
        return ""

    soup = BeautifulSoup(html_text, "html.parser")

    for tag in soup(["script", "style", "img"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)
    text = " ".join(text.split())

    return text


def load_posted_news():
    if not os.path.exists(config.POSTED_NEWS_FILE):
        return []

    try:
        with open(config.POSTED_NEWS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except Exception:
        return []


def save_posted_news(news_urls):
    trimmed = news_urls[-config.MAX_STORED_NEWS:]

    with open(config.POSTED_NEWS_FILE, "w", encoding="utf-8") as f:
        json.dump(trimmed, f, ensure_ascii=False, indent=2)


def is_news_posted(url):
    posted = load_posted_news()
    return url in posted


def add_posted_news(url):
    posted = load_posted_news()

    if url not in posted:
        posted.append(url)

    save_posted_news(posted)


def generate_russian_news_post(title, url, summary=""):
    clean_summary = clean_html_summary(summary)

    if len(clean_summary) > 1200:
        clean_summary = clean_summary[:1200].rsplit(" ", 1)[0] + "..."

    try:
        print("HF GENERATION START")

        client = InferenceClient(api_key=config.HUGGINGFACE_TOKEN)

        messages = [
            {
                "role": "user",
                "content": (
                    "Ты редактор телеграм-канала про osu!.\n"
                    "Сделай краткий пересказ новости на русском языке.\n"
                    "Нельзя выдумывать факты, добавлять детали от себя, преувеличивать или писать рекламным стилем.\n"
                    "Используй только информацию из текста новости.\n"
                    "Напиши 2-4 коротких предложения, спокойно и понятно.\n\n"
                    f"Заголовок: {title}\n"
                    f"Текст новости: {clean_summary}"
                )
            }
        ]

        response = client.chat_completion(
            model=config.HF_MODEL,
            messages=messages,
            max_tokens=250,
            temperature=0.5,
        )

        russian_text = response.choices[0].message.content.strip()
        print("HF GENERATION OK")

        return (
            f"📰 {title}\n\n"
            f"{russian_text}\n\n"
            f"Подробнее: {url}"
        )

    except Exception as e:
        print("HF GENERATION ERROR:", e)

        short_summary = clean_summary
        if len(short_summary) > 350:
            short_summary = short_summary[:350].rsplit(" ", 1)[0] + "..."

        return (
            f"📰 {title}\n\n"
            f"{short_summary}\n\n"
            f"Подробнее: {url}"
        )
