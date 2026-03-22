from datetime import datetime, timedelta

from osu_service import get_world_top, get_country_top, get_user_info
from database import (
    get_all_users,
    update_user_ranks,
    update_last_notified_at,
    add_rank_history,
)

from news_service import (
    get_latest_osu_news,
    is_news_posted,
    add_posted_news,
    generate_russian_news_post,
)

import config


def parse_db_time(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def should_notify(last_notified_at, interval_minutes):
    if not last_notified_at:
        return True

    last_time = parse_db_time(last_notified_at)
    if not last_time:
        return True

    return datetime.utcnow() >= last_time + timedelta(minutes=interval_minutes)


async def post_rankings_to_channel(bot):
    world_top = get_world_top(limit=10)
    ru_top = get_country_top(country_code="RU", limit=10)

    world_lines = ["🏆 Топ мира по osu!:"]
    for i, player in enumerate(world_top, start=1):
        world_lines.append(f"{i}. {player['username']} — #{player['global_rank']}")

    ru_lines = ["🇷🇺 Топ России по osu!:"]
    for i, player in enumerate(ru_top, start=1):
        ru_lines.append(f"{i}. {player['username']} — global #{player['global_rank']}")

    message = "\n".join(world_lines) + "\n\n" + "\n".join(ru_lines)
    await bot.send_message(chat_id=config.CHANNEL_ID, text=message)


async def post_osu_news_to_channel(bot):
    try:
        print("NEWS JOB START")

        news_list = get_latest_osu_news()
        print("NEWS LIST SIZE:", len(news_list))

        if not news_list:
            print("NO NEWS FOUND")
            return

        next_news = None

        for news in news_list:
            if not is_news_posted(news["url"]):
                next_news = news
                break

        if not next_news:
            print("NO UNPOSTED NEWS FOUND")
            return

        print("NEXT NEWS:", next_news["url"])

        post_text = generate_russian_news_post(
            next_news["title"],
            next_news["url"],
            next_news.get("summary", "")
        )
        print("POST TEXT READY")

        await bot.send_message(
            chat_id=config.CHANNEL_ID,
            text=post_text
        )

        add_posted_news(next_news["url"])
        print("NEWS SENT TO CHANNEL")

    except Exception as e:
        print("OSU NEWS ERROR:", e)


async def send_user_updates(bot):
    users = get_all_users()

    for row in users:
        (
            telegram_id,
            osu_username,
            last_global_rank,
            last_country_rank,
            _country_code,
            update_interval_minutes,
            _top_country_code,
            _last_check_at,
            last_notified_at,
            _created_at
        ) = row

        if not should_notify(last_notified_at, update_interval_minutes):
            continue

        try:
            info = get_user_info(osu_username)

            new_global_rank = info["global_rank"]
            new_country_rank = info["country_rank"]
            new_country_code = info["country_code"]
            pp = info["pp"]

            add_rank_history(
                telegram_id=telegram_id,
                global_rank=new_global_rank,
                country_rank=new_country_rank,
                country_code=new_country_code,
                pp=pp
            )

            changed = (
                last_global_rank != new_global_rank
                or last_country_rank != new_country_rank
            )

            if changed:
                old_global = f"#{last_global_rank}" if last_global_rank else "—"
                old_country = f"#{last_country_rank}" if last_country_rank else "—"
                new_global = f"#{new_global_rank}" if new_global_rank else "—"
                new_country = f"#{new_country_rank}" if new_country_rank else "—"

                message = (
                    f"📢 Обновление по игроку {info['username']}\n\n"
                    f"PP: {pp}\n"
                    f"Мир: {old_global} → {new_global}\n"
                    f"Страна ({new_country_code}): {old_country} → {new_country}"
                )

                await bot.send_message(chat_id=telegram_id, text=message)
                update_last_notified_at(telegram_id)

            update_user_ranks(
                telegram_id=telegram_id,
                global_rank=new_global_rank,
                country_rank=new_country_rank,
                country_code=new_country_code
            )

        except Exception:
            continue




