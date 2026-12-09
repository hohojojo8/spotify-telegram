"""
کانال اصلی  ->  کانال بکاپ

فایل‌های صوتی‌ای که @DeezerMusicBot در کانال اصلی می‌گذارد را با copyMessage به کانال بکاپ کپی می‌کند.
(copyMessage فایل را دوباره آپلود نمی‌کند و بالایش «Forwarded from» نمی‌آید.)

چطور کار می‌کند: بات (که در کانال اصلی ادمین است) پست‌های کانال را با getUpdates می‌گیرد.
تلگرام آپدیت‌های خوانده‌نشده را حدود ۲۴ ساعت نگه می‌دارد؛ پس این اسکریپت باید دست‌کم
روزی یک بار اجرا شود وگرنه فایل‌های آن بازه از دست می‌روند.

لازم:   BOT_TOKEN, SOURCE_CHAT_ID (آیدی عددی -100... کانال اصلی), BACKUP_CHAT_ID (@username یا آیدی عددی)
اختیاری: PROXY
"""
import json
import os
import time

import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
SOURCE    = int(os.environ["SOURCE_CHAT_ID"])
TARGET    = os.environ["BACKUP_CHAT_ID"]
PROXY     = os.environ.get("PROXY", "").strip() or None
API       = f"https://api.telegram.org/bot{BOT_TOKEN}"
ALLOWED   = json.dumps(["channel_post"])
COPY_DELAY = float(os.environ.get("COPY_DELAY", "3.2"))   # برای رعایت محدودیت سرعت تلگرام

# خطاهایی که فقط مربوط به همان یک پیام‌اند (مثلاً بعداً پاک شده) و نباید کل کار را متوقف کنند
SKIPPABLE = ("message to copy not found", "message can't be copied")

session = requests.Session()
if PROXY:
    session.proxies = {"http": PROXY, "https": PROXY}


def call(method, **params):
    """صدا زدن Bot API با تلاش مجدد برای قطعی شبکه و محدودیت سرعت (429)."""
    last_err = None
    for attempt in range(6):
        try:
            r = session.post(f"{API}/{method}", data=params, timeout=60)
            data = r.json()
        except (requests.exceptions.ConnectionError,
                requests.exceptions.Timeout, ValueError) as e:
            last_err = e
            time.sleep(2 ** attempt)            # 1، 2، 4، 8، 16، 32 ثانیه
            continue
        if r.status_code == 429:
            time.sleep(data["parameters"]["retry_after"] + 1)
            continue
        if not data.get("ok"):
            raise RuntimeError(f"{method}: {data.get('description')}")
        return data["result"]
    raise RuntimeError(f"{method}: failed after retries ({last_err})")


copied = skipped = 0
offset = None
while True:
    params = dict(timeout=0, limit=100, allowed_updates=ALLOWED)
    if offset is not None:
        params["offset"] = offset
    updates = call("getUpdates", **params)
    if not updates:
        break
    for u in updates:
        post = u.get("channel_post")
        is_audio = bool(post and post["chat"]["id"] == SOURCE and "audio" in post)
        if is_audio:
            try:
                call("copyMessage", chat_id=TARGET, from_chat_id=SOURCE,
                     message_id=post["message_id"])
                copied += 1
                time.sleep(COPY_DELAY)
            except RuntimeError as e:
                if any(s in str(e) for s in SKIPPABLE):
                    skipped += 1
                    print("رد شد:", post["message_id"], "-", e)
                else:
                    raise
        offset = u["update_id"] + 1
        if is_audio:
            # تأیید همین آپدیت (و قبلی‌ها)؛ اگر وسط کار خطا شد، دوباره کپی نمی‌شود
            call("getUpdates", offset=offset, limit=1, timeout=0, allowed_updates=ALLOWED)

print("فایل کپی‌شده:", copied, "| ردشده:", skipped)
