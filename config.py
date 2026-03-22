import os
from dotenv import load_dotenv

load_dotenv()

CHANNEL_ID = "@osu_project"
DB_FILE = "users.db"

TG_BOT_TOKEN = os.getenv("TG_BOT_TOKEN")
OSU_CLIENT_ID = os.getenv("OSU_CLIENT_ID")
OSU_CLIENT_SECRET = os.getenv("OSU_CLIENT_SECRET")
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN")

HF_MODEL = "meta-llama/Llama-3.1-8B-Instruct"
LAST_NEWS_FILE = "last_osu_news.txt"
POSTED_NEWS_FILE = "posted_osu_news.json"
MAX_STORED_NEWS = 10
