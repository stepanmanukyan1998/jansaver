import os
import asyncio
import logging
import sqlite3
import re
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, FSInputFile
from aiogram.filters import Command, CommandObject
from yt_dlp import YoutubeDL

# --- [ КОՆՖԻԳՈՒՐԱՑԻԱ ] ---
TOKEN = "8754219354:AAFcg6soIkBghFakf8yMRXbn8TnCOayfSNU"
ADMIN_ID = 874003629 
bot = Bot(token=TOKEN)
dp = Dispatcher()

FOOTER = "\nՆերբեռնված է՝ <b>@JanSaverBot</b>-ի միջոցով ✨"

logging.basicConfig(level=logging.INFO)

# --- [ ԲԱԶԱՅԻ ՀԵՏ ԱՇԽԱՏԱՆՔ (РАБОТА С БАЗОЙ) ] ---
def init_db():
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    # Создаем таблицу, если её нет
    cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                      (user_id INTEGER PRIMARY KEY, 
                       username TEXT, 
                       first_name TEXT)''')
    
    # ЛЕЧИЛКА: Проверяем наличие колонок (если база старая)
    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'username' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN username TEXT")
    if 'first_name' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN first_name TEXT")

    cursor.execute('''CREATE TABLE IF NOT EXISTS stats (key TEXT PRIMARY KEY, value INTEGER)''')
    cursor.execute("INSERT OR IGNORE INTO stats (key, value) VALUES ('total_downloads', 0)")
    conn.commit()
    conn.close()

def save_user(user_id, username, first_name):
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO users (user_id, username, first_name) VALUES (?, ?, ?)", 
                   (user_id, username, first_name))
    conn.commit()
    conn.close()

def increment_downloads():
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE stats SET value = value + 1 WHERE key = 'total_downloads'")
    conn.commit()
    conn.close()

# --- [ ՏԵՔՍՏԵՐ (ТЕКСТЫ) ] ---
TEXTS = {
    'welcome': "Բարի գալուստ <b>JanSaver</b>, {name} ջան: 📥\n\nԱյստեղ կարող ես արագ և անվճար ներբեռնել քո սիրելի <b>Reels</b>-երը, <b>TikTok</b>-ները, <b>Youtube Shorts</b>-երը կամ <b>Pinterest</b>-ի տեսանյութերը: Ուղարկիր հղումը, և մնացածը թող ինձ: 🤍✨",
    'wait': "🧪 <i>Մի վայրկյան, ջան, հիմա կախարդում եմ...</i>",
    'video_msg': "Հաճելի դիտում 🤍",
    'audio_msg': "Երաժշտությունը՝ քեզ համար ✨",
    'err_private': "ջան, այս պրոֆիլը փակ է, չեմ կարողանում մուտք գործել: 🔒",
    'err_invalid': "ջան, այս հղումը չի աշխատում կամ տեսանյութը հեռացված է: 🧐",
    'err_no_link': "Էս ի՞նչ ես գրել, <b>{name}</b> ջան: 😂 Ես միայն հղումներ եմ հասկանում: Ուղարկիր Reels-ի կամ TikTok-ի հղումը, որ գործ անեմ: 🚀",
}

# --- [ ԼՈԳԻԿԱ (ЛОГИКА СКАНЕРА) ] ---
async def download_all(url):
    if not os.path.exists('downloads'): os.makedirs('downloads')
    ffmpeg_path = os.path.join(os.getcwd(), 'ffmpeg.exe')
    if not os.path.exists(ffmpeg_path): ffmpeg_path = 'ffmpeg'
    ydl_opts_common = {
        'quiet': True, 'noplaylist': True, 'ffmpeg_location': ffmpeg_path,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    }
    v_opts = {'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best', 'outtmpl': 'downloads/v_%(id)s.%(ext)s'}
    v_opts.update(ydl_opts_common)
    a_opts = {'format': 'bestaudio/best', 'outtmpl': 'downloads/a_%(id)s.%(ext)s', 'postprocessors': [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'}]}
    a_opts.update(ydl_opts_common)
    loop = asyncio.get_event_loop()
    with YoutubeDL(v_opts) as ydl:
        info_v = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=True))
        video_file = ydl.prepare_filename(info_v)
    audio_file = None
    try:
        with YoutubeDL(a_opts) as ydl:
            info_a = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=True))
            path = ydl.prepare_filename(info_a)
            audio_file = os.path.splitext(path)[0] + '.mp3'
    except: pass
    return video_file, audio_file

# --- [ ՀԱՆԴԼԵՐՆԵՐ (ОБРАБОТЧИКИ) ] ---

@dp.message(Command("start"))
async def cmd_start(message: Message):
    user_id = message.from_user.id
    username = message.from_user.username or "չկա"
    first_name = message.from_user.first_name or "ջան"
    save_user(user_id, username, first_name)
    await message.answer(TEXTS['welcome'].format(name=first_name), parse_mode="HTML")

@dp.message(Command("admin"))
async def cmd_admin(message: Message):
    if message.from_user.id != ADMIN_ID:
        user_name = message.from_user.first_name or "ջան"
        await message.answer(TEXTS['err_no_link'].format(name=user_name), parse_mode="HTML")
        return
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0]
    cursor.execute("SELECT value FROM stats WHERE key = 'total_downloads'")
    downloads_count = cursor.fetchone()[0]
    conn.close()
    admin_msg = (f"<b>📊 JanSaver Վիճակագրություն:</b>\n\n👤 Օգտատերեր: <b>{users_count}</b>\n📥 Ներբեռնումներ: <b>{downloads_count}</b>\n\n"
                 "📜 Ցուցակը՝ /users\n📢 Ռասսիլկա՝ <code>/broadcast տեքստը</code>")
    await message.answer(admin_msg, parse_mode="HTML")

@dp.message(Command("users"))
async def cmd_users_list(message: Message):
    if message.from_user.id != ADMIN_ID: return
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT first_name, username, user_id FROM users")
    users = cursor.fetchall()
    conn.close()
    if not users:
        await message.answer("Բազան դատարկ է:")
        return
    response = "<b>👥 Օգտատերերի ցուցակը:</b>\n\n"
    for i, user in enumerate(users, 1):
        name, user_tag, u_id = user
        tag = f"@{user_tag}" if user_tag != "չկա" else "առանց նիքի"
        response += f"{i}. <b>{name}</b> ({tag}) | ID: <code>{u_id}</code>\n"
    await message.answer(response, parse_mode="HTML")

@dp.message(Command("broadcast"))
async def cmd_broadcast(message: Message, command: CommandObject):
    if message.from_user.id != ADMIN_ID: return
    if not command.args:
        await message.answer("Հաղորդագրության տեքստը չկա:")
        return
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()
    conn.close()
    count = 0
    for user in users:
        try:
            await bot.send_message(user[0], command.args, parse_mode="HTML")
            count += 1
            await asyncio.sleep(0.05)
        except: pass
    await message.answer(f"✅ Ուղարկվեց <b>{count}</b> հոգու:")

LINK_PATTERN = r'(https?://(?:www\.)?(?:instagram\.com|tiktok\.com|youtube\.com|youtu\.be|pinterest\.com|pin\.it)/[^\s]+)'

@dp.message(F.text.regexp(LINK_PATTERN))
async def handle_link(message: Message):
    url = message.text
    user_name = message.from_user.first_name or "ջան"
    status_msg = await message.answer(TEXTS['wait'], parse_mode="HTML")
    try:
        video_path, audio_path = await download_all(url)
        if video_path and os.path.exists(video_path):
            await message.answer_video(FSInputFile(video_path), caption=f"{TEXTS['video_msg']}\n{FOOTER}", parse_mode="HTML")
            os.remove(video_path)
        if audio_path and os.path.exists(audio_path):
            await message.answer_audio(FSInputFile(audio_path), caption=f"{TEXTS['audio_msg']}\n{FOOTER}", parse_mode="HTML")
            os.remove(audio_path)
        increment_downloads()
        await status_msg.delete()
    except Exception as e:
        logging.error(f"Error: {e}")
        await status_msg.edit_text(f"<b>{user_name}</b> {TEXTS['err_invalid']}", parse_mode="HTML")

@dp.message(F.text)
async def handle_unknown(message: Message):
    user_name = message.from_user.first_name or "ջան"
    await message.answer(TEXTS['err_no_link'].format(name=user_name), parse_mode="HTML")

async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
