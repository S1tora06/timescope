# TimeScope

Buxoro bo'ylab cho'ntakdagi gid: sayyoh obidani rasmga oladi, Telegram bot uni taniydi va tarixini o'zbek, rus yoki ingliz tilida matn, ovoz yoki video shaklida beradi. Mini App'da xarita, yashirin marshrutlar, hunarmandlar katalogi, City Pass va kabinet bor.

| Xarita | Obida | Marshrut | Kabinet |
|---|---|---|---|
| ![Xarita](docs/screenshots/map.png) | ![Obida](docs/screenshots/monument.png) | ![Marshrut](docs/screenshots/route.png) | ![Kabinet](docs/screenshots/cabinet.png) |

## MVP imkoniyatlari

- **Skanerlash:** GPS bo'yicha 300 m ichidagi obidalar topiladi, AI vision rasmni tasdiqlaydi. Ishonch 0,6 dan past bo'lsa, bot 2–3 nomzodni tugma qilib chiqaradi. AI ishlamasa GPS va qo'lda tanlash qoladi.
- **Kontent:** 8 obida, 3 tilda matn va audiogid. Ark, Poi Kalon, Lyabi Hovuz va Somoniylar bepul, qolganlari City Pass bilan.
- **City Pass:** to'lovsiz demo, 7 kun.
- **Buyurtma:** hunarmandga xabar boradi, u holatni tugma bilan o'zgartiradi, sayyoh har safar xabar oladi.

Kafe, mehmonxona va hunarmandlar **namunaviy** (o'ylab topilgan), ilovada ham "namuna" deb ko'rsatiladi.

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

**Mini App'ni brauzerda ko'rish.** Telegram Mini App uchun HTTPS talab qiladi, shuning uchun lokalda "Xarita" tugmasi ishlamaydi. Ekranlarni ko'rish uchun `.env` ga `DEV_USER_ID=1` yozing va <http://localhost:8080/app/> ni oching. Bu rejim `PUBLIC_URL` bor serverda o'chiq.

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
- **Video:** `media/video/ark.mp4` kabi nom bilan qo'ying va qayta ishga tushiring. Nomlar: `ark`, `poi_kalon`, `mir_arab`, `lyabi_hovuz`, `somoniylar`, `chashmai_ayub`, `chor_minor`, `zindon`. Telegram 50 MB gacha qabul qiladi. Fayl yo'q bo'lsa "tez orada" yozuvi chiqadi.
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

TZ'dagi 14 endpointga uchta qo'shildi: `/api/monuments/{id}/audio`, `/api/monuments/{id}/video` (yopiq fayl faqat City Pass bilan berilsin uchun) va `/api/places/{id}/route-click` (statistika).

## Maxfiylik

Rasmlar serverda saqlanmaydi: xotirada kichraytirilib AI xizmatiga yuboriladi. Lokatsiya faqat skanerlash yozuvida turadi.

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

Xarita: © [OpenStreetMap](https://www.openstreetmap.org/copyright) mualliflari.
