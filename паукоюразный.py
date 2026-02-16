import logging
import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
from telegram.ext import (
    Application, 
    CommandHandler,
    CallbackQueryHandler,
    PreCheckoutQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from datetime import datetime
import random
import string

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Константы
CURRENCY = "XTR"                      # валюта для Stars
PROVIDER_TOKEN = ""                    # для Stars оставляем пустым
BOT_TOKEN = "8571670339:AAGtJmTJcPzoGRy5e9MIBSZyU6gvdcVEiOE"           # токен бота от @BotFather
ADMIN_ID = 2024747823                    # ВАШ ID В TELEGRAM (замените на свой)

# Файл для хранения данных
DATA_FILE = "bot_data.json"
USERS_FILE = "users_data.json"

# ПОДАРКИ С ТОЧНЫМИ ЦЕНАМИ КАК В СПИСКЕ
GIFTS = {
    # ❤️ Сердце – 15 🐟
    "heart": {
        "id": "5170145012310081615", 
        "name": "❤️ Сердце", 
        "price": 15, 
        "emoji": "❤️",
        "category": "basic"
    },
    # 🐟 Мишка – 15 🐟
    "bear": {
        "id": "5199986088438923265", 
        "name": "🧸 Мишка", 
        "price": 15, 
        "emoji": "🧸",
        "category": "basic"
    },
    # 👑 Коробка сюрприз – 15 🐟 (в списке написано 15)
    "surprise_box": {
        "id": "5201456022471901225", 
        "name": "👑 Коробка сюрприз", 
        "price": 15, 
        "emoji": "👑",
        "category": "basic"
    },
    # 🌹 Роза – 25 🐟
    "rose": {
        "id": "5201455913007644717", 
        "name": "🌹 Роза", 
        "price": 25, 
        "emoji": "🌹",
        "category": "medium"
    },
    # 🎶 Торт – 50 🐟
    "cake": {
        "id": "5201456107534688295", 
        "name": "🎶 Торт", 
        "price": 50, 
        "emoji": "🎶",
        "category": "premium"
    },
    # 💐 Цветы – 50 🐟
    "flowers": {
        "id": "5201455818067804204", 
        "name": "💐 Цветы", 
        "price": 50, 
        "emoji": "💐",
        "category": "premium"
    },
    # 🪙 Пакета – 50 🐟
    "package": {
        "id": "5199986135426940930", 
        "name": "🪙 Пакета", 
        "price": 50, 
        "emoji": "🪙",
        "category": "premium"
    },
    # 🏆 Кубок – 100 🐟
    "cup": {
        "id": "5199986204972876005", 
        "name": "🏆 Кубок", 
        "price": 100, 
        "emoji": "🏆",
        "category": "vip"
    },
    # 🌿 Кольцо – 100 🐟
    "ring": {
        "id": "5170145012310081615", 
        "name": "🌿 Кольцо", 
        "price": 100, 
        "emoji": "🌿",
        "category": "vip"
    },
    # 💎 Кристалл – 100 🐟
    "crystal": {
        "id": "5199986088438923265", 
        "name": "💎 Кристалл", 
        "price": 100, 
        "emoji": "💎",
        "category": "vip"
    },
    # 🦋 Бутылка – 50 🐟
    "bottle": {
        "id": "5199986135426940930", 
        "name": "🦋 Бутылка", 
        "price": 50, 
        "emoji": "🦋",
        "category": "premium"
    },
}

class BotDatabase:
    """Класс для хранения всей статистики бота."""
    
    def __init__(self):
        self.users = {}  # user_id -> данные пользователя
        self.total_sold = 0  # всего продано подарков
        self.total_stars_earned = 0  # всего заработано звезд
        self.total_users = 0  # всего пользователей
        self.daily_sales = {}  # продажи по дням
        
        # ID подарков для статистики продаж
        self.gifts_sold = {
            "heart": 0,
            "bear": 0,
            "surprise_box": 0,
            "rose": 0,
            "cake": 0,
            "flowers": 0,
            "package": 0,
            "cup": 0,
            "ring": 0,
            "crystal": 0,
            "bottle": 0,
        }
        
        self.load_data()
    
    def load_data(self):
        """Загружает данные из файла."""
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, 'r') as f:
                    data = json.load(f)
                    self.total_sold = data.get('total_sold', 0)
                    self.total_stars_earned = data.get('total_stars_earned', 0)
                    self.total_users = data.get('total_users', 0)
                    self.gifts_sold = data.get('gifts_sold', self.gifts_sold)
                    self.daily_sales = data.get('daily_sales', {})
            except:
                pass
        
        # Загружаем пользователей
        if os.path.exists(USERS_FILE):
            try:
                with open(USERS_FILE, 'r') as f:
                    self.users = json.load(f)
            except:
                self.users = {}
    
    def save_data(self):
        """Сохраняет данные в файл."""
        with open(DATA_FILE, 'w') as f:
            json.dump({
                'total_sold': self.total_sold,
                'total_stars_earned': self.total_stars_earned,
                'total_users': self.total_users,
                'gifts_sold': self.gifts_sold,
                'daily_sales': self.daily_sales,
            }, f)
        
        with open(USERS_FILE, 'w') as f:
            json.dump(self.users, f)
    
    def register_user(self, user_id, username, first_name, referrer=None):
        """Регистрирует нового пользователя."""
        if str(user_id) not in self.users:
            self.users[str(user_id)] = {
                'user_id': user_id,
                'username': username,
                'first_name': first_name,
                'referrer': referrer,
                'registered_at': str(datetime.now()),
                'purchases': 0,
                'total_spent': 0,
                'purchased_gifts': [],
                'ref_link': self.generate_ref_code(user_id)
            }
            self.total_users += 1
            self.save_data()
            return True
        return False
    
    def generate_ref_code(self, user_id):
        """Генерирует реферальный код."""
        return f"ref_{user_id}_{''.join(random.choices(string.ascii_letters + string.digits, k=6))}"
    
    def record_purchase(self, user_id, gift_key, price):
        """Записывает покупку."""
        # Общая статистика
        self.total_sold += 1
        self.total_stars_earned += price
        self.gifts_sold[gift_key] = self.gifts_sold.get(gift_key, 0) + 1
        
        # Статистика по дням
        today = str(datetime.now().date())
        if today not in self.daily_sales:
            self.daily_sales[today] = 0
        self.daily_sales[today] += price
        
        # Статистика пользователя
        if str(user_id) in self.users:
            self.users[str(user_id)]['purchases'] += 1
            self.users[str(user_id)]['total_spent'] += price
            self.users[str(user_id)]['purchased_gifts'].append({
                'gift': gift_key,
                'price': price,
                'date': str(datetime.now())
            })
        
        self.save_data()
    
    def get_stats(self):
        """Возвращает общую статистику."""
        return {
            'total_sold': self.total_sold,
            'total_stars': self.total_stars_earned,
            'total_users': self.total_users,
            'gifts_sold': self.gifts_sold,
            'daily_sales': self.daily_sales,
        }
    
    def get_user_profile(self, user_id):
        """Возвращает профиль пользователя."""
        return self.users.get(str(user_id), None)

# Создаем глобальный объект базы данных
db = BotDatabase()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Приветствие с полным меню."""
    user = update.effective_user
    user_id = user.id
    username = user.username or "нет_юзернейма"
    first_name = user.first_name
    
    # Проверяем реферальный код
    referrer = None
    if context.args and context.args[0].startswith('ref_'):
        referrer = context.args[0]
    
    # Регистрируем пользователя
    db.register_user(user_id, username, first_name, referrer)
    
    # Получаем статистику
    stats = db.get_stats()
    
    text = f"""
╔══════════════════════╗
║     🎁 SHOP BOT 🎁    ║
╚══════════════════════╝

🌟 **Добро пожаловать, {first_name}!** 🌟

📊 **СТАТИСТИКА БОТА:**
• 👥 Пользователей: **{stats['total_users']}**
• 💝 Продано подарков: **{stats['total_sold']}**
• ⭐ Оборот звёзд: **{stats['total_stars']}**

💰 **НАШИ ЦЕНЫ:**
❤️ Сердце – 15 ⭐
🧸 Мишка – 15 ⭐
 👑Коробка сюрприз – 15 ⭐
🌹 Роза – 25 ⭐
🎶 Торт – 50 ⭐
💐 Цветы – 50 ⭐
🪙 Пакета – 50 ⭐
🏆 Кубок – 100 ⭐
🌿 Кольцо – 100 ⭐
💎 Кристалл – 100 ⭐
🦋 Бутылка – 50 ⭐

👇 **Выбери действие:**
"""
    
    keyboard = [
        [InlineKeyboardButton("🎁 Все подарки", callback_data="all_gifts")],
        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton("👤 Мой профиль", callback_data="profile")],
        [InlineKeyboardButton("🔗 Реферальная ссылка", callback_data="ref_link")],
    ]
    
    # Админ панель
    if user_id == ADMIN_ID:
        keyboard.append([InlineKeyboardButton("👑 Админ панель", callback_data="admin")])
    
    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def all_gifts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает все подарки по категориям."""
    query = update.callback_query
    await query.answer()
    
    text = """
╔══════════════════════╗
║     🎁 ВСЕ ПОДАРКИ   ║
╚══════════════════════╝

**💝 БАЗОВЫЕ (15 ⭐):**
❤️ Сердце – 15 ⭐
🧸 Мишка – 15 ⭐
👑 Коробка сюрприз – 15 ⭐

**🌹 СРЕДНИЕ (25 ⭐):**
🌹 Роза – 25 ⭐

**✨ ПРЕМИУМ (50 ⭐):**
🎶 Торт – 50 ⭐
💐 Цветы – 50 ⭐
🪙 Пакета – 50 ⭐
🦋 Бутылка – 50 ⭐

**👑 VIP (100 ⭐):**
🏆 Кубок – 100 ⭐
🌿 Кольцо – 100 ⭐
💎 Кристалл – 100 ⭐

👇 **Выбери подарок:**
"""
    
    keyboard = [
        [InlineKeyboardButton("❤️ Сердце (15⭐)", callback_data="buy_heart")],
        [InlineKeyboardButton("🧸 Мишка (15⭐)", callback_data="buy_bear")],
        [InlineKeyboardButton("👑 Коробка сюрприз (15⭐)", callback_data="buy_surprise_box")],
        [InlineKeyboardButton("🌹 Роза (25⭐)", callback_data="buy_rose")],
        [InlineKeyboardButton("🎶 Торт (50⭐)", callback_data="buy_cake")],
        [InlineKeyboardButton("💐 Цветы (50⭐)", callback_data="buy_flowers")],
        [InlineKeyboardButton("🪙 Пакета (50⭐)", callback_data="buy_package")],
        [InlineKeyboardButton("🏆 Кубок (100⭐)", callback_data="buy_cup")],
        [InlineKeyboardButton("🌿 Кольцо (100⭐)", callback_data="buy_ring")],
        [InlineKeyboardButton("💎 Кристалл (100⭐)", callback_data="buy_crystal")],
        [InlineKeyboardButton("🦋 Бутылка (50⭐)", callback_data="buy_bottle")],
        [InlineKeyboardButton("🔙 Назад", callback_data="back")]
    ]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает подробную статистику."""
    query = update.callback_query
    await query.answer()
    
    stats = db.get_stats()
    
    text = f"""
╔══════════════════════╗
║     📊 СТАТИСТИКА    ║
╚══════════════════════╝

**👥 ПОЛЬЗОВАТЕЛИ:**
• Всего: {stats['total_users']}
• Активных сегодня: {len([u for u in db.users.values() if u.get('purchases', 0) > 0])}

**💝 ПРОДАЖИ:**
• Всего подарков: {stats['total_sold']}
• Оборот звёзд: {stats['total_stars']} ⭐

**📦 ПО КАТЕГОРИЯМ:**
❤️ Сердце: {stats['gifts_sold'].get('heart', 0)}
🧸 Мишка: {stats['gifts_sold'].get('bear', 0)}
👑 Коробка: {stats['gifts_sold'].get('surprise_box', 0)}
🌹 Роза: {stats['gifts_sold'].get('rose', 0)}
🎶 Торт: {stats['gifts_sold'].get('cake', 0)}
💐 Цветы: {stats['gifts_sold'].get('flowers', 0)}
🪙 Пакета: {stats['gifts_sold'].get('package', 0)}
🏆 Кубок: {stats['gifts_sold'].get('cup', 0)}
🌿 Кольцо: {stats['gifts_sold'].get('ring', 0)}
💎 Кристалл: {stats['gifts_sold'].get('crystal', 0)}
🦋 Бутылка: {stats['gifts_sold'].get('bottle', 0)}

**📈 ПРОДАЖИ ПО ДНЯМ:**
"""
    
    # Добавляем продажи за последние 5 дней
    sorted_days = sorted(stats['daily_sales'].items(), reverse=True)[:5]
    for day, amount in sorted_days:
        text += f"• {day}: {amount} ⭐\n"
    
    keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back")]]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает профиль пользователя."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user_data = db.get_user_profile(user_id)
    
    if not user_data:
        await query.edit_message_text("Профиль не найден!")
        return
    
    # Считаем рефералов
    referrals = len([u for u in db.users.values() if u.get('referrer') == str(user_id)])
    
    text = f"""
╔══════════════════════╗
║     👤 МОЙ ПРОФИЛЬ   ║
╚══════════════════════╝

**🆔 ID:** `{user_id}`
**👤 Имя:** {user_data['first_name']}
**📱 Username:** @{user_data['username']}

**📊 МОЯ СТАТИСТИКА:**
• Куплено подарков: {user_data['purchases']}
• Потрачено звёзд: {user_data['total_spent']} ⭐
• Приглашено друзей: {referrals}

**🎁 ПОСЛЕДНИЕ ПОКУПКИ:**
"""
    
    # Последние 3 покупки
    for purchase in user_data['purchased_gifts'][-3:]:
        gift_name = GIFTS.get(purchase['gift'], {}).get('name', 'Подарок')
        text += f"• {gift_name} — {purchase['price']}⭐\n"
    
    keyboard = [
        [InlineKeyboardButton("🔗 Реферальная ссылка", callback_data="ref_link")],
        [InlineKeyboardButton("🔙 Назад", callback_data="back")]
    ]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def ref_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает реферальную ссылку."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    bot_username = (await context.bot.get_me()).username
    
    # Получаем или создаем реферальный код
    user_data = db.get_user_profile(user_id)
    if user_data and 'ref_link' in user_data:
        ref_code = user_data['ref_link']
    else:
        ref_code = f"ref_{user_id}"
    
    ref_url = f"https://t.me/{bot_username}?start={ref_code}"
    
    # Считаем рефералов
    referrals = len([u for u in db.users.values() if u.get('referrer') == str(user_id)])
    
    text = f"""
╔══════════════════════╗
║     🔗 РЕФЕРАЛЫ      ║
╚══════════════════════╝

**Твоя реферальная ссылка:**
`{ref_url}`

**📊 СТАТИСТИКА:**
• Приглашено друзей: {referrals}
• Бонус за рефералов: {referrals * 5} ⭐

**💡 Как это работает:**
1. Отправь ссылку друзьям
2. Друг переходит по ссылке
3. Ты получаешь 5% от его покупок

👇 **Нажми чтобы скопировать ссылку**
"""
    
    keyboard = [
        [InlineKeyboardButton("📋 Копировать ссылку", callback_data=f"copy_{ref_url}")],
        [InlineKeyboardButton("🔙 Назад", callback_data="profile")]
    ]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def buy_gift(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Покупка подарка."""
    query = update.callback_query
    await query.answer()
    
    gift_key = query.data.replace("buy_", "")
    
    if gift_key not in GIFTS:
        await query.message.reply_text("Подарок не найден!")
        return
    
    gift = GIFTS[gift_key]
    
    # Сохраняем в контексте
    context.user_data['gift_key'] = gift_key
    
    text = f"""
╔══════════════════════╗
║     💝 ПОКУПКА       ║
╚══════════════════════╝

**{gift['name']}**
💰 Цена: {gift['price']} ⭐

📦 **В наличии:** Да
✨ **Категория:** {gift['category']}

⚠️ **После оплаты подарок сразу придет в твой профиль!**

✅ **Подтверди покупку:**
"""
    
    keyboard = [
        [
            InlineKeyboardButton(f"✅ Купить за {gift['price']} ⭐", callback_data="confirm_payment"),
            InlineKeyboardButton("❌ Отмена", callback_data="back")
        ]
    ]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def confirm_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Подтверждение и отправка инвойса."""
    query = update.callback_query
    await query.answer()
    
    gift_key = context.user_data.get('gift_key', 'heart')
    
    if gift_key not in GIFTS:
        await query.edit_message_text("Ошибка! Подарок не найден.")
        return
    
    gift = GIFTS[gift_key]
    
    # Отправляем инвойс
    prices = [LabeledPrice(label=gift['name'], amount=gift['price'])]
    
    await context.bot.send_invoice(
        chat_id=query.message.chat_id,
        title=gift['name'],
        description=f"Покупка подарка {gift['name']}",
        payload=f"gift_{gift_key}_{query.from_user.id}",
        provider_token=PROVIDER_TOKEN,
        currency=CURRENCY,
        prices=prices,
        max_tip_amount=0,
        suggested_tip_amounts=[]
    )

async def pre_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Проверка платежа."""
    query = update.pre_checkout_query
    await query.answer(ok=True)

async def successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Успешная оплата и отправка подарка."""
    message = update.message
    user_id = message.from_user.id
    user_name = message.from_user.full_name
    
    # Получаем информацию о покупке
    payload = message.successful_payment.invoice_payload
    parts = payload.split('_')
    gift_key = parts[1]
    
    if gift_key not in GIFTS:
        await message.reply_text("Ошибка! Подарок не найден.")
        return
    
    gift = GIFTS[gift_key]
    price = gift['price']
    
    try:
        # Отправляем подарок
        await context.bot.send_gift(
            chat_id=user_id,
            gift_id=gift['id'],
            text=f"Подарок от {user_name} ✨"
        )
        
        # Записываем покупку в статистику
        db.record_purchase(user_id, gift_key, price)
        
        # Получаем обновленную статистику
        stats = db.get_stats()
        
        # Отправляем подтверждение
        await message.reply_text(
            f"✅ **Покупка успешна!**\n\n"
            f"{gift['name']} отправлен в твой профиль!\n"
            f"Потрачено: {price} ⭐\n\n"
            f"📊 **Статистика бота:**\n"
            f"• Всего продаж: {stats['total_sold']}\n"
            f"• Оборот: {stats['total_stars']} ⭐",
            parse_mode='Markdown'
        )
        
        # Уведомление админу
        if user_id != ADMIN_ID:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=f"💰 **НОВАЯ ПРОДАЖА!**\n\n"
                     f"Пользователь: {user_name} (ID: {user_id})\n"
                     f"Подарок: {gift['name']}\n"
                     f"Цена: {price} ⭐\n"
                     f"Всего продаж: {stats['total_sold']}\n"
                     f"Оборот: {stats['total_stars']} ⭐",
                parse_mode='Markdown'
            )
        
    except Exception as e:
        logger.error(f"Ошибка отправки подарка: {e}")
        await message.reply_text(
            "❌ Ошибка при отправке подарка. Администратор уже уведомлен."
        )
        
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"⚠️ **ОШИБКА ОТПРАВКИ!**\n\n"
                 f"Пользователь: {user_name}\n"
                 f"Подарок: {gift['name']}\n"
                 f"Ошибка: {str(e)}",
            parse_mode='Markdown'
        )

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Админ панель."""
    query = update.callback_query
    await query.answer()
    
    if query.from_user.id != ADMIN_ID:
        await query.edit_message_text("⛔ Доступ запрещен!")
        return
    
    stats = db.get_stats()
    
    text = f"""
╔══════════════════════╗
║     👑 АДМИН ПАНЕЛЬ  ║
╚══════════════════════╝

**📊 ОБЩАЯ СТАТИСТИКА:**
• 👥 Пользователей: {stats['total_users']}
• 💝 Продано подарков: {stats['total_sold']}
• ⭐ Оборот звёзд: {stats['total_stars']}

**📦 ПРОДАЖИ ПО КАТЕГОРИЯМ:**
❤️ Сердце (15⭐): {stats['gifts_sold'].get('heart', 0)}
🧸 Мишка (15⭐): {stats['gifts_sold'].get('bear', 0)}
👑 Коробка (15⭐): {stats['gifts_sold'].get('surprise_box', 0)}
🌹 Роза (25⭐): {stats['gifts_sold'].get('rose', 0)}
🎶 Торт (50⭐): {stats['gifts_sold'].get('cake', 0)}
💐 Цветы (50⭐): {stats['gifts_sold'].get('flowers', 0)}
🪙 Пакета (50⭐): {stats['gifts_sold'].get('package', 0)}
🏆 Кубок (100⭐): {stats['gifts_sold'].get('cup', 0)}
🌿 Кольцо (100⭐): {stats['gifts_sold'].get('ring', 0)}
💎 Кристалл (100⭐): {stats['gifts_sold'].get('crystal', 0)}
🦋 Бутылка (50⭐): {stats['gifts_sold'].get('bottle', 0)}

**📈 ДОХОД ПО ДНЯМ:**
"""
    
    # Продажи за последние 7 дней
    sorted_days = sorted(stats['daily_sales'].items(), reverse=True)[:7]
    for day, amount in sorted_days:
        text += f"• {day}: {amount} ⭐\n"
    
    keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back")]]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Возврат в главное меню."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    first_name = query.from_user.first_name
    stats = db.get_stats()
    
    text = f"""
╔══════════════════════╗
║     🎁 SHOP BOT 🎁    ║
╚══════════════════════╝

🌟 **{first_name}, добро пожаловать!** 🌟

📊 **СТАТИСТИКА БОТА:**
• 👥 Пользователей: **{stats['total_users']}**
• 💝 Продано подарков: **{stats['total_sold']}**
• ⭐ Оборот звёзд: **{stats['total_stars']}**

👇 **Выбери действие:**
"""
    
    keyboard = [
        [InlineKeyboardButton("🎁 Все подарки", callback_data="all_gifts")],
        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton("👤 Мой профиль", callback_data="profile")],
        [InlineKeyboardButton("🔗 Реферальная ссылка", callback_data="ref_link")],
    ]
    
    if user_id == ADMIN_ID:
        keyboard.append([InlineKeyboardButton("👑 Админ панель", callback_data="admin")])
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

def main():
    """Запуск бота."""
    application = Application.builder().token(BOT_TOKEN).build()

    # Обработчики команд
    application.add_handler(CommandHandler("start", start))
    
    # Обработчики callback
    application.add_handler(CallbackQueryHandler(all_gifts, pattern="^all_gifts$"))
    application.add_handler(CallbackQueryHandler(show_stats, pattern="^stats$"))
    application.add_handler(CallbackQueryHandler(profile, pattern="^profile$"))
    application.add_handler(CallbackQueryHandler(ref_link, pattern="^ref_link$"))
    application.add_handler(CallbackQueryHandler(admin_panel, pattern="^admin$"))
    application.add_handler(CallbackQueryHandler(back, pattern="^back$"))
    
    # Обработчики покупок
    for gift_key in GIFTS.keys():
        application.add_handler(CallbackQueryHandler(buy_gift, pattern=f"^buy_{gift_key}$"))
    
    application.add_handler(CallbackQueryHandler(confirm_payment, pattern="^confirm_payment$"))
    application.add_handler(PreCheckoutQueryHandler(pre_checkout))
    application.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment))

    print("🤖 Бот запущен с ТОЧНЫМИ ЦЕНАМИ ИЗ СПИСКА!")
    print(f"👑 Админ ID: {ADMIN_ID}")
    print(f"💝 Всего подарков: {len(GIFTS)}")
    application.run_polling()

if __name__ == "__main__":
    main()