import sqlite3
import random
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from groq import Groq

import os

TOKEN = os.getenv("TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = Groq(api_key=GROQ_API_KEY)


async def ask_ai(system_text, user_text):
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_text},
                {"role": "user", "content": user_text}
            ]
        )
        return response.choices[0].message.content

    except Exception as e:
        print("AI ERROR:", e)
        return "Қазір AI жауап бере алмай тұр. Біраздан соң қайталап көріңіз 🌱"


def db():
    conn = sqlite3.connect("demeumath.db")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            name TEXT,
            role TEXT,
            pearls INTEGER DEFAULT 0,
            games INTEGER DEFAULT 0,
            weakness TEXT DEFAULT 'Әлі анықталмады',
            last_active TEXT
        )
    """)

    conn.commit()
    conn.close()


def add_user(user_id, name):
    conn = sqlite3.connect("demeumath.db")
    cur = conn.cursor()

    cur.execute("""
        INSERT OR IGNORE INTO users
        (user_id, name, pearls, games, last_active)
        VALUES (?, ?, 0, 0, ?)
    """, (
        user_id,
        name,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))

    conn.commit()
    conn.close()


def update_role(user_id, role):
    conn = sqlite3.connect("demeumath.db")
    cur = conn.cursor()

    cur.execute(
        "UPDATE users SET role=? WHERE user_id=?",
        (role, user_id)
    )

    conn.commit()
    conn.close()


def get_user(user_id):
    conn = sqlite3.connect("demeumath.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM users WHERE user_id=?",
        (user_id,)
    )

    user = cur.fetchone()
    conn.close()
    return user


def add_progress(user_id, pearls, weakness):
    conn = sqlite3.connect("demeumath.db")
    cur = conn.cursor()

    cur.execute("""
        UPDATE users
        SET pearls = pearls + ?,
            games = games + 1,
            weakness = ?,
            last_active = ?
        WHERE user_id = ?
    """, (
        pearls,
        weakness,
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        user_id
    ))

    conn.commit()
    conn.close()


def start_button():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 Бастау", callback_data="begin")]
    ])


def role_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👦 Мен баламын", callback_data="child")],
        [InlineKeyboardButton("👨‍👩‍👧 Мен ата-анамын", callback_data="parent")]
    ])


def child_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎮 Ойындар", callback_data="games")],
        [InlineKeyboardButton("🎯 Daily Quest", callback_data="daily")],
        [InlineKeyboardButton("🏆 Achievement", callback_data="achievement")],
        [InlineKeyboardButton("💎 Інжулерім", callback_data="pearls")],
        [InlineKeyboardButton("💙 Психолог қолдауы", callback_data="child_ai")]
    ])


def parent_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Прогресс", callback_data="progress")],
        [InlineKeyboardButton("🧠 Диагностика", callback_data="diagnostic")],
        [InlineKeyboardButton("🤖 AI көмекші", callback_data="parent_ai")],
        [InlineKeyboardButton("🔔 Reminder", callback_data="reminder")]
    ])


def games_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🚢 Кемені жеткіз", callback_data="game_counting")],
        [InlineKeyboardButton("🧠 Memory Pearl", callback_data="game_memory")],
        [InlineKeyboardButton("🌊 Сан сызығы", callback_data="game_numberline")],
        [InlineKeyboardButton("🔢 Заңдылықты тап", callback_data="game_pattern")],
        [InlineKeyboardButton("🐠 Салыстыру", callback_data="game_compare")],
        [InlineKeyboardButton("⬅️ Артқа", callback_data="child_back")]
    ])


def answer_menu(options):
    keyboard = []
    for option in options:
        keyboard.append([
            InlineKeyboardButton(str(option), callback_data=f"answer_{option}")
        ])
    keyboard.append([InlineKeyboardButton("⬅️ Ойындар", callback_data="games")])
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    add_user(user.id, user.first_name)

    await update.message.reply_text(
        "🌊 DemeuMATH-қа қош келдің!\n\n"
        "Ойын арқылы математиканы үйренеміз 💎\n\n"
        "Бастау үшін кнопканы бас 👇",
        reply_markup=start_button()
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    data = query.data

    if data == "begin":
        await query.edit_message_text(
            "Сіз кімсіз?",
            reply_markup=role_menu()
        )

    elif data == "child":
        update_role(user_id, "child")
        await query.edit_message_text(
            "👦 Бала режимі қосылды!\n\n"
            "Ойын ойна, інжу жина, өз темпіңмен үйрен 🌊",
            reply_markup=child_menu()
        )

    elif data == "parent":
        update_role(user_id, "parent")
        await query.edit_message_text(
            "👨‍👩‍👧 Ата-ана режимі қосылды!",
            reply_markup=parent_menu()
        )

    elif data == "games":
        context.user_data.clear()
        await query.edit_message_text(
            "🎮 Ойын таңда:",
            reply_markup=games_menu()
        )

    elif data == "game_counting":
        a = random.randint(2, 15)
        b = random.randint(1, 10)
        correct = a + b

        options = [correct, correct + 1, correct - 1, correct + 2]
        options = list(set(options))
        random.shuffle(options)

        context.user_data.clear()
        context.user_data["game_answer"] = str(correct)
        context.user_data["pearls"] = 15
        context.user_data["weakness"] = "Санау дағдысын дамыту керек"

        await query.edit_message_text(
            f"🚢 Кемені жеткіз\n\n"
            f"Кемеде {a} інжу болды.\n"
            f"Тағы {b} інжу қосылды.\n\n"
            f"Барлығы қанша інжу болды?",
            reply_markup=answer_menu(options)
        )

    elif data == "game_memory":
        nums = [random.randint(1, 9) for _ in range(3)]
        correct = "".join(map(str, nums))

        wrong1 = correct[::-1]
        wrong2 = "".join(map(str, nums[1:] + nums[:1]))
        wrong3 = "".join(str(random.randint(1, 9)) for _ in range(3))

        options = list(set([correct, wrong1, wrong2, wrong3]))
        random.shuffle(options)

        context.user_data.clear()
        context.user_data["game_answer"] = correct
        context.user_data["pearls"] = 20
        context.user_data["weakness"] = "Есте сақтау дағдысын дамыту керек"

        await query.edit_message_text(
            f"🧠 Memory Pearl\n\n"
            f"Мына сандарды есте сақта:\n\n"
            f"{'  '.join(map(str, nums))}\n\n"
            f"Дұрыс тізбекті таңда:",
            reply_markup=answer_menu(options)
        )

    elif data == "game_numberline":
        correct = random.randint(1, 20)

        options = [correct, correct + 1, correct - 1, correct + 2]
        options = [x for x in options if 1 <= x <= 20]
        options = list(set(options))
        random.shuffle(options)

        context.user_data.clear()
        context.user_data["game_answer"] = str(correct)
        context.user_data["pearls"] = 20
        context.user_data["weakness"] = "Сан сызығын дамыту керек"

        await query.edit_message_text(
            f"🌊 Сан сызығы\n\n"
            f"0 — 20 аралығындағы сан: {correct}\n\n"
            f"Дұрыс санды таңда:",
            reply_markup=answer_menu(options)
        )

    elif data == "game_pattern":
        start_num = random.randint(1, 5)
        step = random.randint(2, 5)

        seq = [
            start_num,
            start_num + step,
            start_num + step * 2,
            start_num + step * 3
        ]

        correct = start_num + step * 4

        options = [correct, correct + step, correct - step, correct + 1]
        options = list(set(options))
        random.shuffle(options)

        context.user_data.clear()
        context.user_data["game_answer"] = str(correct)
        context.user_data["pearls"] = 25
        context.user_data["weakness"] = "Заңдылықты табу дағдысын дамыту керек"

        await query.edit_message_text(
            f"🔢 Заңдылықты тап\n\n"
            f"{seq[0]}, {seq[1]}, {seq[2]}, {seq[3]}, ?\n\n"
            f"Келесі санды таңда:",
            reply_markup=answer_menu(options)
        )

    elif data == "game_compare":
        a = random.randint(1, 30)
        b = random.randint(1, 30)

        while a == b:
            b = random.randint(1, 30)

        correct = ">" if a > b else "<"

        context.user_data.clear()
        context.user_data["game_answer"] = correct
        context.user_data["pearls"] = 15
        context.user_data["weakness"] = "Сандарды салыстыруды дамыту керек"

        await query.edit_message_text(
            f"🐠 Салыстыру\n\n"
            f"{a} ? {b}\n\n"
            f"Дұрыс таңбаны таңда:",
            reply_markup=answer_menu([">", "<"])
        )

    elif data.startswith("answer_"):
        selected = data.replace("answer_", "")
        correct = context.user_data.get("game_answer")
        pearls = context.user_data.get("pearls", 10)
        weakness = context.user_data.get("weakness", "Әлі анықталмады")

        if correct is None:
            await query.edit_message_text(
                "Ойын табылмады. Қайтадан ойын таңда 🌊",
                reply_markup=games_menu()
            )
            return

        if selected == correct:
            add_progress(user_id, pearls, weakness)
            text = (
                f"✅ Дұрыс!\n\n"
                f"+{pearls} інжу 💎 қосылды!"
            )
        else:
            text = (
                f"❌ Қате емес, бұл үйрену процесі 🌱\n\n"
                f"Дұрыс жауап: {correct}"
            )

        context.user_data.clear()

        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🎮 Тағы ойын ойнау", callback_data="games")],
                [InlineKeyboardButton("👦 Бала менюі", callback_data="child_back")]
            ])
        )

    elif data == "daily":
        await query.edit_message_text(
            "🎯 Бүгінгі миссия:\n\n"
            "• 1 санау ойыны\n"
            "• 1 memory ойыны\n"
            "• 1 заңдылық ойыны\n\n"
            "Ойынды таңда да, інжу жина 💎",
            reply_markup=games_menu()
        )

    elif data == "achievement":
        user = get_user(user_id)
        games = user[4]

        if games >= 10:
            text = "🏆 Сен — DemeuMATH чемпионысың!"
        elif games >= 5:
            text = "🏆 Achievement unlocked!\n\n🌊 Сан капитаны"
        elif games >= 1:
            text = "🏆 Achievement unlocked!\n\n💎 Алғашқы маржан"
        else:
            text = "🏆 Әзірге achievement жоқ.\n\nАлдымен бір ойын ойна 🌱"

        await query.edit_message_text(
            text,
            reply_markup=child_menu()
        )

    elif data == "pearls":
        user = get_user(user_id)

        await query.edit_message_text(
            f"💎 Сенің інжулерің: {user[3]}",
            reply_markup=child_menu()
        )

    elif data == "child_ai":
        context.user_data.clear()
        context.user_data["child_ai"] = True

        await query.edit_message_text(
            "💙 DemeuMATH психологынан қолдау\n\n"
            "Маған не сезіп тұрғаныңды жаз 🌱"
        )

    elif data == "progress":
        user = get_user(user_id)

        await query.edit_message_text(
            "📊 Прогресс:\n\n"
            f"🎮 Ойын саны: {user[4]}\n"
            f"💎 Інжу саны: {user[3]}\n"
            f"🌱 Әлсіз тұсы: {user[5]}",
            reply_markup=parent_menu()
        )

    elif data == "diagnostic":
        context.user_data.clear()
        context.user_data["parent_ai"] = True

        await query.edit_message_text(
            "🧠 Диагностика AI арқылы өтеді.\n\n"
            "Бала туралы қысқаша жазыңыз:\n"
            "жасы, неге қиналады, сандарды шатастыра ма, санауы қалай?"
        )

    elif data == "parent_ai":
        context.user_data.clear()
        context.user_data["parent_ai"] = True

        await query.edit_message_text(
            "🤖 AI көмекші\n\n"
            "Кез келген сұрақ жазыңыз 🌱"
        )

    elif data == "reminder":
        await query.edit_message_text(
            "🔔 Reminder\n\n"
            "Бүгін 10 минут DemeuMATH ойнауды ұмытпаңыз 🌱",
            reply_markup=parent_menu()
        )

    elif data == "child_back":
        context.user_data.clear()

        await query.edit_message_text(
            "👦 Бала менюі:",
            reply_markup=child_menu()
        )

    elif data == "parent_back":
        context.user_data.clear()

        await query.edit_message_text(
            "👨‍👩‍👧 Ата-ана менюі:",
            reply_markup=parent_menu()
        )


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if context.user_data.get("child_ai"):
        answer = await ask_ai(
            """
Сен DemeuMATH платформасының балаға арналған AI-психолог қолдаушысысың.

Міндетің:
- баланы тыңдау
- қорқынышын азайту
- математикадан қиналса, жұмсақ қолдау беру
- өзін ақымақ сезінбеуге көмектесу
- жылы, қысқа, қазақша жауап беру

Ережелер:
- диагноз қойма
- баланы кінәлама
- қорқытпа
- 5-8 сөйлемнен аспа
- соңында кішкентай әрекет ұсын
- егер бала өзіне зиян келтіру туралы айтса, бірден үлкен адамға айтуын және 112-ге хабарласуын айт
""",
            text
        )

        await update.message.reply_text(
            answer,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("💙 Тағы сөйлесу", callback_data="child_ai")],
                [InlineKeyboardButton("⬅️ Бала менюі", callback_data="child_back")]
            ])
        )
        return

    if context.user_data.get("parent_ai"):
        answer = await ask_ai(
            """
Сен DemeuMATH платформасының ата-аналарға арналған AI көмекшісісің.

Сен кез келген сұраққа жауап бересің, бірақ негізгі бағытың:
- бала тәрбиесі
- математикаға қызықтыру
- дискалькуляция
- оқу мотивациясы
- психологиялық қолдау
- DemeuMATH ойындарын ұсыну

Ережелер:
- қазақша жауап бер
- жұмсақ әрі нақты бол
- диагноз қойма
- қорқытпа
- қауіпті жағдайда маманға немесе 112-ге жүгінуді айт
""",
            text
        )

        await update.message.reply_text(
            answer,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🤖 Тағы сұрақ", callback_data="parent_ai")],
                [InlineKeyboardButton("⬅️ Ата-ана менюі", callback_data="parent_back")]
            ])
        )
        return

    await update.message.reply_text(
        "Менюден таңдаңыз немесе /start деп қайта бастаңыз 🌊"
    )


def main():
    db()

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    print("DemeuMATH бот іске қосылды...")
    app.run_polling()


if __name__ == "__main__":
    main()