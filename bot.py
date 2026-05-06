"""
GeoWork Bot — биржа вакансий и фриланса для Грузии
Версия: 1.1 (исправленная)
Библиотека: python-telegram-bot==21.x
"""

import logging
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)

# ─── Настройки ────────────────────────────────────────────────────────────────
# ИСПРАВЛЕНО: токен берётся из переменной окружения по имени, не хардкодится
BOT_TOKEN = os.environ.get("BOT_TOKEN")
# ИСПРАВЛЕНО: CHANNEL_ID кастуется в int, так как Telegram API требует число
CHANNEL_ID = int(os.environ.get("CHANNEL_ID", "-1003596536418"))
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7423378154"))

if not BOT_TOKEN:
    raise ValueError("Переменная окружения BOT_TOKEN не задана!")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)

# ─── Состояния диалога ────────────────────────────────────────────────────────
(
    CHOOSING_ROLE,
    JOB_TITLE, JOB_CATEGORY, JOB_FORMAT, JOB_SALARY, JOB_DESCRIPTION, JOB_CONTACT,
    RESUME_NAME, RESUME_CATEGORY, RESUME_SKILLS, RESUME_SALARY, RESUME_CONTACT,
) = range(12)

CATEGORIES = [
    "💻 IT / Разработка",
    "🎨 Дизайн / Творчество",
    "📊 Маркетинг / SMM",
    "📝 Переводы / Копирайтинг",
    "🏠 Строительство / Ремонт",
    "🍽 Рестораны / Сервис",
    "📚 Образование / Репетиторство",
    "💼 Офис / Администрирование",
    "🚗 Транспорт / Доставка",
    "🔧 Другое",
]

FORMATS = ["🏢 Офис", "🏠 Удалённо", "🔄 Гибрид"]


# ─── Вспомогательная функция ──────────────────────────────────────────────────
def get_username(user) -> str:
    """ИСПРАВЛЕНО: безопасное получение username — у части пользователей его нет"""
    if user.username:
        return f"@{user.username}"
    return f"id:{user.id}"


# ─── /start ───────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📢 Разместить вакансию", callback_data="post_job")],
        [InlineKeyboardButton("👤 Разместить резюме", callback_data="post_resume")],
        [InlineKeyboardButton("🔍 Смотреть вакансии", url="https://t.me/geoworkbot_channel")],
    ]
    await update.message.reply_text(
        "👋 Добро пожаловать в *GeoWork Bot*!\n\n"
        "Работа и фриланс в Грузии — на русском, английском и грузинском.\n\n"
        "Что хочешь сделать?",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )
    return CHOOSING_ROLE


# ─── Публикация вакансии ──────────────────────────────────────────────────────
async def post_job_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "📋 *Название должности:*\n\nНапример: Python-разработчик, SMM-менеджер, Переводчик...",
        parse_mode="Markdown"
    )
    return JOB_TITLE

async def job_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["job_title"] = update.message.text
    keyboard = [[InlineKeyboardButton(cat, callback_data=f"cat_{i}")] for i, cat in enumerate(CATEGORIES)]
    await update.message.reply_text(
        "📂 *Выбери категорию:*",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )
    return JOB_CATEGORY

async def job_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    idx = int(query.data.split("_")[1])
    context.user_data["job_category"] = CATEGORIES[idx]
    keyboard = [[InlineKeyboardButton(f, callback_data=f"fmt_{i}")] for i, f in enumerate(FORMATS)]
    await query.edit_message_text(
        "🏢 *Формат работы:*",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )
    return JOB_FORMAT

async def job_format(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    idx = int(query.data.split("_")[1])
    context.user_data["job_format"] = FORMATS[idx]
    await query.edit_message_text(
        "💰 *Зарплата / Бюджет:*\n\nНапример: 1500 GEL, 500-800$, По договорённости",
        parse_mode="Markdown"
    )
    return JOB_SALARY

async def job_salary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["job_salary"] = update.message.text
    await update.message.reply_text(
        "📝 *Описание вакансии:*\n\nЧто нужно делать? Какие требования? (2-5 предложений)",
        parse_mode="Markdown"
    )
    return JOB_DESCRIPTION

async def job_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["job_description"] = update.message.text
    await update.message.reply_text(
        "📞 *Контакт для связи:*\n\nTelegram @username, email или номер телефона",
        parse_mode="Markdown"
    )
    return JOB_CONTACT

async def job_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["job_contact"] = update.message.text
    d = context.user_data

    post_text = (
        f"🆕 *ВАКАНСИЯ*\n\n"
        f"💼 *{d['job_title']}*\n"
        f"📂 {d['job_category']}\n"
        f"🏢 {d['job_format']}\n"
        f"💰 {d['job_salary']}\n\n"
        f"📝 {d['job_description']}\n\n"
        f"📞 Контакт: {d['job_contact']}\n\n"
        f"#вакансия #работа #Грузия #Тбилиси"
    )

    # ИСПРАВЛЕНО: обёртка в try/except — если бот не админ канала, не упадём
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text=post_text, parse_mode="Markdown")
        # ИСПРАВЛЕНО: безопасный username
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"✅ Новая вакансия от {get_username(update.message.from_user)}:\n\n{post_text}",
            parse_mode="Markdown"
        )
        await update.message.reply_text(
            "✅ *Вакансия опубликована!*\n\n"
            "Она уже видна всем подписчикам канала.\n\n"
            "Хочешь разместить ещё? Нажми /start",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Ошибка публикации вакансии: {e}")
        await update.message.reply_text(
            "❌ Ошибка при публикации. Убедись, что бот добавлен в канал как администратор.\n"
            "Попробуй снова — /start"
        )

    return ConversationHandler.END


# ─── Публикация резюме ────────────────────────────────────────────────────────
async def post_resume_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "👤 *Как тебя зовут?*\n\nВведи имя и фамилию (или псевдоним):",
        parse_mode="Markdown"
    )
    return RESUME_NAME

async def resume_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["resume_name"] = update.message.text
    keyboard = [[InlineKeyboardButton(cat, callback_data=f"rcat_{i}")] for i, cat in enumerate(CATEGORIES)]
    await update.message.reply_text(
        "📂 *Твоя сфера:*",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )
    return RESUME_CATEGORY

async def resume_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    idx = int(query.data.split("_")[1])
    context.user_data["resume_category"] = CATEGORIES[idx]
    await query.edit_message_text(
        "🛠 *Твои навыки и опыт:*\n\nКратко, 2-4 предложения. Что умеешь? Сколько лет опыта?",
        parse_mode="Markdown"
    )
    return RESUME_SKILLS

async def resume_skills(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["resume_skills"] = update.message.text
    await update.message.reply_text(
        "💰 *Желаемая зарплата:*\n\nНапример: от 1000 GEL, 500$/проект, По договорённости",
        parse_mode="Markdown"
    )
    return RESUME_SALARY

async def resume_salary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["resume_salary"] = update.message.text
    await update.message.reply_text(
        "📞 *Контакт для связи:*\n\nTelegram @username, email или номер",
        parse_mode="Markdown"
    )
    return RESUME_CONTACT

async def resume_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["resume_contact"] = update.message.text
    d = context.user_data

    post_text = (
        f"👤 *РЕЗЮМЕ*\n\n"
        f"🙋 *{d['resume_name']}*\n"
        f"📂 {d['resume_category']}\n"
        f"💰 {d['resume_salary']}\n\n"
        f"🛠 {d['resume_skills']}\n\n"
        f"📞 Контакт: {d['resume_contact']}\n\n"
        f"#резюме #ищуработу #Грузия #Тбилиси"
    )

    # ИСПРАВЛЕНО: обёртка в try/except + безопасный username
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text=post_text, parse_mode="Markdown")
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"✅ Новое резюме от {get_username(update.message.from_user)}:\n\n{post_text}",
            parse_mode="Markdown"
        )
        await update.message.reply_text(
            "✅ *Резюме опубликовано!*\n\n"
            "Работодатели уже могут тебя найти.\n\n"
            "Нажми /start чтобы вернуться в меню.",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Ошибка публикации резюме: {e}")
        await update.message.reply_text(
            "❌ Ошибка при публикации. Убедись, что бот добавлен в канал как администратор.\n"
            "Попробуй снова — /start"
        )

    return ConversationHandler.END


# ─── Отмена ───────────────────────────────────────────────────────────────────
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Отменено. Нажми /start чтобы начать заново.")
    return ConversationHandler.END


# ─── Запуск ───────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            CallbackQueryHandler(post_job_start, pattern="^post_job$"),
            CallbackQueryHandler(post_resume_start, pattern="^post_resume$"),
        ],
        states={
            CHOOSING_ROLE: [
                CallbackQueryHandler(post_job_start, pattern="^post_job$"),
                CallbackQueryHandler(post_resume_start, pattern="^post_resume$"),
            ],
            JOB_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, job_title)],
            JOB_CATEGORY: [CallbackQueryHandler(job_category, pattern="^cat_")],
            JOB_FORMAT: [CallbackQueryHandler(job_format, pattern="^fmt_")],
            JOB_SALARY: [MessageHandler(filters.TEXT & ~filters.COMMAND, job_salary)],
            JOB_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, job_description)],
            JOB_CONTACT: [MessageHandler(filters.TEXT & ~filters.COMMAND, job_contact)],
            RESUME_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, resume_name)],
            RESUME_CATEGORY: [CallbackQueryHandler(resume_category, pattern="^rcat_")],
            RESUME_SKILLS: [MessageHandler(filters.TEXT & ~filters.COMMAND, resume_skills)],
            RESUME_SALARY: [MessageHandler(filters.TEXT & ~filters.COMMAND, resume_salary)],
            RESUME_CONTACT: [MessageHandler(filters.TEXT & ~filters.COMMAND, resume_contact)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )

    app.add_handler(conv_handler)

    print("🚀 GeoWork Bot запущен!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()