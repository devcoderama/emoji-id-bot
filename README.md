# emoji-id-bot

Bot Telegram simpel buat ambil `custom_emoji_id` (ID emoji gerak) dan info stiker.

Kirim atau forward pesan yang berisi emoji gerak (custom emoji) ke bot,
bot langsung balas ID-nya. Cocok buat nyomot ID emoji dari pack publik
(misal pack logo) biar bisa dipakai di bot lo sendiri.

## Cara pakai

1. Bikin bot di [@BotFather](https://t.me/BotFather), dapetin token-nya.
2. Clone repo ini, terus copy `.env.example` jadi `.env` dan isi token-nya:

```bash
cp .env.example .env
# isi BOT_TOKEN di file .env (sekali saja)
```

3. Jalankan:

```bash
python3 emoji_id_bot.py
```

File `.env` sudah di-gitignore, jadi **token lo aman** — `git pull` nanti
tidak akan menimpa atau menghapus `.env` lo, nggak perlu isi ulang token.

(Bisa juga tanpa `.env`: `BOT_TOKEN=<token bot lo> python3 emoji_id_bot.py`.)

3. Buka bot-nya di Telegram, kirim `/start`, terus forward pesan yang ada
   emoji geraknya ke bot. Bot balas tiap emoji beserta ID-nya, format
   `emoji -> id` (emoji-nya tampil gerak, ID-nya dalam kotak kode),
   plus nama pack-nya biar nggak lupa.

   **Kalau forward tidak memunculkan ID** (misal pack-nya Premium-only dan
   akun lo bukan Premium, Telegram kadang tidak menyertakan emoji-nya di
   pesan forward), pakai perintah pack saja:

   ```
   /pack <nama_pack>
   ```

   Contoh: `/pack logoskirnel_online`. Bot balas semua ID emoji di pack itu
   sekaligus. Nama pack bisa dilihat dari link share pack-nya
   (`t.me/addemoji/<nama_pack>`).

Kalau yang dikirim stiker, bot balas `file_id`, `file_unique_id`, `emoji`,
`set_name`, dan `custom_emoji_id`-nya (kalau ada).

## Yang dibutuhkan

- Python 3 (nggak butuh install library tambahan, cuma standar library)
- Token bot dari @BotFather

Token **jangan** ditulis di file — isi lewat environment variable `BOT_TOKEN`.

## Catatan

- Bot harus tetap jalan (di VPS/laptop/server) biar bisa balas pesan.
- Pack emoji yang dipakai bot nggak harus punya lo — bot cuma butuh ID-nya.
  Akun lo nggak perlu Telegram Premium buat bot-nya pakai custom emoji.

## Dokumentasi: pakai ID emoji di bot sendiri

Bagian ini buat nanti, pas akun lo udah Telegram Premium. Disimpan dulu
di sini biar nggak lupa.

### 1. Emoji gerak (custom emoji)

**Syarat tampil:** custom emoji cuma tampil gerak di akun **Telegram
Premium**. Akun gratis cuma liat kotak placeholder (bukan salah bot —
bot-nya ngambil ID + nama pack dengan benar). Yang ngaruh itu akun yang
**liat** pesannya, bukan akun yang bikin bot.

**Cara pakai ID-nya di bot lo:** custom emoji nggak bisa dikirim lewat
`parse_mode=HTML` saja — harus lewat `entities` (tipe `custom_emoji`).
`offset`/`length` dihitung dalam unit UTF-16 (satu emoji di luar BMP
panjangnya 2).

```python
import requests

TOKEN = "token-bot-lo"  # isi dari .env, jangan di-hardcode di repo
ID_API = "5461118356440522596"  # contoh ID dari bot ini

text = "🔥 FLASH SALE!"
entities = [
    {
        "type": "custom_emoji",
        "offset": 0,       # posisi karakter placeholder di teks
        "length": 2,       # panjang placeholder (UTF-16)
        "custom_emoji_id": ID_API,
    }
]

requests.post(
    f"https://api.telegram.org/bot{TOKEN}/sendMessage",
    json={"chat_id": 123456, "text": text, "entities": entities},
)
```

Karakter `🔥` di teks cuma placeholder — Telegram ganti tampilannya
dengan custom emoji sesuai ID. Satu pesan bisa berisi banyak custom
emoji, tinggal tambah entity per emoji.

### 2. Tabel produk (teks monospace)

Telegram **nggak punya tabel beneran**. Yang kelihatan kayak tabel itu
blok kode monospace (`<pre>`) yang kolomnya diratain pakai spasi.

```python
import requests

TOKEN = "token-bot-lo"

rows = [
    ("CapCut Pro 7 Hari", "Rp 2.500", "15 pcs"),
    ("CapCut Pro 1 Bulan", "Rp 15.000", "10 pcs"),
]

lines = [
    f"{'Varian':<24}{'Harga':>10}  {'Stok':>6}",
    "-" * 42,
]
for nama, harga, stok in rows:
    lines.append(f"{nama:<24}{harga:>10}  {stok:>6}")

text = "<pre>" + "\n".join(lines) + "</pre>"

requests.post(
    f"https://api.telegram.org/bot{TOKEN}/sendMessage",
    json={"chat_id": 123456, "text": text, "parse_mode": "HTML"},
)
```

Kuncinya: font monospace (`<pre>`) + `str.ljust`/`str.rjust` (atau
f-string `{nama:<24}`) biar kolom rata. Kalau mau ada garis kotak,
pakai karakter box-drawing (`─ │ ┌ ┐ └ ┘ ├ ┤`) di dalam `<pre>` yang
sama — tetap teks biasa, bukan komponen tabel.

### 3. Blockquote yang bisa tampil sebagian (collapsible)

Kotak "Shortcuts Perintah" itu `<blockquote>` di `parse_mode=HTML`.
Kalau isinya panjang, Telegram otomatis bikin dia bisa di-collapse /
expand (ada panah di kanan bawah). Perintah `/xxx` di dalamnya otomatis
jadi link yang bisa ditekan.

```python
import requests

TOKEN = "token-bot-lo"

text = """<b>Shortcuts Perintah</b>
<blockquote>/start — Mulai bot
/akusiapa — Status Kamu
/cekstok — Lihat Seluruh Stok
/panduan — Panduan Cara Order
/helpadmin — Panel Admin</blockquote>"""

requests.post(
    f"https://api.telegram.org/bot{TOKEN}/sendMessage",
    json={"chat_id": 123456, "text": text, "parse_mode": "HTML"},
)
```

Catatan: `parse_mode` cuma mengatur format **teks**. Tombol di bawah
pesan itu hal lain — parameter `reply_markup` terpisah (`inline_keyboard`
buat tombol nempel di pesan, `keyboard` buat tombol gantiin keyboard HP).
