import os
import json
import re
import logging
from telegram import (
    ReplyKeyboardMarkup,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# 🔒 البيانات الأساسية
TOKEN = "8065032361:AAHQlqU1STwoFleV3D7HJkfj9CXLk0MIvsk"
CHANNEL_USERNAME = "@YourChannelUsername"  # غيّر هذا لمعرّف قناتك

VIDEO_DATABASE = {}
STATS = {
    "users": set(),
    "usernames": set(),
    "searches": 0,
    "search_users": set(),
    "new_videos": 0,
    "video_authors": set()
}

# 📁 تحميل قاعدة البيانات التلقائية من ملف JSON
def load_database():
    global VIDEO_DATABASE
    if os.path.exists("video_database.json"):
        try:
            with open("video_database.json", "r", encoding="utf-8") as f:
                VIDEO_DATABASE = json.load(f)
        except Exception as e:
            logger.error(f"خطأ في تحميل قاعدة البيانات: {e}")
            VIDEO_DATABASE = {}

def save_database():
    try:
        with open("video_database.json", "w", encoding="utf-8") as f:
            json.dump(VIDEO_DATABASE, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"خطأ في حفظ قاعدة البيانات: {e}")

load_database()

def normalize_digits(text: str) -> str:
    """تحويل الأرقام العربية إلى إنجليزية لضمان مطابقة الأسئلة"""
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    english_digits = "0123456789"
    return text.translate(str.maketrans(arabic_digits, english_digits))

async def send_media_file(update: Update, context: ContextTypes.DEFAULT_TYPE, video_id: str, caption_text: str):
    """إرسال الفيديو مع إمكانية التحويل التلقائي لـ Document في حال الفشل"""
    try:
        await context.bot.send_video(
            chat_id=update.effective_chat.id,
            video=video_id,
            caption=caption_text
        )
    except Exception as e:
        logger.warning(f"فشل الإرسال كـ Video، جاري المحاولة كـ Document: {e}")
        try:
            await context.bot.send_document(
                chat_id=update.effective_chat.id,
                document=video_id,
                caption=caption_text
            )
        except Exception as ex:
            logger.error(f"فشل إرسال الملف كاملاً: {ex}")
            await update.message.reply_text("⚠️ تعذر إرسال فيديو السؤال.")

# ----------------- أجزاء الخاصة (المستخدمين + القوائم التفاعلية) -----------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    STATS["users"].add(user.id)
    STATS["usernames"].add(user.username or str(user.id))

    keyboard = [
        ["🧬 أحياء - كتاب الامتحان"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    
    welcome_text = (
        "✨ أهلاً بك في بوت إجابات كتاب الامتحان - أحياء ✨\n\n"
        "اختر من القائمة بالأسفل للبدء:"
    )
    await update.message.reply_text(welcome_text, reply_markup=reply_markup)

async def handle_private_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    raw_text = update.message.text.strip()
    text = normalize_digits(raw_text)

    # 1️⃣ القائمة الرئيسية
    if text in ["🧬 أحياء - كتاب الامتحان", "🔙 الفصول"]:
        keyboard = [
            ["الفصل الأول: الدعامة والحركة"],
            ["الفصل الثاني: التنسيق الهرموني"]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        await update.message.reply_text("اختر الفصل الدراسي:", reply_markup=reply_markup)

    # 2️⃣ اختيار الفصل
    elif text in ["الفصل الأول: الدعامة والحركة", "🔙 الدروس"]:
        keyboard = [
            ["الدرس الأول", "الدرس الثاني"],
            ["🔙 الفصول"]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        await update.message.reply_text("اختر الدرس:", reply_markup=reply_markup)

    # 3️⃣ اختيار الدرس
    elif text in ["الدرس الأول", "🔙 أنواع الأسئلة"]:
        keyboard = [
            ["أسئلة اختيار من متعدد", "أسئلة مقالية"],
            ["🔙 الدروس"]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        await update.message.reply_text("اختر نوع الأسئلة:", reply_markup=reply_markup)

    # 4️⃣ اختيار نوع الأسئلة
    elif text in ["أسئلة اختيار من متعدد", "🔙 نطاق الأسئلة"]:
        keyboard = [
            ["من سؤال 1 إلى 20"],
            ["من سؤال 21 إلى 40"],
            ["🔙 أنواع الأسئلة"]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        await update.message.reply_text("اختر نطاق الأسئلة:", reply_markup=reply_markup)

    # 5️⃣ عند اختيار نطاق الأسئلة
    elif text in ["من سؤال 1 إلى 20", "من سؤال 21 إلى 40"]:
        keyboard = [
            ["🔙 نطاق الأسئلة", "القائمة الرئيسية 🏠"]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        await update.message.reply_text("ادخل رقم السؤال:", reply_markup=reply_markup)

    elif text == "القائمة الرئيسية 🏠":
        await start(update, context)

    # 6️⃣ البحث في قاعدة البيانات وإرسال الفيديو
    else:
        STATS["searches"] += 1
        STATS["search_users"].add(user.username or str(user.id))

        clean_num = re.sub(r'[^\d]', '', text)
        video_id = VIDEO_DATABASE.get(clean_num) or VIDEO_DATABASE.get(text) or VIDEO_DATABASE.get(raw_text)

        if video_id:
            caption_str = f"🎥 إجابة السؤال رقم ({clean_num if clean_num else raw_text}) - أحياء"
            await send_media_file(update, context, video_id, caption_str)
        else:
            if clean_num or raw_text.startswith("سؤال"):
                await update.message.reply_text(f"⏳ جاري رفع فيديو السؤال رقم ({clean_num if clean_num else raw_text}) قريباً.")
            else:
                await update.message.reply_text("يرجى اختيار عنصر من القائمة أو كتابة رقم السؤال.")

# ----------------- أجهزة القناة (الرفع والتفاعل بالأزرار) -----------------

async def save_channel_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    post = update.channel_post
    if post and post.video:
        file_id = post.video.file_id
        context.chat_data["pending_file_id"] = file_id

        author = "مجهول/القناة"
        if post.from_user:
            author = post.from_user.username or str(post.from_user.id)
        elif post.author_signature:
            author = post.author_signature

        STATS["video_authors"].add(author)
        await post.reply_text("📌 اكتب رقم السؤال لهذا الفيديو:")

async def save_channel_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    post = update.channel_post
    if post and "pending_file_id" in context.chat_data:
        file_id = context.chat_data.pop("pending_file_id")
        raw_text = post.text.strip()
        question_num = normalize_digits(re.sub(r'[^\d]', '', raw_text))

        if not question_num:
            await post.reply_text("⚠️ من فضلك اكتب رقم صحيح (مثال: 12).")
            return

        VIDEO_DATABASE[question_num] = file_id
        save_database()

        STATS["new_videos"] += 1

        # زر شفاف لإمكانية الحذف المباشر من القناة
        keyboard = [
            [InlineKeyboardButton(f"🗑️ حذف سؤال {question_num} من القاعدة", callback_data=f"del_{question_num}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await post.reply_text(
            f"✅ تم حفظ فيديو سؤال {question_num} بنجاح في قاعدة البيانات.",
            reply_markup=reply_markup
        )

# ----------------- أوامر الحذف والتفاعل مع الأزرار -----------------

async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """حذف سؤال عبر أمر /del أو /delete"""
    if not context.args:
        await update.message.reply_text("⚠️ يرجى كتابة رقم السؤال بعد الأمر.\nمثال: `/del 12`", parse_mode="Markdown")
        return

    raw_num = context.args[0].strip()
    q_num = normalize_digits(re.sub(r'[^\d]', '', raw_num))

    if q_num in VIDEO_DATABASE:
        del VIDEO_DATABASE[q_num]
        save_database()
        await update.message.reply_text(f"✅ تم حذف فيديو السؤال رقم ({q_num}) من قاعدة البيانات.")
    else:
        await update.message.reply_text(f"❌ السؤال رقم ({q_num}) غير موجود في قاعدة البيانات.")

async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة أزرار الحذف الشفافة داخل القناة"""
    query = update.callback_query
    await query.answer()

    data = query.data
    if data.startswith("del_"):
        q_num = data.replace("del_", "")
        if q_num in VIDEO_DATABASE:
            del VIDEO_DATABASE[q_num]
            save_database()
            await query.edit_message_text(f"🗑️ تم حذف سؤال ({q_num}) بنجاح من قاعدة البيانات.")
        else:
            await query.edit_message_text(f"⚠️ سؤال ({q_num}) محذوف بالفعل أو غير موجود.")

# ----------------- التقرير اليومي الإحصائي -----------------

async def daily_report(context: ContextTypes.DEFAULT_TYPE):
    users_count = len(STATS["users"])
    searches_count = STATS["searches"]
    new_videos = STATS["new_videos"]

    usernames_str = ", ".join(STATS["usernames"]) if STATS["usernames"] else "لا يوجد"
    search_users_str = ", ".join(STATS["search_users"]) if STATS["search_users"] else "لا يوجد"
    authors_str = ", ".join(STATS["video_authors"]) if STATS["video_authors"] else "لا يوجد"

    report = (
        f"📊 تقرير يومي:\n"
        f"- عدد المستخدمين: {users_count}\n"
        f"- أسماء المستخدمين: {usernames_str}\n"
        f"- عدد عمليات البحث: {searches_count}\n"
        f"- أسماء الباحثين: {search_users_str}\n"
        f"- عدد الفيديوهات الجديدة: {new_videos}\n"
        f"- ناشري الفيديوهات: {authors_str}"
    )

    try:
        await context.bot.send_message(chat_id=CHANNEL_USERNAME, text=report)
    except Exception as e:
        logger.error(f"فشل إرسال التقرير اليومي للقناة: {e}")

    STATS["searches"] = 0
    STATS["search_users"].clear()
    STATS["new_videos"] = 0
    STATS["video_authors"].clear()

# ----------------- التشغيل الرئيسي -----------------

def main():
    app = Application.builder().token(TOKEN).build()

    # 1️⃣ معالجة أمر الحذف
    app.add_handler(CommandHandler(["del", "delete"], delete_command))

    # 2️⃣ معالجة الخاصة (المحادثات المباشرة للمستخدمين)
    app.add_handler(CommandHandler("start", start, filters=filters.ChatType.PRIVATE))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE, handle_private_message))

    # 3️⃣ معالجة منشورات القناة والتفاعل
    app.add_handler(MessageHandler(filters.ChatType.CHANNEL & filters.VIDEO, save_channel_video))
    app.add_handler(MessageHandler(filters.ChatType.CHANNEL & filters.TEXT & ~filters.COMMAND, save_channel_number))
    
    # 4️⃣ معالجة الأزرار الشفافة
    app.add_handler(CallbackQueryHandler(handle_callback_query))

    # 5️⃣ التقرير اليومي الدوري
    if app.job_queue:
        app.job_queue.run_repeating(daily_report, interval=86400, first=10)

    print("🚀 تم تشغيل البوت بنجاح مع خيارات الحذف والأزرار الشفافة...")
    app.run_polling()

if __name__ == "__main__":
    main()
