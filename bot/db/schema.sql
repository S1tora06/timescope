-- TimeScope bazasi: TZ 6-bo'limdagi 19 ta jadval va free_uses.
-- payments, masterclasses, reviews, promotions keyingi bosqich uchun oldindan yaratiladi.
-- Vaqtlar UTC'da 'YYYY-MM-DD HH:MM:SS' ko'rinishida: SQLite datetime('now') bilan to'g'ri solishtiriladi.

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,              -- Telegram ID
  username TEXT, full_name TEXT,
  lang TEXT NOT NULL DEFAULT 'uz',
  city TEXT NOT NULL DEFAULT 'bukhara',   -- tanlangan shahar (data/cities.json)
  role TEXT NOT NULL DEFAULT 'tourist' CHECK (role IN ('tourist','artisan','business','admin')),
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS monuments (
  id INTEGER PRIMARY KEY, slug TEXT NOT NULL UNIQUE, city TEXT NOT NULL DEFAULT 'bukhara',
  lat REAL NOT NULL, lon REAL NOT NULL, built_year INTEGER,
  is_free INTEGER NOT NULL DEFAULT 0, is_hidden INTEGER NOT NULL DEFAULT 0,
  vision_hint TEXT, image_url TEXT, video_file_id TEXT
);
CREATE TABLE IF NOT EXISTS monument_i18n (
  monument_id INTEGER NOT NULL REFERENCES monuments(id) ON DELETE CASCADE,
  lang TEXT NOT NULL, name TEXT NOT NULL, period TEXT,
  short_text TEXT NOT NULL, full_text TEXT NOT NULL, audio_path TEXT,
  PRIMARY KEY (monument_id, lang)
);
-- places/artisans/products: asosiy ustunlar o'zbekcha, i18n ustunida JSON tarjimalar
CREATE TABLE IF NOT EXISTS places (
  id INTEGER PRIMARY KEY, type TEXT NOT NULL CHECK (type IN ('cafe','restaurant','hotel')),
  city TEXT NOT NULL DEFAULT 'bukhara', photo_url TEXT,
  name TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL,
  address TEXT, phone TEXT, open_time TEXT, close_time TEXT,
  is_open INTEGER NOT NULL DEFAULT 1,  -- egasi qo'lda yopib qo'yishi uchun
  price_level INTEGER, rating REAL, is_top INTEGER NOT NULL DEFAULT 0, top_until TEXT,
  owner_id INTEGER REFERENCES users(id), is_sample INTEGER NOT NULL DEFAULT 0, i18n TEXT
);
CREATE TABLE IF NOT EXISTS artisans (
  id INTEGER PRIMARY KEY, user_id INTEGER,   -- NULL bo'lsa buyurtma admin chatiga tushadi
  city TEXT NOT NULL DEFAULT 'bukhara',
  name TEXT NOT NULL, craft TEXT, icon TEXT, lat REAL, lon REAL, address TEXT,
  photo_url TEXT, rating REAL, is_verified INTEGER NOT NULL DEFAULT 0,
  is_sample INTEGER NOT NULL DEFAULT 0, i18n TEXT
);
CREATE TABLE IF NOT EXISTS products (
  id INTEGER PRIMARY KEY, artisan_id INTEGER NOT NULL REFERENCES artisans(id) ON DELETE CASCADE,
  name TEXT NOT NULL, description TEXT, price_uzs INTEGER NOT NULL,
  photo_url TEXT, in_stock INTEGER NOT NULL DEFAULT 1, i18n TEXT
);
CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id), artisan_id INTEGER NOT NULL REFERENCES artisans(id),
  status TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new','accepted','preparing','ready','done','cancelled')),
  delivery TEXT NOT NULL CHECK (delivery IN ('pickup','delivery')),
  address TEXT, comment TEXT, total_uzs INTEGER NOT NULL, commission_uzs INTEGER NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now')), updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS order_items (
  order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
  product_id INTEGER NOT NULL REFERENCES products(id),
  qty INTEGER NOT NULL CHECK (qty > 0), price_uzs INTEGER NOT NULL,
  PRIMARY KEY (order_id, product_id)
);
CREATE TABLE IF NOT EXISTS routes (
  id INTEGER PRIMARY KEY, slug TEXT NOT NULL UNIQUE, city TEXT NOT NULL DEFAULT 'bukhara',
  name_uz TEXT NOT NULL, name_ru TEXT NOT NULL, name_en TEXT NOT NULL,
  duration_min INTEGER, distance_m INTEGER, pass_required INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS route_points (
  route_id INTEGER NOT NULL REFERENCES routes(id) ON DELETE CASCADE, seq INTEGER NOT NULL,
  monument_id INTEGER REFERENCES monuments(id), lat REAL, lon REAL, note_i18n TEXT,
  PRIMARY KEY (route_id, seq)
);
CREATE TABLE IF NOT EXISTS scans (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id),
  monument_id INTEGER REFERENCES monuments(id), lat REAL, lon REAL, confidence REAL,
  method TEXT NOT NULL CHECK (method IN ('gps','vision','manual')),
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS favorites (
  user_id INTEGER NOT NULL REFERENCES users(id),
  target_type TEXT NOT NULL CHECK (target_type IN ('monument','place','artisan')),
  target_id INTEGER NOT NULL, PRIMARY KEY (user_id, target_type, target_id)
);
CREATE TABLE IF NOT EXISTS pass_plans (
  id INTEGER PRIMARY KEY, city TEXT NOT NULL, days INTEGER NOT NULL,
  price_cents INTEGER NOT NULL, currency TEXT NOT NULL DEFAULT 'USD', is_active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS payments (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER REFERENCES users(id), provider TEXT,
  amount INTEGER, currency TEXT, telegram_charge_id TEXT UNIQUE, provider_charge_id TEXT,
  purpose TEXT CHECK (purpose IN ('pass','top','order')), created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS passes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id),
  plan_id INTEGER NOT NULL REFERENCES pass_plans(id), city TEXT NOT NULL,
  starts_at TEXT NOT NULL, expires_at TEXT NOT NULL,
  payment_id INTEGER REFERENCES payments(id), status TEXT NOT NULL DEFAULT 'active'
);
CREATE TABLE IF NOT EXISTS masterclasses (
  id INTEGER PRIMARY KEY, artisan_id INTEGER REFERENCES artisans(id), title TEXT,
  starts_at TEXT, seats INTEGER, price_uzs INTEGER
);
CREATE TABLE IF NOT EXISTS reviews (
  id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), target_type TEXT, target_id INTEGER,
  rating INTEGER CHECK (rating BETWEEN 1 AND 5), text TEXT, reply_text TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS promotions (
  id INTEGER PRIMARY KEY, place_id INTEGER REFERENCES places(id), title TEXT,
  discount_pct INTEGER, valid_until TEXT
);
CREATE TABLE IF NOT EXISTS place_stats (
  place_id INTEGER NOT NULL REFERENCES places(id), date TEXT NOT NULL,
  map_views INTEGER NOT NULL DEFAULT 0, card_opens INTEGER NOT NULL DEFAULT 0,
  route_clicks INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (place_id, date)
);

-- City Pass'siz bepul foydalanishlar hisobi
CREATE TABLE IF NOT EXISTS free_uses (
  user_id INTEGER NOT NULL REFERENCES users(id),
  feature TEXT NOT NULL CHECK (feature IN ('audio','video','more','route')),
  used INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (user_id, feature)
);

CREATE INDEX IF NOT EXISTS ix_monuments_geo ON monuments(lat, lon);
CREATE INDEX IF NOT EXISTS ix_places_geo ON places(type, lat, lon);
CREATE INDEX IF NOT EXISTS ix_orders_artisan ON orders(artisan_id, status);
CREATE INDEX IF NOT EXISTS ix_passes_user ON passes(user_id, expires_at);
CREATE INDEX IF NOT EXISTS ix_scans_user ON scans(user_id, created_at);
