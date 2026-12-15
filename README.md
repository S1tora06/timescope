# TimeScope

Buxoro, Samarqand va Xiva bo'ylab cho'ntakdagi gid: sayyoh obidani rasmga oladi, Telegram bot uni taniydi va tarixini o'zbek, rus yoki ingliz tilida matn, ovoz yoki video shaklida beradi. Mini App'da xarita, yashirin marshrutlar, hunarmandlar katalogi, City Pass va kabinet bor.

| Xarita | Obida | Marshrut | Kabinet |
|---|---|---|---|
| ![Xarita](docs/screenshots/map.png) | ![Obida](docs/screenshots/monument.png) | ![Marshrut](docs/screenshots/route.png) | ![Kabinet](docs/screenshots/cabinet.png) |

## MVP imkoniyatlari

- **GPS:** bir marta yoqiladi. Botda Telegram'ning jonli lokatsiyasi, saytda brauzer ruxsati orqali joy o'zi yangilanib turadi.
- **Skanerlash:** GPS bo'yicha 300 m ichidagi obidalar topiladi, AI vision rasmni yoki 30 soniyagacha videoni tasdiqlaydi (videodan 3 ta kadr olinadi). Asosiy model band bo'lsa, zaxirasi parallel so'raladi. Ishonch 0,6 dan past bo'lsa, bot 2–3 nomzodni tugma qilib chiqaradi. AI ishlamasa GPS va qo'lda tanlash qoladi.
- **Shaharlar:** Buxoro (8 obida), Samarqand (6), Xiva (6). Shahar botdagi "🏙 Shahar" tugmasi yoki xaritadagi menyudan tanlanadi, GPS va skanerlangan obida bo'yicha o'zi ham almashadi. Bot va saytda tanlov umumiy.
- **Kontent:** 20 obidaning har birida 3 tilda matn, audiogid va video. Buxoroda 4, Samarqand va Xivada 3 tadan obida bepul, qolganlari City Pass bilan.
- **City Pass:** har shaharga alohida, to'lovsiz demo, 7 kun. Botda passsiz ham audio, video, to'liq matn va marshrutning har biri 5 martadan bepul (`bot/config.py`, `FREE_USES`).
- **Virtual sayr:** 20 obida bo'ylab 79 ta surat, obidalar orasida haqiqiy ko'chalar bo'ylab yurish.
- **Til:** botda yoki xaritadagi tugmada almashtirilsa, joylar va ko'cha nomlari ham almashadi. OpenStreetMap'da tarjimasi yo'q ko'cha asl nomida qoladi.
- **Buyurtma:** hunarmandga xabar boradi, u holatni tugma bilan o'zgartiradi, sayyoh har safar xabar oladi.

Kafe, mehmonxona va hunarmandlar **namunaviy** (o'ylab topilgan), ilovada ham "namuna" deb ko'rsatiladi. Ularning suratlari ham misol uchun: Wikimedia Commons'dan olingan, boshqa joy yoki buyumniki.

## Lokal ishga tushirish

Python 3.11 yoki yangiroq kerak. Windows (PowerShell):

```powershell
py -3.11 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python -m bot.main
```

Linux va macOS:

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -m bot.main
```

Ishga tushirishdan oldin `.env` faylini to'ldiring:

| O'zgaruvchi | Qayerdan olinadi |
|---|---|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather), `/newbot` |
| `ADMIN_ID` | [@userinfobot](https://t.me/userinfobot) ko'rsatadigan ID'ingiz. Egasi Telegram'da bo'lmagan buyurtmalar va xatolar shu yerga keladi |
| `DEMO_ARTISAN_TG_ID` | Ixtiyoriy: hunarmand rolini o'ynaydigan ikkinchi akkaunt. U ham botga `/start` bosishi shart |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey) |
| `ANTHROPIC_API_KEY` | Ixtiyoriy zaxira: [Claude Console](https://console.anthropic.com/) |

Baza (`timescope.db`) va namunaviy ma'lumotlar o'zi yaratiladi.

**Mini App'ni brauzerda ko'rish.** Telegram ichida ochish uchun HTTPS kerak. Lokalda esa botdagi "Xarita", "Virtual sayr" va "Kabinetim" tugmalari saytni shu kompyuter brauzerida, sizning akkauntingiz bilan ochadi (`http://127.0.0.1:8080/app/`). Havola telefonda ochilmaydi va 7 kun amal qiladi, uni boshqalarga bermang. Botsiz ko'rish uchun `.env` ga `DEV_USER_ID=1` yozing. Serverda bu ikki yo'l ham o'chiq.

## Render'ga deploy

1. Loyihani GitHub'ga yuklang. `.env` repoga tushmaydi.
2. [Render](https://dashboard.render.com/) → **New** → **Blueprint** → repongizni tanlang. Sozlamalar `render.yaml` dan olinadi.
3. So'ralgan qiymatlarni kiriting: `BOT_TOKEN`, `ADMIN_ID`, `GEMINI_API_KEY`. Keraksizini bo'sh qoldirsa bo'ladi.
4. Deploy tugagach `https://SERVIS.onrender.com/healthz` ni oching: `{"status": "ok"}` chiqishi kerak.
5. Botga `/start` yuboring. Webhook va Mini App tugmasi o'zi sozlanadi, manzil `https://SERVIS.onrender.com/app/`.

Shu bilan hammasi ishlaydi. GitHub Pages ixtiyoriy.

Bepul tarifda ikki narsani bilib qo'ying:

- **Server uxlab qoladi.** Birinchi so'rov 30–60 soniya kutishi mumkin. Demodan 5 daqiqa oldin botga yozing yoki [UptimeRobot](https://uptimerobot.com/) orqali `/healthz` ni har 5 daqiqada tekshirtiring.
- **Disk vaqtinchalik.** Har deploy yoki qayta ishga tushishda foydalanuvchi, pass va buyurtmalar o'chadi, kontent esa o'zi qaytadi. Saqlab qolish uchun pullik tarifda disk ulang va `DB_PATH=/var/data/timescope.db` yozing.

Bitta token bilan bir vaqtda faqat bitta nusxa ishlaydi. Botni lokalda yoqsangiz, serverdagi webhook o'chadi va serverni qayta ishga tushirish kerak bo'ladi.

## Mini App'ni GitHub Pages'ga qo'yish (ixtiyoriy)

1. `webapp/config.js` ga backend manzilini yozing: `window.TIMESCOPE_API = "https://SERVIS.onrender.com";`
2. GitHub repo → **Settings** → **Pages** → **Source: GitHub Actions**.
3. `main` branch'ga push qiling, `webapp/` papkasi o'zi joylanadi.
4. Render'da `WEBAPP_URL=https://USERNAME.github.io/REPO/` qo'shing va qayta deploy qiling.

## Kontentni o'zgartirish

- **Matn, joy, hunarmand, marshrut:** `data/*.json`. Keyingi ishga tushishda bazaga yoziladi.
- **Audiogid:** `media/audio/{obida}_{til}.mp3`. To'liq matnni o'zgartirsangiz, shu obidaning eski MP3 fayllarini o'chiring, ular qayta yaratiladi. gTTS o'zbekchani qo'llamaydi, shuning uchun o'zbekcha ovoz faqat edge-tts'da bor.
- **Video:** `media/video/{obida}_{til}.mp4`, sayr suratlari va audiogid ovozidan yasalgan. Qayta yasash: `python tools/make_videos.py ark`. O'zingiz olgan videoni shu nom bilan yoki hamma til uchun `ark.mp4` deb qo'ying (50 MB gacha) va botni qayta ishga tushiring. Obida nomlari `data/monuments.json` dagi `slug` maydonida. Suratlar CC BY-SA bo'lgani uchun bu videolar ham CC BY-SA 4.0 shartlarida tarqatiladi.
- **Virtual sayr:** suratlar `media/walk/` da, tartibi, izohlari, mualliflari va yo'l chizig'i `data/walk.json` da.
- **Kafe va mahsulot suratlari:** `media/photos/{nom}.jpg`, nomi `places.json` yoki `artisans.json` dagi `photo` maydonida, muallifi `data/photos.json` da.
- **Yangi shahar:** `data/cities.json` ga qo'shing, so'ng shu shahar uchun obida (`city` maydoni bilan), joy, hunarmand, marshrut va sayr ma'lumotlarini kiriting. Muqova surati: `media/images/{obida}.jpg`. Videolar: `python tools/make_videos.py`.
- **City Pass narxi:** bazadagi `pass_plans` jadvali.

## Testlar

```bash
pip install -r requirements-dev.txt
pytest
```

Testlar Telegram va AI o'rniga soxta javoblardan foydalanadi, kalit kerak emas.

## Tuzilma

```
bot/       main.py, handlers/ (bot), api/ (REST), services/ (geo, vision, scan, tts, access, orders), db/, locales/
data/      namunaviy ma'lumotlar (JSON, 3 tilda)
media/     rasm, audio, video
webapp/    Mini App (Leaflet, oddiy JS, yig'ish bosqichi yo'q)
tests/     pytest
TZ.md      texnik topshiriq
```

TZ'dagi 14 endpointga to'rtta qo'shildi: `/api/walk` (virtual sayr), `/api/monuments/{id}/audio`, `/api/monuments/{id}/video` (yopiq fayl faqat City Pass bilan berilsin uchun) va `/api/places/{id}/route-click` (statistika).

## Maxfiylik

Rasm va videolar serverda saqlanmaydi: xotirada kichraytirilib AI xizmatiga yuboriladi. Jonli lokatsiya faqat xotirada turadi, bazaga faqat skanerlash paytidagi joy yoziladi.

## Rasm mualliflari

Wikimedia Commons, o'lchami kichraytirilgan:

| Obida | Muallif | Litsenziya |
|---|---|---|
| Ark | ほっきー | CC0 |
| Poi Kalon | Hylgeriak | CC BY-SA 3.0 |
| Mir Arab | Ymblanter | CC BY-SA 4.0 |
| Lyabi Hovuz (Nodir Devonbegi madrasasi) | Mario J. Schwaiger | CC BY-SA 4.0 |
| Somoniylar | Apfel51 | Public domain |
| Chashmai Ayub | Hylgeriak | CC BY-SA 3.0 |
| Chor Minor | Petar Milošević | CC BY-SA 4.0 |
| Zindon | David Stanley | CC BY 2.0 |
| Go'ri Amir | Bgag | CC0 |
| Registon | Bernard Gagnon | CC0 |
| Bibixonim | Petar Milošević | CC BY-SA 4.0 |
| Hazrati Xizr | Bobyrr | CC BY-SA 4.0 |
| Shohi Zinda | Bgag | CC0 |
| Ulug'bek rasadxonasi | Blcksprt | CC BY-SA 4.0 |
| Ko'hna Ark | Petar Milošević | CC BY-SA 4.0 |
| Kalta Minor | Bosinus (nemis Vikipediyasi) | CC BY-SA 3.0 |
| Pahlavon Mahmud | Ramón | CC BY-SA 2.0 |
| Islom Xo'ja | Jean-Pierre Dalbéra | CC BY 2.0 |
| Juma masjidi | Bgag | CC0 |
| Tosh Hovli | Fulvio Spada | CC BY-SA 2.0 |

Kafe, mehmonxona va mahsulot suratlari: `data/photos.json`, ilovada ham surat ostida yozilgan.

Virtual sayr suratlarining muallifi, litsenziyasi va manbasi `data/walk.json` da va sayrda har bir surat ostida ko'rsatilgan.

Xarita: © [OpenStreetMap](https://www.openstreetmap.org/copyright) mualliflari, [OpenFreeMap](https://openfreemap.org), [OpenMapTiles](https://www.openmaptiles.org/).
