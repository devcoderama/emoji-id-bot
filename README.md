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
   emoji geraknya ke bot. Bot balas ID emoji-nya dalam kotak kode,
   tinggal tap buat copy.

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
