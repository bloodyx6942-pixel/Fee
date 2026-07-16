#!/usr/bin/env python3
import logging
import json
import os
import re
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler, MessageHandler, filters
from flask import Flask
import threading

# ============================================================
# FLASK APP FOR PORT (Render.com)
# ============================================================
app = Flask(__name__)

@app.route('/')
def home():
    return "Fee Bot is Running!"

@app.route('/health')
def health():
    return "OK", 200

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# ============================================================
# LOGGING
# ============================================================
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============================================================
# CONFIG
# ============================================================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
OWNER_ID = int(os.environ.get("OWNER_ID", 123456789))

USERS_FILE = "users.json"
FEES_FILE = "fees.json"

# ============================================================
# STYLISH CHARACTERS
# ============================================================
STYLISH = {
    'A': '𝙰', 'B': '𝙱', 'C': '𝙲', 'D': '𝙳', 'E': '𝙴', 'F': '𝙵', 'G': '𝙶',
    'H': '𝙷', 'I': '𝙸', 'J': '𝙹', 'K': '𝙺', 'L': '𝙻', 'M': '𝙼', 'N': '𝙽',
    'O': '𝙾', 'P': '𝙿', 'Q': '𝚀', 'R': '𝚁', 'S': '𝚂', 'T': '𝚃', 'U': '𝚄',
    'V': '𝚅', 'W': '𝚆', 'X': '𝚇', 'Y': '𝚈', 'Z': '𝚉',
    'a': '𝚊', 'b': '𝚋', 'c': '𝚌', 'd': '𝚍', 'e': '𝚎', 'f': '𝚏',
    'g': '𝚐', 'h': '𝚑', 'i': '𝚒', 'j': '𝚓', 'k': '𝚔', 'l': '𝚕',
    'm': '𝚖', 'n': '𝚗', 'o': '𝚘', 'p': '𝚙', 'q': '𝚚', 'r': '𝚛',
    's': '𝚜', 't': '𝚝', 'u': '𝚞', 'v': '𝚟', 'w': '𝚠', 'x': '𝚡',
    'y': '𝚢', 'z': '𝚣',
    '0': '𝟶', '1': '𝟷', '2': '𝟸', '3': '𝟹', '4': '𝟺',
    '5': '𝟻', '6': '𝟼', '7': '𝟽', '8': '𝟾', '9': '𝟿'
}

def stylish(text):
    return ''.join(STYLISH.get(c, c) for c in text)

# ============================================================
# PREMIUM EMOJIS (tg-emoji with IDs)
# ============================================================
PREMIUM_EMOJIS = {
    "verified": {"id": "6147565374289220368", "fallback": "✅"},
    "flex": {"id": "6147464060305676048", "fallback": "😎"},
    "frozen": {"id": "5449449325434266744", "fallback": "❄️"},
    "crying": {"id": "6273840152980755328", "fallback": "😭"},
    "done": {"id": "6274007313107915274", "fallback": "👍"},
    "stars": {"id": "6235403472741603087", "fallback": "⭐"},
    "lock": {"id": "5465443379917629504", "fallback": "🔓"},
    "telegram": {"id": "5895735846698487922", "fallback": "🌐"},
    "dollar": {"id": "5197434882321567830", "fallback": "💵"},
    "india": {"id": "5913754823643107921", "fallback": "🇮🇳"},
    "motion": {"id": "5971944878815317190", "fallback": "💠"},
    "heart": {"id": "6147617184479711380", "fallback": "❤️‍🔥"},
    "fire": {"id": "5463071033256848094", "fallback": "🔥"},
    "crown": {"id": "5463256910851546817", "fallback": "👑"},
    "shield": {"id": "5463423955014529788", "fallback": "🛡️"},
    "lightning": {"id": "5465443379917629504", "fallback": "⚡"},
    "bro": {"id": "5463256910851546817", "fallback": "🤝"},
    "yes": {"id": "5463423955014529788", "fallback": "👌"},
    "good": {"id": "5465465194056525619", "fallback": "👍"},
    "sigma": {"id": "6235620067942341623", "fallback": "🥃"},
    "don": {"id": "6235717714023814969", "fallback": "🍂"},
    "skills": {"id": "6235593671073339928", "fallback": "💀"},
}

def e(name):
    if name in PREMIUM_EMOJIS:
        data = PREMIUM_EMOJIS[name]
        return f'<tg-emoji emoji-id="{data["id"]}">{data["fallback"]}</tg-emoji>'
    return ""

# ============================================================
# DEFAULT FEE STRUCTURE
# ============================================================
DEFAULT_FEES = {
    "under_500": 10,
    "501_to_1000": 15,
    "1001_to_3000": 2.5,
    "above_3000": 3,
    "hold_deals": 5,
    "refund_deals": 0,
    "exchange_fix": 100,
}

def load_fees():
    try:
        if os.path.exists(FEES_FILE):
            with open(FEES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except:
        pass
    return DEFAULT_FEES.copy()

def save_fees(fees):
    try:
        with open(FEES_FILE, 'w', encoding='utf-8') as f:
            json.dump(fees, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Error saving fees: {e}")

# ============================================================
# USER STORAGE
# ============================================================
def load_users():
    try:
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except:
        pass
    return {}

def save_users(users):
    try:
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Error saving users: {e}")

# ============================================================
# CALCULATE FEE
# ============================================================
def calculate_fee(amount, fee_type="normal"):
    fees = load_fees()
    
    if fee_type == "hold":
        return round((amount * fees["hold_deals"]) / 100, 2)
    
    if fee_type == "refund":
        return 0
    
    if fee_type == "exchange":
        return fees["exchange_fix"]
    
    if amount <= 500:
        return fees["under_500"]
    elif amount <= 1000:
        return fees["501_to_1000"]
    elif amount <= 3000:
        return round((amount * fees["1001_to_3000"]) / 100, 2)
    else:
        return round((amount * fees["above_3000"]) / 100, 2)

# ============================================================
# /start COMMAND - JOIN GC FIRST
# ============================================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    # Check if user already joined (saved in db)
    users = load_users()
    user_id = str(user.id)
    
    if user_id in users and users[user_id].get("joined_gc", False):
        # User already joined, show main menu
        await show_main_menu(update, context)
        return
    
    # Show join message
    join_msg = f"""{e('fire')} {stylish('WELCOME TO KALYUG FEE BOT')} {e('fire')}

{e('verified')} {stylish('Please join our group to use this bot')} {e('verified')}

{e('crown')} {stylish('Click Join GC button below')} {e('crown')}

{e('shield')} {stylish('After joining, click Joined button')} {e('shield')}

{e('india')} {stylish('Made with ❤️ in India')} {e('india')}
"""
    
    keyboard = [
        [InlineKeyboardButton("Join GC", url="https://t.me/+5Z_XCSm-BzE4YTJl")],
        [InlineKeyboardButton("Joined ✅", callback_data="joined_gc")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(join_msg, reply_markup=reply_markup, parse_mode='HTML')

# ============================================================
# JOINED CALLBACK
# ============================================================
async def joined_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    users = load_users()
    user_id = str(user.id)
    
    # Save that user joined
    if user_id not in users:
        users[user_id] = {
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "joined_gc": True,
            "joined": datetime.now().isoformat()
        }
    else:
        users[user_id]["joined_gc"] = True
    
    save_users(users)
    
    # Show main menu
    await query.edit_message_text(
        f"{e('done')} {stylish('Thank you for joining!')} {e('done')}\n\n"
        f"{e('flex')} {stylish('Now you can use the bot')} {e('flex')}",
        parse_mode='HTML'
    )
    
    await show_main_menu(update, context)

# ============================================================
# MAIN MENU
# ============================================================
async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user if update.effective_user else update.callback_query.from_user
    
    users = load_users()
    user_id = str(user.id)
    
    if user_id not in users:
        users[user_id] = {
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "joined_gc": True,
            "joined": datetime.now().isoformat()
        }
        save_users(users)
    
    welcome = f"""{e('fire')} {stylish('KALYUG FEE CALCULATOR')} {e('fire')}

{e('verified')} {stylish('Calculate your deal fees instantly')} {e('verified')}

{e('stars')} {stylish('Commands:')} {e('stars')}
/fee {stylish('amount')} - {stylish('Normal deal fee')}
/fees {stylish('amount')} - {stylish('Normal deal fee')}
/hold {stylish('amount')} - {stylish('Hold deal fee')}
/refund {stylish('amount')} - {stylish('Refund deal fee (0%)')}
/exchange {stylish('amount')} - {stylish('Exchange deal fee')}

{e('india')} {stylish('Made with ❤️ in India')} {e('india')}
"""
    
    keyboard = [
        [InlineKeyboardButton(f"{e('dollar')} {stylish('Calculate Fee')} {e('dollar')}", callback_data="calc_fee")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.message:
        await update.message.reply_text(welcome, reply_markup=reply_markup, parse_mode='HTML')
    else:
        await update.callback_query.edit_message_text(welcome, reply_markup=reply_markup, parse_mode='HTML')

# ============================================================
# CALC FEE BUTTON
# ============================================================
async def calc_fee_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        f"{e('flex')} {stylish('Send me an amount to calculate fee')} {e('flex')}\n\n"
        f"{e('verified')} {stylish('Example:')} /fee {stylish('500')} {e('verified')}",
        parse_mode='HTML'
    )

# ============================================================
# FEE COMMANDS
# ============================================================
async def fee_command(update: Update, context: ContextTypes.DEFAULT_TYPE, fee_type="normal"):
    user = update.effective_user
    users = load_users()
    user_id = str(user.id)
    
    # Check if user joined
    if user_id not in users or not users[user_id].get("joined_gc", False):
        await update.message.reply_text(
            f"{e('crying')} {stylish('Please join our group first!')} {e('crying')}\n\n"
            f"{e('telegram')} {stylish('Use /start to join')} {e('telegram')}",
            parse_mode='HTML'
        )
        return
    
    if user_id not in users:
        users[user_id] = {
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "joined_gc": True,
            "joined": datetime.now().isoformat()
        }
        save_users(users)
    
    args = context.args
    if not args:
        await update.message.reply_text(
            f"{e('crying')} {stylish('Please provide an amount')} {e('crying')}\n\n"
            f"{e('verified')} {stylish('Example:')} /fee {stylish('500')} {e('verified')}",
            parse_mode='HTML'
        )
        return
    
    try:
        amount = float(args[0].replace(',', ''))
        if amount <= 0:
            await update.message.reply_text(
                f"{e('crying')} {stylish('Amount must be greater than 0')} {e('crying')}",
                parse_mode='HTML'
            )
            return
    except:
        await update.message.reply_text(
            f"{e('crying')} {stylish('Invalid amount! Please enter a number')} {e('crying')}",
            parse_mode='HTML'
        )
        return
    
    fee = calculate_fee(amount, fee_type)
    
    labels = {
        "normal": "Normal Deal",
        "hold": "Hold Deal",
        "refund": "Refund Deal",
        "exchange": "Exchange Deal"
    }
    
    label = labels.get(fee_type, "Normal Deal")
    
    if fee_type == "exchange":
        fee_msg = f"""✦━━━━━━━━━━━━━━━━━━✦
{e('crown')} {stylish('KALYUG FEES')} {e('crown')}
✦━━━━━━━━━━━━━━━━━━✦

{e('dollar')} {stylish('Amount')} » ₹{amount:,.0f}
{e('verified')} {stylish('Deal Type')} » {stylish(label)}
{e('fire')} {stylish('Fee')} » ₹{fee:,.0f} ({stylish('50/50 from both')})

{e('lightning')} {stylish('Fast • Secure • Trusted')} {e('lightning')}

{e('india')} {stylish('Baby fees kam pay ki to RLs me se cut hogi')} {e('india')}
✦━━━━━━━━━━━━━━━━━━✦"""
    else:
        fee_msg = f"""✦━━━━━━━━━━━━━━━━━━✦
{e('crown')} {stylish('KALYUG FEES')} {e('crown')}
✦━━━━━━━━━━━━━━━━━━✦

{e('dollar')} {stylish('Amount')} » ₹{amount:,.0f}
{e('verified')} {stylish('Deal Type')} » {stylish(label)}
{e('fire')} {stylish('Fee')} » ₹{fee}

{e('lightning')} {stylish('Fast • Secure • Trusted')} {e('lightning')}

{e('india')} {stylish('Baby fees kam pay ki to RLs me se cut hogi')} {e('india')}
✦━━━━━━━━━━━━━━━━━━✦"""
    
    await update.message.reply_text(fee_msg, parse_mode='HTML')

# ============================================================
# COMMAND HANDLERS
# ============================================================
async def fee_normal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await fee_command(update, context, "normal")

async def fee_hold(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await fee_command(update, context, "hold")

async def fee_refund(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await fee_command(update, context, "refund")

async def fee_exchange(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await fee_command(update, context, "exchange")

# ============================================================
# /users - OWNER PANEL
# ============================================================
async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    if user.id != OWNER_ID:
        await update.message.reply_text(
            f"{e('crying')} {stylish('Not authorized')} {e('crying')}",
            parse_mode='HTML'
        )
        return
    
    users = load_users()
    total = len(users)
    
    msg = f"""{e('fire')} {stylish('USER LIST')} {e('fire')}
✦━━━━━━━━━━━━━━━━━━✦

{e('stars')} {stylish('Total Users:')} {total} {e('stars')}

{e('verified')} {stylish('Users:')} {e('verified')}
"""
    for uid, data in list(users.items())[:20]:
        name = data.get('first_name', 'Unknown')
        username = data.get('username', 'N/A')
        joined = data.get('joined_gc', False)
        status = "✅" if joined else "❌"
        msg += f"\n{e('done')} {stylish(name)} - @{username} {status}"
    
    if total > 20:
        msg += f"\n\n{e('motion')} {stylish('And')} {total-20} {stylish('more users')} {e('motion')}"
    
    await update.message.reply_text(msg, parse_mode='HTML')

# ============================================================
# /updatefee - OWNER PANEL
# ============================================================
async def update_fee(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    if user.id != OWNER_ID:
        await update.message.reply_text(
            f"{e('crying')} {stylish('Not authorized')} {e('crying')}",
            parse_mode='HTML'
        )
        return
    
    args = context.args
    if len(args) < 2:
        current = load_fees()
        msg = f"""{e('fire')} {stylish('CURRENT FEE STRUCTURE')} {e('fire')}
✦━━━━━━━━━━━━━━━━━━✦

{e('verified')} {stylish('Under 500:')} ₹{current['under_500']}
{e('verified')} {stylish('501 to 1000:')} ₹{current['501_to_1000']}
{e('verified')} {stylish('1001 to 3000:')} {current['1001_to_3000']}%
{e('verified')} {stylish('Above 3000:')} {current['above_3000']}%
{e('verified')} {stylish('Hold Deals:')} {current['hold_deals']}%
{e('verified')} {stylish('Refund Deals:')} {current['refund_deals']}%
{e('verified')} {stylish('Exchange Fix:')} ₹{current['exchange_fix']}

✦━━━━━━━━━━━━━━━━━━✦
{e('lightning')} {stylish('Usage:')} /updatefee {stylish('under_500 10')} {e('lightning')}
"""
        await update.message.reply_text(msg, parse_mode='HTML')
        return
    
    key = args[0].lower()
    try:
        value = float(args[1])
    except:
        await update.message.reply_text(
            f"{e('crying')} {stylish('Invalid value!')} {e('crying')}",
            parse_mode='HTML'
        )
        return
    
    fees = load_fees()
    if key in fees:
        fees[key] = value
        save_fees(fees)
        await update.message.reply_text(
            f"{e('done')} {stylish('Fee updated successfully!')} {e('done')}\n\n"
            f"{e('verified')} {stylish(key)} = {value} {e('verified')}",
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text(
            f"{e('crying')} {stylish('Invalid fee key!')} {e('crying')}\n\n"
            f"{e('verified')} {stylish('Available keys:')} {', '.join(fees.keys())} {e('verified')}",
            parse_mode='HTML'
        )

# ============================================================
# MAIN
# ============================================================
def run_bot():
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("fee", fee_normal))
    application.add_handler(CommandHandler("fees", fee_normal))
    application.add_handler(CommandHandler("hold", fee_hold))
    application.add_handler(CommandHandler("refund", fee_refund))
    application.add_handler(CommandHandler("exchange", fee_exchange))
    application.add_handler(CommandHandler("users", users_command))
    application.add_handler(CommandHandler("updatefee", update_fee))
    application.add_handler(CallbackQueryHandler(joined_callback, pattern="joined_gc"))
    application.add_handler(CallbackQueryHandler(calc_fee_button, pattern="calc_fee"))
    
    logger.info("Fee Bot Started!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    run_bot()