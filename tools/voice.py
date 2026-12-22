#!/usr/bin/env python3
"""Озвучка утверждённого текста через VoiceGen по шаблону (голос) из сервиса.

    voice.py <text.txt> <out_base> [--template "ПЛАНЕТА"]

Пишет <out_base>.mp3 и <out_base>.srt. Ключ и адрес — из окружения
VOICEGEN_API_KEY / VOICEGEN_API_URL (в облаке — Secrets репозитория).
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request


def req(method, path, body=None, raw=False, timeout=180):
    base = os.environ["VOICEGEN_API_URL"].rstrip("/")
    url = path if path.startswith("http") else base + path
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("X-API-Key", os.environ["VOICEGEN_API_KEY"])
    if data:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            blob = resp.read()
    except urllib.error.HTTPError as e:
        sys.exit("сервис ответил %s на %s %s: %s" % (e.code, method, path, e.read()[:300].decode("utf-8", "replace")))
    return blob if raw else json.loads(blob.decode("utf-8"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    template = "ПЛАНЕТА"
    if "--template" in sys.argv:
        template = sys.argv[sys.argv.index("--template") + 1]
    src, out = args[0], args[1]
    text = open(src, encoding="utf-8").read().strip()
    if re.search(r"\d", text):
        sys.exit("в тексте есть цифры — сервис склоняет их неверно, пишите прописью")
    for k in ("VOICEGEN_API_KEY", "VOICEGEN_API_URL"):
        if not os.environ.get(k):
            sys.exit("нет переменной %s" % k)

    tpls = {t["name"]: t["id"] for t in req("GET", "/api/v1/client/templates")}
    if template not in tpls:
        sys.exit("шаблона «%s» нет. Есть: %s" % (template, ", ".join(sorted(tpls))))

    ans = req("POST", "/api/v1/client/tasks", {
        "text": text,
        "template_id": tpls[template],
        "include_timestamps": True,
        "timestamps_granularity": "phrase",
        "auto_start": True,
    })
    task = ans.get("task") or {}
    task_id = task.get("task_id") or task.get("id")
    if not task_id:
        sys.exit("сервис не вернул номер задачи: %s" % str(ans)[:300])

    deadline = time.time() + 1800
    last = ""
    while time.time() < deadline:
        st = req("GET", "/api/v1/client/tasks/%s/state" % task_id)
        status = (st.get("status") or "").lower()
        if status != last:
            print(status, st.get("status_message") or "", flush=True)
            last = status
        if status in ("completed", "done", "finished", "success"):
            break
        if status in ("failed", "error", "cancelled", "canceled"):
            sys.exit("озвучка не удалась: %s" % (st.get("error_message") or status))
        time.sleep(5)
    else:
        sys.exit("сервис не отдал результат за полчаса")

    audio = req("GET", st.get("result_download_url") or "/api/v1/client/tasks/%s/download" % task_id, raw=True)
    subs = req("GET", st.get("timestamps_url") or "/downloads/tasks/%s/timestamps" % task_id, raw=True)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out + ".mp3", "wb").write(audio)
    open(out + ".srt", "wb").write(subs)
    print("ok", out + ".mp3", len(audio), "bytes;", out + ".srt", len(subs), "bytes")


if __name__ == "__main__":
    main()
