# اجرا روی کامپیوتر خودم (نسخه‌ی پشتیبان)

این نسخه همان `sync.py` و `backup.py` است، ولی با تایمر systemd روی Arch Linux (شل: fish) اجرا می‌شود. محدودیت‌ها: کامپیوتر باید روشن باشد و در ایران برنامه‌ی پروکسی هم روشن باشد. اگر یکی خاموش باشد، همان اجرا خطا می‌دهد ولی چیزی گم نمی‌شود؛ بار بعد آهنگ‌های جدید فرستاده می‌شوند (فایل‌های بکاپ فقط تا ۲۴ ساعت قابل جبران‌اند).

> **قبل از فعال کردن این نسخه، GitHub Actions را غیرفعال کن** (Actions ← workflow ← ⋯ ← Disable workflow) وگرنه هر آهنگ دو بار می‌رود.

## ۱) آماده‌سازی

```fish
mkdir -p ~/spotify-bot
cd ~/spotify-bot
python -m venv venv
source venv/bin/activate.fish        # در bash/zsh: source venv/bin/activate
pip install -r requirements.txt
```

نکته‌ها:
- روی آرچ `pip install` بیرون از venv خطای `externally-managed-environment` می‌دهد، برای همین venv.
- در fish حتماً `activate.fish`؛ فایل `activate` معمولی خطای `'case' builtin not inside of switch block` می‌دهد.
- اگر `ModuleNotFoundError: No module named 'spotapi'` دیدی، یعنی venv فعال نیست (ترمینال جدید باز کرده‌ای).

## ۲) فایل‌ها

`sync.py`، `backup.py` و `requirements.txt` را در `~/spotify-bot/` بگذار. بعد:

```fish
cp env.example ~/spotify-bot/.env
nano ~/spotify-bot/.env              # مقدارها را پر کن
chmod 600 ~/spotify-bot/.env
```

در `.env` مقدار `PROXY` را از `env | grep -i proxy` بردار (مثلاً `http://127.0.0.1:2080`). اگر پروکسی لازم نداری، خط را پاک کن.

## ۳) تست دستی

در fish متغیرهای `.env` را این‌طور بار کن (این کد را با نمونه‌ی `.env` آزمودم؛ هر خط `KEY=VALUE` را متغیر محیطی می‌کند و خط‌های `#` را رد می‌کند):

```fish
cd ~/spotify-bot
for line in (grep -v '^[[:space:]]*#' .env | grep '=')
    set -l kv (string split -m1 = -- $line)
    set -gx $kv[1] $kv[2]
end
python sync.py
```

در bash/zsh ساده‌تر است: `set -a; source .env; set +a; python sync.py`.

**اجرای اول فقط مبنا را می‌سازد** (`seen.json`) و چیزی نمی‌فرستد. بعد از آن، تست واقعی: یک آهنگ به پلی‌لیست اضافه کن و دوباره اجرا کن.

## ۴) نصب سرویس و تایمر

```fish
mkdir -p ~/.config/systemd/user
cp spotify-sync.service spotify-sync.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now spotify-sync.timer
```

فایل‌های سرویس از `%h/spotify-bot/` (یعنی `~/spotify-bot/`) استفاده می‌کنند. اگر پوشه‌ات جای دیگری است، مسیرها را عوض کن.

## ۵) تست و پایش

```fish
systemctl --user start spotify-sync.service          # اجرای فوری
journalctl --user -u spotify-sync.service -n 20      # لاگ
systemctl --user list-timers                         # زمان اجرای بعدی
```

انتظار: آخر لاگ خطی شبیه `ارسال مجدد دستی: 0 | ... | فرستاده‌شده: 0 | باقی‌مانده: 0` و `Finished`.

## دستورهای مفید

```fish
systemctl --user stop spotify-sync.timer                 # توقف موقت
systemctl --user disable --now spotify-sync.timer        # خاموش کردن کامل
loginctl enable-linger $USER                             # اجرا حتی بدون لاگین
```

- تایمر کاربر بدون `enable-linger` فقط بعد از لاگین کار می‌کند.
- برای تغییر فاصله، خط `OnUnitActiveSec=6h` را در `~/.config/systemd/user/spotify-sync.timer` عوض کن و `daemon-reload` و `restart` بزن.
- خطوط `Restart=on-failure` و `RestartSec=20min` در فایل سرویس برای تلاش مجدد بعد از شکست‌اند. روی سیستم من تست نشده‌اند. برای آزمودن: پروکسی را خاموش کن، سرویس را اجرا کن و `systemctl --user status spotify-sync.service` را ببین؛ باید `activating (auto-restart)` بنویسد. اگر مشکل‌ساز بودند، حذفشان کن.

## چند هشدار

- اجرای خیلی پشت‌سرهم (مثلاً هر ۵ دقیقه) ممکن است Spotify را حساس کند و آی‌پی پروکسی را موقتاً محدود کند. ۶ ساعت یا ۳۰ دقیقه کافی است.
- هر اجرا حدود ۱۷ ثانیه طول می‌کشد و ۱ ثانیه CPU مصرف می‌کند (اندازه‌گیری خودم)؛ سنگین نیست.
- `seen.json` اینجا در `~/spotify-bot/` است، نه در GitHub. اگر از GitHub به محلی برگشتی و می‌خواهی تکراری نرود، `seen.json` ریپوی زنده را به همین پوشه کپی کن.
