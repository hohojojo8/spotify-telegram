# رفع خطا

اول متن خطا را پیدا کن:
- **GitHub:** تب Actions ← اجرای قرمز ← مرحله‌ی قرمز.
- **محلی:** `journalctl --user -u spotify-sync.service -n 30`

## Spotify

**`ImportError: cannot import name 'PublicPlaylist' from 'spotapi'`**
نسخه‌ی ۲.x کتابخانه نصب شده و آن شیء حذف شده. کد این ریپو از `SyncCatalogue` استفاده می‌کند. اگر کد دیگری نوشتی، همان را به کار ببر.

**`HTTPError: Request failed after 3 attempts` / `Connection reset by peer` از `open.spotify.com`** (محلی، در ایران)
کلاینت `spotapi` پروکسی سیستم را نمی‌خواند. در `.env` مقدار `PROXY=http://127.0.0.1:2080` را بگذار (آدرس را از `env | grep -i proxy` بردار) و مطمئن شو برنامه‌ی پروکسی روشن است.

**روی GitHub Actions خطای Spotify (۴۰۳، captcha، `Request failed`)**
احتمالاً Spotify آی‌پی GitHub را رد کرده یا ساختار صفحه عوض شده. قدم‌ها:
1. `pip install --upgrade spotapi` را محلی بزن و ببین همان‌جا کار می‌کند یا نه.
2. اگر محلی کار کرد و روی GitHub نه، به نسخه‌ی محلی برگرد (`local/LOCAL.md`).
3. اگر هیچ‌جا کار نکرد، احتمالاً Spotify چیزی را عوض کرده. در issueهای ریپوی `SpotAPI` دنبال خطا بگرد. راه موقت: صفحه‌ی embed فقط ۱۰۰ آهنگ اول را می‌دهد، پس برای پلی‌لیست بزرگ بی‌فایده است.

**ساختن اپ در developer.spotify.com ممکن نیست («Premium لازم است»)**
از فوریه‌ی ۲۰۲۶ همین است. به همین دلیل از Web API رسمی استفاده نمی‌کنیم.

## Telegram

**`404 Not Found` از `api.telegram.org`**
توکن غلط است یا در آدرس کلمه‌ی `bot` جا افتاده. شکل درست: `https://api.telegram.org/bot<TOKEN>/sendMessage`، با `bot` چسبیده به توکن. توکن شکلش `123456789:AAF...` است (عدد، دو نقطه، رشته).

**`Bad Request: chat not found`**
`CHAT_ID` غلط است، یا بات در کانال ادمین نیست. کانال public با `@username` و کانال private فقط با آیدی `-100...` کار می‌کند.

**`Forbidden: bot is not a member of the channel chat` / `not enough rights`**
بات را ادمین کانال کن (اجازه‌ی Post Messages).

**`Bad Request: message to be replied not found`** (وقتی `REPLY_TO` گذاشته‌ای)
پیامی که به آن ریپلای می‌شود پاک شده یا در این چت نیست. کد ما `allow_sending_without_reply` را می‌فرستد، پس این خطا پنهان می‌شود و پیام بدون ریپلای می‌رود. برای دیدن خطای واقعی در تست دستی آن گزینه را نفرست. معمولاً `REPLY_TO` لازم نیست.

**`Bad Request: message to copy not found`** (در `backup.py`)
فایل بعد از دیده شدن پاک شده. کد رد می‌کند و ادامه می‌دهد؛ در لاگ `رد شد: ...` می‌بینی و طبیعی است.

**`Connection reset by peer` در `backup.py`**
کد تا ۶ بار با فاصله‌ی فزاینده تلاش می‌کند. اگر باز هم شکست خورد، احتمالاً شبکه یا آی‌پی موقتاً محدود شده؛ دوباره اجرا کن.

**`429 Too Many Requests`**
کد خودش `retry_after` را صبر می‌کند. اگر مدام پیش می‌آید، `SEND_DELAY` (برای `sync.py`) یا `COPY_DELAY` (برای `backup.py`) را بزرگ‌تر کن.

**بات `channel_post` نمی‌گیرد (`backup.py` می‌گوید `کپی‌شده: 0` ولی کانال فایل دارد)**
چند علت:
1. بات در کانال اصلی ادمین نیست.
2. `SOURCE_CHAT_ID` غلط است (باید آیدی عددی `-100...` باشد، نه username).
3. فایل‌ها بیشتر از ۲۴ ساعت پیش آمده‌اند و تلگرام آپدیتشان را پاک کرده.
4. یک وب‌هوک روی بات تنظیم شده؛ `getUpdates` با وب‌هوک کار نمی‌کند (`deleteWebhook`).
5. کسی روی همان بات `getUpdates` را با `offset` صدا زده و آپدیت‌ها را پاک کرده. در ترمینال دستی از `offset` استفاده نکن.

برای دیدن آنچه تلگرام نگه داشته:
```
curl "https://api.telegram.org/botTOKEN/getUpdates?allowed_updates=%5B%22channel_post%22%5D" | tail -c 1500
```

**`DeezerMusicBot` جواب نمی‌دهد**
- مطمئن شو در کانال ادمین است.
- `MENTION=@DeezerMusicBot` را (در Secrets) امتحان کن تا بالای هر لینک بیاید.
- تست دستی: خودت در کانال یک لینک آهنگ بفرست. اگر باز جواب نداد، مشکل از خود آن بات است، نه از کد ما.
- یادآوری: در گروه (نه کانال) این جواب‌گیری برای ما کار نکرد.

**`Too many attempts` در my.telegram.org** (برای Telethon)
موقتی است. چند ساعت یا فردا، یا با آی‌پی دیگر امتحان کن. ما این مسیر را کنار گذاشتیم.

## GitHub

**مرحله‌ی Save state: خطای `git push` / `Permission denied`**
Settings ← Actions ← General ← Workflow permissions ← **Read and write permissions**.

**هشدار «Node.js 20 is deprecated»**
بی‌ضرر است. اگر خواستی، نسخه‌ی `actions/checkout` و `actions/setup-python` را در `sync.yml` بالا ببر.

**workflow خودکار اجرا نمی‌شود**
- فقط روی شاخه‌ی پیش‌فرض (`main`) اجرا می‌شود.
- تا جایی که می‌دانم GitHub گاهی cron را چند دقیقه دیر اجرا می‌کند؛ در ریپوی public بعد از ۶۰ روز بی‌فعالیتی هم زمان‌بندی‌ها خاموش می‌شوند. ریپوی زنده private است.
- تب Actions را چک کن که workflow غیرفعال نشده باشد.

**تکراری رفتن آهنگ‌ها**
تقریباً همیشه یعنی دو چیز هم‌زمان اجرا می‌شوند: مثلاً تایمر محلی و GitHub. یکی را خاموش کن: `systemctl --user disable --now spotify-sync.timer`.

**آهنگی که اضافه کردم نیامد**
- `seen.json` آن را از قبل دارد (مثلاً قبلاً فرستاده شده و حذف و دوباره اضافه شده). از `resend` یا `resend_last` استفاده کن.
- Spotify گاهی چند دقیقه دیر داده‌ی پلی‌لیست را به‌روز می‌کند؛ بعداً دوباره اجرا کن.
- پلی‌لیست باید **عمومی** باشد و `PLAYLIST_ID` درست.
