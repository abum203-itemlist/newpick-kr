import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(ROOT, "data", "products.json")
LEDGER_URL = os.environ.get(
    "LEDGER_URL",
    "https://script.google.com/macros/s/AKfycbye1vDqQ9sjDAlgNMGHJ3v6ZpMSoQCkWAqW9iISmCI_smRrZOCfjJW41pVH7VUYv4Kt/exec",
)
LEDGER_PIN = os.environ.get("LEDGER_PIN", "1234")
AUTO_APPROVE = os.environ.get("NEWPICK_AUTO_APPROVE", "false").lower() == "true"
KST = timezone(timedelta(hours=9))


def make_slug(brand, model, fallback_id):
    raw = f"{brand} {model}".lower()
    ascii_part = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    if len(ascii_part) >= 5:
        return ascii_part[:60]
    return fallback_id.lower()


VALID_CATS = {"it", "living", "food", "global"}
CAT_ALIAS = {
    "beauty": "living", "뷰티": "living", "화장품": "living", "미용": "living",
    "스킨케어": "living", "헤어": "living", "헤어케어": "living", "리빙": "living",
    "생활": "living", "패션": "living", "잡화": "living",
    "식품": "food", "음식": "food", "음료": "food", "간식": "food", "푸드": "food",
    "가전": "it", "디지털": "it", "it/가전": "it", "it·가전": "it",
}


def normalize_category(raw_cat):
    cat = str(raw_cat or "it").strip().lower()
    cat = CAT_ALIAS.get(cat, cat)
    return cat if cat in VALID_CATS else "it"


def format_krw(raw_val):
    s = str(raw_val or "").strip()
    if not s:
        return ""
    ds = re.sub(r"[^\d]", "", s)
    if s.replace(",", "").replace(" ", "").replace("원", "").isdigit() and ds:
        return f"{int(ds):,}원"
    return s


def norm_key(s):
    t = str(s or "").lower()
    t = re.sub(r"\d+(?:\.\d+)?\s*(?:kg|g|ml|l|개입|입|매|포|팩|ea|p|box|박스|세대)", "", t)
    return re.sub(r"[\s,.\-_/()\[\]]+", "", t)


MONTH_MAP = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04",
    "may": "05", "jun": "06", "jul": "07", "aug": "08",
    "sep": "09", "oct": "10", "nov": "11", "dec": "12",
}


def format_mmdd(raw_date):
    """Parse ISO or JS Date strings into 'MM.DD' without substring slicing bugs."""
    s = str(raw_date or "").strip()
    m = re.match(r"^\d{4}[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return f"{int(m.group(1)):02d}.{int(m.group(2)):02d}"
    m = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})\b", s, re.I)
    if m:
        return f"{MONTH_MAP[m.group(1).lower()]}.{int(m.group(2)):02d}"
    m = re.match(r"^(\d{1,2})\.(\d{1,2})$", s)
    if m:
        return f"{int(m.group(1)):02d}.{int(m.group(2)):02d}"
    return datetime.now(KST).strftime("%m.%d")


def fetch_queue():
    url = f"{LEDGER_URL}?action=newpick_queue"
    req = urllib.request.Request(url, headers={"User-Agent": "NewPickSync/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    if not res.get("ok"):
        return []
    return res.get("items") or []


def mark_published(qid):
    qs = urllib.parse.urlencode({
        "action": "mark_newpick",
        "id": qid,
        "status": "발행완료",
        "pin": LEDGER_PIN,
    })
    req = urllib.request.Request(f"{LEDGER_URL}?{qs}", headers={"User-Agent": "NewPickSync/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run():
    try:
        queue = fetch_queue()
    except Exception as e:
        print(f"[WARN] Could not fetch NewPickQueue: {e}")
        return

    allowed = {"발행승인", "수정반영", "승인대기"} if AUTO_APPROVE else {"발행승인", "수정반영"}
    pending = [x for x in queue if x.get("status") in allowed]
    if not pending:
        print(f"QUEUE: 0 items ready to publish ({len(queue)} total in queue).")
        sync_affiliate_links()
        return

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    products = data.get("products", [])
    existing_models = {norm_key(p.get("modelName")) for p in products}
    existing_slugs = {p.get("slug") for p in products}
    max_num = 0
    for p in products:
        m = re.match(r"NP-(\d+)", str(p.get("id", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))

    today = datetime.now(KST).strftime("%Y-%m-%d")
    max_per_day = int(os.environ.get("NEWPICK_MAX_PER_DAY", "5"))
    today_count = sum(1 for p in products if p.get("releaseDate") == today)
    has_updates = any(x.get("status") == "수정반영" for x in pending)
    if today_count >= max_per_day and not has_updates:
        print(f"QUEUE: reached daily limit ({today_count}/{max_per_day}) for {today}; keeping remaining drafts in backlog.")
        sync_affiliate_links()
        return

    added = 0
    valid_cats = {"it", "living", "food", "global"}

    for item in reversed(pending):
        if item.get("status") != "수정반영" and today_count + added >= max_per_day:
            continue
        try:
            draft = json.loads(item.get("draftJson") or "{}")
        except Exception:
            draft = {}
        model = (draft.get("modelName") or item.get("modelName") or "").strip()
        target = None
        if item.get("status") == "수정반영":
            pid_hint = str(draft.get("productId") or item.get("productId") or "").strip().upper()
            if pid_hint:
                target = next((p for p in products if str(p.get("id") or "").upper() == pid_hint), None)
            if not target and model:
                target = next((p for p in products if norm_key(p.get("modelName")) == norm_key(model)), None)
            if not target and (draft.get("title") or item.get("title")):
                tk = norm_key(draft.get("title") or item.get("title"))
                target = next((p for p in products if norm_key(p.get("title")) == tk), None)
            if target:
                for k in ("title", "imageUrl", "verdict", "cautionHook", "recommendedFor", "notRecommendedFor", "badge", "badgeType", "specs", "buyerPros", "buyerCons", "checkpoints", "alternatives", "faqs", "tags", "coupangKeyword"):
                    if draft.get(k):
                        target[k] = draft[k]
                if draft.get("msrp"):
                    target["msrp"] = format_krw(draft["msrp"])
                if draft.get("coupangPrice"):
                    target["coupangPrice"] = format_krw(draft["coupangPrice"])
                raw_upd_cat = draft.get("category") or item.get("category")
                if raw_upd_cat:
                    target["category"] = normalize_category(raw_upd_cat)
                if draft.get("verdict"):
                    target["mediaSummary"] = draft["verdict"]
                if draft.get("imageUrl"):
                    target["imageLocked"] = True
                # Secretary-controlled switches (Muse owns the full product lifecycle)
                if "hidden" in draft:
                    target["hidden"] = bool(draft["hidden"])
                if "coupangDisabled" in draft:
                    target["coupangDisabled"] = bool(draft["coupangDisabled"])
                    if target["coupangDisabled"]:
                        target.setdefault("links", {})["coupang"] = ""
                        target["coupangPrice"] = ""
                if draft.get("officialUrl"):
                    target.setdefault("links", {})["official"] = draft["officialUrl"]
                target["updatedAt"] = today
                added += 1
                mark_published(item.get("id"))
                print(f"[UPDATE] {item.get('id')} -> {target.get('id')} ({target.get('title')}) cat={target.get('category')} msrp={target.get('msrp')}")
                continue
        title = (draft.get("title") or item.get("title") or "").strip()
        brand = (draft.get("brand") or item.get("brand") or "").strip()
        verdict = (draft.get("verdict") or "").strip()
        pros = draft.get("buyerPros") or []
        cons = draft.get("buyerCons") or []
        if not model or not title or len(verdict) < 15 or len(pros) < 2 or len(cons) < 2:
            print(f"[SKIP-INCOMPLETE] {item.get('id')}: missing verdict/pros/cons")
            continue
        raw_msrp = format_krw(draft.get("msrp") or item.get("msrp") or "")
        if norm_key(model) in existing_models:
            print(f"[DUP] {item.get('id')} ({model}): already in products.json")
            try:
                mark_published(item["id"])
            except Exception:
                pass
            continue

        max_num += 1
        pid = f"NP-{max_num:03d}"
        slug = make_slug(brand, model, pid)
        if slug in existing_slugs:
            slug = f"{slug}-{pid.lower()}"

        cat = normalize_category(draft.get("category") or item.get("category") or "it")
        kw = (draft.get("coupangKeyword") or f"{brand} {model}").strip()
        naver_q = urllib.parse.quote_plus(kw)

        new_prod = {
            "id": pid,
            "slug": slug,
            "category": cat,
            "brand": brand or "뉴픽 선정",
            "modelName": model,
            "title": title,
            "coupangKeyword": kw,
            "releaseDate": today,
            "updatedAt": today,
            "msrp": raw_msrp,
            "coupangPrice": "",
            "isRocket": False,
            "imageUrl": str(draft.get("imageUrl") or "").strip(),
            "verdict": draft.get("verdict") or "",
            "badge": draft.get("badge") or "검증 완료",
            "badgeType": draft.get("badgeType") or "pick",
            "cautionHook": draft.get("cautionHook") or "",
            "tags": draft.get("tags") or [],
            "scores": draft.get("scores") or {"가성비": 4.4, "성능·품질": 4.3, "실용성": 4.5},
            "specs": draft.get("specs") or [],
            "mediaSummary": draft.get("mediaSummary") or "",
            "buyerPros": draft.get("buyerPros") or [],
            "buyerCons": draft.get("buyerCons") or [],
            "checkpoints": draft.get("checkpoints") or [],
            "alternatives": draft.get("alternatives") or [],
            "recommendedFor": draft.get("recommendedFor") or "",
            "notRecommendedFor": draft.get("notRecommendedFor") or "",
            "faqs": draft.get("faqs") or [],
            "links": {
                "coupang": str(draft.get("coupangUrl") or "").strip(),
                "naver": str(draft.get("naverUrl") or "").strip(),
                "official": str(draft.get("officialUrl") or "").strip(),
            },
            "sources": draft.get("sources") or [
                {"name": "쿠팡 파트너스 공식 상품 정보", "url": "https://www.coupang.com"},
                {"name": f"네이버 쇼핑 {kw} 비교 검색", "url": f"https://search.shopping.naver.com/search/all?query={naver_q}"},
            ],
        }
        products.insert(0, new_prod)
        existing_models.add(norm_key(model))
        existing_slugs.add(slug)
        added += 1
        print(f"[ADD] {item['id']} -> {pid} ({brand} {model})")
        try:
            mark_published(item["id"])
        except Exception as e:
            print(f"[WARN] Could not mark {item['id']} published: {e}")

    if added > 0:
        data["products"] = products
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"QUEUE SYNC DONE: {added} new products merged.")

    # Sync Pickle's multi-affiliate links (toss / linkprice / adpick / naver)
    sync_affiliate_links()


def sync_affiliate_links():
    try:
        url = f"{LEDGER_URL}?action=affiliate_links"
        req = urllib.request.Request(url, headers={"User-Agent": "NewPickSync/1.0"})
        res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
        if not res.get("ok"):
            return
        items = res.get("items") or []
    except Exception as e:
        print(f"[WARN] Could not fetch affiliate_links: {e}")
        return
    if not items:
        return

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    by_id = {p["id"]: p for p in data.get("products", [])}
    changed = 0
    for row in items:
        pid = str(row.get("productId") or "").strip().upper()
        plat = str(row.get("platform") or "").strip().lower()
        link = str(row.get("url") or "").strip()
        label = str(row.get("label") or "").strip()
        if pid not in by_id:
            continue
        if link.upper() == "REMOVE" and plat in ("coupang", "toss", "linkprice", "adpick", "naver", "official"):
            links = by_id[pid].setdefault("links", {})
            if links.get(plat) or links.get(f"{plat}Label") or links.get(f"{plat}Price"):
                links[plat] = ""
                for extra in (f"{plat}Label", f"{plat}Price", f"{plat}PriceDate"):
                    if extra in links:
                        links[extra] = ""
                if plat == "coupang":
                    by_id[pid]["coupangPrice"] = ""
                    by_id[pid]["coupangLocked"] = False
                changed += 1
                print(f"[AFF-REMOVE] {pid}.{plat} cleared")
            continue
        if not link.startswith("http"):
            continue
        # 2nd-tier official affiliate image fallback (e.g. Toss/LinkPrice thumbnail supplied in sheet)
        if plat == "image":
            if by_id[pid].get("imageUrl") != link:
                by_id[pid]["imageUrl"] = link
                by_id[pid]["imageLocked"] = True
                changed += 1
                print(f"[AFF-IMG] {pid} fallback image locked")
            continue
        if plat not in ("coupang", "toss", "linkprice", "adpick", "naver", "official"):
            continue
        links = by_id[pid].setdefault("links", {})
        if plat == "coupang":
            by_id[pid]["coupangLocked"] = True
        if links.get(plat) != link:
            links[plat] = link
            if label and plat in ("linkprice", "adpick"):
                links[f"{plat}Label"] = label
            changed += 1
            print(f"[AFF-LINK] {pid}.{plat} updated")
        row_price = str(row.get("price") or "").strip()
        if row_price and plat in ("naver", "toss", "linkprice", "adpick") and links.get(f"{plat}Price") != row_price:
            links[f"{plat}Price"] = row_price
            links[f"{plat}PriceDate"] = format_mmdd(row.get("createdAt"))
            changed += 1
            print(f"[AFF-PRICE] {pid}.{plat}Price = {row_price} ({links[f'{plat}PriceDate']})")
        # Also accept optional imageUrl field attached to any affiliate link row when product has no photo yet
        row_img = str(row.get("imageUrl") or "").strip()
        if row_img.startswith("http") and not by_id[pid].get("imageUrl"):
            by_id[pid]["imageUrl"] = row_img
            by_id[pid]["imageLocked"] = True
            changed += 1
            print(f"[AFF-IMG] {pid} fallback image attached from {plat}")
    if changed > 0:
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"AFFILIATE LINKS SYNC DONE: {changed} updated ({len(items)} total in sheet).")


if __name__ == "__main__":
    run()
