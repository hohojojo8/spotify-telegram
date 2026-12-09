"""
Spotify playlist  ->  Telegram channel

هر بار که اجرا شود:
  1) همه‌ی آهنگ‌های یک پلی‌لیست «عمومی» Spotify را می‌خواند (بدون لاگین، با کتابخانه‌ی غیررسمی spotapi)
  2) آهنگ‌هایی را که قبلاً نفرستاده پیدا می‌کند (حافظه: seen.json کنار همین فایل)
  3) لینک هر آهنگ جدید را در کانال تلگرام می‌فرستد

تنظیمات از متغیرهای محیطی خوانده می‌شود (در GitHub: Secrets). README.md را ببین.

لازم:   BOT_TOKEN, CHAT_ID, PLAYLIST_ID
اختیاری: REPLY_TO, MENTION, PROXY, RESEND, RESEND_LAST, MAX_PER_RUN, SEND_DELAY
"""
import json
import os
import re
import sys
import time

import requests
from spotapi import SyncCatalogue

BOT_TOKEN   = os.environ["BOT_TOKEN"]
CHAT_ID     = os.environ["CHAT_ID"]            # @username کانال یا آیدی عددی -100...
PLAYLIST_ID = os.environ["PLAYLIST_ID"]        # بخش بعد از /playlist/ در لینک پلی‌لیست
REPLY_TO    = os.environ.get("REPLY_TO", "").strip()      # اگر پر باشد، پیام ریپلای به این آیدی پیام می‌شود
MENTION     = os.environ.get("MENTION", "").strip()       # مثلاً @DeezerMusicBot؛ اگر پر باشد، بالای لینک می‌آید
PROXY       = os.environ.get("PROXY", "").strip() or None  # مثلاً http://127.0.0.1:2080 (فقط برای اجرا در ایران)
RESEND      = os.environ.get("RESEND", "")                 # لینک/آیدی آهنگ‌هایی که باید دوباره فرستاده شوند
RESEND_LAST = os.environ.get("RESEND_LAST", "").strip()    # تعداد آهنگ‌های آخر پلی‌لیست برای ارسال مجدد
MAX_PER_RUN = int(os.environ.get("MAX_PER_RUN", "100"))    # سقف تعداد پیام در هر اجرا
SEND_DELAY  = float(os.environ.get("SEND_DELAY", "3.5"))   # فاصله‌ی بین پیام‌ها (ثانیه)

SEEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seen.json")

session = requests.Session()
if PROXY:
    session.proxies = {"http": PROXY, "https": PROXY}


def tg(method, **params):
    """صدا زدن Bot API با تلاش مجدد برای قطعی شبکه و محدودیت سرعت (429)."""
    last_err = None
    for attempt in range(6):
        try:
            r = session.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
                data=params, timeout=60)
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


def fetch_tracks():
    """همه‌ی آهنگ‌های پلی‌لیست به ترتیب واقعی (آهنگ تازه آخر لیست است): {id: name}"""
    tracks = {}
    with SyncCatalogue(proxy=PROXY) as s:
        for page in s.get_playlist_tracks(PLAYLIST_ID, limit=100):
            for t in page:
                tracks[t.id] = t.name
    return tracks


def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(sorted(seen), f, indent=0)    # هر آیدی در یک خط تا تغییرات در git کوچک باشد


def send_link(track_id):
    text = f"https://open.spotify.com/track/{track_id}"
    if MENTION:
        text = f"{MENTION}\n{text}"
    params = {"chat_id": CHAT_ID, "text": text}
    if REPLY_TO:
        params["reply_parameters"] = json.dumps(
            {"message_id": int(REPLY_TO), "allow_sending_without_reply": True})
    tg("sendMessage", **params)


tracks = fetch_tracks()           # اگر خطا بدهد همین‌جا متوقف می‌شود و هیچ چیز تغییر نمی‌کند
if not tracks:
    sys.exit("پلی‌لیست خالی برگشت، رد شد")

# اجرای اول: فقط وضعیت فعلی را به‌عنوان مبنا ذخیره می‌کند، چیزی نمی‌فرستد
if not os.path.exists(SEEN_FILE):
    save_seen(set(tracks))
    print("مبنا ذخیره شد:", len(tracks), "آهنگ (چیزی فرستاده نشد)")
    sys.exit()

with open(SEEN_FILE) as f:
    seen = set(json.load(f))

# ۱) ارسال مجدد آهنگ‌های مشخص: آیدی‌های ۲۲ حرفی را از متن لینک‌ها بیرون می‌کشد
resend_ids = set(re.findall(r"(?<![A-Za-z0-9])[A-Za-z0-9]{22}(?![A-Za-z0-9])", RESEND))
forced = resend_ids & seen
seen -= resend_ids

# ۲) ارسال مجدد N آهنگ آخر پلی‌لیست
last_n = 0
if RESEND_LAST.isdigit() and int(RESEND_LAST) > 0:
    last_ids = list(tracks)[-int(RESEND_LAST):]
    last_n = len(set(last_ids) & seen)
    seen -= set(last_ids)

# ۳) آهنگ‌هایی که از پلی‌لیست حذف شده‌اند را فراموش کن (اگر دوباره اضافه شوند، دوباره می‌روند).
#    اگر یک‌جا بیش از ۲۰ تا گم شده بود، احتمالاً Spotify ناقص جواب داده؛ فراموشی انجام نمی‌شود.
removed = seen - set(tracks)
if removed and len(removed) <= 20:
    seen -= removed
    print("فراموش‌شده (حذف‌شده از پلی‌لیست):", len(removed))
elif removed:
    print("تعداد حذف‌شده‌ها زیاد است، فراموشی انجام نشد:", len(removed))

save_seen(seen)

pending = [tid for tid in tracks if tid not in seen]
batch = pending[:MAX_PER_RUN]

for tid in batch:
    send_link(tid)
    seen.add(tid)
    save_seen(seen)               # بعد از هر ارسال ذخیره می‌شود تا اگر وسط کار خطا شد تکراری نرود
    time.sleep(SEND_DELAY)

print("ارسال مجدد دستی:", len(forced), "| آخرین‌ها:", last_n,
      "| فرستاده‌شده:", len(batch), "| باقی‌مانده:", len(pending) - len(batch))
