#!/usr/bin/env python3
"""Bot simpel ambil custom_emoji_id + info stiker (Telegram).

Cara pakai:
    BOT_TOKEN=<token bot dari @BotFather> python3 emoji_id_bot.py

Terus buka bot-nya di Telegram, kirim atau forward pesan yang ada
emoji geraknya (custom emoji). Bot balas ID emoji-nya.

- Nggak butuh library tambahan (cuma Python 3 standar).
- Token JANGAN ditulis di file ini — isi lewat environment variable.
"""

import html
import json
import os
import sys
import time
import urllib.error
import urllib.request

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not TOKEN:
    print("BOT_TOKEN belum diisi.")
    print("Jalankan: BOT_TOKEN=<token bot lo> python3 emoji_id_bot.py")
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
                        "(custom emoji) ke bot ini, nanti gue balas ID-nya.",
                    },
                )
                continue
            try:
                handle(msg)
            except Exception as e:  # noqa: BLE001
                print("handle error:", e)


if __name__ == "__main__":
    main()
