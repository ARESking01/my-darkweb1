import asyncio
import aiohttp
import json
import os
import time
import random

# ===== CONFIG =====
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
SUDO_FILE = "sudo_users.json"

# SUDO SYSTEM
sudo_users = {str(OWNER_USER_ID): "owner"}
if os.path.exists(SUDO_FILE):
    try:
        with open(SUDO_FILE, 'r') as f:
            sudo_users.update(json.load(f))
    except: pass

def is_sudo(user_id: int) -> bool:
    return str(user_id) in sudo_users

# CONTENT
hearts = ["❤️", "💕", "♥️", "💖", "💗"] * 50
words = ["cudkd", "cud", "tmkc", "chmr", "dafan"] * 50
animals = ["🐶", "🐱", "🐭", "🐹", "🐰", "🦊", "🐻", "🐼", "🐨", "🐯", "🦁", "🐮", "🐷", "🐸", "🐵"] * 20

# STATES
ncs_states = {}
slide_states = {}
ncs_lock = asyncio.Lock()
slide_lock = asyncio.Lock()

async def api_call(session, token, endpoint, data=None):
    url = f"https://api.telegram.org/bot{token}/{endpoint}"
    try:
        async with session.post(url, json=data, timeout=aiohttp.ClientTimeout(total=0.2)) as resp:
            return resp.status == 200
    except:
        return False

# NC WORKER
async def ncs_worker(token: str):
    async with aiohttp.ClientSession() as session:
        while True:
            async with ncs_lock:
                active_chats = {cid: st for cid, st in ncs_states.items() if st.get("active")}
            
            if active_chats:
                for chat_id, st in list(active_chats.items()):
                    loop_type = st.get("type", "")
                    name = st.get("name", "Vaibhav")
                    
                    if loop_type == "TIME":
                        title = f"{name} | {time.strftime('%H:%M:%S')}"
                    elif loop_type == "HEARTS":
                        title = f"{random.choice(hearts)} {name} {random.choice(hearts)}"
                    elif loop_type == "WORDS":
                        title = f"{name} {random.choice(words)} ❤️"
                    else:
                        title = f"{random.choice(animals)} {name} {random.choice(animals)}"
                    
                    await api_call(session, token, "setChatTitle", {"chat_id": chat_id, "title": title[:100]})
            
            await asyncio.sleep(0.001)

# SLIDE WORKER
async def slide_worker(token: str):
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=100)) as session:
        while True:
            async with slide_lock:
                active_slides = {cid: st for cid, st in slide_states.items() if st.get("active")}
            
            if active_slides:
                for chat_id, st in list(active_slides.items()):
                    text = st.get("text", "")
                    target = st.get("target_msg_id")
                    
                    data = {
                        "chat_id": chat_id,
                        "text": text,
                        "disable_notification": True,
                        "disable_web_page_preview": True
                    }
                    if target:
                        data["reply_to_message_id"] = target
                    
                    await api_call(session, token, "sendMessage", data)
            
            await asyncio.sleep(0.0005)

async def start_ncs(chat_id: int, loop_type: str, name: str):
    async with ncs_lock:
        ncs_states[chat_id] = {"active": True, "type": loop_type, "name": name}

async def stop_ncs(chat_id: int = None):
    async with ncs_lock:
        if chat_id is None:
            for cid in list(ncs_states): ncs_states[cid]["active"] = False
        else:
            if chat_id in ncs_states: ncs_states[chat_id]["active"] = False

async def start_slide(chat_id: int, text: str, target=None):
    async with slide_lock:
        slide_states[chat_id] = {"active": True, "text": text, "target_msg_id": target}

async def stop_slide(chat_id: int = None):
    async with slide_lock:
        if chat_id is None:
            for cid in list(slide_states): slide_states[cid]["active"] = False
        else:
            if chat_id in slide_states: slide_states[chat_id]["active"] = False

async def poll_bot(token: str):
    async with aiohttp.ClientSession() as session:
        offset = 0
        while True:
            try:
                async with session.get(
                    f"https://api.telegram.org/bot{token}/getUpdates",
                    params={"offset": offset + 1, "timeout": 1}
                ) as resp:
                    data = await resp.json()
                if not data.get("ok"):
                    await asyncio.sleep(0.5)
                    continue
                for update in data.get("result", []):
                    offset = update["update_id"]
                    msg = update.get("message")
                    if not msg or not msg.get("text"): continue
                    text = msg["text"].strip()
                    if not text.startswith("-"): continue
                    
                    chat_id = msg["chat"]["id"]
                    user_id = msg["from"]["id"]
                    cmd, *args = text[1:].lower().split()
                    args = " ".join(args)
                    reply_to = msg.get("reply_to_message", {}).get("message_id")
                    
                    if not is_sudo(user_id): continue
                    
                    if cmd == "ncloop": await start_ncs(chat_id, "TIME", args or "Vaibhav")
                    elif cmd == "ncloop2": await start_ncs(chat_id, "HEARTS", args or "Vaibhav")
                    elif cmd == "stopnc": await stop_ncs(chat_id)
                    elif cmd == "stopallnc": await stop_ncs()
                    elif cmd == "slide" and args: await start_slide(chat_id, args)
                    elif cmd == "targetslide" and args and reply_to: await start_slide(chat_id, args, reply_to)
                    elif cmd == "stopslide": await stop_slide(chat_id)
                    elif cmd == "stopallslide": await stop_slide()
                await asyncio.sleep(0.01)
            except: await asyncio.sleep(0.5)

async def main():
    print("🚀 SCRIPT 2 (Prefix: -) - G2")
    worker_tasks = []
    for token in BOT_TOKENS:
        worker_tasks.extend([asyncio.create_task(ncs_worker(token)), asyncio.create_task(slide_worker(token))])
    poll_task = asyncio.create_task(poll_bot(BOT_TOKENS[0]))
    await asyncio.gather(*worker_tasks, poll_task, return_exceptions=True)

if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: pass
