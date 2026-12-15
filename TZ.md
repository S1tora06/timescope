TimeScope: texnik topshiriq

Dec 15, 2026 @Shakhzod

1. Umumiy ma'lumot

TimeScope sayyohga obidani rasmga olib, uning tarixini o'z tilida matn, ovoz yoki video shaklida olish imkonini beradigan Buxoro turizm platformasi. Xakaton uchun MVP TimeScope Telegram boti va Mini App ko'rinishida 3 kishilik jamoa tomonidan bir kunda quriladi; onlayn to'lov va mobil ilova keyingi bosqichda.

Muammo. Buxoroga yiliga taxminan 6 mln sayyoh keladi (2024, shundan 1,745 mln xorijiy), lekin obidalar haqida ularning tilida qisqa va qiziqarli ma'lumot topish qiyin. Gid qimmat, lavhalar kam, kam mashhur joylar (Zindon, Chor Minor) va 1 474 ta hunarmand sayyoh nazaridan chetda qoladi.

Maqsad. Sayyoh uchun bitta oyna: obidani tanish, tarixini tinglash, yaqin kafe va hunarmandni topish, yashirin marshrut bo'ylab yurish. Biznes uchun: hunarmand va kafelar sayyohga to'g'ridan-to'g'ri chiqadigan kanal.

Maqsadli auditoriya.

- Xorijiy va mahalliy sayyohlar (o'rtacha 8 kun qoladi, o'rtacha 503$ sarflaydi)
- Hunarmandlar (kulolchilik, zardo'zlik, misgarlik va boshqalar)
- Kafe, restoran va mehmonxona egalari

Atamalar.

| Atama | Ma'nosi |
| Obida | Tarixiy-me'moriy yodgorlik (masalan, Ark, Poi Kalon) |
| Skanerlash | Sayyoh obida rasmi va lokatsiyasini yuborib, uni aniqlatishi |
| City Pass | Bitta shahar uchun 7 kunlik bir martalik to'lovli kirish (4,99$) |
| Yashirin marshrut | Kam mashhur obidalar bo'ylab tayyor yo'nalish |
| Mini App | Telegram ichida ochiladigan veb-sahifa |
| Kabinet | Rol egasining shaxsiy boshqaruv paneli |
| MVP | Xakatonda ko'rsatiladigan minimal ishlaydigan prototip |

2. Rollar va daromad modeli

Platformada to'rtta rol bor; daromad freemium sayyoh tarifi, hunarmand komissiyasi va biznes reklamasidan keladi.

| Rol | Kim | Asosiy huquqlar |
| Sayyoh | Har qanday Telegram foydalanuvchisi | Skanerlash, xarita, buyurtma, City Pass sotib olish |
| Hunarmand | Tasdiqlangan usta | Mahsulot va master-klass qo'shish, buyurtmalarni boshqarish, daromad |
| Biznes | Kafe, restoran, mehmonxona egasi | Profil, ish vaqti, menyu, aksiya, sharhlarga javob, TOP joy |
| Administrator | Loyiha jamoasi | Obida kontenti, foydalanuvchi va bizneslarni tasdiqlash, statistika |

Sayyoh tariflari

| Imkoniyat | Bepul | City Pass (4,99$) |
| Obidani skanerlash va tanish | Ha | Ha |
| Tarix matni va audiogid | Asosiy 3–5 ta obida | Shahardagi barcha obidalar |
| Tarix videolari | Asosiy 3–5 ta obida, qisqa | Barcha obidalar, to'liq |
| Kafe, restoran, mehmonxona, hunarmand xaritasi | Ha | Ha |
| Hunarmanddan buyurtma | Ha | Ha |
| Oflayn xarita | Yo'q | Ha |
| Yashirin marshrutlar (Zindon, Chor Minor va boshq.) | Yo'q | Ha |
| Virtual sayr (keyingi bosqich) | Namuna | To'liq |

MVP'da onlayn to'lov yo'q: City Pass "Faollashtirish" tugmasi bilan to'lovsiz demo rejimida yoqiladi, shunda hakam yopiq kontent qanday ochilishini ko'radi. Keyingi bosqichda City Pass obuna emas: bir martalik to'lov, bitta shahar uchun, faollashtirilgandan keyin 7 kun amal qiladi. Muddatli variant (1 kun – 1,99$) keyinroq qo'shilishi mumkin; narxlar ma'lumotlar bazasidagi pass_plans jadvalida saqlanadi, kodni o'zgartirmasdan tahrirlanadi.

Boshqa daromad manbalari

- Hunarmand komissiyasi: har bir sotuvdan 12%.
- Xaritada TOP joy: kafe va restoranlar uchun oyiga 35$; joy xaritada va ro'yxatda birinchi chiqadi, belgisi ajralib turadi.
- Master-klass bronlari: hunarmand komissiyasi bilan bir xil, 12%.

3. Funksional talablar

Quyida platformaning barcha funksiyalari; har bir talabning ID'si bor, MVP ustunida u xakatonda qilinadimi yoki keyingi bosqichdami ko'rsatilgan (4-bo'lim).

3.1. Obidani skanerlash va tarix (F-01 – F-08)

| ID | Talab | MVP |
| F-01 | Sayyoh obida rasmi va joriy lokatsiyasini yuboradi | Ha |
| F-02 | Tizim lokatsiyaga 300 m radiusdagi eng yaqin obidalarni topadi (Haversine formula) | Ha |
| F-03 | AI vision API rasmni nomzod obidalar bilan solishtirib tasdiqlaydi va ishonch darajasini (0–1) qaytaradi | Ha |
| F-04 | Ishonch 0,6 dan past bo'lsa yoki lokatsiya yo'q bo'lsa, bot 2–3 ta nomzodni tugma qilib chiqaradi, sayyoh o'zi tanlaydi | Ha |
| F-05 | Natija: obida nomi, qurilgan yili, qisqa tarix (300–600 belgi), "Batafsil" tugmasi | Ha |
| F-06 | Audiogid: tarix matni tanlangan tilda ovozga aylantiriladi (Edge TTS, zaxira gTTS), fayl keshlanadi | Ha |
| F-07 | Tarix videosi: oldindan tayyorlangan 30–90 soniyalik video; bepul tarifda faqat asosiy obidalar | Ha (2–3 ta video) |
| F-08 | Skanerlash tarixga yoziladi; sayyoh kabinetida ko'rinadi | Ha (yozish) |

Tillar: o'zbek, rus, ingliz (MVP); keyin turk, xitoy, fransuz, nemis, koreys.

3.2. Xarita va yaqin joylar (F-10 – F-15)

| ID | Talab | MVP |
| F-10 | Xaritada obidalar, kafe, restoran, mehmonxona va hunarmandlar toifa belgilari bilan | Ha |
| F-11 | Toifa bo'yicha filtr va "Yaqin atrofda" ro'yxati (masofa, reyting) | Ha |
| F-12 | Joy kartochkasi: rasm, ish vaqti, ochiq/yopiq, reyting, narx darajasi, telefon | Ha |
| F-13 | "Yo'l" tugmasi: piyoda marshrut (OSM yo'nalishi yoki Google/Yandex Maps havolasi) | Ha (havola) |
| F-14 | TOP joylar ro'yxat boshida va xaritada ajralgan belgi bilan | Ha (bayroq) |
| F-15 | Oflayn xarita: shahar plitkalari va ma'lumotlarini yuklab olish (City Pass) | Keyin |

3.3. Yashirin marshrutlar (F-20 – F-23)

| ID | Talab | MVP |
| F-20 | Tayyor marshrutlar ro'yxati: nomi, davomiyligi, masofasi, nuqtalar soni | Ha (1–2 ta) |
| F-21 | Marshrut xaritada chiziq va raqamlangan nuqtalar bilan | Ha |
| F-22 | Har nuqtada qisqa tarix va audio | Ha |
| F-23 | Marshrutlar faqat City Pass egalariga ochiq; bepul foydalanuvchi qulf va "City Pass olish" tugmasini ko'radi | Ha |

3.4. Hunarmandlar bozori (F-30 – F-36)

| ID | Talab | MVP |
| F-30 | Hunarmand profili: ism, hunar turi, ustaxona manzili, rasmlar, reyting | Ha |
| F-31 | Mahsulotlar katalogi: nom, rasm, narx, mavjudligi | Ha |
| F-32 | Buyurtma berish: mahsulot, soni, yetkazish yoki olib ketish, izoh | Ha |
| F-33 | Buyurtma holatlari: yangi, qabul qilindi, tayyorlanmoqda, tayyor, topshirildi, bekor qilindi | Ha |
| F-34 | Hunarmandga yangi buyurtma haqida Telegram xabari | Ha |
| F-35 | Master-klass: sana, vaqt, o'rinlar soni, narx, bron qilish | Keyin |
| F-36 | Onlayn to'lov va 12% komissiyani avtomatik ushlab qolish | Keyin |

3.5. City Pass va to'lov (F-40 – F-43)

| ID | Talab | MVP |
| F-40 | City Pass ekrani: imkoniyatlar, narx, "Sotib olish" | Ha |
| F-41 | To'lov: Telegram Payments (Click/Payme provayderi) yoki Telegram Stars | Keyin |
| F-42 | Faollashtirilgach (MVP'da to'lovsiz demo) passes yozuvi yaratiladi, tugash sanasi = hozir + 7 kun | Ha |
| F-43 | Muddat tugashidan 24 soat oldin eslatma | Keyin |

3.6. Virtual sayr (F-50 – F-53)

| ID | Talab | MVP |
| F-50 | Ko'chalar bo'ylab 360° ko'rinishda yurish (panorama ketma-ketligi) | Keyin (mockup) |
| F-51 | Har nuqtada sayyoh tilidagi audiogid | Keyin |
| F-52 | Mini-xarita va joriy nuqta belgisi | Keyin |
| F-53 | Panoramadagi obidaga bosilsa uning kartochkasi ochiladi | Keyin |

3.7. Sayyoh kabineti (F-60 – F-65)

| ID | Talab | MVP |
| F-60 | City Pass holati va qolgan kunlar | Ha |
| F-61 | Skanerlangan obidalar tarixi | Ha |
| F-62 | Saqlangan joylar (sevimlilar) | Ha |
| F-63 | Buyurtmalarim va ularning holati | Ha |
| F-64 | Oflayn yuklamalar boshqaruvi | Keyin |
| F-65 | Til va bildirishnoma sozlamalari | Ha (til) |

3.8. Hunarmand kabineti (F-70 – F-75)

| ID | Talab | MVP |
| F-70 | Daromad: jami sotuv, 12% komissiya, sof daromad, pul yechish so'rovi | Keyin |
| F-71 | Savdo grafigi (kun, hafta, oy) | Keyin |
| F-72 | Mahsulot qo'shish, tahrirlash, yashirish | Keyin (MVP'da admin kiritadi) |
| F-73 | Master-klass qo'shish va bronlar ro'yxati | Keyin |
| F-74 | Buyurtmalar ro'yxati va holatni o'zgartirish | Ha (bot tugmalari orqali) |
| F-75 | Sharhlarga javob | Keyin |

3.9. Kafe va restoran kabineti (F-80 – F-86)

| ID | Talab | MVP |
| F-80 | Ochiq/yopiq tugmasi va haftalik ish vaqti | Keyin |
| F-81 | Statistika: xaritada ko'rishlar, kartochka ochilishi, "Yo'l" bosilishi | Keyin (MVP'da faqat yozib boriladi) |
| F-82 | "Xaritada TOP joy" obunasi, 35$/oy | Keyin |
| F-83 | Menyu: taom, narx, rasm | Keyin |
| F-84 | Aksiyalar: matn, muddat, chegirma foizi | Keyin |
| F-85 | Sharhlar va ularga javob yozish | Keyin |
| F-86 | Mehmonxona uchun xonalar va narxlar (bron havola orqali) | Keyin |

3.10. Administrator paneli (F-90 – F-93)

| ID | Talab | MVP |
| F-90 | Obida, joy, hunarmand ma'lumotlarini kiritish | Ha (seed skript) |
| F-91 | Biznes va hunarmand arizalarini tasdiqlash | Keyin |
| F-92 | Umumiy statistika: foydalanuvchilar, skanerlar, City Pass sotuvi, buyurtmalar | Ha (/stats buyrug'i) |
| F-93 | Barcha foydalanuvchilarga xabar yuborish | Keyin |

4. MVP doirasi va bosqichlar

Xakaton MVP'si bitta kunda Telegram bot va Mini App sifatida quriladi va Buxoroning 8 ta obidasi bilan cheklanadi; kabinetlar, virtual sayr va mobil ilova faqat mockupda ko'rsatiladi.

4.1. MVP'ga kiradi

- Bot: /start, til tanlash, rasm va lokatsiya orqali skanerlash, tarix matni, audiogid, 2–3 ta video, City Pass demo faollashtirish (to'lovsiz), buyurtma xabarlari.
- Mini App: xarita (obidalar, kafe, restoran, mehmonxona, hunarmand), joy kartochkasi, hunarmand katalogi va buyurtma, yashirin marshrut, City Pass ekrani, sayyoh kabineti.
- Ma'lumotlar: SQLite, seed skript bilan to'ldirilgan 8 ta obida, 10 ta kafe/restoran, 3 ta mehmonxona, 5 ta hunarmand (har birida 3–4 mahsulot), 2 ta yashirin marshrut.

MVP obidalari: Ark qal'asi, Poi Kalon majmuasi (Minorai Kalon bilan), Mir Arab madrasasi, Lyabi Hovuz, Somoniylar maqbarasi, Chashmai Ayub, Chor Minor, Zindon. Oxirgi ikkitasi yashirin marshrutga kiradi.

4.2. MVP'ga kirmaydi

- Hunarmand va biznes kabinetlari (bot ichida faqat buyurtma holatini o'zgartirish tugmalari bor)
- Virtual sayr, oflayn xarita, master-klasslar
- Onlayn to'lov (Telegram Payments, Click, Payme), pul o'tkazmasi va komissiya hisob-kitobi
- Mobil ilova (iOS, Android)

4.3. Bosqichlar

| Bosqich | Muddat | Natija |
| 0. Xakaton MVP | 1 kun | Bot + Mini App, 8 obida, GitHub, video, pitch |
| 1. Pilot | 1–3 oy | Buxorodagi 30–50 obida, onlayn to'lov (Click, Payme, Telegram Payments), hunarmand va kafe kabinetlari, admin panel, 5 til |
| 2. Kengayish | 4–9 oy | Oflayn xarita, master-klasslar, virtual sayr (Buxoro markazi), PostgreSQL'ga ko'chish |
| 3. Mobil ilova | 9–18 oy | iOS va Android ilova, kamera orqali jonli tanish, Samarqand va Xiva |

5. Arxitektura va texnologiyalar

Bitta Python jarayoni ham botni, ham Mini App uchun REST API'ni yuritadi va SQLite bazaga yozadi; Mini App statik sahifa sifatida GitHub Pages'da turadi.

Sayyoh (Telegram)
   |  rasm, lokatsiya, buyruqlar            Mini App (GitHub Pages: HTML/CSS/JS + Leaflet)
   v                                              |  fetch /api/*  (initData bilan)
+--------------------------------------------------v------+
| Backend (Render yoki Railway), Python 3.11+              |
|  aiogram 3 bot (webhook)  +  aiohttp REST API           |
|  servislar: geo, vision, tts, pass, orders              |
+-----+---------------+---------------+-------------+------+
      |               |               |             |
   SQLite         AI vision API     Edge TTS
 (volume'da)    (Gemini / Claude)   (gTTS)

| Qatlam | Texnologiya | Izoh |
| Bot | Python 3.11+, aiogram 3 | Webhook rejimi (Render), lokal sinovda polling |
| REST API | aiohttp (aiogram bilan bir jarayonda) | Mini App uchun JSON endpointlar |
| Ma'lumotlar bazasi | SQLite 3 + aiosqlite | WAL rejimi; fayl persistent diskda |
| Obidani tanish | GPS (Haversine) + AI vision API | Gemini Flash yoki Claude Haiku; model o'qitilmaydi |
| Ovoz | edge-tts, zaxira gTTS | MP3 fayl keshlanadi: media/audio/{obida}_{til}.mp3 |
| Video | Tayyor MP4 fayllar | Telegram file_id keshlanadi, qayta yuklanmaydi |
| Mini App | HTML, CSS, JavaScript (yoki React + Vite) | telegram-web-app.js SDK |
| Xarita | Leaflet + OpenStreetMap plitkalari | API kalit talab qilmaydi |
| To'lov | Telegram Payments API | Keyingi bosqich; MVP'da yo'q |
| Joylashtirish | Render yoki Railway (backend), GitHub Pages (Mini App) | HTTPS majburiy |
| Kod | GitHub repo, README, .env.example | Kalitlar repoga kirmaydi |

5.1. Loyiha tuzilmasi

timescope/
  bot/
    main.py            # bot + API ishga tushirish
    handlers/          # start, scan, pass, orders, admin
    services/          # geo.py, vision.py, tts.py, pass.py
    api/               # Mini App uchun REST endpointlar
    db/
      schema.sql
      seed.py          # obida, joy, hunarmand ma'lumotlari
      repo.py          # SQL so'rovlar
    locales/           # uz.json, ru.json, en.json
  media/               # video, rasm, audio kesh
  webapp/              # Mini App (GitHub Pages)
    index.html, map.js, styles.css
  requirements.txt
  .env.example
  README.md

5.2. SQLite bo'yicha qaror

JSON fayl o'rniga SQLite tanlandi: buyurtma, to'lov va skanerlash tarixi bir vaqtda yoziladi, JSON'da bu ma'lumot yo'qolishiga olib keladi. SQLite tranzaksiya, indeks va SQL so'rovlarni beradi va server talab qilmaydi.

- Render'ning bepul tarifida disk vaqtinchalik: har deploy'da baza o'chadi. Yechim: Railway volume yoki Render persistent disk ulanadi, yoki har ishga tushishda seed.py kontentni qayta yozadi (foydalanuvchi ma'lumotlari demo uchun yo'qolsa ham bo'ladi).
- Ulanishda PRAGMA journal_mode=WAL va PRAGMA foreign_keys=ON yoqiladi.
- Pilot bosqichida PostgreSQL'ga ko'chish oson bo'lishi uchun SQL so'rovlar db/repo.py da jamlanadi.

6. Ma'lumotlar bazasi sxemasi (SQLite)

Baza 19 ta jadvaldan iborat; MVP'da 15 tasi ishlatiladi, qolgan 4 tasi (to'lovlar, master-klass, sharh, aksiya) kabinetlar bosqichi uchun oldindan yaratiladi. Ko'p tilli matnlar alohida *_i18n jadvallarida saqlanadi.

| Jadval | Asosiy ustunlar | MVP |
| users | id (Telegram ID), username, full_name, lang, role (tourist / artisan / business / admin), created_at | Ha |
| monuments | id, slug, lat, lon, built_year, is_free (bepul tarifdami), is_hidden (yashirin marshrut), image_url, video_file_id | Ha |
| monument_i18n | monument_id, lang, name, short_text, full_text, audio_path | Ha |
| places | id, type (cafe / restaurant / hotel), name, lat, lon, address, phone, open_time, close_time, is_open, price_level, rating, is_top, top_until, owner_id | Ha |
| artisans | id, user_id, name, craft, lat, lon, address, photo_url, rating, is_verified | Ha |
| products | id, artisan_id, name, description, price_uzs, photo_url, in_stock | Ha |
| orders | id, user_id, artisan_id, status, delivery (pickup / delivery), address, comment, total_uzs, commission_uzs, created_at, updated_at | Ha |
| order_items | order_id, product_id, qty, price_uzs | Ha |
| routes | id, slug, name_uz, name_ru, name_en, duration_min, distance_m, pass_required | Ha |
| route_points | route_id, seq, monument_id yoki lat/lon, note_i18n (JSON) | Ha |
| scans | id, user_id, monument_id, lat, lon, confidence, method (gps / vision / manual), created_at | Ha |
| favorites | user_id, target_type (monument / place / artisan), target_id | Ha |
| pass_plans | id, city, days, price_cents, currency, is_active | Ha |
| passes | id, user_id, plan_id, city, starts_at, expires_at, payment_id, status | Ha |
| payments | id, user_id, provider, amount, currency, telegram_charge_id, provider_charge_id, purpose (pass / top / order), created_at | Keyin |
| masterclasses | id, artisan_id, title, starts_at, seats, price_uzs | Keyin |
| reviews | id, user_id, target_type, target_id, rating (1–5), text, reply_text, created_at | Keyin |
| promotions | id, place_id, title, discount_pct, valid_until | Keyin |
| place_stats | place_id, date, map_views, card_opens, route_clicks | Ha (yozib borish) |

6.1. Asosiy qoidalar

- Indekslar: monuments(lat, lon), places(type, lat, lon), orders(artisan_id, status), passes(user_id, expires_at), scans(user_id, created_at).
- Pul summalari butun son: so'mda (*_uzs) yoki sentda (price_cents); haqiqiy son ishlatilmaydi.
- Faol City Pass tekshiruvi: SELECT 1 FROM passes WHERE user_id=? AND city='bukhara' AND status='active' AND expires_at > datetime('now').
- Buyurtma yaratilganda commission_uzs = total_uzs * 12 / 100 hisoblanadi.
- Vaqtlar UTC'da ISO 8601 formatida saqlanadi, ekranda Toshkent vaqtida (UTC+5) ko'rsatiladi.

6.2. Holatlar

- orders.status: new → accepted → preparing → ready → done; istalgan bosqichda cancelled.
- passes.status: active → expired (MVP); to'lov qo'shilgach pending (to'lov kutilmoqda) va refunded holatlari qo'shiladi.

7. Telegram bot: buyruqlar va oqimlar

Bot sayyohning asosiy kirish nuqtasi: skanerlash bot chatida bo'ladi, xarita va katalog esa Mini App tugmasi orqali ochiladi.

7.1. Buyruqlar

| Buyruq | Kim uchun | Vazifasi |
| /start | Hamma | Salomlashish, til tanlash (birinchi kirishda), asosiy menyu |
| /scan | Sayyoh | Skanerlash yo'riqnomasi: "Lokatsiyani yuboring, keyin rasm" |
| /map | Sayyoh | Mini App'ni xarita ekranida ochish |
| /routes | Sayyoh | Yashirin marshrutlar ro'yxati |
| /pass | Sayyoh | City Pass holati yoki demo faollashtirish |
| /orders | Sayyoh, hunarmand | Buyurtmalar ro'yxati |
| /lang | Hamma | Tilni o'zgartirish |
| /help | Hamma | Yordam va aloqa |
| /stats | Admin | Foydalanuvchilar, skanerlar, sotuvlar soni |

Asosiy menyu (reply klaviatura): "Obidani skanerlash", "Xarita" (Mini App), "Marshrutlar", "City Pass", "Kabinetim" (Mini App), "Til".

7.2. Skanerlash oqimi

1. Sayyoh "Obidani skanerlash" ni bosadi; bot "Lokatsiyani yuborish" tugmasini (request_location) chiqaradi.
2. Lokatsiya kelgach bot 300 m ichidagi obidalarni topadi va holatda saqlaydi (aiogram FSM), so'ng rasm so'raydi.
3. Sayyoh rasm yuboradi. Bot "Aniqlanmoqda..." xabarini chiqaradi.
4. Bot rasmni va nomzodlar ro'yxatini AI vision API'ga yuboradi; javob JSON: {"monument_id": "ark", "confidence": 0.87}.
5. Natija bo'yicha qaror:
   - nomzod bitta va ishonch ≥ 0,6 bo'lsa, obida tasdiqlanadi;
   - ishonch past bo'lsa, 2–3 nomzod tugma qilib chiqariladi;
   - lokatsiya yo'q bo'lsa, vision API Buxoroning barcha MVP obidalari bilan solishtiradi;
   - API ishlamasa yoki 8 soniyadan oshsa, faqat GPS natijasi ishlatiladi.
6. Bot obida kartochkasini yuboradi: rasm, nom, yil, qisqa tarix va inline tugmalar "Audiogid", "Video", "Batafsil", "Xaritada", "Saqlash".
7. "Video" yoki "Batafsil" yopiq obida uchun bosilsa va City Pass bo'lmasa, bot City Pass taklifini chiqaradi.
8. Skan scans jadvaliga yoziladi.

7.3. City Pass oqimi (MVP demo)

1. /pass yoki qulf tugmasi: bot City Pass imkoniyatlari va "Faollashtirish (demo)" tugmasini chiqaradi.
2. Tugma bosilganda passes yozuvi status=active, expires_at = hozir + 7 kun bilan yaratiladi; to'lov olinmaydi.
3. Bot "City Pass faollashdi (demo), 7 kun amal qiladi, tugash sanasi: ..." xabarini yuboradi.
4. Keyingi bosqichda 1-qadam sendInvoice bilan almashtiriladi: pre_checkout_query 10 soniyada tasdiqlanadi, pass faqat successful_payment kelgach yoqiladi va payments jadvaliga yoziladi.

7.4. Buyurtma oqimi

1. Sayyoh Mini App'da mahsulotni tanlab buyurtma beradi; API orders yozuvini status=new bilan yaratadi.
2. Bot hunarmandga xabar yuboradi: mahsulot, soni, summa, sayyoh izohi va tugmalar "Qabul qilish", "Rad etish".
3. Hunarmand har tugmani bosganda holat o'zgaradi (accepted → preparing → ready → done), sayyohga bot orqali xabar boradi.
4. Hunarmandda Telegram akkaunt bo'lmasa, buyurtma admin chatiga tushadi va admin telefon orqali hal qiladi.

8. Mini App ekranlari

Mini App 10 ta ekrandan iborat, ulardan 7 tasi MVP'da ishlaydi va UI/UX talabini qoplaydi; tayyor mockuplar loyiha fayllaridagi obidalens/mockup/ papkasida (fayl nomlari jadvalda). Ekranlar Telegram mavzusiga moslashadi (themeParams: yorug' va qorong'i rejim).

| # | Ekran | Tarkibi | Mockup | MVP |
| 1 | Xarita (bosh ekran) | Leaflet xarita, toifa filtrlari (Obidalar, Kafe, Restoran, Mehmonxona, Hunarmand), "Yaqin atrofda" pastki varag'i, foydalanuvchi nuqtasi | 4-xarita.png | Ha |
| 2 | Joy kartochkasi | Rasm, nom, reyting, masofa, ochiq/yopiq, ish vaqti, telefon, "Yo'l", "Saqlash", TOP belgisi | 4-xarita.png | Ha |
| 3 | Obida sahifasi | Tarix matni, audio pleyer, video (qulf yoki ochiq), "Xaritada" | 3-tarix-videosi.png | Ha |
| 4 | Yashirin marshrutlar | Marshrutlar ro'yxati, xaritada chiziq, raqamlangan nuqtalar, City Pass qulfi | 5-yashirin-marshrutlar.png | Ha |
| 5 | Hunarmandlar | Hunarmandlar ro'yxati, profil, mahsulotlar, savat, buyurtma formasi | 6-hunarmand.png | Ha |
| 6 | City Pass | Bepul va City Pass taqqoslash jadvali, narx, "Faollashtirish" (MVP'da to'lovsiz demo) | 7-city-pass.png | Ha |
| 7 | Sayyoh kabineti | Pass holati va qolgan kunlar, skan tarixi, saqlanganlar, buyurtmalar, til | 10-sayyoh-kabineti.png | Ha |
| 8 | Hunarmand kabineti | Daromad, pul yechish, savdo grafigi, mahsulotlar, master-klasslar, buyurtmalar | 8-hunarmand-kabineti.png | Keyin |
| 9 | Biznes kabineti | Ochiq/yopiq, ish vaqti, ko'rishlar statistikasi, TOP joy 35$/oy, menyu, aksiyalar, sharhlar | 9-biznes-kabineti.png | Keyin |
| 10 | Virtual sayr | 360° panorama, audiogid, mini-xarita | 11-virtual-sayr.png | Keyin |

8.1. Mini App texnik talablari

- Ochilishda Telegram.WebApp.ready() va expand() chaqiriladi; har API so'rovida initData sarlavhada yuboriladi.
- Pastki navigatsiya: Xarita, Marshrutlar, Hunarmandlar, Kabinet.
- Asosiy tugma (MainButton) savatda "Buyurtma berish", City Pass ekranida "Faollashtirish" bo'ladi.
- Lokatsiya brauzer Geolocation API orqali olinadi; ruxsat berilmasa xarita Buxoro markaziga (39.7747, 64.4286) ochiladi.
- Til bot sozlamasidan olinadi (/api/me), matnlar locales/*.json dan.
- Sahifa hajmi 500 KB dan oshmaydi (rasmlarsiz), mobil 3G'da 3 soniyada ochiladi.

9. API va integratsiyalar

Mini App backend bilan 14 ta REST endpoint orqali gaplashadi; tashqi xizmatlardan faqat AI vision, TTS va Telegram API pullik yoki kalitli.

9.1. Ichki REST API

Har so'rov X-Telegram-Init-Data sarlavhasini yuboradi; server uni bot tokeni bilan HMAC-SHA256 orqali tekshiradi va user.id ni oladi. Javoblar JSON.

| Metod | Yo'l | Vazifasi |
| GET | /api/me | Foydalanuvchi, til, rol, City Pass holati |
| PATCH | /api/me | Tilni o'zgartirish |
| GET | /api/monuments?lat=&lon=&radius= | Obidalar ro'yxati (masofa bilan) |
| GET | /api/monuments/{id} | Obida tafsiloti; yopiq kontent pass bo'lmasa qaytarilmaydi |
| GET | /api/places?type=&lat=&lon= | Kafe, restoran, mehmonxona; TOP birinchi |
| GET | /api/places/{id} | Joy kartochkasi; ko'rish place_stats ga yoziladi |
| GET | /api/artisans | Hunarmandlar ro'yxati |
| GET | /api/artisans/{id}/products | Mahsulotlar |
| POST | /api/orders | Buyurtma yaratish (items, delivery, comment) |
| GET | /api/orders | Mening buyurtmalarim |
| GET | /api/routes | Marshrutlar; pass talab qilinsa locked: true |
| GET | /api/routes/{id} | Marshrut nuqtalari (faqat pass bilan) |
| GET, POST, DELETE | /api/favorites | Saqlangan joylar |
| POST | /api/pass/activate | MVP: 7 kunlik demo passni to'lovsiz yoqish; keyin to'lov bilan almashtiriladi |

9.2. Tashqi integratsiyalar

| Xizmat | Nima uchun | Kalit | Narx (MVP) |
| Telegram Bot API | Bot, webhook, fayllar | BOT_TOKEN | Bepul |
| Telegram Payments | City Pass to'lovi (keyingi bosqich, MVP'da yo'q) | PROVIDER_TOKEN | Keyin |
| Gemini API yoki Claude API | Rasmdan obidani tasdiqlash | VISION_API_KEY | Bepul limit yoki bir necha dollar |
| edge-tts (gTTS zaxira) | Matndan ovoz | Kerak emas | Bepul |
| OpenStreetMap + Leaflet | Xarita plitkalari | Kerak emas | Bepul (adolatli foydalanish qoidasi bilan) |
| OSRM yoki Google/Yandex Maps havolasi | Piyoda marshrut | Kerak emas | Bepul |
| GitHub Pages | Mini App hosting | Kerak emas | Bepul |
| Render yoki Railway | Backend hosting | Kerak emas | Bepul tarif yoki ~5$/oy |

9.3. AI vision so'rovi

Modelga rasm va nomzodlar ro'yxati (id, nom, qisqa tavsif) yuboriladi, javob faqat JSON bo'lishi so'raladi:

Rasmda Buxorodagi qaysi obida? Faqat quyidagi ro'yxatdan tanla:
[ark: Ark qal'asi], [poi_kalon: Poi Kalon], [chor_minor: Chor Minor] ...
Javob: {"monument_id": "<id yoki null>", "confidence": 0..1}

Rasm yuborishdan oldin 1024 px gacha kichraytiriladi; so'rov vaqti chegarasi 8 soniya.

10. Nofunksional talablar

| Yo'nalish | Talab |
| Tezlik | Bot buyruqlariga javob 1 soniyagacha; skanerlash natijasi 10 soniyagacha (AI bilan), GPS natijasi 2 soniyagacha; Mini App 3G'da 3 soniyada ochiladi |
| Aniqlik | 8 ta MVP obidasining 20 ta sinov rasmida to'g'ri tanish kamida 85% (GPS + vision birga) |
| Ishonchlilik | AI API ishlamasa bot GPS va qo'lda tanlash bilan ishlashda davom etadi; xatolar foydalanuvchiga tushunarli xabar bilan chiqadi |
| Xavfsizlik | Tokenlar .env da, repoga kirmaydi; Mini App so'rovlari initData HMAC bilan tekshiriladi; SQL faqat parametrli so'rovlar bilan; HTTPS majburiy |
| Maxfiylik | Lokatsiya faqat skanerlash uchun saqlanadi; rasmlar AI'ga yuborilgach serverda saqlanmaydi; foydalanuvchi /delete_me bilan ma'lumotini o'chira oladi (pilot) |
| To'lov | Keyingi bosqichda: ikki marta to'lovdan himoya: telegram_charge_id noyob; pass faqat successful_payment'dan keyin faollashadi |
| Ko'p tillilik | Barcha interfeys matnlari locales fayllarida; MVP'da uz, ru, en; yangi til kod o'zgartirmasdan qo'shiladi |
| Masshtab | MVP: 100 ta bir vaqtdagi foydalanuvchi; pilotda PostgreSQL va bir nechta shaharga ko'chish |
| Qulaylik | Har ekranda 3 ta bosishdan ko'p bo'lmagan asosiy harakat; tugmalar kamida 44 px; qorong'i rejim |
| Kuzatuv | Xatolar log faylga va admin chatiga; /stats buyrug'i asosiy ko'rsatkichlarni beradi |
| Kod sifati | README'da ishga tushirish yo'riqnomasi, .env.example, requirements.txt; geo va pass tekshiruvi uchun pytest testlari |

11. Qabul qilish mezonlari va topshiriladigan natijalar

MVP quyidagi ro'yxatdagi har bir band hakam ko'z oldida bajarilsa qabul qilingan hisoblanadi.

11.1. Qabul mezonlari

- [ ] Hakam bot havolasini ochib /start bosadi va 3 tildan birini tanlaydi
- [ ] Ark yoki Poi Kalon rasmi va lokatsiyasi yuborilganda bot 10 soniyada to'g'ri obidani chiqaradi
- [ ] Lokatsiyasiz rasm yuborilganda ham bot obidani taniydi yoki 2–3 nomzod taklif qiladi
- [ ] "Audiogid" bosilganda tanlangan tilda ovozli xabar keladi
- [ ] Bepul foydalanuvchi asosiy obida videosini ko'radi, yopiq obidada City Pass taklifini oladi
- [ ] City Pass ekranida "Faollashtirish" bosilgach pass yoqiladi, yopiq video va yashirin marshrut ochiladi, kabinetda "7 kun qoldi" ko'rinadi
- [ ] Mini App'da xarita ochiladi, toifa filtrlari ishlaydi, yaqin kafe masofa bilan chiqadi, "Yo'l" xarita ilovasini ochadi
- [ ] Hunarmand mahsulotiga buyurtma berilganda hunarmandga xabar boradi, holat o'zgarganda sayyohga xabar keladi
- [ ] Sayyoh kabinetida skan tarixi, saqlanganlar va buyurtmalar ko'rinadi
- [ ] Bot va Mini App ketma-ket 10 ta skanerlashda ishdan chiqmaydi

11.2. Topshiriladigan natijalar

| # | Natija | Talab |
| 1 | MVP | Ochiq GitHub repo (README, ishga tushirish yo'riqnomasi, skrinshotlar), TimeScope boti havolasi (username @TimeScopeBot, band bo'lsa @TimeScopeUzBot), Mini App havolasi |
| 2 | UI/UX dizayn | 11 ta mockup (tayyor) + ishlaydigan Mini App ekranlari; Figma yoki PNG to'plami |
| 3 | Video | 1–2 daqiqa: muammo (10 s), skanerlash (30 s), xarita va buyurtma (30 s), City Pass (20 s), kabinet va virtual sayr mockuplari (15 s); Google Drive'ga, havola ochiq |
| 4 | Pitch deck | Tayyor 12 slaydli taqdimot MVP skrinshotlari bilan yangilanadi |

12. Bir kunlik ish rejasi va xavflar

Ish 3 kishilik jamoaga 12 soatga mo'ljallangan: backend, Mini App va kontent/video parallel ketadi; 9-soatdan keyin yangi funksiya qo'shilmaydi.

| Soat | Backend (Python) | Mini App (frontend) | Kontent va taqdimot |
| 0–1 | Repo, aiogram skeleti, .env, schema.sql | Leaflet xarita, Telegram SDK | 8 obida matni (uz, ru, en), rasmlar |
| 1–4 | Geo qidiruv, vision servis, skanerlash oqimi | Xarita, filtr, joy kartochkasi | Kafe, mehmonxona, hunarmand ma'lumotlari, seed.py |
| 4–6 | TTS va kesh, video, REST API | Hunarmand katalogi, savat, buyurtma | 2–3 video tayyorlash, audio sinovi |
| 6–8 | City Pass demo faollashtirish, buyurtma xabarlari | Marshrutlar, City Pass, kabinet ekranlari | Pitch deck'ni yangilash |
| 8–9 | Render/Railway'ga deploy, webhook | GitHub Pages'ga deploy, BotFather'da Mini App ulash | Video ssenariysi |
| 9–11 | Qabul mezonlari bo'yicha sinov, xatolarni tuzatish | Sinov, mobil ko'rinish | Ekran yozuvi va video montaj |
| 11–12 | README, repo tozalash | Skrinshotlar | Videoni Drive'ga yuklash, havolalarni tekshirish |

12.1. Xavflar va zaxira yo'llar

| Xavf | Ehtimol | Zaxira yo'li |
| AI vision noto'g'ri taniydi yoki sekin | O'rta | GPS birinchi, vision faqat tasdiqlaydi; past ishonchda nomzod tugmalari |
| API kaliti limiti tugaydi | Past | Ikkinchi provayder kaliti (Gemini va Claude) .env da; GPS va qo'lda tanlash |
| Bepul hostingda baza o'chadi | Yuqori | Railway volume yoki har ishga tushishda seed.py; demo oldidan tekshirish |
| Bepul server "uxlab qoladi" (sovuq start 30–60 s) | Yuqori | Demo oldidan 5 daqiqa ichida botga so'rov yuborib uyg'otish yoki UptimeRobot ping |
| Hakam to'lov qayerda deb so'raydi | O'rta | Pitch'da aytiladi: City Pass hozir demo rejimida, Click/Payme orqali to'lov keyingi bosqichda |
| Demo joyida internet sust | O'rta | Oldindan yozilgan video va skrinshotlar zaxirada |
| Vaqt yetmaydi | Yuqori | Kesish tartibi: avval video, keyin marshrutlar, keyin kabinet; skanerlash, xarita va buyurtma albatta qoladi |
