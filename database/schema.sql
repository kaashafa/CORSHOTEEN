-- =====================================================================
-- WEVRS SHOP — Database Schema & Seed Data
-- Target: MySQL 8.x (filess.io MySQL instance)
-- Usage : Paste/run this entire file in the filess.io CLI / MySQL client
--         connected to your database. It is safe to run once on a
--         fresh database (uses CREATE TABLE, no IF NOT EXISTS games).
-- =====================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------
-- Table: users
-- ---------------------------------------------------------------------
CREATE TABLE users (
  id                    INT AUTO_INCREMENT PRIMARY KEY,
  name                  VARCHAR(120) NOT NULL,
  email                 VARCHAR(180) NOT NULL UNIQUE,
  password_hash         VARCHAR(255) NOT NULL,
  phone                 VARCHAR(30),
  address               VARCHAR(255),
  city                  VARCHAR(100),
  postal_code           VARCHAR(20),
  is_admin              TINYINT(1) NOT NULL DEFAULT 0,
  is_active_account      TINYINT(1) NOT NULL DEFAULT 1,
  failed_login_attempts INT DEFAULT 0,
  locked_until          DATETIME NULL,
  created_at            DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: artists
-- ---------------------------------------------------------------------
CREATE TABLE artists (
  id                      INT AUTO_INCREMENT PRIMARY KEY,
  name                    VARCHAR(80) NOT NULL,
  slug                    VARCHAR(80) NOT NULL UNIQUE,
  tagline                 VARCHAR(200),
  description             TEXT,
  agency                  VARCHAR(120),
  fandom_name             VARCHAR(80),
  accent_color            VARCHAR(20) DEFAULT '#7C5CFF',
  accent_color_secondary  VARCHAR(20) DEFAULT '#C9CDD6'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: categories
-- ---------------------------------------------------------------------
CREATE TABLE categories (
  id    INT AUTO_INCREMENT PRIMARY KEY,
  name  VARCHAR(80) NOT NULL,
  slug  VARCHAR(80) NOT NULL UNIQUE,
  icon  VARCHAR(10) DEFAULT '🎵'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: products
-- ---------------------------------------------------------------------
CREATE TABLE products (
  id                  INT AUTO_INCREMENT PRIMARY KEY,
  artist_id           INT NOT NULL,
  category_id         INT NOT NULL,
  name                VARCHAR(160) NOT NULL,
  slug                VARCHAR(180) NOT NULL UNIQUE,
  sku                 VARCHAR(40) NOT NULL UNIQUE,
  description         TEXT,
  price               INT NOT NULL,
  compare_at_price    INT NULL,
  stock               INT NOT NULL DEFAULT 0,
  is_featured         TINYINT(1) DEFAULT 0,
  is_preorder         TINYINT(1) DEFAULT 0,
  swatch_from         VARCHAR(20) DEFAULT '#7C5CFF',
  swatch_to           VARCHAR(20) DEFAULT '#1a1c24',
  icon                VARCHAR(10) DEFAULT '💿',
  created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_products_artist   FOREIGN KEY (artist_id)   REFERENCES artists(id),
  CONSTRAINT fk_products_category FOREIGN KEY (category_id) REFERENCES categories(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: reviews
-- ---------------------------------------------------------------------
CREATE TABLE reviews (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  product_id  INT NOT NULL,
  user_id     INT NOT NULL,
  rating      INT NOT NULL,
  comment     TEXT,
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_reviews_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
  CONSTRAINT fk_reviews_user    FOREIGN KEY (user_id)    REFERENCES users(id),
  CONSTRAINT uq_review_per_user_product UNIQUE (product_id, user_id),
  CONSTRAINT chk_rating_range CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: cart_items
-- ---------------------------------------------------------------------
CREATE TABLE cart_items (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  user_id     INT NOT NULL,
  product_id  INT NOT NULL,
  quantity    INT NOT NULL DEFAULT 1,
  added_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_cart_user    FOREIGN KEY (user_id)    REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_cart_product FOREIGN KEY (product_id) REFERENCES products(id),
  CONSTRAINT uq_cart_user_product UNIQUE (user_id, product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: orders
-- ---------------------------------------------------------------------
CREATE TABLE orders (
  id                            INT AUTO_INCREMENT PRIMARY KEY,
  order_number                  VARCHAR(30) NOT NULL UNIQUE,
  user_id                       INT NOT NULL,
  status                        VARCHAR(30) NOT NULL DEFAULT 'pending_payment',
  subtotal_amount               INT NOT NULL DEFAULT 0,
  shipping_fee                  INT NOT NULL DEFAULT 0,
  total_amount                  INT NOT NULL DEFAULT 0,
  shipping_name                 VARCHAR(160) NOT NULL,
  shipping_phone                VARCHAR(30) NOT NULL,
  shipping_address               VARCHAR(255) NOT NULL,
  shipping_city                  VARCHAR(100) NOT NULL,
  shipping_postal_code           VARCHAR(20) NOT NULL,
  payment_method                 VARCHAR(40),
  midtrans_snap_token            VARCHAR(255),
  midtrans_transaction_id        VARCHAR(120),
  midtrans_transaction_status    VARCHAR(40),
  created_at                    DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at                    DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users(id),
  CONSTRAINT chk_order_status CHECK (status IN ('pending_payment','paid','processing','shipped','completed','cancelled'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: order_items
-- ---------------------------------------------------------------------
CREATE TABLE order_items (
  id                     INT AUTO_INCREMENT PRIMARY KEY,
  order_id               INT NOT NULL,
  product_id             INT NULL,
  product_name_snapshot  VARCHAR(160) NOT NULL,
  price_snapshot         INT NOT NULL,
  quantity               INT NOT NULL DEFAULT 1,
  CONSTRAINT fk_order_items_order   FOREIGN KEY (order_id)   REFERENCES orders(id) ON DELETE CASCADE,
  CONSTRAINT fk_order_items_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: order_tracking
-- ---------------------------------------------------------------------
CREATE TABLE order_tracking (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  order_id    INT NOT NULL,
  status      VARCHAR(30) NOT NULL,
  note        VARCHAR(255),
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_tracking_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Table: admin_activity_log
-- ---------------------------------------------------------------------
CREATE TABLE admin_activity_log (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  admin_id    INT NULL,
  action      VARCHAR(160) NOT NULL,
  target      VARCHAR(160),
  ip_address  VARCHAR(64),
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_activity_admin FOREIGN KEY (admin_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

SET FOREIGN_KEY_CHECKS = 1;

-- =====================================================================
-- SEED DATA
-- =====================================================================

-- ---------------------------------------------------------------------
-- Artists
-- ---------------------------------------------------------------------
INSERT INTO artists (name, slug, tagline, description, agency, fandom_name, accent_color, accent_color_secondary) VALUES
('CORTIS', 'cortis',
 'Color Outside The Lines.',
 'CORTIS adalah boy group 5 anggota (Martin, James, Juhoon, Seonghyeon, Keonho) di bawah naungan BIGHIT MUSIC, grup pertama label ini dalam 6 tahun sejak TXT. Dikenal sebagai "creator crew" yang terlibat langsung dalam produksi musik, koreografi, dan visual mereka sendiri, dengan konsep kebebasan berkreasi tanpa batas.',
 'BIGHIT MUSIC', 'COER', '#7C5CFF', '#cdbcff'),
('LNGSHOT', 'lngshot',
 'Even when the odds are against us.',
 'LNGSHOT adalah boy group 4 anggota (Ohyul, Ryul, Woojin, Louis) di bawah MORE VISION, label yang didirikan oleh Jay Park. Dikenal dengan sound hip-hop dan R&B yang mentah dan otentik, nama mereka merepresentasikan semangat underdog yang berjuang meraih kesuksesan meski peluang kecil.',
 'MORE VISION', 'SHOTTIE', '#E8A33D', '#f6d6a0'),
('SEVENTEEN', 'seventeen',
 '13 members, 3 units, 1 team.',
 'SEVENTEEN adalah self-producing boy group beranggotakan 13 orang di bawah PLEDIS Entertainment, terdiri dari 3 unit: Hip-Hop, Vocal, dan Performance. Nama SEVENTEEN merepresentasikan 13 anggota + 3 unit + 1 tim. Warna resmi fandom mereka adalah Rose Quartz & Serenity.',
 'PLEDIS Entertainment', 'CARAT', '#F5B8C4', '#9DB4D3');

-- ---------------------------------------------------------------------
-- Categories
-- ---------------------------------------------------------------------
INSERT INTO categories (name, slug, icon) VALUES
('Album', 'album', '💿'),
('Photocard', 'photocard', '🎴'),
('Lightstick', 'lightstick', '🔦'),
('Apparel', 'apparel', '👕'),
('Aksesori', 'aksesori', '🎒');

-- ---------------------------------------------------------------------
-- Products — CORTIS (artist_id = 1)
-- ---------------------------------------------------------------------
INSERT INTO products (artist_id, category_id, name, slug, sku, description, price, compare_at_price, stock, is_featured, is_preorder, swatch_from, swatch_to, icon) VALUES
(1, 1, 'CORTIS 1st EP "COLOR OUTSIDE THE LINES"', 'cortis-color-outside-the-lines', 'COR-ALB-001',
 'Album debut CORTIS berisi lagu utama "What You Want" beserat photobook, photocard random, dan poster terlipat. Tersedia dalam 3 versi cover berbeda.',
 289000, 329000, 120, 1, 0, '#9b82ff', '#241a4d', '💿'),
(1, 2, 'CORTIS Photocard Set — Martin', 'cortis-photocard-martin', 'COR-PC-MTN',
 'Photocard resmi member Martin dari era "Color Outside The Lines", termasuk 1 photocard random + 1 special ver.',
 65000, NULL, 200, 0, 0, '#a996ff', '#1e1738', '🎴'),
(1, 2, 'CORTIS Photocard Set — James', 'cortis-photocard-james', 'COR-PC-JMS',
 'Photocard resmi member James, cetakan glossy premium dengan sertifikat keaslian.',
 65000, NULL, 200, 0, 0, '#a996ff', '#1e1738', '🎴'),
(1, 3, 'CORTIS Official Lightstick', 'cortis-official-lightstick', 'COR-LS-001',
 'Lightstick resmi CORTIS dengan koneksi Bluetooth untuk sinkronisasi warna saat konser, desain terinspirasi konsep "coret di luar garis".',
 450000, NULL, 60, 1, 0, '#7c5cff', '#151221', '🔦'),
(1, 4, 'CORTIS "GO!" Oversized Hoodie', 'cortis-go-oversized-hoodie', 'COR-APP-HD1',
 'Hoodie oversized bahan fleece tebal dengan bordir logo CORTIS di dada dan artwork "GO!" di punggung.',
 385000, 450000, 45, 1, 0, '#8a72e0', '#1c1830', '👕'),
(1, 5, 'CORTIS COER Membership Card Pouch', 'cortis-coer-membership-pouch', 'COR-ACC-PCH',
 'Pouch akrilik untuk menyimpan photocard dan membership card fandom COER, dilengkapi gantungan strap.',
 95000, NULL, 150, 0, 0, '#a996ff', '#1e1738', '🎒');

-- ---------------------------------------------------------------------
-- Products — LNGSHOT (artist_id = 2)
-- ---------------------------------------------------------------------
INSERT INTO products (artist_id, category_id, name, slug, sku, description, price, compare_at_price, stock, is_featured, is_preorder, swatch_from, swatch_to, icon) VALUES
(2, 1, 'LNGSHOT 1st EP "SHOT CALLERS"', 'lngshot-shot-callers', 'LNG-ALB-001',
 'Album debut LNGSHOT berisi single utama "Moonwalkin\'", photobook eksklusif, dan photocard random dari salah satu 4 member.',
 259000, NULL, 100, 1, 0, '#ffcf82', '#3a2a10', '💿'),
(2, 1, 'LNGSHOT EP "Training Day"', 'lngshot-training-day', 'LNG-ALB-002',
 'EP kedua LNGSHOT yang menonjolkan sisi self-producing grup dengan nuansa hip-hop dan R&B yang lebih matang.',
 265000, NULL, 80, 0, 0, '#ffcf82', '#3a2a10', '💿'),
(2, 2, 'LNGSHOT Photocard Set — Ohyul', 'lngshot-photocard-ohyul', 'LNG-PC-OHY',
 'Photocard resmi Ohyul (leader) dari era debut "Shot Callers".',
 60000, NULL, 180, 0, 0, '#ffdca0', '#241b0c', '🎴'),
(2, 3, 'LNGSHOT Official Lightstick "4SHO Beacon"', 'lngshot-official-lightstick', 'LNG-LS-001',
 'Lightstick resmi LNGSHOT dengan desain minimalis raw-hip-hop, dilengkapi mode getar mengikuti beat musik.',
 420000, NULL, 50, 1, 0, '#e8a33d', '#1c1712', '🔦'),
(2, 4, 'LNGSHOT "SHOTTIE" Varsity Jacket', 'lngshot-shottie-varsity-jacket', 'LNG-APP-VJ1',
 'Jaket varsity dengan patch bordir logo SHOTTIE dan LNGSHOT, bahan premium tahan angin, cocok untuk gaya streetwear.',
 550000, 620000, 30, 1, 0, '#e2ac57', '#241c10', '👕'),
(2, 5, 'LNGSHOT Dogtag Necklace', 'lngshot-dogtag-necklace', 'LNG-ACC-DTG',
 'Kalung dogtag stainless steel dengan ukiran logo LNGSHOT, terinspirasi tema "long shot, high stakes".',
 175000, NULL, 90, 0, 0, '#ffdca0', '#241b0c', '🎒');

-- ---------------------------------------------------------------------
-- Products — SEVENTEEN (artist_id = 3)
-- ---------------------------------------------------------------------
INSERT INTO products (artist_id, category_id, name, slug, sku, description, price, compare_at_price, stock, is_featured, is_preorder, swatch_from, swatch_to, icon) VALUES
(3, 1, 'SEVENTEEN Best Album "17 IS RIGHT HERE"', 'seventeen-17-is-right-here', 'SVT-ALB-001',
 'Album kompilasi lagu-lagu terbaik SEVENTEEN sejak debut, dilengkapi photobook tebal dan photocard random dari 13 member.',
 310000, 359000, 150, 1, 0, '#f7c9d2', '#3a2530', '💿'),
(3, 2, 'SEVENTEEN Photocard Set — Woozi', 'seventeen-photocard-woozi', 'SVT-PC-WZI',
 'Photocard resmi Woozi (leader unit vokal & produser utama SEVENTEEN).',
 55000, NULL, 220, 0, 0, '#f0c6d6', '#241a26', '🎴'),
(3, 2, 'SEVENTEEN Photocard Set — Hoshi', 'seventeen-photocard-hoshi', 'SVT-PC-HSH',
 'Photocard resmi Hoshi (leader unit performance).',
 55000, NULL, 220, 0, 0, '#f0c6d6', '#241a26', '🎴'),
(3, 3, 'SEVENTEEN Official Lightstick "CARAT BONG Ver. 2"', 'seventeen-carat-bong-ver2', 'SVT-LS-002',
 'Lightstick resmi generasi ke-2 SEVENTEEN dengan warna Rose Quartz & Serenity, dilengkapi konektivitas Bluetooth untuk sinkronisasi konser.',
 480000, NULL, 70, 1, 0, '#f5b8c4', '#241a26', '🔦'),
(3, 4, 'SEVENTEEN "GOING SEVENTEEN" T-Shirt', 'seventeen-going-seventeen-tshirt', 'SVT-APP-TS1',
 'Kaos katun premium dengan artwork variety show "Going Seventeen", nyaman untuk dipakai sehari-hari.',
 245000, NULL, 100, 0, 0, '#dcc3e8', '#241a30', '👕'),
(3, 5, 'SEVENTEEN CARAT Diamond Keyring', 'seventeen-carat-diamond-keyring', 'SVT-ACC-KR1',
 'Gantungan kunci akrilik bertema berlian, terinspirasi nama fandom CARAT dan konsep "17 karat".',
 85000, NULL, 160, 0, 0, '#f0c6d6', '#241a26', '🎒');

-- =====================================================================
-- OPTIONAL: create the first admin user directly via SQL.
-- The password hash below corresponds to the plaintext password: ChangeMe123!
-- IMPORTANT: log in once after import and change this password immediately,
-- or better, use `flask create-admin` from the app CLI instead of this block.
-- =====================================================================
-- INSERT INTO users (name, email, password_hash, is_admin) VALUES
-- ('Store Admin', 'admin@gmail.com',
--  'pbkdf2:sha256:600000$REPLACE_WITH_REAL_HASH$replace_with_real_hash',
--  1);
