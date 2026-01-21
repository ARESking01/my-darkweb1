import asyncio
import telethon
import os
import base64
import yt_dlp
from telethon import TelegramClient, events
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.photos import UploadProfilePhotoRequest, DeletePhotosRequest
from openai import OpenAI

# The newest OpenAI model is "gpt-5" which was released August 7, 2025.
# do not change this unless explicitly requested by the user

api_id = 37878138
api_hash = "240fd4c2458f0b331b4fba5ed5b91c73"

# Replit AI Integrations setup
AI_INTEGRATIONS_OPENAI_API_KEY = os.environ.get("AI_INTEGRATIONS_OPENAI_API_KEY")
AI_INTEGRATIONS_OPENAI_BASE_URL = os.environ.get("AI_INTEGRATIONS_OPENAI_BASE_URL")

if AI_INTEGRATIONS_OPENAI_API_KEY:
    openai_client = OpenAI(
        api_key=AI_INTEGRATIONS_OPENAI_API_KEY,
        base_url=AI_INTEGRATIONS_OPENAI_BASE_URL
    )
else:
    openai_client = None

# 🔹 KENTO MESSAGES
KENTO_MESSAGES = [
    "Teri ma Kali randy 💔🦋",
    "Chal Ma Chuda mere se 🖕",
    "Chal Kento ko Baap Bol",
    "Teri ma mar du randyke 😂🦋",
    "KHAKE BURGUR TERI MA CHODU GHAR GHAR",
    "BAAP BOL MUJHE GAREEB",
    "Teri ma bhooki randy",
    "Chal na gawar",
    "Hakla kyun rha tu😂"
]

# Track active loops per chat
active_kento_loops = {}

async def main():
    async with TelegramClient("session", api_id, api_hash) as client:
        # Song feature handler
        @client.on(events.NewMessage(pattern="-song", outgoing=True))
        async def song_handler(event):
            song_name = event.message.message.replace("-song", "").strip()
            if not song_name:
                await event.edit("❌ Please provide a song name after -song")
                return
            
            await event.edit(f"🎵 Searching and downloading: {song_name}...")
            
            # yt-dlp options for high-quality audio
            file_base = f"temp_song_{event.id}"
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': f'{file_base}.%(ext)s',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'quiet': True,
                'no_warnings': True,
                'default_search': 'ytsearch',
                'noplaylist': True,
            }
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(f"ytsearch:{song_name}", download=True)
                    if 'entries' in info and len(info['entries']) > 0:
                        video_info = info['entries'][0]
                    else:
                        video_info = info
                    
                    file_path = f"{file_base}.mp3"
                    
                    if os.path.exists(file_path):
                        await event.edit(f"📤 Sending: {video_info['title']}...")
                        try:
                            # Try sending as voice note first
                            await client.send_file(
                                event.chat_id,
                                file_path,
                                voice_note=True,
                                reply_to=event.reply_to_msg_id,
                                attributes=[telethon.tl.types.DocumentAttributeAudio(
                                    duration=int(video_info.get('duration', 0)),
                                    title=video_info.get('title'),
                                    performer=video_info.get('uploader')
                                )]
                            )
                        except telethon.errors.rpcerrorlist.ChatSendAudiosForbiddenError:
                            # Fallback to document if voice note/audio is forbidden
                            await event.edit(f"⚠️ Voice notes forbidden. Sending as file: {video_info['title']}...")
                            await client.send_file(
                                event.chat_id,
                                file_path,
                                force_document=True,
                                reply_to=event.reply_to_msg_id
                            )
                        
                        await event.delete()
                        if os.path.exists(file_path):
                            os.remove(file_path)
                    else:
                        await event.edit("❌ Failed to download song.")
            except Exception as e:
                print(f"⚠️ Song error: {e}")
                await event.edit(f"❌ Error: {e}")

        # Voice Note feature handler
        @client.on(events.NewMessage(pattern="-vn", outgoing=True))
        async def vn_handler(event):
            text = event.message.message.replace("-vn", "").strip()
            if not text:
                await event.edit("❌ Please provide text after -vn")
                return
            
            await event.edit("🎤 Generating voice note...")
            
            if not openai_client:
                await event.edit("❌ OpenAI integration not configured. Please add the OpenAI integration in Replit.")
                return
            
            try:
                response = openai_client.chat.completions.create(
                    model="gpt-audio-mini",
                    modalities=["text", "audio"],
                    audio={"voice": "alloy", "format": "wav"},
                    messages=[
                        {"role": "system", "content": "You are a text-to-speech assistant. You must output the user's text as audio. Repeat the text exactly as provided."},
                        {"role": "user", "content": text},
                    ],
                )
                
                audio_data = getattr(response.choices[0].message, "audio", None)
                if audio_data and hasattr(audio_data, "data"):
                    audio_bytes = base64.b64decode(audio_data.data)
                    file_name = f"temp_vn_{event.id}.wav"
                    with open(file_name, "wb") as f:
                        f.write(audio_bytes)
                    
                    await client.send_file(
                        event.chat_id,
                        file_name,
                        voice_note=True,
                        reply_to=event.reply_to_msg_id
                    )
                    await event.delete()
                    if os.path.exists(file_name):
                        os.remove(file_name)
                else:
                    await event.edit("❌ Model did not return audio.")
            except Exception as e:
                print(f"⚠️ Voice Note error: {e}")
                await event.edit(f"❌ Error: {e}")

        # Clone feature handler
        @client.on(events.NewMessage(pattern="-cl", outgoing=True))
        async def clone_handler(event):
            if not event.is_reply:
                await event.edit("❌ Reply to a user to clone them.")
                return
            
            reply_msg = await event.get_reply_message()
            target_user = await client.get_entity(reply_msg.sender_id)
            
            await event.edit(f"👤 Cloning {target_user.first_name}...")
            
            try:
                # 1. Update Name and Bio
                full_target = await client(telethon.functions.users.GetFullUserRequest(target_user))
                about = full_target.full_user.about or ""
                
                await client(UpdateProfileRequest(
                    first_name=target_user.first_name or "",
                    last_name=target_user.last_name or "",
                    about=about
                ))
                
                # 2. Update Profile Photo
                photos = await client.get_profile_photos(target_user)
                if photos:
                    # Download the latest photo
                    path = await client.download_media(photos[0])
                    # Upload it as our own
                    await client(UploadProfilePhotoRequest(
                        file=await client.upload_file(path)
                    ))
                    if os.path.exists(path):
                        os.remove(path)
                else:
                    # If target has no photo, delete our current photo to match
                    my_photos = await client.get_profile_photos('me')
                    if my_photos:
                        await client(DeletePhotosRequest(id=my_photos))
                
                await event.edit("Summon successful")
            except Exception as e:
                print(f"⚠️ Cloning error: {e}")
                await event.edit(f"❌ Error: {e}")

        # Reset profile feature handler
        @client.on(events.NewMessage(pattern="-reset", outgoing=True))
        async def reset_handler(event):
            await event.edit("♻️ Resetting profile...")
            try:
                # Set a default name and bio
                await client(UpdateProfileRequest(
                    first_name="User",
                    last_name="",
                    about="Telegram User"
                ))
                
                # Delete profile photos
                my_photos = await client.get_profile_photos('me')
                if my_photos:
                    await client(DeletePhotosRequest(id=my_photos))
                
                await event.edit("✅ Profile reset to default.")
            except Exception as e:
                print(f"⚠️ Reset error: {e}")
                await event.edit(f"❌ Error: {e}")

        # Update bio feature handler
        @client.on(events.NewMessage(pattern="-bio", outgoing=True))
        async def bio_handler(event):
            new_bio = event.message.message.replace("-bio", "").strip()
            if not new_bio:
                await event.edit("❌ Please provide a bio after -bio")
                return
            
            await event.edit("📝 Updating bio...")
            try:
                await client(UpdateProfileRequest(about=new_bio))
                await event.edit("✅ Bio updated successfully.")
            except Exception as e:
                print(f"⚠️ Bio error: {e}")
                await event.edit(f"❌ Error: {e}")

        # Set First Name feature handler
        @client.on(events.NewMessage(pattern="-sc", outgoing=True))
        async def set_name_handler(event):
            new_name = event.message.message.replace("-sc", "").strip()
            if not new_name:
                await event.edit("❌ Please provide a name after -sc")
                return
            await event.edit("👤 Updating first name...")
            try:
                await client(UpdateProfileRequest(first_name=new_name))
                await event.edit("✅ First name updated.")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        # Set Last Name feature handler
        @client.on(events.NewMessage(pattern="-ss", outgoing=True))
        async def set_surname_handler(event):
            new_surname = event.message.message.replace("-ss", "").strip()
            if not new_surname:
                await event.edit("❌ Please provide a surname after -ss")
                return
            await event.edit("👤 Updating last name...")
            try:
                await client(UpdateProfileRequest(last_name=new_surname))
                await event.edit("✅ Last name updated.")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        # Set Profile Photo feature handler (by reply)
        @client.on(events.NewMessage(pattern="-sp", outgoing=True))
        async def set_photo_handler(event):
            if not event.is_reply:
                await event.edit("❌ Please reply to a photo with -sp")
                return
            reply_msg = await event.get_reply_message()
            if not reply_msg.photo:
                await event.edit("❌ Replied message must contain a photo.")
                return
            await event.edit("🖼️ Updating profile photo...")
            try:
                path = await client.download_media(reply_msg.photo)
                await client(UploadProfilePhotoRequest(file=await client.upload_file(path)))
                if os.path.exists(path):
                    os.remove(path)
                await event.edit("✅ Profile photo updated.")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        # Slot Machine Game
        @client.on(events.NewMessage(pattern="-slot", outgoing=True))
        async def slot_handler(event):
            import random
            emojis = ["🍎", "🍋", "🍒", "💎", "🔔"]
            res = [random.choice(emojis) for _ in range(3)]
            msg = f"🎰 Slot Machine 🎰\n\n| {res[0]} | {res[1]} | {res[2]} |\n\n"
            if len(set(res)) == 1:
                msg += "🎉 JACKPOT! You won! 🎉"
            elif len(set(res)) == 2:
                msg += "✨ Close! You got two matching! ✨"
            else:
                msg += "❌ Better luck next time! ❌"
            await event.edit(msg)

        # Hacking Simulation
        @client.on(events.NewMessage(pattern="-hack", outgoing=True))
        async def hack_handler(event):
            if not event.is_reply:
                await event.edit("❌ Reply to a user to hack them!")
                return
            reply_msg = await event.get_reply_message()
            target = await client.get_entity(reply_msg.sender_id)
            target_name = target.first_name
            
            stages = [
                f"📡 Connecting to {target_name}'s database...",
                "🔓 Bypassing two-factor authentication...",
                "📁 Accessing private media and files...",
                "💬 Extracting deleted chat history...",
                "💉 Injecting malicious script...",
                f"✅ Hacking complete! Data from {target_name} uploaded to server."
            ]
            
            for stage in stages:
                await event.edit(stage)
                await asyncio.sleep(1.5)

        # Roast command (using AI if available, otherwise fallback)
        @client.on(events.NewMessage(pattern="-roast", outgoing=True))
        async def roast_handler(event):
            if not event.is_reply:
                await event.edit("❌ Reply to someone to roast them!")
                return
            
            await event.edit("🔥 Preparing the roast...")
            
            if openai_client:
                try:
                    response = openai_client.chat.completions.create(
                        model="gpt-4o",
                        messages=[{"role": "user", "content": "Write a funny, creative roast for a friend. Keep it edgy but within Telegram's TOS."}]
                    )
                    roast = response.choices[0].message.content
                except Exception:
                    roast = "Your face is enough of a roast."
            else:
                roasts = [
                    "You're the reason the gene pool needs a lifeguard.",
                    "I'd roast you, but my mom told me not to burn trash.",
                    "If laughter is the best medicine, your face must be curing the world."
                ]
                import random
                roast = random.choice(roasts)
            
            await event.edit(roast)

        # Bash command (predefined aggressive messages)
        @client.on(events.NewMessage(pattern="-bash", outgoing=True))
        async def bash_handler(event):
            if not event.is_reply:
                await event.edit("❌ Reply to someone to bash them!")
                return
            
            bash_msgs = [
                "Tu gawar hai kya? 😂",
                "Chal nikal yahan se loser.",
                "Teri aukat nahi mujhse baat karne ki.",
                "Dimaag bech ke aaya hai kya? 🤡"
            ]
            import random
            await event.edit(random.choice(bash_msgs))

        # Help Menu
        @client.on(events.NewMessage(pattern="-menu", outgoing=True))
        async def menu_handler(event):
            menu_text = """
✨ **Userbot Menu** ✨

🎵 **Media**
`-song [name]` - Download song
`-vn [text]` - Text to Voice Note

👤 **Profile**
`-cl` - Full Clone (reply)
`-vl [username]` - Clone by Username
`-reset` - Default Profile
`-sc [name]` - Set First Name
`-ss [surname]` - Set Last Name
`-sp` - Set DP (reply to photo)
`-bio [text]` - Set Bio

🎮 **Games & Fun**
`-slot` - Slot Machine
`-hack` - Hack Simulation
`-roast` - AI Roast
`-bash` - Quick Bash

🛠️ **Utilities**
`-info` - User Info
`-id` - Chat/User ID
`-calc [expr]` - Calculator
`-google [query]` - Google Link
`-purge` - Delete your messages (reply)
`-kick` - Kick user (reply)
`-off` - Stop Kento loop
"""
            await event.edit(menu_text)

        # User Info
        @client.on(events.NewMessage(pattern="-info", outgoing=True))
        async def info_handler(event):
            target = event.chat_id
            if event.is_reply:
                reply = await event.get_reply_message()
                target = reply.sender_id
            
            user = await client.get_entity(target)
            full = await client(telethon.functions.users.GetFullUserRequest(user))
            
            info = f"👤 **User Info**\n"
            info += f"Name: {user.first_name} {user.last_name or ''}\n"
            info += f"ID: `{user.id}`\n"
            info += f"Username: @{user.username if user.username else 'None'}\n"
            info += f"Bio: {full.full_user.about if full.full_user.about else 'None'}"
            await event.edit(info)

        # ID Handler
        @client.on(events.NewMessage(pattern="-id", outgoing=True))
        async def id_handler(event):
            if event.is_reply:
                reply = await event.get_reply_message()
                await event.edit(f"User ID: `{reply.sender_id}`\nChat ID: `{event.chat_id}`")
            else:
                await event.edit(f"Chat ID: `{event.chat_id}`")

        # Purge command (delete your messages)
        @client.on(events.NewMessage(pattern="-purge", outgoing=True))
        async def purge_handler(event):
            if not event.is_reply:
                await event.edit("❌ Reply to a message to start purging from there.")
                return
            
            await event.edit("🧹 Purging messages...")
            count = 0
            async for msg in client.iter_messages(event.chat_id, min_id=event.reply_to_msg_id, from_user="me"):
                await msg.delete()
                count += 1
            
            status = await event.respond(f"✅ Purged {count} messages.")
            await asyncio.sleep(3)
            await status.delete()

        # Kick command (requires admin rights)
        @client.on(events.NewMessage(pattern="-kick", outgoing=True))
        async def kick_handler(event):
            if not event.is_reply:
                await event.edit("❌ Reply to a user to kick them.")
                return
            
            reply_msg = await event.get_reply_message()
            try:
                await client.kick_participant(event.chat_id, reply_msg.sender_id)
                await event.edit("👞 User kicked successfully.")
            except Exception as e:
                await event.edit(f"❌ Failed to kick: {e}")

        # Calculate command
        @client.on(events.NewMessage(pattern="-calc", outgoing=True))
        async def calc_handler(event):
            expr = event.message.message.replace("-calc", "").strip()
            if not expr:
                await event.edit("❌ Provide an expression (e.g., -calc 2+2)")
                return
            try:
                # Basic safety check for characters
                allowed = "0123456789+-*/(). "
                if all(c in allowed for c in expr):
                    result = eval(expr)
                    await event.edit(f"🔢 **Result:** `{result}`")
                else:
                    await event.edit("❌ Invalid characters in expression.")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        # Google search link
        @client.on(events.NewMessage(pattern="-google", outgoing=True))
        async def google_handler(event):
            query = event.message.message.replace("-google", "").strip()
            if not query:
                await event.edit("❌ Provide a search query.")
                return
            link = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            await event.edit(f"🔍 **Google Search:** [{query}]({link})")

        # Clone by Username feature handler
        @client.on(events.NewMessage(pattern="-vl", outgoing=True))
        async def clone_username_handler(event):
            username = event.message.message.replace("-vl", "").strip()
            if not username:
                await event.edit("❌ Please provide a username after -vl")
                return
            
            await event.edit(f"👤 Searching for {username}...")
            
            try:
                target_user = await client.get_entity(username)
                await event.edit(f"👤 Cloning {target_user.first_name}...")
                
                # 1. Update Name and Bio
                full_target = await client(telethon.functions.users.GetFullUserRequest(target_user))
                about = full_target.full_user.about or ""
                
                await client(UpdateProfileRequest(
                    first_name=target_user.first_name or "",
                    last_name=target_user.last_name or "",
                    about=about
                ))
                
                # 2. Update Profile Photo
                photos = await client.get_profile_photos(target_user)
                if photos:
                    path = await client.download_media(photos[0])
                    await client(UploadProfilePhotoRequest(
                        file=await client.upload_file(path)
                    ))
                    if os.path.exists(path):
                        os.remove(path)
                else:
                    my_photos = await client.get_profile_photos('me')
                    if my_photos:
                        await client(DeletePhotosRequest(id=my_photos))
                
                await event.edit("Summon successful")
            except Exception as e:
                print(f"⚠️ Cloning error: {e}")
                await event.edit(f"❌ Error: {e}")

        # Stop command handler
        @client.on(events.NewMessage(pattern="-off", outgoing=True))
        async def off_handler(event):
            chat_id = event.chat_id
            if chat_id in active_kento_loops:
                active_kento_loops[chat_id] = False
                await event.edit("🛑 Kento mode stopped.")
            else:
                await event.edit("❌ No active Kento loop in this chat.")

        # Kento Reply Mode handler
        @client.on(events.NewMessage(pattern="-kento", outgoing=True))
        async def kento_handler(event):
            if not event.is_reply:
                await event.edit("❌ Please reply to a message with -kento")
                return
            
            chat_id = event.chat_id
            if chat_id in active_kento_loops and active_kento_loops[chat_id]:
                await event.edit("⚠️ A Kento loop is already active here.")
                return
            
            reply_msg = await event.get_reply_message()
            chat = await event.get_input_chat()
            
            await event.delete() 
            
            print(f"🔥 Kento mode activated in chat {chat_id}")
            active_kento_loops[chat_id] = True
            
            msg_count = 0
            while active_kento_loops.get(chat_id, False):
                for msg_text in KENTO_MESSAGES:
                    if not active_kento_loops.get(chat_id, False):
                        break
                        
                    try:
                        await client.send_message(
                            chat, 
                            msg_text, 
                            reply_to=reply_msg.id
                        )
                        msg_count += 1
                        
                        if msg_count % 3 == 0:
                            for _ in range(10): 
                                if not active_kento_loops.get(chat_id, False):
                                    break
                                await asyncio.sleep(1)
                        else:
                            await asyncio.sleep(1)
                            
                    except telethon.errors.rpcerrorlist.FloodWaitError as e:
                        print(f"🛑 FloodWait: waiting {e.seconds} seconds...")
                        await asyncio.sleep(e.seconds)
                    except Exception as e:
                        print(f"⚠️ Kento error: {e}")
                        await asyncio.sleep(5)
            
            print(f"🏁 Kento loop ended in chat {chat_id}")

        print("🤖 Bot is running. Commands: -cl, -kento, -off, -vn, -song")
        await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())