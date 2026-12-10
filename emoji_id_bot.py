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


def u16len(s):
    """Panjang string dalam unit UTF-16 (satuan offset entity Telegram)."""
    return len(s.encode("utf-16-le")) // 2


def u16slice(text, offset, length):
    """Ambil substring berdasarkan offset/length UTF-16."""
    b = text.encode("utf-16-le")
    try:
        return b[offset * 2:(offset + length) * 2].decode("utf-16-le")
    except Exception:  # noqa: BLE001
        return ""


class Builder:
    """Susun teks + entities Telegram (offset dihitung dalam UTF-16)."""

    def __init__(self):
        self.text = ""
        self.entities = []
        self.size = 0  # panjang teks dalam unit UTF-16

    def add(self, s):
        self.text += s
        self.size += u16len(s)
        return self

    def add_custom_emoji(self, placeholder, custom_emoji_id):
        off = self.size
        self.add(placeholder)
        self.entities.append(
            {"type": "custom_emoji", "offset": off,
             "length": u16len(placeholder),
             "custom_emoji_id": custom_emoji_id}
        )
        return self

    def add_code(self, s):
        off = self.size
        self.add(s)
        self.entities.append(
            {"type": "code", "offset": off, "length": u16len(s)}
        )
        return self


def send_lines(chat_id, builders):
    """Kirim daftar Builder, dipecah per pesan (batas Telegram 4096 karakter)."""
    buf_text = ""
    buf_entities = []
    buf_size = 0
    for b in builders:
        if buf_size + b.size + 1 > 3500 and buf_text:
            api("sendMessage", {"chat_id": chat_id, "text": buf_text,
                                "entities": buf_entities})
            buf_text, buf_entities, buf_size = "", [], 0
            time.sleep(0.3)
        shift = buf_size
        for e in b.entities:
            e2 = dict(e)
            e2["offset"] += shift
            buf_entities.append(e2)
        buf_text += b.text
        buf_size += b.size
    if buf_text:
        api("sendMessage", {"chat_id": chat_id, "text": buf_text,
                            "entities": buf_entities})


def collect_custom_emoji(msg):
    """Ambil (placeholder, custom_emoji_id) dari pesan (teks + caption)."""
    out = []
    for key, tkey in (("entities", "text"), ("caption_entities", "caption")):
        text = msg.get(tkey) or ""
        for e in msg.get(key, []) or []:
            if e.get("type") == "custom_emoji" and e.get("custom_emoji_id"):
                ph = u16slice(text, e.get("offset", 0), e.get("length", 0))
                if not ph:
                    ph = "✨"
                out.append((ph, e["custom_emoji_id"]))
    seen = set()
    uniq = []
    for ph, cid in out:
        if cid not in seen:
            seen.add(cid)
            uniq.append((ph, cid))
    return uniq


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
                % (set_name, (" (" + err + ")") if err else ""),
            },
        )
        return
    stickers = res.get("result", {}).get("stickers", [])
    if not stickers:
        api(
            "sendMessage",
            {"chat_id": chat_id, "text": "Pack %s kosong." % set_name},
        )
        return
    builders = []
    head = Builder()
    head.add("Pack %s: %d emoji\n" % (set_name, len(stickers)))
    builders.append(head)
    for st in stickers:
        cid = st.get("custom_emoji_id", "")
        if not cid:
            continue
        b = Builder()
        b.add_custom_emoji(st.get("emoji") or "✨", cid)
        b.add(" -> ")
        b.add_code(cid)
        b.add("\n")
        builders.append(b)
    send_lines(chat_id, builders)


def handle(msg):
    chat_id = msg["chat"]["id"]
    builders = []

    found = collect_custom_emoji(msg)
    if found:
        # cari nama pack tiap emoji biar kebawa di balasan
        pack_names = {}
        try:
            res = api(
                "getCustomEmojiStickers",
                {"custom_emoji_ids": [cid for _, cid in found]},
            )
            for st in res.get("result", []):
                if st.get("custom_emoji_id") and st.get("set_name"):
                    pack_names[st["custom_emoji_id"]] = st["set_name"]
        except Exception as e:  # noqa: BLE001
            print("getCustomEmojiStickers error:", e)
        head = Builder()
        head.add("Ketemu %d custom emoji:\n" % len(found))
        builders.append(head)
        # kelompokkan per pack (urutan kemunculan tetap)
        groups = {}
        order = []
        for ph, cid in found:
            name = pack_names.get(cid, "")
            if name not in groups:
                groups[name] = []
                order.append(name)
            groups[name].append((ph, cid))
        n = 0
        for name in order:
            if name:
                h = Builder()
                h.add("Pack: %s\n" % name)
                builders.append(h)
            for ph, cid in groups[name]:
                n += 1
                b = Builder()
                b.add("%d. " % n)
                b.add_custom_emoji(ph, cid)
                b.add(" -> ")
                b.add_code(cid)
                b.add("\n")
                builders.append(b)

    st = msg.get("sticker")
    if st:
        head = Builder()
        head.add("Stiker:\n")
        builders.append(head)
        if st.get("custom_emoji_id"):
            b = Builder()
            b.add_custom_emoji(st.get("emoji") or "✨", st["custom_emoji_id"])
            b.add(" -> ")
            b.add_code(st["custom_emoji_id"])
            b.add("\n")
            builders.append(b)
        for label, val in (("file_id", st.get("file_id", "")),
                           ("file_unique_id", st.get("file_unique_id", ""))):
            b = Builder()
            b.add("%s: " % label)
            b.add_code(val)
            b.add("\n")
            builders.append(b)
        if st.get("emoji"):
            b = Builder()
            b.add("emoji: %s\n" % st["emoji"])
            builders.append(b)
        if st.get("set_name"):
            b = Builder()
            b.add("set_name: ")
            b.add_code(st["set_name"])
            b.add("\n")
            builders.append(b)

    if not builders:
        api(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": "Nggak ada custom emoji / stiker di pesan itu.\n"
                "Kirim atau forward pesan yang ada emoji geraknya.",
            },
        )
        return
    send_lines(chat_id, builders)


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
