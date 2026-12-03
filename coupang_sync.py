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
MAX_PER_RUN = int(os.environ.get("COUPANG_MAX_PER_RUN", "35"))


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


def pick_best_item(items, msrp_int, brand_str=""):
    if not items:
        return None
    tokens = extract_brand_tokens(brand_str)
    branded = [x for x in items if matches_brand(x.get("productName"), tokens)]
    # Strictly require brand name in Coupang product title so competitor photos never attach!
    if tokens and not branded:
        return None
    pool = branded if branded else items

    if not msrp_int:
        rocket = [x for x in pool if x.get("isRocket")]
        return rocket[0] if rocket else pool[0]

    # Guard against bundle/station/accessory mismatches: [0.45x ~ 1.25x] of MSRP
    low, high = int(msrp_int * 0.45), int(msrp_int * 1.25)
    in_band = [x for x in pool if x.get("productPrice") and low <= int(x["productPrice"]) <= high]
    if not in_band:
        # Relaxed fallback [0.35x ~ 1.45x]
        low2, high2 = int(msrp_int * 0.35), int(msrp_int * 1.45)
        in_band = [x for x in pool if x.get("productPrice") and low2 <= int(x["productPrice"]) <= high2]
    if not in_band:
        return None

    # Prefer Rocket delivery, then items <= MSRP (discount), then closest to MSRP
    def score(x):
        p = int(x["productPrice"])
        is_rocket = 0 if x.get("isRocket") else 1
        is_over = 0 if p <= msrp_int else 1
        diff_ratio = abs(msrp_int - p) / msrp_int
        return (is_rocket, is_over, diff_ratio)

    in_band.sort(key=score)
    return in_band[0]


def search_coupang(keyword, access_key, secret_key, msrp_int=None, brand_str="", limit=10):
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
    return pick_best_item(items, msrp_int, brand_str=brand_str)


def sync_all():
    ak, sk = load_keys()
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    products = data.get("products", [])
    # Oldest-first rotation so scaling to 100s of products never exceeds rate limits
    ordered = sorted(products, key=lambda p: p.get("priceCheckedAt") or "")
    batch = ordered[:MAX_PER_RUN]

    updated = 0
    sync_ts = now_kst_str()
    for p in batch:
        kw = p.get("coupangKeyword") or p.get("title", "")
        if not kw:
            continue
        msrp_int = parse_price(p.get("msrp"))
        brand_str = p.get("brand", "")
        try:
            hit = search_coupang(kw, ak, sk, msrp_int=msrp_int, brand_str=brand_str, limit=10)
            if hit:
                price = hit.get("productPrice")
                if price:
                    p["coupangPrice"] = f"{int(price):,}원"
                p["isRocket"] = bool(hit.get("isRocket"))
                if hit.get("productImage"):
                    p["imageUrl"] = hit["productImage"]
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


if __name__ == "__main__":
    sync_all()
