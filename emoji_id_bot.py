#!/usr/bin/env python3
"""Bot simpel ambil custom_emoji_id + info stiker (Telegram).

Cara pakai:
    1. Copy .env.example jadi .env, isi BOT_TOKEN di dalamnya (sekali saja).
    2. Jalankan: python3 emoji_id_bot.py
    (Bisa juga tanpa .env: BOT_TOKEN=<token bot dari @BotFather> python3 emoji_id_bot.py)

Terus buka bot-nya di Telegram, kirim atau forward pesan yang ada
emoji geraknya (custom emoji). Bot balas ID emoji-nya.

- Nggak butuh library tambahan (cuma Python 3 standar).
- Token dibaca dari file .env (atau environment variable BOT_TOKEN).
  File .env di-gitignore, jadi aman: git pull tidak akan menimpa token lo.
"""

import html
import json
import os
import sys
import time
import urllib.error
import urllib.request


def load_dotenv():
    """Baca file .env di folder script (tanpa library tambahan).

    Format per baris: KEY=value (komentar diawali #, nilai boleh pakai
    tanda kutip). Environment variable yang sudah ada tidak ditimpa.
    """
    for path in (
        os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"),
        os.path.join(os.getcwd(), ".env"),
    ):
        try:
            with open(path, encoding="utf-8") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = val
        except FileNotFoundError:
            continue
        except OSError:
            continue


load_dotenv()

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not TOKEN:
    print("BOT_TOKEN belum diisi.")
    print("Copy .env.example jadi .env lalu isi BOT_TOKEN di dalamnya,")
    print("atau jalankan: BOT_TOKEN=<token bot lo> python3 emoji_id_bot.py")
    sys.exit(1)

API = "https://api.telegram.org/bot" + TOKEN


def api(method, payload=None, timeout=35):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        API + "/" + method,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def esc(s):
    return html.escape(str(s))


def collect_custom_emoji(msg):
    """Ambil semua custom_emoji_id dari pesan (teks + caption)."""
    out = []
    for key in ("entities", "caption_entities"):
        for e in msg.get(key, []) or []:
            if e.get("type") == "custom_emoji" and e.get("custom_emoji_id"):
                out.append(e["custom_emoji_id"])
    return list(dict.fromkeys(out))  # buang duplikat, urutan tetap


def handle_pack(msg, text):
    """Jawab perintah /pack <nama_pack> dengan semua custom_emoji_id di pack itu.

    Nama pack bisa dilihat dari link share pack-nya:
    t.me/addemoji/<nama_pack>
    """
    chat_id = msg["chat"]["id"]
    parts = text.split()
    if len(parts) < 2:
        api(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": "Pakai: /pack <nama_pack>\n"
                "Contoh: /pack logoskirnel_online\n"
                "Nama pack bisa dilihat dari link share pack-nya "
                "(t.me/addemoji/<nama_pack>).",
            },
        )
        return
    set_name = parts[1].strip()
    # terima link lengkap t.me/addemoji/<nama> juga, ambil namanya saja
    if "addemoji/" in set_name:
        set_name = set_name.split("addemoji/")[-1]
    set_name = set_name.strip("/").split("?")[0].split("#")[0]
    try:
        res = api("getStickerSet", {"name": set_name})
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode()).get("description", "")
        except Exception:  # noqa: BLE001
            err = ""
        api(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": "Pack %s nggak ketemu. Cek lagi nama pack-nya.%s"
                % (esc(set_name), (" (" + esc(err) + ")") if err else ""),
                "parse_mode": "HTML",
            },
        )
        return
    stickers = res.get("result", {}).get("stickers", [])
    if not stickers:
        api(
            "sendMessage",
            {"chat_id": chat_id, "text": "Pack %s kosong." % esc(set_name),
             "parse_mode": "HTML"},
        )
        return
    lines = ["Pack %s: %d emoji" % (esc(set_name), len(stickers))]
    for st in stickers:
        emoji = st.get("emoji", "")
        cid = st.get("custom_emoji_id", "")
        if cid:
            lines.append("%s <code>%s</code>" % (esc(emoji), esc(cid)))
    send_chunked(chat_id, lines)


def send_chunked(chat_id, lines):
    """Kirim daftar baris dalam beberapa pesan (batas Telegram 4096 karakter)."""
    buf = ""
    for line in lines:
        if len(buf) + len(line) + 1 > 3500:
            api(
                "sendMessage",
                {"chat_id": chat_id, "text": buf, "parse_mode": "HTML"},
            )
            buf = ""
            time.sleep(0.3)
        buf += line + "\n"
    if buf:
        api(
            "sendMessage",
            {"chat_id": chat_id, "text": buf, "parse_mode": "HTML"},
        )


def handle(msg):
    chat_id = msg["chat"]["id"]
    lines = []

    ids = collect_custom_emoji(msg)
    if ids:
        lines.append("Ketemu %d custom emoji:" % len(ids))
        for i, cid in enumerate(ids, 1):
            lines.append("%d. <code>%s</code>" % (i, esc(cid)))

    st = msg.get("sticker")
    if st:
        lines.append("Stiker:")
        lines.append("file_id: <code>%s</code>" % esc(st.get("file_id", "")))
        lines.append(
            "file_unique_id: <code>%s</code>" % esc(st.get("file_unique_id", ""))
        )
        if st.get("emoji"):
            lines.append("emoji: %s" % esc(st["emoji"]))
        if st.get("set_name"):
            lines.append("set_name: <code>%s</code>" % esc(st["set_name"]))
        if st.get("custom_emoji_id"):
            lines.append(
                "custom_emoji_id: <code>%s</code>" % esc(st["custom_emoji_id"])
            )

    if not lines:
        lines.append(
            "Nggak ada custom emoji / stiker di pesan itu.\n"
            "Kirim atau forward pesan yang ada emoji geraknya."
        )

    api(
        "sendMessage",
        {"chat_id": chat_id, "text": "\n".join(lines), "parse_mode": "HTML"},
    )


def main():
    print("Bot jalan. Kirim/forward pesan berisi custom emoji ke bot.")
    offset = 0
    while True:
        try:
            res = api("getUpdates", {"offset": offset, "timeout": 30}, timeout=35)
        except Exception as e:  # noqa: BLE001 - polling harus tahan banting
            print("getUpdates error:", e)
            time.sleep(3)
            continue
        for upd in res.get("result", []):
            offset = upd["update_id"] + 1
            msg = upd.get("message") or upd.get("channel_post")
            if not msg:
                continue
            text = msg.get("text") or ""
            if text.startswith("/start"):
                api(
                    "sendMessage",
                    {
                        "chat_id": msg["chat"]["id"],
                        "text": "Kirim atau forward pesan berisi emoji gerak "
                        "(custom emoji) ke bot ini, nanti gue balas ID-nya.\n"
                        "Atau kirim /pack <nama_pack> buat ambil semua ID "
                        "emoji di satu pack sekaligus.",
                    },
                )
                continue
            if text.startswith("/pack"):
                try:
                    handle_pack(msg, text)
                except urllib.error.HTTPError as e:
                    try:
                        detail = e.read().decode()
                    except Exception:  # noqa: BLE001
                        detail = ""
                    print("pack error:", e, detail)
                except Exception as e:  # noqa: BLE001
                    print("pack error:", e)
                continue
            try:
                handle(msg)
            except Exception as e:  # noqa: BLE001
                print("handle error:", e)


if __name__ == "__main__":
    main()
