import os, re, tempfile, asyncio
from urllib.parse import quote_plus
import yt_dlp
from shazamio import Shazam
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.environ["BOT_TOKEN"]
INSTA = re.compile(r"https?://(?:www\.)?instagram\.com/\S+")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Video yoki Instagram havolasini yuboring.")

async def find_music(msg, path):
    try:
        track = (await Shazam().recognize(path)).get("track")
    except Exception as e:
        print(e)
        track = None
    if not track:
        await msg.reply_text("Musiqa topilmadi.")
        return
    name = f"{track.get('subtitle', '')} - {track.get('title', '')}"
    link = "https://www.youtube.com/results?search_query=" + quote_plus(name)
    await msg.reply_text(f"🎵 {name}\n{link}")

async def media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    item = msg.video or msg.video_note or msg.audio or msg.voice or msg.document
    if item.file_size > 20 * 1024 * 1024:
        await msg.reply_text("Fayl 20 MB dan katta.")
        return
    await msg.reply_text("Qidiryapman...")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "input")
        await (await item.get_file()).download_to_drive(path)
        await find_music(msg, path)

def download(url, d):
    opts = {"outtmpl": os.path.join(d, "v.%(ext)s"), "format": "mp4/best", "noplaylist": True}
    with yt_dlp.YoutubeDL(opts) as y:
        return y.prepare_filename(y.extract_info(url, download=True))

async def link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    found = INSTA.search(msg.text)
    if not found:
        await msg.reply_text("Instagram havolasini yuboring.")
        return
    await msg.reply_text("Yuklayapman...")
    with tempfile.TemporaryDirectory() as d:
        try:
            path = await asyncio.to_thread(download, found.group(), d)
        except Exception as e:
            print(e)
            await msg.reply_text("Yuklab bo'lmadi. Video yopiq yoki Instagram bloklagan.")
            return
        if os.path.getsize(path) <= 50 * 1024 * 1024:
            with open(path, "rb") as f:
                await msg.reply_video(f)
        else:
            await msg.reply_text("Video 50 MB dan katta.")
        await find_music(msg, path)

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.VIDEO | filters.VIDEO_NOTE | filters.AUDIO | filters.VOICE | filters.Document.VIDEO, media))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, link))
app.run_polling()
