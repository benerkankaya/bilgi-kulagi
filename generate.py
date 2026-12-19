"""Ertesi günün 4 gönderisini Claude ile üretir, slaytları çizer, queue/ içine yazar.

Ortam: ANTHROPIC_API_KEY (zorunlu), CLAUDE_MODEL (opsiyonel), TARGET_DATE=YYYY-MM-DD (opsiyonel)
"""
import datetime as dt
import glob
import json
import os
import re
import sys

import anthropic

sys.path.insert(0, os.path.dirname(__file__))
from render import render_slide  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
TR_OFFSET = 3  # Türkiye UTC+3

SLOTS = [  # (saat TR, sütun, slayt sayısı, rozet)
    (9, "iyi_haber", 1, "İYİ HABER"),
    (13, "gelecek", 6, "HİPOTEZ / KURGU"),
    (18, "biliyor_muydun", 1, "BİLİYOR MUYDUN?"),
    (21, "ya_olsaydi", 1, "YA OLSAYDI?"),
]

SYSTEM = """Sen 'Bilgi Kulağı' Instagram hesabının Türkçe içerik editörüsün.
Hesap: bilime dayalı öngörülü kurgu + olumlu bilim/teknoloji haberleri.
KURALLAR:
- Gerçek ile kurguyu ayır. 'gelecek' sütunu her zaman hipotezdir; 'olacak' değil 'olabilir' de.
- Doğrulanamayan sayı/tarih/kurum uydurma. Emin değilsen genel ve güvenli yaz.
- 'iyi_haber' için canlı haber erişimin yok: yerleşik, doğrulanmış ve güncelliği iddia etmeyen
  olumlu bilimsel gelişmeleri anlat; 'bu hafta/bugün' deme.
- Kısa, akıcı, merak uyandıran Türkçe. Slayt başlığı <= 70 karakter, gövde <= 190 karakter.
- Çıktı SADECE geçerli JSON."""


def recent_titles():
    out = []
    for p in glob.glob(f"{ROOT}/queue/*.json") + glob.glob(f"{ROOT}/posted/*.json"):
        try:
            out.append(json.load(open(p, encoding="utf-8")).get("topic", ""))
        except Exception:
            pass
    return [t for t in out if t][-80:]


def build_prompt(date, avoid):
    spec = "\n".join(
        f"- slot {i}: sütun={p}, slayt_sayısı={n}" for i, (_, p, n, _) in enumerate(SLOTS)
    )
    return f"""{date} günü için 4 gönderi üret.
{spec}

Daha önce işlenen konular (TEKRARLAMA): {avoid}

Sütun yönergeleri:
- iyi_haber: umut veren bilimsel/teknolojik gelişme. 1 slayt (başlık + gövde).
- gelecek: öngörülü kurgu carousel. Slayt akışı: 1 kanca, 2 bugün bilinen gerçek bilim, 3 fikir/mekanizma,
  4 2050 sahnesi, 5 en büyük engel (dürüst), 6 kapanış sorusu. Her slaytta title+body.
- biliyor_muydun: şaşırtıcı, doğrulanabilir bilgi. 1 slayt.
- ya_olsaydi: tartışma açan 'ya ... olsaydı?' sorusu. 1 slayt, body kısa bağlam.

JSON şeması:
{{"posts":[{{"slot":0,"topic":"kısa konu adı","slides":[{{"title":"","body":""}}],
"caption":"Instagram açıklaması, 2-5 cümle + yorum çağrısı","hashtags":["#bilgikulağı","..."]}}]}}
Her post için 5-8 hashtag, #bilgikulağı mutlaka olsun."""


def main():
    date = os.environ.get("TARGET_DATE") or (
        dt.datetime.utcnow() + dt.timedelta(hours=TR_OFFSET, days=1)
    ).strftime("%Y-%m-%d")
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=MODEL,
        max_tokens=6000,
        system=SYSTEM,
        messages=[{"role": "user", "content": build_prompt(date, recent_titles())}],
    )
    text = "".join(b.text for b in msg.content if b.type == "text")
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    posts = json.loads(text)["posts"]
    assert len(posts) == len(SLOTS), "Beklenen 4 gönderi gelmedi"

    for post in posts:
        hour, pillar, n_slides, badge = SLOTS[post["slot"]]
        slides = post["slides"][:n_slides]
        pid = f"{date}-{hour:02d}"
        images = []
        for i, s in enumerate(slides):
            rel = f"images/{date}/{hour:02d}_{i + 1}.png"
            render_slide(f"{ROOT}/{rel}", pillar, s["title"], s.get("body", ""), i, len(slides), badge=badge)
            images.append(rel)
        publish_utc = dt.datetime.strptime(f"{date} {hour:02d}:00", "%Y-%m-%d %H:%M") - dt.timedelta(hours=TR_OFFSET)
        caption = post["caption"].strip() + "\n\n" + " ".join(post.get("hashtags", []))
        if pillar == "gelecek":
            caption = "🔮 Hipotez / kurgu: bugünün bilimine dayalı bir öngörü.\n\n" + caption
        item = {
            "id": pid,
            "topic": post.get("topic", ""),
            "pillar": pillar,
            "publish_at": publish_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "caption": caption,
            "images": images,
        }
        json.dump(item, open(f"{ROOT}/queue/{pid}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("üretildi:", pid, item["topic"])


if __name__ == "__main__":
    main()
