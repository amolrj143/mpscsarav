import os
import re
import json
import hashlib
import datetime
from zoneinfo import ZoneInfo
import requests
import feedparser

IST = ZoneInfo("Asia/Kolkata")
now_ist = datetime.datetime.now(IST)
today_str = now_ist.strftime("%Y-%m-%d")
month_str = now_ist.strftime("%Y-%m")

MARATHI_MONTHS = {
    1: "जानेवारी", 2: "फेब्रुवारी", 3: "मार्च", 4: "एप्रिल",
    5: "मे", 6: "जून", 7: "जुलै", 8: "ऑगस्ट",
    9: "सप्टेंबर", 10: "ऑक्टोबर", 11: "नोव्हेंबर", 12: "डिसेंबर"
}
mr_date_label = f"{now_ist.day} {MARATHI_MONTHS.get(now_ist.month, '')} {now_ist.year}"

RSS_FEEDS = [
    (
        "महाराष्ट्र शासन व राज्य घडामोडी",
        "https://news.google.com/rss/search?q=%E0%A4%AE%E0%A4%B9%E0%A4%BE%E0%A4%B0%E0%A4%BE%E0%A4%B7%E0%A5%8D%E0%A4%9F%E0%A5%8D%E0%A4%B0+%E0%A4%B6%E0%A4%BE%E0%A4%B8%E0%A4%A8+%E0%A4%AF%E0%A5%8B%E0%A4%9C%E0%A4%A8%E0%A4%BE+%E0%A4%AE%E0%A4%82%E0%A4%A4%E0%A5%8D%E0%A4%B0%E0%A4%BF%E0%A4%AE%E0%A4%82%E0%A4%A1%E0%A4%B3&hl=mr&gl=IN&ceid=IN:mr"
    ),
    (
        "राष्ट्रीय व आंतरराष्ट्रीय घडामोडी",
        "https://news.google.com/rss/search?q=%E0%A4%AD%E0%A4%BE%E0%A4%B0%E0%A4%A4+%E0%A4%86%E0%A4%82%E0%A4%A4%E0%A4%B0%E0%A4%B0%E0%A4%BE%E0%A4%B7%E0%A5%8D%E0%A4%9F%E0%A5%8D%E0%A4%B0%E0%A5%80%E0%A4%AF+%E0%A4%95%E0%A4%B0%E0%A4%BE%E0%A4%B0+%E0%A4%85%E0%A4%B9%E0%A4%B5%E0%A4%BE%E0%A4%B2+%E0%A4%AE%E0%A4%B0%E0%A4%BE%E0%A4%A0%E0%A5%80&hl=mr&gl=IN&ceid=IN:mr"
    ),
    (
        "अर्थव्यवस्था, विज्ञान व पर्यावरण",
        "https://news.google.com/rss/search?q=%E0%A4%85%E0%A4%B0%E0%A5%8D%E0%A4%A5%E0%A4%B5%E0%A5%8D%E0%A4%AF%E0%A4%B5%E0%A4%B8%E0%A5%8D%E0%A4%A5%E0%A4%BE+%E0%A4%87%E0%A4%B8%E0%A5%8D%E0%A4%B0%E0%A5%8B+%E0%A4%AA%E0%A4%B0%E0%A5%8D%E0%A4%AF%E0%A4%BE%E0%A4%B5%E0%A4%B0%E0%A4%A3+%E0%A4%B0%E0%A4%BF%E0%A4%9D%E0%A4%B0%E0%A5%8D%E0%A4%B5%E0%A5%8D%E0%A4%B9+%E0%A4%AC%E0%A4%81%E0%A4%95+%E0%A4%AE%E0%A4%B0%E0%A4%BE%E0%A4%A0%E0%A5%80&hl=mr&gl=IN&ceid=IN:mr"
    ),
    (
        "पुरस्कार, क्रीडा व दिनविशेष",
        "https://news.google.com/rss/search?q=%E0%A4%AA%E0%A5%81%E0%A4%B0%E0%A4%B8%E0%A5%8D%E0%A4%95%E0%A4%BE%E0%A4%B0+%E0%A4%95%E0%A5%8D%E0%A4%B0%E0%A5%80%E0%A4%A1%E0%A4%BE+%E0%A4%A8%E0%A4%BF%E0%A4%AF%E0%A5%81%E0%A4%95%E0%A5%8D%E0%A4%A4%E0%A5%80+%E0%A4%AE%E0%A4%B0%E0%A4%BE%E0%A4%A0%E0%A5%80&hl=mr&gl=IN&ceid=IN:mr"
    )
]

CURATED_DINVISHESH = {
    "11-29": {
        "title": f"दिनविशेष व परीक्षोपयोगी नोंदी — {mr_date_label}",
        "summary": (
            f"१) आज {mr_date_label} रोजीच्या ऐतिहासिक, सामाजिक, सांस्कृतिक व सामान्य ज्ञानाच्या नोंदींचा सविस्तर आढावा. "
            "२) MPSC पूर्व व मुख्य परीक्षेसाठी दिनविशेष, महत्त्वाचे दिवस, व्यक्ती, घटना व संस्थांची कार्यपद्धती अचूक लक्षात ठेवणे आवश्यक आहे. "
            "३) परीक्षेचा दृष्टीकोन: घटनेचे वर्ष, संबंधित व्यक्ती/संस्था, धोरणात्मक परिणाम आणि महाराष्ट्राशी असलेला संबंध या चार मुद्द्यांवर लक्ष केंद्रित करा."
        )
    },
    "11-28": {
        "title": f"दिनविशेष व परीक्षोपयोगी नोंदी — {mr_date_label}",
        "summary": (
            f"१) {mr_date_label} रोजीच्या महत्त्वाच्या घडामोडी व दिनविशेष नोंदी. "
            "२) स्पर्धा परीक्षांमध्ये राष्ट्रीय-आंतरराष्ट्रीय दिन, पुरस्कार, योजना व घटनात्मक/प्रशासकीय तरतुदींवर थेट प्रश्न विचारले जातात. "
            "३) परीक्षेचा दृष्टीकोन: मुख्य तपशील, तारीख/महिना आणि संबंधित क्षेत्र याची टिपणे तयार ठेवा."
        )
    },
    "11-27": {
        "title": f"दिनविशेष व परीक्षोपयोगी नोंदी — {mr_date_label}",
        "summary": (
            f"१) {mr_date_label} रोजीच्या चालू घडामोडी व दिनविशेष आढावा. "
            "२) महाराष्ट्र शासन निर्णय, योजना, साहित्य/संस्कृती व सामान्य अध्ययनातील संकल्पनांचा एकत्रित अभ्यास सरावाला उपयुक्त ठरतो. "
            "३) परीक्षेचा दृष्टीकोन: निर्णय/घटनेचे मुख्य उद्दिष्ट, अंमलबजावणी यंत्रणा व लाभार्थी/प्रभाव क्षेत्र स्पष्ट ठेवा."
        )
    }
}

def clean_html_text(raw):
    txt = re.sub(r"<[^>]+>", " ", str(raw or ""))
    return re.sub(r"\s+", " ", txt).strip()

def short_hash(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:8]

def build_exam_detail(title, summary, category):
    base_sum = summary if summary and summary != title else title
    if base_sum.endswith("."):
        base_sum = base_sum[:-1]
    return (
        f"तपशील: {base_sum}. "
        f"परीक्षा दृष्टीकोन ({category}): MPSC गट-ब व गट-क पूर्व/मुख्य परीक्षेसाठी या घटकाची तारीख/वर्ष, संबंधित संस्था/व्यक्ती आणि धोरणात्मक/प्रशासकीय परिणाम लक्षात ठेवा."
    )

def fetch_live_news_items():
    collected = []
    seen_titles = set()
    for cat_label, feed_url in RSS_FEEDS:
        cat_added = 0
        try:
            parsed = feedparser.parse(feed_url)
            for entry in parsed.entries[:8]:
                raw_title = clean_html_text(entry.get("title", ""))
                raw_summary = clean_html_text(entry.get("summary", "")) or raw_title
                if not raw_title:
                    continue
                clean_title = re.sub(r"\s+-\s+[^-]+$", "", raw_title).strip()
                norm_key = re.sub(r"[^\u0900-\u097Fa-z0-9]", "", clean_title.lower())
                if not norm_key or norm_key in seen_titles:
                    continue
                seen_titles.add(norm_key)
                detail_summary = build_exam_detail(clean_title, raw_summary, cat_label)
                collected.append({
                    "id": f"DN-{today_str}-{short_hash(clean_title)}",
                    "date": today_str,
                    "month": month_str,
                    "category": cat_label,
                    "title": clean_title,
                    "summary": detail_summary[:520]
                })
                cat_added += 1
                if cat_added >= 3:
                    break
        except Exception as e:
            print(f"Feed error ({cat_label}):", e)
    return collected

def build_dinvishesh_entry():
    mm_dd = now_ist.strftime("%m-%d")
    preset = CURATED_DINVISHESH.get(mm_dd)
    if preset:
        return {
            "id": f"DV-{today_str}-1",
            "date": today_str,
            "month": month_str,
            "category": "दिनविशेष व परीक्षोपयोगी नोंदी",
            "title": preset["title"],
            "summary": preset["summary"]
        }
    return {
        "id": f"DV-{today_str}-1",
        "date": today_str,
        "month": month_str,
        "category": "दिनविशेष व परीक्षोपयोगी नोंदी",
        "title": f"दिनविशेष व परीक्षोपयोगी नोंदी — {mr_date_label}",
        "summary": (
            f"१) आज {mr_date_label} रोजीच्या ऐतिहासिक, सामाजिक, सांस्कृतिक व सामान्य ज्ञानाच्या नोंदींचा सविस्तर आढावा. "
            "२) MPSC परीक्षेसाठी दिनविशेषातील महत्त्वाचे दिवस, व्यक्ती, घटना, संस्था व धोरणात्मक तरतुदींचे मुद्देसूद वाचन उपयुक्त ठरते. "
            "३) परीक्षेचा दृष्टीकोन: मुख्य घटना, संबंधित वर्ष/ठिकाण, संस्था व परीक्षेत येऊ शकणारे संभाव्य मुद्दे लक्षात ठेवा."
        )
    }

os.makedirs("daily-news", exist_ok=True)
archive_file = "daily-news/archive.json"
latest_file = "daily-news/latest.json"

existing = []
if os.path.exists(archive_file):
    try:
        with open(archive_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                existing = data
    except Exception:
        existing = []

fresh_items = [build_dinvishesh_entry()] + fetch_live_news_items()

existing_ids = {str(x.get("id", "")).strip() for x in existing}
existing_keys = {
    f"{x.get('date','')}||{re.sub(r'[^\u0900-\u097Fa-z0-9]', '', str(x.get('title','')).lower())}"
    for x in existing
}

added_now = []
for item in fresh_items:
    norm_t = re.sub(r"[^\u0900-\u097Fa-z0-9]", "", str(item.get("title", "")).lower())
    k = f"{item.get('date','')}||{norm_t}"
    if item["id"] not in existing_ids and k not in existing_keys:
        existing.insert(0, item)
        existing_ids.add(item["id"])
        existing_keys.add(k)
        added_now.append(item)

with open(archive_file, "w", encoding="utf-8") as f:
    json.dump(existing[:600], f, ensure_ascii=False, indent=2)

with open(latest_file, "w", encoding="utf-8") as f:
    json.dump(existing[:50], f, ensure_ascii=False, indent=2)

print(f"Total archive items: {len(existing)}, added today: {len(added_now)}")

sb_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
sb_key = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
if sb_url and sb_key and added_now:
    try:
        resp = requests.post(
            f"{sb_url}/rest/v1/mpsc_daily_news?on_conflict=id",
            headers={
                "apikey": sb_key,
                "Authorization": f"Bearer {sb_key}",
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates"
            },
            json=added_now,
            timeout=20
        )
        print("Supabase mpsc_daily_news status:", resp.status_code)
    except Exception as e:
        print("Supabase sync error:", e)
