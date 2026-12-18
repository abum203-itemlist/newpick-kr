import hashlib
import hmac
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(ROOT, "data", "products.json")
KEYS_PATH = r"D:\auto(s)\api_keys.json"
KST = timezone(timedelta(hours=9))
MAX_PER_RUN = int(os.environ.get("COUPANG_MAX_PER_RUN", "20"))
MIN_RECHECK_HOURS = float(os.environ.get("COUPANG_MIN_RECHECK_HOURS", "2.0"))


def load_keys():
    ak = os.environ.get("COUPANG_ACCESS_KEY", "").strip()
    sk = os.environ.get("COUPANG_SECRET_KEY", "").strip()
    if ak and sk:
        return ak, sk
    with open(KEYS_PATH, "r", encoding="utf-8") as f:
        k = json.load(f)
    return k["coupang_access_key"].strip(), k["coupang_secret_key"].strip()


def parse_price(val):
    if val is None:
        return None
    nums = re.sub(r"[^\d]", "", str(val))
    return int(nums) if nums else None


def now_kst_str():
    return datetime.now(KST).strftime("%Y-%m-%d %H:%M")


def sign_hmac(method, path, query, access_key, secret_key):
    dt = time.strftime("%y%m%dT%H%M%SZ", time.gmtime())
    msg = dt + method + path + query
    sig = hmac.new(secret_key.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"CEA algorithm=HmacSHA256,access-key={access_key},signed-date={dt},signature={sig}"


KNOCKOFF_WORDS = (
    "호환", "교체용", "리필", "전용케이스", "케이스단품", "보호필름",
    "액정수리", "자가수리", "부품", "숙박", "리조트", "콘도", "호텔", "이용권", "티켓", "렌탈"
)


def extract_brand_tokens(brand_str):
    if not brand_str:
        return []
    # e.g. "신일전자 (SHINIL)" -> ["신일전자", "신일", "shinil"]
    parts = re.findall(r"[가-힣A-Za-z0-9]{2,}", str(brand_str).lower())
    stop = {"주식회사", "공식", "선정", "뉴픽"}
    out = []
    for t in parts:
        if t in stop:
            continue
        out.append(t)
        for suf in ("전자", "리빙", "코리아", "산업"):
            if t.endswith(suf) and len(t) - len(suf) >= 2:
                out.append(t[: -len(suf)])
    return out


def matches_brand(prod_name, tokens):
    if not tokens:
        return True
    low = re.sub(r"\s+", "", str(prod_name or "").lower())
    return any(re.sub(r"\s+", "", t) in low for t in tokens)


def extract_keyword_rules(keyword, brand_tokens, title=""):
    """Return (category_nouns, modifier_tokens) from search keyword + title."""
    if not keyword and not title:
        return [], []
    brand_set = {re.sub(r"\s+", "", b) for b in brand_tokens}
    ko_words = [
        w for w in re.findall(r"[가-힣]{2,}", str(keyword or ""))
        if w.lower() not in brand_set and not any(w.lower() in b or b in w.lower() for b in brand_set if len(b) >= 2)
    ]
    category_nouns = []
    if ko_words:
        last_ko = ko_words[-1]
        category_nouns.append(last_ko)
        # Handle compound nouns like 고속충전기->충전기, 큐브히터->히터, 진공청소기->청소기
        for suf in ("충전기", "청소기", "정수기", "가습기", "제습기", "선풍기", "손난로", "모니터", "히터", "드링크", "배터리", "마우스", "키보드", "이어폰", "헤드폰", "냉장고", "텀블러", "온풍기"):
            if last_ko.endswith(suf) and suf not in category_nouns:
                category_nouns.append(suf)

    combined = f"{keyword or ''} {title or ''}".lower()
    raw_tokens = re.findall(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*|[가-힣]{2,}", combined)
    generic = {"신제품", "가성비", "초고속", "대용량", "휴대용", "충전식", "가정용", "원룸", "추천", "무선", "미니", "소형", "검증", "리뷰"}
    modifiers = []
    for tok in raw_tokens:
        if len(tok) < 2 or tok in generic or tok in brand_set or tok in category_nouns:
            continue
        if any(tok in b or b in tok for b in brand_set if len(b) >= 2):
            continue
        if tok not in modifiers:
            modifiers.append(tok)
    return category_nouns, modifiers


def is_knockoff_or_unrelated(prod_name, keyword):
    low_name = re.sub(r"\s+", "", str(prod_name or "").lower())
    low_kw = re.sub(r"\s+", "", str(keyword or "").lower())
    for bad in KNOCKOFF_WORDS:
        if bad in low_name and bad not in low_kw:
            return True
    return False


def pick_best_item(items, msrp_int, brand_str="", keyword="", title=""):
    if not items:
        return None
    tokens = extract_brand_tokens(brand_str)
    cat_nouns, mod_tokens = extract_keyword_rules(keyword, tokens, title=title)

    filtered = []
    for x in items:
        pname = x.get("productName") or ""
        if tokens and not matches_brand(pname, tokens):
            continue
        if is_knockoff_or_unrelated(pname, keyword):
            continue
        low_p = re.sub(r"\s+", "", pname.lower())
        # Must match the product category noun (e.g. 손난로, 가습기, 청소기, 정수기)
        if cat_nouns and not any(n in low_p for n in cat_nouns):
            continue
        mod_hits = sum(1 for m in mod_tokens if re.sub(r"\s+", "", m) in low_p)
        filtered.append((mod_hits, x))

    if not filtered:
        return None

    # Require at least 1 model/line modifier match when modifiers exist (prevents same-brand wrong-model swap)
    # Exception: if keyword is an exact alphanumeric model code and Coupang returned only 1 branded item in total, trust Coupang's catalog match
    with_mod = [(h, x) for (h, x) in filtered if h >= 1]
    if mod_tokens and not with_mod and len(filtered) > 1:
        return None
    pool = with_mod if with_mod else filtered

    if not msrp_int:
        pool.sort(key=lambda pair: (-pair[0], 0 if pair[1].get("isRocket") else 1))
        return pool[0][1]

    # Guard against bundle/station/accessory mismatches: [0.45x ~ 1.25x] of MSRP
    low, high = int(msrp_int * 0.45), int(msrp_int * 1.25)
    in_band = [(h, x) for (h, x) in pool if x.get("productPrice") and low <= int(x["productPrice"]) <= high]
    if not in_band:
        # Relaxed fallback [0.35x ~ 1.45x]
        low2, high2 = int(msrp_int * 0.35), int(msrp_int * 1.45)
        in_band = [(h, x) for (h, x) in pool if x.get("productPrice") and low2 <= int(x["productPrice"]) <= high2]
    if not in_band:
        return None

    # Prefer highest model/keyword match count FIRST, then Rocket delivery, then closest to MSRP
    def score(pair):
        mod_hits, x = pair
        p = int(x["productPrice"])
        is_rocket = 0 if x.get("isRocket") else 1
        is_over = 0 if p <= msrp_int else 1
        diff_ratio = abs(msrp_int - p) / msrp_int
        return (-mod_hits, is_rocket, is_over, diff_ratio)

    in_band.sort(key=score)
    return in_band[0][1]


def search_coupang(keyword, access_key, secret_key, msrp_int=None, brand_str="", title="", limit=10):
    path = "/v2/providers/affiliate_open_api/apis/openapi/v1/products/search"
    query = urllib.parse.urlencode({"keyword": keyword, "limit": limit})
    req = urllib.request.Request(
        f"https://api-gateway.coupang.com{path}?{query}",
        headers={
            "Authorization": sign_hmac("GET", path, query, access_key, secret_key),
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        }
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    if str(res.get("rCode")) != "0":
        return None
    items = (res.get("data") or {}).get("productData") or []
    return pick_best_item(items, msrp_int, brand_str=brand_str, keyword=keyword, title=title)


def short_keyword_fallback(kw, brand_str):
    words = [w for w in str(kw or "").split() if w]
    if len(words) <= 3:
        return []
    b = (extract_brand_tokens(brand_str) or [words[0]])[0]
    ko = re.findall(r"[가-힣]{2,}", kw)
    cat = ko[-1] if ko else ""
    mid = [w for w in words[1:] if w != cat and w.lower() != b.lower()]
    cands = []
    if mid and cat:
        cands.append(f"{b} {mid[0]} {cat}")
    if cat:
        cands.append(f"{b} {cat}")
    return [c for c in cands if c != kw]


def sync_all():
    ak, sk = load_keys()
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    products = data.get("products", [])
    # Oldest-first rotation, skipping products checked within MIN_RECHECK_HOURS so scaling to 100s never hits rate limits
    now_dt = datetime.now(KST)
    due = []
    for p in products:
        chk = str(p.get("priceCheckedAt") or "").strip()
        if not chk or not p.get("coupangPrice"):
            due.append(p)
            continue
        try:
            chk_dt = datetime.strptime(chk[:16], "%Y-%m-%d %H:%M").replace(tzinfo=KST)
            if (now_dt - chk_dt).total_seconds() >= MIN_RECHECK_HOURS * 3600:
                due.append(p)
        except Exception:
            due.append(p)
    ordered = sorted(due, key=lambda p: p.get("priceCheckedAt") or "")
    batch = ordered[:MAX_PER_RUN]

    updated = 0
    sync_ts = now_kst_str()
    for p in batch:
        is_locked = bool(p.get("coupangLocked"))
        if is_locked and str(p.get("imageUrl") or "").strip().startswith("http"):
            print(f"[COUPANG-LOCKED] {p['id']} keeping manual Coupang affiliate link")
            continue
        if p.get("coupangDisabled"):
            # Owner switched off auto Coupang matching for this product (wrong/bundle match etc.)
            p.setdefault("links", {})["coupang"] = ""
            p["coupangPrice"] = ""
            p["priceCheckedAt"] = now_kst_str()
            print(f"[COUPANG-OFF] {p['id']} auto-match disabled by owner")
            continue
        kw = p.get("coupangKeyword") or p.get("title", "")
        if not kw:
            continue
        msrp_int = parse_price(p.get("msrp"))
        brand_str = p.get("brand", "")
        try:
            hit = search_coupang(kw, ak, sk, msrp_int=msrp_int, brand_str=brand_str, title=p.get("title", ""), limit=10)
            if not hit:
                for skw in short_keyword_fallback(kw, brand_str):
                    time.sleep(0.6)
                    hit = search_coupang(skw, ak, sk, msrp_int=msrp_int, brand_str=brand_str, title=p.get("title", ""), limit=10)
                    if hit:
                        print(f"[FALLBACK-KW] {p['id']} matched via '{skw}'")
                        break
            if hit:
                if is_locked:
                    if hit.get("productImage") and not str(p.get("imageUrl") or "").strip().startswith("http"):
                        p["imageUrl"] = hit["productImage"]
                        p["imageLocked"] = True
                        updated += 1
                        print(f"[COUPANG-LOCKED-IMG] {p['id']} filled missing imageUrl while keeping manual Coupang link")
                else:
                    old_num = parse_price(p.get("coupangPrice"))
                    price = hit.get("productPrice")
                    new_num = int(price) if price else None
                    if price:
                        p["coupangPrice"] = f"{int(price):,}원"
                    if old_num and new_num and new_num != old_num:
                        hist = p.setdefault("priceHistory", [])
                        hist.append({
                            "at": sync_ts,
                            "from": f"{old_num:,}원",
                            "to": f"{new_num:,}원",
                            "diff": new_num - old_num
                        })
                        p["priceHistory"] = hist[-10:]
                        if new_num < old_num:
                            p["prevCoupangPrice"] = f"{old_num:,}원"
                            p["priceDropAmount"] = old_num - new_num
                            p["priceDropAt"] = sync_ts
                        else:
                            # Clear drop badge if price went back up
                            p.pop("prevCoupangPrice", None)
                            p.pop("priceDropAmount", None)
                            p.pop("priceDropAt", None)
                    p["isRocket"] = bool(hit.get("isRocket"))
                    # Preserve verified/locked photos: daily sync updates price & Rocket status only
                    if hit.get("productImage") and not (p.get("imageLocked") and p.get("imageUrl")):
                        p["imageUrl"] = hit["productImage"]
                        p["imageLocked"] = True
                    if hit.get("productUrl"):
                        p.setdefault("links", {})["coupang"] = hit["productUrl"]
                    p["priceCheckedAt"] = now_kst_str()
                    updated += 1
                    print(f"[OK] {p['id']} ({kw}) -> msrp={p.get('msrp')} / cp={p.get('coupangPrice')} | rocket={p['isRocket']} | at={p['priceCheckedAt']}")
            else:
                print(f"[SKIP-PRICE] {p['id']} ({kw}) -> no match within price band of {p.get('msrp')}")
        except urllib.error.HTTPError as e:
            print(f"[HTTP {e.code}] {p['id']} ({kw})")
            if e.code == 429:
                print("[RATE-LIMIT] Stopping batch cleanly to preserve progress.")
                break
        except Exception as e:
            print(f"[ERR] {p['id']} ({kw}): {e}")
        time.sleep(1.5)

    if updated > 0:
        data.setdefault("site", {})["lastPriceSync"] = sync_ts
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"SYNC DONE: {updated}/{len(batch)} batch ({len(products)} total) updated at {sync_ts}.")
    notify_missing_affiliates(products)


def notify_missing_affiliates(products):
    """Auto-post a deduplicated notice to 피클 when a product has no affiliate links yet."""
    ledger_url = os.environ.get(
        "LEDGER_URL",
        "https://script.google.com/macros/s/AKfycbye1vDqQ9sjDAlgNMGHJ3v6ZpMSoQCkWAqW9iISmCI_smRrZOCfjJW41pVH7VUYv4Kt/exec",
    )
    pin = os.environ.get("LEDGER_PIN", "1234")
    missing = [
        p for p in products
        if not any((p.get("links") or {}).get(k) for k in ("coupang", "naver", "linkprice", "adpick"))
    ]
    if not missing:
        return
    try:
        res = json.loads(urllib.request.urlopen(f"{ledger_url}?action=notices&ai=피클", timeout=20).read().decode("utf-8"))
        existing_texts = "\n".join(str(n.get("content") or "") for n in (res.get("notices") or []))
    except Exception as e:
        print(f"[WARN] Could not check existing notices for missing affiliates: {e}")
        return
    for p in missing:
        pid = p.get("id", "")
        if not pid or pid in existing_texts:
            continue
        msg = (
            f"[자동 제휴 요청] {pid} ({p.get('title', '')})에 쿠팡 및 타제휴 링크가 아직 없습니다. "
            f"링크프라이스·네이버·애드픽 제휴링크를 add_affiliate_link(productId={pid})로 등록한 뒤 notice_done 처리하세요."
        )
        qs = urllib.parse.urlencode({"action": "add_notice", "targetAi": "피클", "content": msg, "pin": pin})
        try:
            urllib.request.urlopen(f"{ledger_url}?{qs}", timeout=20).read()
            print(f"[AUTO-NOTICE] Sent missing-affiliate notice to 피클 for {pid}")
        except Exception as e:
            print(f"[WARN] Failed auto-notice for {pid}: {e}")


if __name__ == "__main__":
    sync_all()
