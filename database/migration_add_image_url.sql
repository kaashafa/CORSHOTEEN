-- =====================================================================
-- MIGRATION: Add product photo support (image_url column)
-- =====================================================================
-- Jalankan file ini di CLI filess.io HANYA JIKA database kamu sudah
-- dibuat sebelumnya dari versi schema.sql yang lama (belum ada kolom
-- image_url). Untuk instalasi baru, tidak perlu file ini — schema.sql
-- yang terbaru sudah menyertakan kolom ini langsung.
-- =====================================================================

ALTER TABLE products
  ADD COLUMN image_url VARCHAR(500) NULL AFTER icon;

-- (opsional) contoh mengisi foto untuk satu produk lewat SQL langsung:
-- UPDATE products SET image_url = 'https://i.imgur.com/contoh.jpg'
-- WHERE slug = 'cortis-color-outside-the-lines';
--
-- Cara yang lebih mudah: buka /admin/products di web kamu, tempel URL
-- foto di kolom yang tersedia, lalu klik "Simpan" — tidak perlu SQL manual.
