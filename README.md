# AnyDownload 5.0

**A lightweight, self-contained Windows video and audio downloader.** Paste a link, select video or audio, choose the quality, and save the result to your computer — without command-line work, Python installation, or a separate FFmpeg setup.

**[Download Setup](https://github.com/AmirhoseiNx4/AnyDownload/releases/latest/download/AnyDownload-Setup.exe)** · **[Download Portable](https://github.com/AmirhoseiNx4/AnyDownload/releases/latest/download/AnyDownload-Portable.exe)**

**Languages:** [English](#english) · [فارسی](#فارسی)

---

## English

### Download videos and audio without the hassle

AnyDownload brings a straightforward download workflow to Windows. Copy a supported media link, paste it into the app, choose what you want to save, and let the download run. It uses the well-established **yt-dlp** engine to work with YouTube and many other supported websites. Available sites and formats depend on the source and yt-dlp support.

### What you can do

- **Download video:** choose Original, 1080p, 720p, or 480p when that format is available.
- **Extract audio:** save audio as MP3 at standard bitrates of **320, 256, 192, or 128 kbps**, or keep the Original audio.
- **Control every download:** pause, resume, or stop a transfer whenever needed.
- **See what is happening:** monitor progress, download speed, estimated file size, and remaining time.
- **Choose where files go:** use the default Windows Downloads folder or select another destination.
- **Handle YouTube access checks:** when anonymous public access is restricted, optionally select an existing Firefox, Chrome, Edge, or Opera browser session.
- **Keep it out of the way:** minimize to the Windows system tray, keep the window on top, and use the Windows startup option.

### Two ways to use AnyDownload

| Edition | Best for |
|---|---|
| **AnyDownload-Setup.exe** | A regular per-user installation with Desktop and Start Menu shortcuts and a standard uninstaller. A fresh installation can start minimized in the system tray. Removing the app keeps personal settings and downloaded files. |
| **AnyDownload-Portable.exe** | A single executable that runs without installation. No separate program folder or sidecar files are needed. |

Both editions are self-contained and include **FFmpeg 7.1**. You do not need to install Python or FFmpeg separately.

### Simple, local, user-based storage

- **Settings:** `%APPDATA%\AnyDownload`
- **Default downloads:** the current Windows user's Downloads folder, inside `AnyDownload`
- **Custom location:** choose a different download folder from the app.

Settings are kept separately for each Windows user. The application does not send your downloads or settings to an AnyDownload cloud service. Browser-session access is used only if you explicitly select a supported browser for the YouTube access fallback.

### Requirements and important notes

- Windows 10 or Windows 11, 64-bit.
- No Python runtime or separate FFmpeg installation is required for the published executables.
- Website and format availability can change as third-party sites and yt-dlp support change.
- Download only media that you are authorized to access and save, and respect the applicable copyright and website terms.
- The Windows executables are currently unsigned. Windows SmartScreen may show a warning; do not disable Windows security protections to bypass it.

### Source code and licensing

The **source code corresponding to version 5.0**, together with its GPL license and third-party notices, is available in the [v5.0 source snapshot](https://github.com/AmirhoseiNx4/AnyDownload/tree/v5.0). AnyDownload is distributed under **GPL-3.0-or-later**.

---

## فارسی

<div dir="rtl">

### دانلود ویدئو و موسیقی، ساده و یک‌مرحله‌ای

**AnyDownload** یک دانلودمنیجر سبک و مستقل برای ویندوز است که دریافت ویدئو و صدا را بدون پیچیدگی و بدون نیاز به کار با خط فرمان انجام می‌دهد. لینک محتوای موردنظر را کپی کنید، داخل برنامه قرار دهید، نوع خروجی و کیفیت را انتخاب کنید و دانلود را شروع کنید.

این برنامه از موتور قدرتمند **yt-dlp** استفاده می‌کند و با یوتیوب و تعداد زیادی از وب‌سایت‌های پشتیبانی‌شده سازگار است. دسترسی به سایت‌ها و کیفیت‌های مختلف به منبع و پشتیبانی فعلی yt-dlp بستگی دارد.

### امکانات اصلی

- **دانلود ویدئو:** انتخاب کیفیت Original، 1080p، 720p یا 480p، در صورت موجود بودن کیفیت موردنظر در منبع.
- **استخراج و تبدیل صدا به MP3:** انتخاب بیت‌ریت‌های استاندارد **320، 256، 192 و 128 کیلوبیت بر ثانیه** یا نگه‌داشتن صدای اصلی.
- **کنترل کامل دانلود:** توقف موقت، ادامه دانلود و لغو عملیات در هر زمان.
- **نمایش وضعیت لحظه‌ای:** مشاهده درصد پیشرفت، سرعت دانلود، حجم تخمینی فایل و زمان باقی‌مانده.
- **انتخاب محل ذخیره:** استفاده از پوشه پیش‌فرض دانلودهای ویندوز یا تعیین مسیر دلخواه.
- **رفع محدودیت دسترسی عمومی یوتیوب:** در صورت نیاز می‌توانید مرورگر Firefox، Chrome، Edge یا Opera را انتخاب کنید تا برنامه از نشست همان مرورگر برای بررسی دسترسی استفاده کند.
- **اجرای مینیمال و بدون مزاحمت:** امکان Minimize to Tray، قرار دادن پنجره روی سایر پنجره‌ها و تنظیم اجرای خودکار همراه ویندوز.

### دو نسخه برای دو نوع استفاده

| نسخه | کاربرد |
|---|---|
| **AnyDownload-Setup.exe** | نصب معمولی برای حساب کاربری فعلی ویندوز، ساخت میانبر دسکتاپ و منوی Start و امکان حذف نصب استاندارد. در نصب تازه، اجرای خودکار به‌صورت مینیمایز در System Tray قابل تنظیم است. با حذف برنامه، تنظیمات شخصی و فایل‌های دانلودشده باقی می‌مانند. |
| **AnyDownload-Portable.exe** | نسخه پرتابل تک‌فایلی؛ بدون نصب و بدون نیاز به پوشه یا فایل جانبی. فایل را اجرا کنید و از برنامه استفاده کنید. |

هر دو نسخه به‌صورت مستقل آماده شده‌اند و **FFmpeg 7.1** داخل آن‌ها قرار دارد. برای تبدیل MP3 و پردازش صدا و تصویر نیازی به نصب جداگانه FFmpeg یا Python ندارید.

### سبک، مستقل و با تنظیمات اختصاصی کاربر

- **محل تنظیمات:** `%APPDATA%\AnyDownload`
- **محل پیش‌فرض دانلودها:** پوشه Downloads حساب کاربری فعلی ویندوز، داخل پوشه `AnyDownload`
- **مسیر دلخواه:** امکان انتخاب پوشه دیگری برای ذخیره فایل‌ها از داخل برنامه.

تنظیمات هر حساب ویندوز مستقل نگهداری می‌شود. فایل‌های دانلودشده و تنظیمات شما به سرویس ابری AnyDownload ارسال نمی‌شوند. اطلاعات نشست مرورگر نیز فقط در صورت انتخاب آگاهانه مرورگر برای مسیر جایگزین بررسی دسترسی یوتیوب استفاده می‌شود.

### پیش‌نیازها و نکات مهم

- ویندوز ۱۰ یا ویندوز ۱۱، نسخه ۶۴ بیتی.
- برای اجرای فایل‌های منتشرشده، نصب Python یا FFmpeg جداگانه لازم نیست.
- پشتیبانی سایت‌ها و فرمت‌ها ممکن است با تغییرات وب‌سایت‌ها و نسخه‌های yt-dlp تغییر کند.
- فقط محتوایی را دانلود کنید که مجوز دسترسی و ذخیره آن را دارید و حقوق ناشر و قوانین وب‌سایت را رعایت کنید.
- فایل‌های اجرایی فعلاً امضای دیجیتال ندارند و ممکن است Windows SmartScreen هشدار نمایش دهد. برای عبور از هشدار، تنظیمات امنیتی ویندوز را غیرفعال نکنید.

### سورس و مجوز انتشار

کد منبع متناظر با **نسخه ۵.۰** به همراه مجوز GPL و اطلاعیه‌های اجزای جانبی در [مخزن سورس نسخه ۵.۰](https://github.com/AmirhoseiNx4/AnyDownload/tree/v5.0) در دسترس است. مجوز انتشار AnyDownload از نوع **GPL-3.0-or-later** است.

</div>
