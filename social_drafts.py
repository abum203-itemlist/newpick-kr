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
        cp = p.get("coupangPrice") or p.get("msrp", "")
        msrp = p.get("msrp", "")
        pct = disc_pct(msrp, p.get("coupangPrice"))
        price_line = f"정가 {msrp} → 쿠팡 {cp} ({pct}%↓)" if pct > 0 else f"쿠팡 확인가 {cp}"
        cons = p.get("buyerCons") or []
        pros = p.get("buyerPros") or []
        cons_lines = "\n".join(f"- {c}" for c in cons[:3])
        pros_lines = "\n".join(f"- {x}" for x in pros[:3])
        caution = p.get("cautionHook") or (cons[0] if cons else "")

        # 1. Threads (Hook body without link + 1st comment link)
        threads_body = (
            f"[{p['brand']} {p['modelName']}] 사기 전에 단점부터 체크하세요.\n\n"
            f"{caution}\n\n"
            f"실구매 후기에서 제일 많이 나온 아쉬운 점:\n{cons_lines}\n\n"
            f"현재 {price_line}\n"
            f"상세 스펙·동급 비교·체크포인트는 첫 번째 댓글에 정리해 뒀어요."
        )
        threads_comment = f"스펙·실구매 장단점·실시간 최저가 비교 👉 {url}"

        # 2. X (Twitter)
        x_post = (
            f"{p['brand']} {p['modelName']} 결제 전 체크\n"
            f"• {caution}\n"
            f"• {price_line}\n\n"
            f"단점·동급 대안 비교 👇\n{url}\n#뉴픽 #신제품리뷰"
        )

        # 3. Naver Blog (700-char safe summary + link to NewPick)
        blog_post = (
            f"제목: {p['brand']} {p['modelName']} 솔직 단점 정리 — 사기 전 꼭 볼 3가지\n\n"
            f"출시 직후 홍보 글만 보고 결제하기 전에, 스펙과 실구매자 불만부터 교차 정리해 봤습니다.\n\n"
            f"■ 한 줄 결론\n{p.get('verdict', '')}\n\n"
            f"■ 실구매자 공통 장점\n{pros_lines}\n\n"
            f"■ 실구매자 공통 아쉬운 점\n{cons_lines}\n\n"
            f"■ 참고 가격 ({p.get('priceCheckedAt', '최근')} 확인)\n{price_line}\n\n"
            f"■ 전체 스펙표 · 동급 경쟁 모델 비교 · 구매 전 FAQ\n"
            f"아래 뉴픽(NewPick) 상세 리포트에서 실시간 가격과 함께 한눈에 확인하실 수 있습니다.\n{url}"
        )

        cards_html.append(f"""
        <section class="card">
          <div class="head">
            <h2>{esc(p['id'])} · {esc(p['brand'])} {esc(p['modelName'])}</h2>
            <a href="{esc(url)}" target="_blank">상세 페이지 ↗</a>
          </div>
          <div class="grid">
            <div class="box">
              <div class="bar"><strong>스레드 본문 (링크 제외)</strong><button onclick="copyEl('th-b-{idx}', this)">복사</button></div>
              <textarea id="th-b-{idx}" rows="9" readonly>{esc(threads_body)}</textarea>
              <div class="bar" style="margin-top:8px;"><strong>스레드 첫 댓글 (링크)</strong><button onclick="copyEl('th-c-{idx}', this)">복사</button></div>
              <textarea id="th-c-{idx}" rows="2" readonly>{esc(threads_comment)}</textarea>
            </div>
            <div class="box">
              <div class="bar"><strong>X (트위터)</strong><button onclick="copyEl('x-{idx}', this)">복사</button></div>
              <textarea id="x-{idx}" rows="12" readonly>{esc(x_post)}</textarea>
            </div>
            <div class="box">
              <div class="bar"><strong>네이버 블로그 (저품질 회피 요약형)</strong><button onclick="copyEl('bl-{idx}', this)">복사</button></div>
              <textarea id="bl-{idx}" rows="12" readonly>{esc(blog_post)}</textarea>
            </div>
          </div>
        </section>""")

    page = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="robots" content="noindex, nofollow" />
  <title>뉴픽 SNS 홍보 초안 복붙함 (관리자용)</title>
  <style>
    body {{ margin:0; font-family:Pretendard,-apple-system,sans-serif; background:#f8f8f6; color:#111; padding:24px 16px 60px; }}
    .wrap {{ max-width:1120px; margin:0 auto; }}
    h1 {{ margin:0 0 6px; font-size:22px; }}
    p.sub {{ margin:0 0 22px; font-size:13px; color:#71717a; }}
    .card {{ background:#fff; border:1px solid #e4e4e7; border-radius:12px; padding:18px; margin-bottom:18px; }}
    .head {{ display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:12px; flex-wrap:wrap; }}
    .head h2 {{ margin:0; font-size:16px; }}
    .head a {{ font-size:12px; font-weight:700; color:#0f766e; text-decoration:none; }}
    .grid {{ display:grid; grid-template-columns:repeat(3, 1fr); gap:12px; }}
    .box {{ display:flex; flex-direction:column; }}
    .bar {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; font-size:12px; }}
    button {{ background:#111; color:#fff; border:none; border-radius:6px; padding:4px 10px; font-size:11.5px; font-weight:700; cursor:pointer; }}
    textarea {{ width:100%; box-sizing:border-box; border:1px solid #d4d4d8; border-radius:8px; padding:10px; font-size:12.5px; line-height:1.55; font-family:inherit; background:#fafafa; resize:vertical; }}
    @media (max-width:860px) {{ .grid {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>뉴픽 (NewPick) SNS 홍보 초안 자동 생성함</h1>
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
