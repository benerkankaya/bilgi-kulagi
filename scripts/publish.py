"""Zamanı gelen gönderileri Instagram Graph API ile yayınlar.

Ortam: IG_USER_ID, IG_ACCESS_TOKEN, GITHUB_REPOSITORY (owner/repo), GITHUB_REF_NAME (varsayılan main)
DRY_RUN=1 ise API'ye istek atmaz, sadece ne yapılacağını yazar.
"""
import datetime as dt
import glob
import json
import os
import shutil
import sys
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://graph.facebook.com/v21.0"
DRY = os.environ.get("DRY_RUN") == "1"
MAX_PER_RUN = 2
MAX_LATE_HOURS = 12  # bundan eski gönderiler atlanır (bayat içerik yayınlama)


def img_url(rel):
    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    return f"https://raw.githubusercontent.com/{repo}/{branch}/{rel}"


def call(method, path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    r = requests.request(method, f"{API}/{path}", params=params if method == "GET" else None,
                         data=params if method == "POST" else None, timeout=60)
    data = r.json()
    if r.status_code >= 400 or "error" in data:
        raise RuntimeError(f"Instagram API hatası: {data}")
    return data


def wait_ready(container_id):
    for _ in range(30):
        st = call("GET", container_id, fields="status_code")["status_code"]
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container {container_id} durumu: {st}")
        time.sleep(4)
    raise RuntimeError("Container hazır olmadı (zaman aşımı)")


def publish(item):
    uid = os.environ["IG_USER_ID"]
    urls = [img_url(p) for p in item["images"]]
    if len(urls) == 1:
        c = call("POST", f"{uid}/media", image_url=urls[0], caption=item["caption"])["id"]
    else:
        kids = []
        for u in urls:
            k = call("POST", f"{uid}/media", image_url=u, is_carousel_item="true")["id"]
            wait_ready(k)
            kids.append(k)
        c = call("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(kids),
                 caption=item["caption"])["id"]
    wait_ready(c)
    return call("POST", f"{uid}/media_publish", creation_id=c)["id"]


def main():
    now = dt.datetime.utcnow()
    due = []
    for p in sorted(glob.glob(f"{ROOT}/queue/*.json")):
        item = json.load(open(p, encoding="utf-8"))
        at = dt.datetime.strptime(item["publish_at"], "%Y-%m-%dT%H:%M:%SZ")
        if at <= now:
            due.append((p, item, at))
    done = 0
    for p, item, at in due:
        if done >= MAX_PER_RUN:
            break
        if now - at > dt.timedelta(hours=MAX_LATE_HOURS):
            print("atlandı (çok eski):", item["id"])
            if DRY:
                continue
            os.makedirs(f"{ROOT}/posted", exist_ok=True)
            item["status"] = "skipped_late"
            json.dump(item, open(f"{ROOT}/posted/{item['id']}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            os.remove(p)
            continue
        if DRY:
            print("[DRY] yayınlanırdı:", item["id"], item["topic"], img_url(item["images"][0]))
            done += 1
            continue
        try:
            media_id = publish(item)
        except Exception as e:  # noqa: BLE001
            print("HATA:", item["id"], e, file=sys.stderr)
            sys.exit(1)
        item["status"] = "published"
        item["ig_media_id"] = media_id
        json.dump(item, open(f"{ROOT}/posted/{item['id']}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        os.remove(p)
        print("yayınlandı:", item["id"], media_id)
        done += 1
    if not due:
        print("zamanı gelen gönderi yok")


if __name__ == "__main__":
    main()
