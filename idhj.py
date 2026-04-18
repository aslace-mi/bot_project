import telebot
from telebot import types
import sqlite3
from datetime import datetime, date, timedelta
import random
import time
import threading
import requests
import os 

TOKEN = "8238204571:AAHwjUbwx2OS0-yzITqqPqXXVnn3uv-_XCE"
bot = telebot.TeleBot(TOKEN)


API_KEY = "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"

def ask_openrouter(question):
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    
    data = {
        "model": "openrouter/free",
        "messages": [
            {"role": "system", "content": "Ты полезный помощник. Отвечай кратко и по делу."},
            {"role": "user", "content": question}
        ]
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"Ошибка при обращении к OpenRouter: {e}")
        return "Извините, произошла ошибка при обращении к нейросети"

def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY,
                  username TEXT,
                  first_seen TEXT,
                  last_checkin TEXT,
                  streak_days INTEGER DEFAULT 0,
                  total_checkins INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

def add_user(user_id, username):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    now = datetime.now().isoformat()
    c.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    if not c.fetchone():
        c.execute("INSERT INTO users (user_id, username, first_seen) VALUES (?, ?, ?)",
                  (user_id, username, now))
        conn.commit()
    conn.close()

def checkin(user_id):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    today = date.today().isoformat()
    
    c.execute("SELECT last_checkin, streak_days, total_checkins FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    
    if not result:
        conn.close()
        return (0, 0, False)
    
    last_checkin, streak, total = result
    
    if last_checkin == today:
        conn.close()
        return (streak, total, False)
    
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if last_checkin == yesterday:
        streak += 1
    else:
        streak = 1
    
    total += 1
    c.execute("UPDATE users SET last_checkin = ?, streak_days = ?, total_checkins = ? WHERE user_id = ?",
              (today, streak, total, user_id))
    conn.commit()
    conn.close()
    return (streak, total, True)

def get_stats(user_id):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT first_seen, streak_days, total_checkins FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    conn.close()
    return result

def get_rating():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT username, streak_days, total_checkins FROM users WHERE total_checkins > 0 ORDER BY total_checkins DESC LIMIT 10")
    result = c.fetchall()
    conn.close()
    return result

def get_user_position(user_id):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT total_checkins FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    if result:
        total = result[0]
        c.execute("SELECT COUNT(*) + 1 FROM users WHERE total_checkins > ?", (total,))
        position = c.fetchone()[0]
        conn.close()
        return position
    conn.close()
    return None

FACTS = [
    "🌡️ *Рекордная жара:* 2023 год стал самым жарким за всю историю наблюдений",
    "🧊 *Таяние ледников:* Арктический лед тает на 13% каждые 10 лет",
    "🌊 *Подъем уровня моря:* Уровень океана поднимается на 3.3 мм в год",
    "💨 *Углекислый газ:* Концентрация CO₂ достигла 424 ppm (безопасно 350 ppm)",
    "🔥 *Лесные пожары:* Площадь пожаров увеличилась в 5 раз за 50 лет",
    "🐠 *Коралловые рифы:* 50% коралловых рифов уже исчезли",
    "🏭 *Выбросы:* 76% парниковых выбросов дает энергетика",
    "🌲 *Амазония:* Леса Амазонии поглощают 2 млрд тонн CO₂ в год",
    "🚗 *Транспорт:* Одна машина = 4.6 тонн CO₂ в год",
    "🥩 *Питание:* Животноводство дает 14.5% всех выбросов",
    "🍕 *Пищевые отходы:* Отходы пищи производят 8% парниковых газов",
    "📱 *Электроника:* Производство смартфона = 80 кг CO₂",
    "👖 *Одежда:* Производство джинсов требует 7600 литров воды",
    "🏔️ *Альпы:* Ледники Альп потеряли 50% объема с 1900 года",
    "🐝 *Пчелы:* Из-за потепления пчелы теряют синхронизацию с цветением",
    "🌪️ *Ураганы:* Мощные ураганы участились на 40% за 40 лет",
    "🏝️ *Острова:* Мальдивы могут уйти под воду до 2100 года",
    "❄️ *Антарктида:* Тает в 3 раза быстрее, чем в 1990-х",
    "🐧 *Пингвины:* Популяция императорских пингвинов сократилась на 50%",
    "🌾 *Урожаи:* При повышении на 1°C урожайность пшеницы падает на 6%"
]

TIPS = [
    "💡 *Замени лампочки на LED:* Экономят 75% энергии",
    "🚴 *Используй велосипед:* Экономит до 150 кг CO₂ в год",
    "🥗 *День без мяса:* Сокращает выбросы на 100 кг CO₂ в год",
    "♻️ *Сортируй мусор:* Переработка экономит 70% энергии",
    "🔌 *Выключай из розетки:* Экономит до 10% электроэнергии",
    "💧 *Экономь воду:* Закрывай кран, чистя зубы",
    "🌱 *Посади дерево:* Одно дерево = 22 кг CO₂ в год",
    "📦 *Многоразовые сумки:* Пакет разлагается 400 лет",
    "☕ *Своя кружка:* Одноразовые стаканчики не перерабатываются",
    "👕 *Носи одежду дольше:* Производство требует много ресурсов",
    "🚿 *Короткий душ:* Сэкономишь 30 литров воды",
    "📱 *Не заряжай на ночь:* Экономит энергию",
    "🚌 *Общественный транспорт:* Сокращает выбросы в 5 раз",
    "❄️ *Кондиционер:* Установи на 2°C выше",
    "🧺 *Стирка:* Стирай при 30°C вместо 40°C",
    "🍅 *Локальные продукты:* Меньше выбросов от транспортировки",
    "🔋 *Аккумуляторы:* Используй перезаряжаемые батарейки",
    "🌿 *Компост:* Компостируй пищевые отходы",
    "🏠 *Утепли дом:* Сокращает отопление на 30%",
    "✈️ *Меньше перелетов:* Один перелет = 1 тонна CO₂"
]

HOURLY_FACTS30 = [
    "🏭 Китай — крупнейший эмитент CO₂ (30% мировых выбросов)",
    "🌞 Солнечная энергия стала дешевле угля в 90% стран",
    "💨 Ветряная турбина за 20 минут может зарядить 1000 электромобилей",
    "🌍 2024 год может побить рекорд 2023 года по жаре",
    "🧊 Гренландия потеряла 3.8 триллиона тонн льда за 30 лет",
    "🐋 Киты накапливают до 33 тонн CO₂ за жизнь",
    "🌿 Водоросли поглощают CO₂ в 5 раз эффективнее деревьев",
    "🏙️ 20 крупнейших городов дают 10% всех выбросов",
    "⚡ Электромобили сократят выбросы на 50% к 2050 году",
    "🌊 Океан поглощает 25% всего CO₂",
    "🔥 Сибирская тайга горит в 10 раз чаще, чем 20 лет назад",
    "🏔️ Если растает Гренландия, уровень моря поднимется на 7 метров",
    "🐻 Белые медведи могут исчезнуть к 2050 году",
    "🌾 Рисовые поля производят 10% мирового метана",
    "💡 Если бы все лампы стали LED, выбросы сократились бы на 5%"
]

DAILY_TASKS = [
    "🌡️ Узнай температуру и подумай, насколько она выше нормы",
    "💡 Выключи свет в пустых комнатах",
    "🚶 Пройдись пешком вместо поездки на машине",
    "🥗 Сегодня не ешь мясо",
    "🔌 Выключи приборы из розеток на ночь",
    "🚿 Прими душ на 2 минуты короче",
    "♻️ Выброси пластик в отдельный контейнер",
    "🌱 Расскажи другу факт о глобальном потеплении",
    "📦 Сходи в магазин со своей сумкой",
    "☕ Попроси налить кофе в свою кружку",
    "📱 Не заряжай телефон на ночь",
    "🧺 Постирай вещи при 30 градусах",
    "🚌 Вместо такси поезжай на автобусе",
    "🍅 Купи продукты местного производителя",
    "🌿 Собери органические отходы для компоста",
    "📚 Почитай новости об экологии 5 минут",
    "🎁 Купи что-то без лишней упаковки",
    "🚰 Пей воду из-под крана вместо бутилированной",
    "🌳 Посади растение или дерево",
    "💚 Пригласи друга в этого бота"
]


def main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_start = types.KeyboardButton("🚀 Начать")
    btn_fact = types.KeyboardButton("🌍 Факт о климате")
    btn_tip = types.KeyboardButton("💚 Эко-совет")
    btn_checkin = types.KeyboardButton("✅ Отметиться")
    btn_stats = types.KeyboardButton("📊 Моя статистика")
    btn_rating = types.KeyboardButton("🏆 Рейтинг")
    btn_help = types.KeyboardButton("❓ Помощь")
    btn_ask = types.KeyboardButton("🤖 Спросить ИИ")
    markup.add(btn_start)
    markup.add(btn_fact, btn_tip)
    markup.add(btn_checkin, btn_stats)
    markup.add(btn_rating, btn_help,btn_ask)
    return markup


@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    add_user(user_id, username)
    
    text = (
        f"🌍 *Привет, {message.from_user.first_name}!*\n\n"
        "Я — *ClimateBot* 🌡️\n"
        "Помогаю бороться с *глобальным потеплением*\n\n"
        "📌 *Что я умею:*\n"
        "• Факты о климате\n"
        "• Эко-советы\n"
        "• Отметки каждый день\n"
        "• Статистика и рейтинг\n\n"
        "✅ *Отмечайся каждый день и спасай планету!*"
    )
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == "🚀 Начать")
def start_button(message):
    start(message)

@bot.message_handler(commands=['ask'])
def ask_ai(message):
    bot.send_message(message.chat.id, "🤔 Задай свой вопрос о климате или экологии:",parse_mode='Markdown')
    bot.register_next_step_handler(message, get_question)
@bot.message_handler(func=lambda message: message.text == "🤖 Спросить ИИ")
def ask_ai_button(message):
    ask_ai(message)
def get_question(message):
    question = message.text
    bot.send_message(message.chat.id, "💭 Думаю...")
    answer = ask_openrouter(question)
    bot.send_message(message.chat.id, answer, parse_mode='Markdown')
@bot.message_handler(commands=['help'])
def help_command(message):
    text = (
        "🌍 *Помощь*\n\n"
        "📌 *Команды и кнопки:*\n"
        "🚀 Начать — главное меню\n"
        "🌍 Факт о климате — случайный факт\n"
        "💚 Эко-совет — как помочь планете\n"
        "✅ Отметиться — продлить серию\n"
        "📊 Моя статистика — твои достижения\n"
        "🏆 Рейтинг — топ участников\n"
        "❓ Помощь — это сообщение\n\n"
        "⏰ *Рассылки:*\n"
        "• Факты (каждые 30 минут)\n"
        "• Ежедневные задания в 11:00\n\n"
        "🏅 *Статусы:*\n"
        "🌱 Новичок (0-6 дней)\n"
        "🌿 Эко-активист (7-29 дней)\n"
        "🌳 Защитник природы (30-99 дней)\n"
        "🏆 Эко-герой (100+ дней)"
    )
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == "🌍 Факт о климате")
def fact_button(message):
    fact = random.choice(FACTS)
    text = f"🌍 *Факт о глобальном потеплении:*\n\n{fact}"
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == "💚 Эко-совет")
def tip_button(message):
    tip = random.choice(TIPS)
    text = f"💚 *Как помочь планете:*\n\n{tip}"
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == "✅ Отметиться")
def checkin_button(message):
    user_id = message.from_user.id
    streak, total, is_first = checkin(user_id)
    
    if not is_first:
        text = (
            f"✅ *Ты уже отмечался сегодня!*\n\n"
            f"🔥 Серия: *{streak}* дней\n"
            f"📊 Всего: *{total}* отметок\n\n"
            f"Возвращайся завтра! 🌱"
        )
    else:
        if streak == 1:
            congrats = "🎉 *Первая отметка!* Отличный старт!"
        elif streak == 7:
            congrats = "🌟 *Целая неделя!* Ты крут!"
        elif streak == 30:
            congrats = "🏆 *30 дней!* Ты эко-герой!"
        elif streak == 100:
            congrats = "💎 *100 дней!* Легенда!"
        else:
            congrats = "🎉 *Отлично!*"
        
        if streak < 7:
            status = "🌱 Новичок"
        elif streak < 30:
            status = "🌿 Эко-активист"
        elif streak < 100:
            status = "🌳 Защитник природы"
        else:
            status = "🏆 Эко-герой"
        
        text = (
            f"{congrats}\n\n"
            f"✅ *Отметка принята!*\n\n"
            f"🔥 Серия: *{streak}* дней\n"
            f"📊 Всего: *{total}* отметок\n"
            f"🏅 Статус: {status}\n\n"
            f"Завтра жди новое задание! 💪"
        )
    
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == "📊 Моя статистика")
def stats_button(message):
    user_id = message.from_user.id
    stats = get_stats(user_id)
    
    if stats:
        first_seen, streak, total = stats
        first_date = datetime.fromisoformat(first_seen).strftime('%d.%m.%Y')
        
        if streak < 7:
            status = "🌱 Новичок"
            next_status = f"До эко-активиста: {7 - streak} дней"
        elif streak < 30:
            status = "🌿 Эко-активист"
            next_status = f"До защитника природы: {30 - streak} дней"
        elif streak < 100:
            status = "🌳 Защитник природы"
            next_status = f"До эко-героя: {100 - streak} дней"
        else:
            status = "🏆 Эко-герой"
            next_status = "✨ Ты достиг максимума!"
        
        text = (
            f"📊 *Моя статистика*\n\n"
            f"🌍 В боте с: {first_date}\n"
            f"🔥 Серия: *{streak}* дней\n"
            f"✅ Всего: *{total}* отметок\n"
            f"🏅 Статус: {status}\n\n"
            f"🎯 *Цель:* {next_status}"
        )
    else:
        text = "❌ Напиши /start для регистрации"
    
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == "🏆 Рейтинг")
def rating_button(message):
    user_id = message.from_user.id
    top_users = get_rating()
    user_position = get_user_position(user_id)
    
    if not top_users:
        text = "🏆 *Рейтинг*\n\nПока нет участников. Будь первым! 🚀"
    else:
        text = "🏆 *ТОП-10 ЭКО-ГЕРОЕВ*\n\n"
        medals = ["🥇", "🥈", "🥉", "📌", "📌", "📌", "📌", "📌", "📌", "📌"]
        
        for i, (username, streak, total) in enumerate(top_users, 1):
            name = f"@{username}" if username else f"Игрок {i}"
            medal = medals[i-1] if i <= 3 else "📌"
            
            if streak < 7:
                icon = "🌱"
            elif streak < 30:
                icon = "🌿"
            elif streak < 100:
                icon = "🌳"
            else:
                icon = "🏆"
            
            text += f"{medal} *{i}. {name}*\n"
            text += f"   {icon} Серия: {streak} дней\n"
            text += f"   ✅ Всего: {total}\n\n"
        
        if user_position:
            stats = get_stats(user_id)
            if stats:
                _, user_streak, user_total = stats
                text += f"📊 *Твое место:* {user_position}-е\n"
                text += f"🔥 Серия: {user_streak} дней\n"
    
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == "❓ Помощь")
def help_button(message):
    help_command(message)

def send_cat():
    files = os.listdir('images')
    random_file = random.choice(files)
    return open('images/' + random_file, 'rb')

def send_hourly_fact():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    conn.close()
    
    fact = random.choice(HOURLY_FACTS30)
    
    for user in users:
        try:
            text = f"⏰ *Факт каждые 30 минут:*\n\n{fact}"
            bot.send_photo(user[0], send_cat(), caption=text, parse_mode='Markdown', reply_markup=main_keyboard())
            time.sleep(0.05)
        except:
            pass

def send_daily_task():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT user_id, streak_days FROM users")
    users = c.fetchall()
    conn.close()
    
    task = random.choice(DAILY_TASKS)
    
    for user in users:
        user_id, streak = user
        try:
            if streak == 0:
                greeting = "🌅 *Доброе утро!* Начнем день с заботы о планете!"
            elif streak < 7:
                greeting = f"🔥 *День {streak}!* Ты в деле!"
            elif streak < 30:
                greeting = f"🌱 *Уже {streak} дней!* Ты крут!"
            elif streak < 100:
                greeting = f"🦸 *{streak} дней!* Ты эко-герой!"
            else:
                greeting = f"🏆 *{streak} дней!* Легенда!"
            
            text = (
                f"{greeting}\n\n"
                f"📋 *Задание на сегодня:*\n{task}\n\n"
                f"✅ Нажми кнопку *Отметиться*"
            )
            bot.send_message(user_id, text, parse_mode='Markdown', reply_markup=main_keyboard())
            time.sleep(0.05)
        except:
            pass


def scheduler():
    last_half_hour = -1
    while True:
        now = datetime.now()
        
        current_half = now.hour * 2 + (now.minute // 30)
        if current_half != last_half_hour:
            send_hourly_fact()
            last_half_hour = current_half
            time.sleep(60)
        
        if now.hour == 11 and now.minute == 0:
            send_daily_task()
            time.sleep(60)
        
        time.sleep(30)

threading.Thread(target=scheduler, daemon=True).start()


if __name__ == '__main__':
    init_db()
    bot.infinity_polling()