import nest_asyncio
nest_asyncio.apply()

import logging
import json
import os
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.error import RetryAfter, Forbidden, BadRequest
import sys
import random
import asyncio
from datetime import datetime
import threading
import time

# Silence noise
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

# ===== 7 BOTS TOKENS ===== (ADD YOUR TOKENS HERE)
BOT_TOKENS = [
    "8315379223:AAFhGKbb6DnHoMJcMBf5Oz6bGQjab0A6M00",
"8587447679:AAHeHxYaydBST0wAtqPQOga2G6lehgNR83I",
"7966291144:AAGsedT-K6H5SM7eN5kWBbDTQUedLb85lpQ",
"8573329126:AAHss3YLZ3w1M-SKbegWZ7hlUTEp2_OcIA0",
"8533855145:AAEeoD4Vz2b1gFz_x0Xcu2LHe7Hi2ngOgeA",
"8287351984:AAH8jZV0C9vkQLPN4_ZBpB3mjoIjIgxeqVA",
"8597521420:AAEwNGf3xM9dqZKy81rwsWke9EBd2HyqMhs"
]

OWNER_USER_ID = 8477357886 
USERS_FILE = "users.json"

# 🔥 UNIQUE SYSTEM: SINGLE vs POWER COMMANDS
SINGLE_BOT_CMDS = {
    "start": True,
    "menu": True,
    "myrank": True,
    "status": True,
    "userinfo": True,
    "ping": True,
    "coinflip": True
}

POWER_BOT_CMDS = {
    "ncloop": True,
    "ncloop2": True,
    "ncloop3": True,
    "ncloop4": True,
    "slide": True,
    "stopslide": True,
    "stop": True,
    "emoreact": True,
    "stopemo": True,
    "promote": True,
    "depromote": True
}

# 🔥 EMOJI LISTS
hearts = ["❤️", "💕", "♥️", "💖", "💗"]
words = ["cudkd", "cud", "tmkc", "chmr", "dafan"]
animals = ["🐶", "🐱", "🐭", "🐹", "🐰", "🦊", "🐻", "🐼", "🐨", "🐯", "🦁", "🐮", "🐷", "🐸", "🐵"]

# 🔥 4 RANK SYSTEM
RANK_EMOJIS = {
    "owner": "👑",
    "coowner": "💎",
    "admin": "🔧",
    "cutie": "🎮"
}
RANK_NAMES = ["owner", "coowner", "admin", "cutie"]

# 🔥 ULTRA FAST BOT ROTATION SYSTEM
ROTATION_INDEX = 0
ROTATION_LOCK = asyncio.Lock()

async def get_next_bot_rotation():
    global ROTATION_INDEX
    async with ROTATION_LOCK:
        current = ROTATION_INDEX
        ROTATION_INDEX = (ROTATION_INDEX + 1) % len(BOT_TOKENS)
        return current

# 🔥 FIXED USER SYSTEM (INSTANT LOAD/SAVE)
def load_users():
    try:
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, 'r') as f:
                data = json.load(f)
            print(f"📁 Loaded {len(data)} users")
            return data
        return {}
    except Exception as e:
        print(f"❌ Load error: {e}")
        return {}

def save_users(users):
    try:
        with open(USERS_FILE, 'w') as f:
            json.dump(users, f, indent=2)
        print(f"💾 Saved {len(users)} users")
    except Exception as e:
        print(f"❌ Save error: {e}")

def get_user_rank(user_id):
    users = load_users()
    return users.get(str(user_id), "none")

def set_user_rank(user_id, rank):
    users = load_users()
    users[str(user_id)] = rank
    save_users(users)
    print(f"👑 PROMOTED {user_id} → {rank}")

def remove_user_rank(user_id):
    users = load_users()
    if str(user_id) in users:
        del users[str(user_id)]
        save_users(users)
    print(f"❌ DEPROMOTED {user_id}")

# 🔥 PERFECT PERMISSION CHECK
def check_permission(user_id, required_rank, command_name=""):
    rank = get_user_rank(user_id)
    rank_order = {"owner": 4, "coowner": 3, "admin": 2, "cutie": 1, "none": 0}
    user_level = rank_order.get(rank, 0)
    required_level = rank_order.get(required_rank, 0)
    if user_level < required_level:
        rank_display = rank.upper() if rank != "none" else "USER"
        return False, f"❌ **PERMISSION DENIED!**\n**{rank_display}** cannot use **{command_name or 'this command'}**\n**Contact Owner for promotion 👑**"
    return True, ""

# 🔥 ULTRA FAST SINGLE BOT COORDINATOR (ROTATION BASED)
last_single_cmd_time = {}
SINGLE_CMD_COOLDOWN = 0.1  # SUPER FAST

def should_handle_single_cmd(bot_id, update):
    cmd = update.message.text.split()[0][1:].lower()
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    key = f"{chat_id}_{user_id}_{cmd}"
    now = time.time()
    
    if key not in last_single_cmd_time:
        last_single_cmd_time[key] = now
        print(f"🎯 BOT {bot_id+1} handles SINGLE: /{cmd}")
        return True
    
    if now - last_single_cmd_time[key] > SINGLE_CMD_COOLDOWN:
        last_single_cmd_time[key] = now
        print(f"🎯 BOT {bot_id+1} handles SINGLE: /{cmd}")
        return True
    
    print(f"⏭️ BOT {bot_id+1} skips SINGLE: /{cmd}")
    return False

# ===== ULTRA FAST BOT STATES =====
bot_states = {i: {
    'loop_running': False, 
    'loop_task': None, 
    'active_chat_id': None, 
    'global_name': "Vaibhav Group", 
    'global_delay': 0.05,  # ULTRA FAST 50ms
    'app': None, 
    'loop_type': None
} for i in range(len(BOT_TOKENS))}

# 🔥 GLOBAL ULTRA FAST SYSTEMS
emoji_react_active = False
emoji_react_chat_id = None
current_emoji = "❤️"
slide_active = False
slide_chat_id = None
slide_text = ""
slide_delay = 0.1  # ULTRA FAST

def api_react(bot_token, chat_id, message_id, emoji):
    url = f"https://api.telegram.org/bot{bot_token}/setMessageReaction"
    data = {"chat_id": chat_id, "message_id": message_id, "reaction": [{"type": "emoji", "emoji": emoji}]}
    try:
        response = requests.post(url, json=data, timeout=2)  # FASTER TIMEOUT
        if response.status_code == 200:
            return True
    except:
        pass
    return False

async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global emoji_react_active, emoji_react_chat_id, current_emoji, slide_active, slide_chat_id, slide_text, slide_delay
    
    message = update.message
    if not message or message.from_user.is_bot or message.text.startswith('/'):
        return
    
    chat_id = message.chat_id
    
    if emoji_react_active and chat_id == emoji_react_chat_id:
        api_react(context.bot.token, chat_id, message.message_id, current_emoji)
    
    if slide_active and chat_id == slide_chat_id:
        try:
            await asyncio.sleep(slide_delay)
            await context.bot.send_message(
                chat_id=chat_id, 
                text=slide_text, 
                reply_to_message_id=message.message_id, 
                disable_notification=True
            )
            print(f"📱 SLIDED '{slide_text}'")
        except:
            pass

# 🔥 ULTRA FAST TITLE SETTER WITH BOT ROTATION
async def safe_set_title(app, chat_id, title, bot_id):
    for attempt in range(2):  # FASTER RETRIES
        try:
            await app.bot.set_chat_title(chat_id=chat_id, title=title)
            print(f"✅ BOT{bot_id+1} TITLE: {title[:30]}")
            return True
        except RetryAfter as e:
            await asyncio.sleep(max(e.retry_after * 0.5, 0.1))  # ULTRA FAST RECOVERY
        except (Forbidden, BadRequest):
            return False
        except:
            await asyncio.sleep(0.05)
    return False

# 🔥 ULTRA FAST ROTATION LOOPS
async def time_loop(bot_id, custom_name):
    state = bot_states[bot_id]
    state['global_name'] = custom_name or state['global_name']
    
    while state['loop_running']:
        try:
            if not state['active_chat_id'] or not state['app']:
                await asyncio.sleep(0.01)
                continue
            
            now = datetime.now().strftime("%H:%M:%S")
            title = f"{state['global_name']} | {now}"
            
            # ULTRA FAST - NO WAITING
            await safe_set_title(state['app'], state['active_chat_id'], title, bot_id)
            
            await asyncio.sleep(state['global_delay'])  # 50ms = ULTRA FAST
            
        except:
            await asyncio.sleep(0.01)

async def heart_loop(bot_id, custom_name):
    state = bot_states[bot_id]
    state['global_name'] = custom_name or state['global_name']
    
    while state['loop_running']:
        try:
            if not state['active_chat_id'] or not state['app']:
                await asyncio.sleep(0.01)
                continue
            
            h1, h2 = random.choice(hearts), random.choice(hearts)
            title = f"{h1} {state['global_name']} {h2}"
            
            await safe_set_title(state['app'], state['active_chat_id'], title, bot_id)
            await asyncio.sleep(state['global_delay'])
            
        except:
            await asyncio.sleep(0.01)

async def words_loop(bot_id, custom_name):
    state = bot_states[bot_id]
    state['global_name'] = custom_name or state['global_name']
    
    while state['loop_running']:
        try:
            if not state['active_chat_id'] or not state['app']:
                await asyncio.sleep(0.01)
                continue
            
            word = random.choice(words)
            title = f"{state['global_name']} {word} ❤️"
            
            await safe_set_title(state['app'], state['active_chat_id'], title, bot_id)
            await asyncio.sleep(state['global_delay'])
            
        except:
            await asyncio.sleep(0.01)

async def animal_loop(bot_id, custom_name):
    state = bot_states[bot_id]
    state['global_name'] = custom_name or state['global_name']
    
    while state['loop_running']:
        try:
            if not state['active_chat_id'] or not state['app']:
                await asyncio.sleep(0.01)
                continue
            
            animal = random.choice(animals)
            title = f"{animal} {state['global_name']} {animal}"
            
            await safe_set_title(state['app'], state['active_chat_id'], title, bot_id)
            await asyncio.sleep(state['global_delay'])
            
        except:
            await asyncio.sleep(0.01)

# 🔥 SINGLE BOT COMMANDS (ROTATION SYSTEM)
async def start(update: Update, context):
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    if not should_handle_single_cmd(bot_id, update):
        return
    
    rank = get_user_rank(update.effective_user.id)
    emoji = RANK_EMOJIS.get(rank, "👤")
    rank_display = rank.upper() if rank != "none" else "USER"
    bot_num = bot_id + 1
    
    await update.message.reply_text(
        f"""🤖 **BOT #{bot_num}** | 🚀 **VAIBHAV 7-BOT ULTRA FAST EMPIRE!** 🔥⚡💎

{emoji} **{rank_display}**: {update.effective_user.first_name}

📋 **/menu** - Your commands 👇

🔍 **/myrank** - Check rank""",
        parse_mode='Markdown'
    )

async def myrank(update: Update, context):
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    if not should_handle_single_cmd(bot_id, update):
        return
    
    user_id = update.effective_user.id
    rank = get_user_rank(user_id)
    emoji = RANK_EMOJIS.get(rank, "👤")
    rank_display = rank.upper() if rank != "none" else "USER"
    bot_num = bot_id + 1
    
    text = f"""🤖 **BOT #{bot_num}** | {emoji} **YOUR RANK:** {rank_display}

**Permissions:** {'✅ ULTRA FAST ACTIVE' if rank != 'none' else '❌ NONE'}"""
    
    if rank == "owner":
        text += """👑 **OWNER ULTRA COMMANDS:**
`/promote` `/depromote` `/ncloop*` `/slide` `/emoreact`"""
    elif rank == "coowner":
        text += """💎 **CO-OWNER ULTRA COMMANDS:**
`/ncloop*` `/slide` `/emoreact`"""
    elif rank == "admin":
        text += """🔧 **ADMIN ULTRA COMMANDS:**
`/ncloop2-4` `/slide` `/stop*`"""
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def menu(update: Update, context):
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    if not should_handle_single_cmd(bot_id, update):
        return
    
    allowed, msg = check_permission(update.effective_user.id, "admin", "/menu")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    rank = get_user_rank(update.effective_user.id)
    rank_display = rank.upper()
    emoji = RANK_EMOJIS[rank]
    bot_num = bot_id + 1
    
    text = f"""🤖 **BOT #{bot_num}** | 🚀 **VAIBHAV ULTRA FAST 7-BOT!** 🔥⚡💎🪙

{emoji} **{rank_display} ULTRA MODE!** ⚡"""
    
    if rank == "owner":
        text += """👑 **OWNER ULTRA FAST** 🔥⚡
├ /ncloop "name" → ⚡ TIME NCLOOP
├ /ncloop2 "name" → 💕 HEARTS NCLOOP  
├ /ncloop3 "name" → 📝 WORDS NCLOOP
├ /ncloop4 "name" → 🐶 ANIMALS NCLOOP
└ /emoreact ❤️ → 🎭 ULTRA REACT"""
    elif rank == "coowner":
        text += """💎 **CO-OWNER ULTRA** ⚡
├ /ncloop* → ALL LOOPS
└ /emoreact → ULTRA REACT"""
    elif rank == "admin":
        text += """🔧 **ADMIN ULTRA** ⚡
├ /ncloop2-4 → LOOPS
└ /slide → ULTRA SLIDE"""
    
    text += f"""

**⚡ ULTRA SPEED: 50ms delay!**
**🎯 BOT ROTATION: ACTIVE**
**{emoji} {rank_display} = MAX SPEED!**"""
    
    await update.message.reply_text(text, parse_mode='Markdown')

# 🔥 POWER COMMANDS (ALL BOTS ULTRA FAST)
async def ncloop(update: Update, context):
    allowed, msg = check_permission(update.effective_user.id, "coowner", "/ncloop")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    state = bot_states[bot_id]
    chat = update.effective_chat
    
    if chat.type not in ['group', 'supergroup']:
        await update.message.reply_text("❌ **GROUP ONLY!**")
        return
    
    custom_name = " ".join(context.args) if context.args else (chat.title or "Vaibhav Group")
    state['active_chat_id'] = chat.id
    state['app'] = context.application
    state['loop_type'] = "⚡TIME"
    
    if state['loop_running']:
        await update.message.reply_text(f"🔄 **⚡ NCLOOP {custom_name} ALREADY ULTRA FAST!**")
        return
    
    state['loop_running'] = True
    state['loop_task'] = asyncio.create_task(time_loop(bot_id, custom_name))
    await update.message.reply_text(f"⚡ **⏲️ ULTRA TIME LOOP ON: {custom_name}!** 50ms SPEED!")

# Similar ultra fast implementations for other loops...
async def ncloop2(update: Update, context):
    allowed, msg = check_permission(update.effective_user.id, "admin", "/ncloop2")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    state = bot_states[bot_id]
    chat = update.effective_chat
    
    if chat.type not in ['group', 'supergroup']:
        await update.message.reply_text("❌ **GROUP ONLY!**")
        return
    
    custom_name = " ".join(context.args) if context.args else (chat.title or "Vaibhav Group")
    state['active_chat_id'] = chat.id
    state['app'] = context.application
    state['loop_type'] = "💕HEARTS"
    
    if state['loop_running']:
        await update.message.reply_text(f"🔄 **💕 NCLOOP {custom_name} ALREADY ULTRA FAST!**")
        return
    
    state['loop_running'] = True
    state['loop_task'] = asyncio.create_task(heart_loop(bot_id, custom_name))
    await update.message.reply_text(f"💕 **💘 ULTRA HEARTS LOOP ON: {custom_name}!** ⚡")

async def ncloop3(update: Update, context):
    allowed, msg = check_permission(update.effective_user.id, "admin", "/ncloop3")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    state = bot_states[bot_id]
    chat = update.effective_chat
    
    if chat.type not in ['group', 'supergroup']:
        await update.message.reply_text("❌ **GROUP ONLY!**")
        return
    
    custom_name = " ".join(context.args) if context.args else (chat.title or "Vaibhav Group")
    state['active_chat_id'] = chat.id
    state['app'] = context.application
    state['loop_type'] = "📝WORDS"
    
    if state['loop_running']:
        await update.message.reply_text(f"🔄 **📝 NCLOOP {custom_name} ALREADY ULTRA FAST!**")
        return
    
    state['loop_running'] = True
    state['loop_task'] = asyncio.create_task(words_loop(bot_id, custom_name))
    await update.message.reply_text(f"📝 **💪 ULTRA WORDS LOOP ON: {custom_name}!** ⚡")

async def ncloop4(update: Update, context):
    allowed, msg = check_permission(update.effective_user.id, "admin", "/ncloop4")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    state = bot_states[bot_id]
    chat = update.effective_chat
    
    if chat.type not in ['group', 'supergroup']:
        await update.message.reply_text("❌ **GROUP ONLY!**")
        return
    
    custom_name = " ".join(context.args) if context.args else (chat.title or "Vaibhav Group")
    state['active_chat_id'] = chat.id
    state['app'] = context.application
    state['loop_type'] = "🐶ANIMALS"
    
    if state['loop_running']:
        await update.message.reply_text(f"🔄 **🐶 NCLOOP {custom_name} ALREADY ULTRA FAST!**")
        return
    
    state['loop_running'] = True
    state['loop_task'] = asyncio.create_task(animal_loop(bot_id, custom_name))
    await update.message.reply_text(f"🐾 **🐶 ULTRA ANIMAL LOOP ON: {custom_name}!** ⚡")

# 🔥 ULTRA FAST GLOBAL COMMANDS (All bots work)
async def slide(update: Update, context):
    allowed, msg = check_permission(update.effective_user.id, "admin", "/slide")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    global slide_active, slide_chat_id, slide_text
    chat = update.effective_chat
    
    if chat.type not in ['group', 'supergroup']:
        await update.message.reply_text("❌ **GROUP ONLY!**")
        return
    
    if not context.args:
        await update.message.reply_text("❌ **`/slide Vaibhav`**")
        return
    
    slide_text = " ".join(context.args)
    slide_chat_id = chat.id
    slide_active = True
    
    bot_num = (int(context.bot.id) % len(BOT_TOKENS)) + 1
    await update.message.reply_text(f"🤖 **BOT #{bot_num}** | 📱 **ULTRA SLIDE ON!** `{slide_text}` ⚡")

async def stop(update: Update, context):
    allowed, msg = check_permission(update.effective_user.id, "admin", "/stop")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    state = bot_states[bot_id]
    
    state['loop_running'] = False
    if state['loop_task']:
        state['loop_task'].cancel()
    
    bot_num = bot_id + 1
    await update.message.reply_text(f"🤖 **BOT #{bot_num}** | ⏹️ **ULTRA LOOP STOPPED!** ⚡")

async def emoreact(update: Update, context):
    allowed, msg = check_permission(update.effective_user.id, "owner", "/emoreact")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    global emoji_react_active, emoji_react_chat_id, current_emoji
    chat = update.effective_chat
    
    if chat.type not in ['group', 'supergroup']:
        await update.message.reply_text("❌ **GROUP ONLY!**")
        return
    
    current_emoji = context.args[0] if context.args else "❤️"
    emoji_react_chat_id = chat.id
    emoji_react_active = True
    
    bot_num = (int(context.bot.id) % len(BOT_TOKENS)) + 1
    await update.message.reply_text(f"🤖 **BOT #{bot_num}** | 🎭 **ULTRA REACTIONS ON!** `{current_emoji}` ⚡👑")

# 🔥 OTHER COMMANDS (SHORTENED FOR SPACE)
async def promote(update: Update, context):
    allowed, msg = check_permission(update.effective_user.id, "owner", "/promote")
    if not allowed:
        await update.message.reply_text(msg)
        return
    
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ **REPLY → `/promote coowner`**\n**Ranks:** `owner coowner admin cutie`", parse_mode='Markdown')
        return
    
    target_id = update.message.reply_to_message.from_user.id
    target_name = update.message.reply_to_message.from_user.first_name or "User"
    
    if not context.args or context.args[0].lower() not in RANK_NAMES:
        await update.message.reply_text(f"❌ **Valid:** `{RANK_NAMES}`\n**REPLY → `/promote coowner`**", parse_mode='Markdown')
        return
    
    rank = context.args[0].lower()
    set_user_rank(target_id, rank)
    emoji = RANK_EMOJIS[rank]
    bot_num = (int(context.bot.id) % len(BOT_TOKENS)) + 1
    
    await update.message.reply_text(f"🤖 **BOT #{bot_num}** | {emoji} **{target_name} → {rank.upper()}!** ⚡✅")

async def status(update: Update, context):
    bot_id = int(context.bot.id) % len(BOT_TOKENS)
    if not should_handle_single_cmd(bot_id, update):
        return
    
    allowed, msg = check_permission(update.effective_user.id, "admin", 