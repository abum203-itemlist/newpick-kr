import html
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(ROOT, "data", "products.json")
OUT_DIR = os.path.join(ROOT, "dist", "sns-drafts")


def esc(s):
    return html.escape(str(s or ""))


def parse_price(val):
    nums = re.sub(r"[^\d]", "", str(val or ""))
    return int(nums) if nums else 0


def disc_pct(msrp, cp):
    m, c = parse_price(msrp), parse_price(cp)
    if not m or not c or c >= m:
        return 0
    pct = round((m - c) / m * 100)
    return pct if 3 <= pct <= 75 else 0


def build_drafts():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)
    site = data["site"]
    base = site["baseUrl"].rstrip("/")
    os.makedirs(OUT_DIR, exist_ok=True)

    cards_html = []
    for idx, p in enumerate(data.get("products", [])):
        url = f"{base}/p/{p['slug']}/"
        num_m = re.search(r"(\d+)", p["id"])
        code3 = num_m.group(1).zfill(3) if num_m else p["id"]
        short_url = f"{base}/{code3}"
        cp = p.get("coupangPrice") or p.get("msrp", "")
        msrp = p.get("msrp", "")
        pct = disc_pct(msrp, p.get("coupangPrice"))
        cp_num = parse_price(cp)
        approx_man = round(cp_num / 10000) if cp_num >= 10000 else 0
        approx_txt = f"약 {approx_man}만원대" if approx_man >= 1 else (cp or "실시간 변동")
        price_line = f"출고가 {msrp} → 확인 시점 {approx_txt} ({pct}%↓ · 실시간 할인가 신상콕 확인)" if pct > 0 else f"출고가 {msrp} · 확인 시점 {approx_txt} (실시간 할인가 신상콕 확인)"
        cons = p.get("buyerCons") or []
        pros = p.get("buyerPros") or []
        cons_lines = "\n".join(f"- {c}" for c in cons[:3])
        pros_lines = "\n".join(f"- {x}" for x in pros[:3])
        caution = p.get("cautionHook") or (cons[0] if cons else "")

        # 1. Threads & Facebook (Hook body without link + 1st comment short link)
        threads_body = (
            f"[#{code3} {p['brand']} {p['modelName']}] 사기 전에 단점부터 체크하세요.\n\n"
            f"{caution}\n\n"
            f"실구매 후기에서 제일 많이 나온 아쉬운 점:\n{cons_lines}\n\n"
            f"현재 {price_line}\n"
            f"상세 스펙·동급 비교·실시간 최저가는 첫 번째 댓글에 정리해 뒀어요."
        )
        threads_comment = f"스펙·단점·판매처별 최저가 비교 👉 {short_url}"

        # 2. Instagram & TikTok Card News (No clickable link -> Profile link + number code)
        insta_tiktok = (
            f"[카드뉴스 캡션 — 인스타 · 틱톡 공용]\n"
            f"{p['brand']} {p['modelName']} 사기 전 단점 3줄 요약 👇\n\n"
            f"⚠ {caution}\n"
            f"{cons_lines}\n\n"
            f"📌 상세 스펙·최저가 확인 방법\n"
            f"👉 프로필 링크(신상콕) 접속 → 검색창에 [{code3}] 입력!\n"
            f"(틱톡에서 링크 안 보이면 네이버/구글에 '신상콕' 검색 → {code3})\n\n"
            f"#신상콕 #내돈내산검증 #신제품리뷰 #{p['brand'].split()[0]}"
        )

        # 3. Pinterest (Direct destination URL + visual description)
        pinterest_post = (
            f"핀 제목: {p['brand']} {p['modelName']} 장단점 · 구매 전 체크리스트 (#{code3})\n"
            f"목적지 URL: {url}\n\n"
            f"설명:\n{p.get('verdict', '')}\n"
            f"• 핵심 주의: {caution}\n"
            f"• 참고 가격: {price_line}\n"
            f"실구매 후기 기반 장단점과 판매처별 가격 비교를 신상콕에서 확인하세요."
        )

        # 4. Naver Blog (700-char safe summary + bridge link to SinsangKok)
        blog_post = (
            f"제목: {p['brand']} {p['modelName']} 솔직 단점 정리 — 사기 전 꼭 볼 3가지\n\n"
            f"출시 직후 홍보 글만 보고 결제하기 전에, 스펙과 실구매자 불만부터 교차 정리해 봤습니다.\n\n"
            f"■ 한 줄 결론\n{p.get('verdict', '')}\n\n"
            f"■ 실구매자 공통 장점\n{pros_lines}\n\n"
            f"■ 실구매자 공통 아쉬운 점\n{cons_lines}\n\n"
            f"■ 참고 가격 ({p.get('priceCheckedAt', '최근')} 확인)\n{price_line}\n\n"
            f"■ 전체 스펙표 · 동급 경쟁 모델 비교 · 판매처별 최저가\n"
            f"아래 신상콕(SinsangKok) 상세 리포트에서 한눈에 확인하실 수 있습니다.\n{url}"
        )

        cards_html.append(f"""
        <section class="card">
          <div class="head">
            <h2>#{esc(code3)} ({esc(p['id'])}) · {esc(p['brand'])} {esc(p['modelName'])}</h2>
            <div>
              <a href="{esc(short_url)}" target="_blank" style="margin-right:10px;">단축주소 /{esc(code3)} ↗</a>
              <a href="{esc(url)}" target="_blank">상세 페이지 ↗</a>
            </div>
          </div>
          <div class="grid">
            <div class="box">
              <div class="bar"><strong>스레드 · 페북 본문 (링크 제외)</strong><button onclick="copyEl('th-b-{idx}', this)">복사</button></div>
              <textarea id="th-b-{idx}" rows="8" readonly>{esc(threads_body)}</textarea>
              <div class="bar" style="margin-top:8px;"><strong>첫 댓글용 신상콕 단축링크</strong><button onclick="copyEl('th-c-{idx}', this)">복사</button></div>
              <textarea id="th-c-{idx}" rows="2" readonly>{esc(threads_comment)}</textarea>
            </div>
            <div class="box">
              <div class="bar"><strong>인스타 · 틱톡 카드뉴스 (번호 #{esc(code3)} 안내)</strong><button onclick="copyEl('ig-{idx}', this)">복사</button></div>
              <textarea id="ig-{idx}" rows="11" readonly>{esc(insta_tiktok)}</textarea>
            </div>
            <div class="box">
              <div class="bar"><strong>핀터레스트 (직접 URL 연결)</strong><button onclick="copyEl('pin-{idx}', this)">복사</button></div>
              <textarea id="pin-{idx}" rows="11" readonly>{esc(pinterest_post)}</textarea>
            </div>
            <div class="box">
              <div class="bar"><strong>네이버 블로그 (저품질 회피 브릿지)</strong><button onclick="copyEl('bl-{idx}', this)">복사</button></div>
              <textarea id="bl-{idx}" rows="11" readonly>{esc(blog_post)}</textarea>
            </div>
          </div>
        </section>""")

    page = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="robots" content="noindex, nofollow" />
  <title>신상콕 SNS 홍보 초안 복붙함 (관리자용)</title>
  <script>(function(){{try{{localStorage.setItem('sk_ignore','1');var ob=navigator.sendBeacon&&navigator.sendBeacon.bind(navigator);if(ob)navigator.sendBeacon=function(u,d){{return String(u).indexOf('cloudflareinsights')!==-1?true:ob(u,d);}};document.addEventListener('DOMContentLoaded',function(){{document.querySelectorAll('script[src*="cloudflareinsights"]').forEach(function(s){{s.remove();}});}});}}catch(e){{}}}})();</script>
  <style>
    body {{ margin:0; font-family:Pretendard,-apple-system,sans-serif; background:#f8f8f6; color:#111; padding:24px 16px 60px; }}
    .wrap {{ max-width:1120px; margin:0 auto; }}
    h1 {{ margin:0 0 6px; font-size:22px; }}
    p.sub {{ margin:0 0 22px; font-size:13px; color:#71717a; }}
    .card {{ background:#fff; border:1px solid #e4e4e7; border-radius:12px; padding:18px; margin-bottom:18px; }}
    .head {{ display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:12px; flex-wrap:wrap; }}
    .head h2 {{ margin:0; font-size:16px; }}
    .head a {{ font-size:12px; font-weight:700; color:#0f766e; text-decoration:none; }}
    .grid {{ display:grid; grid-template-columns:repeat(2, 1fr); gap:12px; }}
    .box {{ display:flex; flex-direction:column; }}
    .bar {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; font-size:12px; }}
    button {{ background:#111; color:#fff; border:none; border-radius:6px; padding:4px 10px; font-size:11.5px; font-weight:700; cursor:pointer; }}
    textarea {{ width:100%; box-sizing:border-box; border:1px solid #d4d4d8; border-radius:8px; padding:10px; font-size:12.5px; line-height:1.55; font-family:inherit; background:#fafafa; resize:vertical; }}
    @media (max-width:860px) {{ .grid {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>신상콕 (SinsangKok) SNS 홍보 초안 자동 생성함</h1>
    <p class="sub">새 제품이 올라오거나 가격이 갱신될 때마다 자동 업데이트됩니다. 폰에서 복사 버튼만 눌러 스레드·X·네이버 블로그에 바로 올리세요. (검색엔진 미노출 noindex)</p>
    {"".join(cards_html)}
  </div>
  <script>
    function copyEl(id, btn) {{
      const el = document.getElementById(id);
      el.select();
      navigator.clipboard.writeText(el.value).then(() => {{
        const prev = btn.textContent;
        btn.textContent = '복사됨 ✓';
        setTimeout(() => btn.textContent = prev, 1200);
      }});
    }}
  </script>
</body>
</html>"""
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"BUILT SNS DRAFTS for {len(data.get('products', []))} products -> {OUT_DIR}")


if __name__ == "__main__":
    build_drafts()
