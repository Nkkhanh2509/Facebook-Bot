
import os
from pathlib import Path
from typing import Any

import requests

from _modules._common import safe_send

SUPPORTED_LANGUAGES = {
    "af", "sq", "am", "ar", "hy", "az", "bn", "bs", "bg", "ca", "ceb",
    "zh-CN", "zh-TW", "co", "hr", "cs", "da", "nl", "en", "eo", "et",
    "fi", "fr", "fy", "gl", "ka", "de", "el", "gu", "ht", "ha",
    "haw", "iw", "hi", "hmn", "hu", "is", "ig", "id", "ga", "it",
    "ja", "jw", "kn", "kk", "km", "ko", "ku", "ky", "lo", "la",
    "lv", "lt", "lb", "mk", "mg", "ms", "ml", "mt", "mi", "mr",
    "mn", "my", "ne", "no", "ny", "ps", "fa", "pl", "pt", "pa",
    "ro", "ru", "sr", "st", "si", "sk", "sl", "so", "es", "su",
    "sw", "sv", "tl", "ta", "te", "th", "tr", "uk", "ur", "uz",
    "vi", "cy", "xh", "yi", "yo", "zu"
}

def _download_tts(text: str, lang: str, path: str) -> None:
    url = (
        "https://translate.google.com/translate_tts"
        f"?ie=UTF-8&q={requests.utils.quote(text)}&tl={requests.utils.quote(lang)}&client=tw-ob"
    )
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        ),
        "Referer": "https://translate.google.com/",
    }
    response = requests.get(url, headers=headers, stream=True, timeout=30)
    response.raise_for_status()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)

def cmd_say(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    thread_id = str(snap.get("replyToID") or snap.get("thread_id") or snap.get("threadID") or "")
    if not thread_id:
        safe_send(bot, snap, "❌ Không xác định được Thread ID.")
        return

    sender_id = str(snap.get("userID") or snap.get("author_id") or snap.get("senderID") or "")
    text = arg.strip()
    if snap.get("type") == "message_reply" and not text:
        text = str(snap.get("messageReply", {}).get("body") or "").strip()

    if not text:
        safe_send(bot, snap, "⚠️ Vui lòng nhập văn bản hoặc trả lời một tin nhắn để bot nói.")
        return

    parts = text.split(None, 1)
    lang = "vi"
    if parts and parts[0].lower() in SUPPORTED_LANGUAGES:
        if len(parts) > 1:
            lang = parts[0].lower()
            text = parts[1].strip()
        else:
            safe_send(bot, snap, "⚠️ Vui lòng nhập văn bản sau mã ngôn ngữ.")
            return

    if not text:
        safe_send(bot, snap, "⚠️ Văn bản không được để trống.")
        return

    cache_dir = os.path.join(os.getcwd(), "temp", "say")
    os.makedirs(cache_dir, exist_ok=True)
    file_path = os.path.join(cache_dir, f"{thread_id}_{sender_id}.mp3")

    try:
        log("bot", f"Đang tạo TTS ({lang}) cho thread {thread_id}")
        _download_tts(text, lang, file_path)

        from _messaging._attachments import func as upload_attachment

        upload_result = upload_attachment(file_path, bot.dataFB)
        attachment_id = upload_result and upload_result.get("attachmentID")
        if not attachment_id:
            raise RuntimeError("Không lấy được attachmentID sau khi upload audio.")

        bot._reply(snap, "🔊 Đã tạo âm thanh.", typeAttachment="audio", attachmentID=attachment_id)
    except Exception as exc:
        log("err", f"[say] Lỗi TTS: {exc}")
        safe_send(bot, snap, f"❌ Không thể tạo âm thanh: {exc}")
    finally:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass

COMMANDS = {"say": cmd_say}
ALIASES = {"tts": "say"}