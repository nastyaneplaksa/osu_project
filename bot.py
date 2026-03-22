from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    filters,
)

import config

from database import (
    init_db,
    get_user,
    get_all_users,
    save_usernames,
    update_user_ranks,
    update_last_notified_at,
    update_update_interval,
    update_top_country_code,
    stop_tracking_user,
    add_rank_history,
    get_rank_history,
    update_update_interval,
)

from osu_service import get_user_info, get_world_top, get_country_top

from scheduler_jobs import (
    post_rankings_to_channel,
    send_user_updates,
    post_osu_news_to_channel,
)


WAITING_MAIN_NICKNAME, WAITING_NICKNAME = range(2)


def get_main_keyboard():
    keyboard = [
        ["Мой рейтинг", "Отслеживать игрока"],
        ["Сменить основной ник", "Остановить отслеживание"],
        ["Топ Россия", "Топ Мир"],
        ["Помощь", "Настройки"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def get_settings_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("30 мин", callback_data="interval_30"),
            InlineKeyboardButton("1 час", callback_data="interval_60"),
        ],
        [
            InlineKeyboardButton("3 часа", callback_data="interval_180"),
            InlineKeyboardButton("6 часов", callback_data="interval_360"),
        ],
        [
            InlineKeyboardButton("12 часов", callback_data="interval_720"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    row = get_user(update.effective_chat.id)

    if not row or not row[1]:
        await update.message.reply_text(
            "Привет! 👋\n\n"
            "Сначала отправь свой основной osu!-ник.\n"
            "Он будет использоваться в кнопке «Мой рейтинг».",
            reply_markup=ReplyKeyboardRemove()
        )
        return WAITING_MAIN_NICKNAME

    text = (
        "Привет! Я бот для отслеживания рейтинга osu!\n\n"
        "Я могу:\n"
        "• отслеживать игрока\n"
        "• показывать твой текущий рейтинг\n"
        "• присылать обновления по изменению ранга\n"
        "• показывать мировой и российский топ\n\n"
        "Нажми «Отслеживать игрока», чтобы выбрать игрока для отслеживания."
    )

    await update.message.reply_text(text, reply_markup=get_main_keyboard())
    return ConversationHandler.END


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📌 Доступные команды:\n\n"
        "/start — запустить бота\n"
        "/help — помощь\n"
        "/settings — настройки уведомлений\n\n"
        "Кнопки:\n"
        "• Отслеживать игрока — сохранить ник osu!\n"
        "• Мой рейтинг — показать текущий рейтинг\n"
        "• Топ мира — топ 10 мира\n"
        "• Топ России — топ 10 России\n"
        "• Моя история — последние изменения ранга\n"
        "• Настройки — выбрать частоту обновлений\n"
        "• Остановить отслеживание — удалить игрока из отслеживания"
    )
    await update.message.reply_text(text, reply_markup=get_main_keyboard())


async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    row = get_user(update.effective_chat.id)

    if not row:
        await update.message.reply_text(
            "Сначала добавь игрока через кнопку «Отслеживать игрока».",
            reply_markup=get_main_keyboard()
        )
        return

    current_interval = row[6]

    text = (
        "⚙️ Настройки уведомлений\n\n"
        f"Сейчас обновления проверяются каждые: {current_interval} мин.\n"
        "Выбери новую периодичность:"
    )

    await update.message.reply_text(
        text,
        reply_markup=get_settings_keyboard()
    )


async def settings_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    telegram_id = query.message.chat_id


    if data.startswith("interval_"):
        interval = int(data.split("_")[1])
        update_update_interval(telegram_id, interval)

        
        labels = {
            30: "30 минут",
            60: "1 час",
            180: "3 часа",
            360: "6 часов",
            720: "12 часов",
        }

        await query.edit_message_text(
            text=(
                "✅ Настройки сохранены.\n\n"
                f"Новая периодичность обновлений: {labels.get(interval, str(interval) + ' мин')}"
            ),
            reply_markup=get_settings_keyboard()
        )


async def ask_nickname(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Введи ник игрока в osu!:",
        reply_markup=ReplyKeyboardRemove()
    )
    return 

async def save_main_nickname(update: Update, context: ContextTypes.DEFAULT_TYPE):
    username = update.message.text.strip()

    try:
        info = get_user_info(username)
        telegram_id = update.effective_chat.id

        save_usernames(
            telegram_id=telegram_id,
            main_username=info["username"],
            tracked_username=info["username"]
        )

        update_user_ranks(
            telegram_id=telegram_id,
            global_rank=info["global_rank"],
            country_rank=info["country_rank"],
            country_code=info["country_code"]
        )

        add_rank_history(
            telegram_id=telegram_id,
            global_rank=info["global_rank"],
            country_rank=info["country_rank"],
            country_code=info["country_code"],
            pp=info["pp"]
        )

        text = (
            f"✅ Твой основной ник сохранён: {info['username']}\n\n"
            f"Теперь кнопка «Мой рейтинг» всегда будет показывать именно этого игрока.\n"
            f"Также я начал отслеживать его по умолчанию.\n\n"
            f"PP: {info['pp']}\n"
            f"Место в мире: #{info['global_rank']}\n"
            f"Место в стране ({info['country_code']}): #{info['country_rank']}"
        )

        await update.message.reply_text(text, reply_markup=get_main_keyboard())
        return ConversationHandler.END

    except Exception:
        await update.message.reply_text(
            "Не удалось найти такого игрока.\nПопробуй ещё раз ввести свой osu!-ник:",
            reply_markup=ReplyKeyboardRemove()
        )
        return WAITING_MAIN_NICKNAME
    
async def set_main_nick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Отправь свой новый основной osu!-ник.\n"
        "Я сохраню его для кнопки «Мой рейтинг».",
        reply_markup=ReplyKeyboardRemove()
    )
    return WAITING_MAIN_NICKNAME


async def save_nickname(update: Update, context: ContextTypes.DEFAULT_TYPE):
    username = update.message.text.strip()

    try:
        info = get_user_info(username)
        telegram_id = update.effective_chat.id
        row = get_user(telegram_id)

        if not row or not row[1]:
            await update.message.reply_text(
                "Сначала укажи свой основной ник через /start.",
                reply_markup=get_main_keyboard()
            )
            return ConversationHandler.END

        save_usernames(
            telegram_id=telegram_id,
            tracked_username=info["username"]
        )

        update_user_ranks(
            telegram_id=telegram_id,
            global_rank=info["global_rank"],
            country_rank=info["country_rank"],
            country_code=info["country_code"]
        )

        add_rank_history(
            telegram_id=telegram_id,
            global_rank=info["global_rank"],
            country_rank=info["country_rank"],
            country_code=info["country_code"],
            pp=info["pp"]
        )

        text = (
            f"✅ Теперь отслеживаю: {info['username']}\n"
            f"Твой основной ник для кнопки «Мой рейтинг» не изменился.\n\n"
            f"PP: {info['pp']}\n"
            f"Место в мире: #{info['global_rank']}\n"
            f"Место в стране ({info['country_code']}): #{info['country_rank']}"
        )

        await update.message.reply_text(text, reply_markup=get_main_keyboard())
        return ConversationHandler.END

    except Exception:
        await update.message.reply_text(
            "Не удалось найти такого игрока.\nПопробуй ещё раз ввести ник:",
            reply_markup=ReplyKeyboardRemove()
        )
        return WAITING_NICKNAME


async def cancel_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Отмена. Возвращаю меню.",
        reply_markup=get_main_keyboard()
    )
    return ConversationHandler.END


async def my_rating(update: Update, context: ContextTypes.DEFAULT_TYPE):
    row = get_user(update.effective_chat.id)

    if not row or not row[1]:
        await update.message.reply_text(
            "Сначала укажи свой основной ник через кнопку «Отслеживать игрока».",
            reply_markup=get_main_keyboard()
        )
        return

    osu_username = row[1]

    try:
        info = get_user_info(osu_username)

        text = (
            f"🎮 Игрок: {info['username']}\n"
            f"PP: {info['pp']}\n"
            f"Место в мире: #{info['global_rank']}\n"
            f"Место в стране ({info['country_code']}): #{info['country_rank']}"
        )

        await update.message.reply_text(text, reply_markup=get_main_keyboard())

    except Exception as e:
        await update.message.reply_text(
            f"Ошибка в my_rating: {e}",
            reply_markup=get_main_keyboard()
        )


async def my_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = get_rank_history(update.effective_chat.id, limit=10)

    if not rows:
        await update.message.reply_text(
            "История ранга пока пустая.",
            reply_markup=get_main_keyboard()
        )
        return

    lines = ["📈 Последние изменения ранга:"]
    for checked_at, global_rank, country_rank, country_code, pp in rows:
        lines.append(
            f"{checked_at} | PP: {pp} | Мир: #{global_rank} | {country_code}: #{country_rank}"
        )

    await update.message.reply_text(
        "\n".join(lines),
        reply_markup=get_main_keyboard()
    )


async def top_world(update: Update, context: ContextTypes.DEFAULT_TYPE):
    top_players = get_world_top(limit=10)

    lines = ["🌍 Топ мира по osu!:"]
    for i, player in enumerate(top_players, start=1):
        lines.append(f"{i}. {player['username']} — #{player['global_rank']}")

    await update.message.reply_text("\n".join(lines), reply_markup=get_main_keyboard())


async def top_ru(update: Update, context: ContextTypes.DEFAULT_TYPE):
    top_players = get_country_top(country_code="RU", limit=10)

    lines = ["🇷🇺 Топ России по osu!:"]
    for i, player in enumerate(top_players, start=1):
        lines.append(f"{i}. {player['username']} — global #{player['global_rank']}")

    await update.message.reply_text("\n".join(lines), reply_markup=get_main_keyboard())


async def stop_tracking(update: Update, context: ContextTypes.DEFAULT_TYPE):
    row = get_user(update.effective_chat.id)

    if not row:
        await update.message.reply_text(
            "У тебя нет активного отслеживания.",
            reply_markup=get_main_keyboard()
        )
        return

    stop_tracking_user(update.effective_chat.id)
    await update.message.reply_text(
        "Отслеживание отключено.",
        reply_markup=get_main_keyboard()
    )


async def text_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    print("TEXT ROUTER GOT:", repr(text))

    if text == "Мой рейтинг":
        print("GO TO my_rating")
        await my_rating(update, context)
    elif text == "Топ мира":
        print("GO TO top_world")
        await top_world(update, context)
    elif text == "Топ России":
        print("GO TO top_ru")
        await top_ru(update, context)
    elif text == "Остановить отслеживание":
        print("GO TO stop_tracking")
        await stop_tracking(update, context)
    elif text == "Настройки":
        print("GO TO settings")
        await settings_command(update, context)
    elif text == "Помощь":
        print("GO TO help")
        await help_command(update, context)
    elif text == "Моя история":
        print("GO TO history")
        await my_history(update, context)
    else:
        print("UNKNOWN TEXT")
        await update.message.reply_text(
            f"Неизвестная кнопка: {text}",
            reply_markup=get_main_keyboard()
        )

async def track_player_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    row = get_user(update.effective_chat.id)

    if not row or not row[1]:
        await update.message.reply_text(
            "Сначала укажи свой основной ник через /start.",
            reply_markup=ReplyKeyboardRemove()
        )
        return WAITING_MAIN_NICKNAME

    await update.message.reply_text(
        "Введите ник игрока, которого хочешь отслеживать:",
        reply_markup=ReplyKeyboardRemove()
    )
    return WAITING_NICKNAME


async def scheduled_channel_post(context: ContextTypes.DEFAULT_TYPE):
    await post_rankings_to_channel(context.bot)


async def scheduled_user_updates(context: ContextTypes.DEFAULT_TYPE):
    await send_user_updates(context.bot)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    print("GLOBAL ERROR:", context.error)


async def scheduled_osu_news(context: ContextTypes.DEFAULT_TYPE):
    await post_osu_news_to_channel(context.bot)

async def post_news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Пробую отправить новость в канал...")
    await post_osu_news_to_channel(context.bot)
    await update.message.reply_text("Готово. Проверь канал и терминал.")

def main():
    init_db()

    app = Application.builder().token(config.TG_BOT_TOKEN).build()

    nickname_conversation = ConversationHandler(
    entry_points=[
        CommandHandler("start", start),
        CommandHandler("setmainnick", set_main_nick),
        MessageHandler(filters.Regex("^Отслеживать игрока$"), track_player_start),
        MessageHandler(filters.Regex("^Сменить основной ник$"), set_main_nick),
    ],
    states={
        WAITING_MAIN_NICKNAME: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, save_main_nickname)
        ],
        WAITING_NICKNAME: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, save_nickname)
        ],
    },
    fallbacks=[],
    allow_reentry=True,
)


    app.add_handler(nickname_conversation)
    
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("settings", settings_command))
    app.add_handler(CommandHandler("postnews", post_news))

    app.add_handler(CallbackQueryHandler(settings_callback, pattern="^interval_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_router))
    app.add_error_handler(error_handler)

    # app.job_queue.run_repeating(scheduled_channel_post, interval=86400, first=10)
    app.job_queue.run_repeating(scheduled_osu_news, interval=86400, first=30)
    app.job_queue.run_repeating(scheduled_user_updates, interval=600, first=20)


    #app.add_handler(CommandHandler("testnews", test_news))


    print("Бот запущен...")
    app.run_polling()


if __name__ == "__main__":
    main()

