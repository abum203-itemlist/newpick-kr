import html
import json
import os
import re
import shutil
import urllib.parse
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(ROOT, "data", "products.json")
DIST = os.path.join(ROOT, "dist")

SVG_ARROW = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7"/><path d="M7 7h10v10"/></svg>'
SVG_SEARCH = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>'
SVG_CHECK = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#15803d" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>'
SVG_MINUS = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#b91c1c" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/></svg>'
ASSETS_DIR = os.path.join(ROOT, "assets")
BRAND_LOGO_HTML = '<img src="/assets/logo-np.png" alt="신상콕 로고" width="30" height="30" style="display:block; object-fit:contain; flex-shrink:0;" />'
MAGPIE_HERO_HTML = '<img src="/assets/mascot-magpie.png" alt="신상콕 까치 마스코트" width="56" height="48" style="display:block; object-fit:contain; flex-shrink:0;" />'
MAGPIE_VERDICT_HTML = '<img src="/assets/mascot-magpie.png" alt="신상콕 에디터" width="52" height="44" style="display:block; object-fit:contain; flex-shrink:0;" />'

CSS = """
:root {
  --bg: #ffffff;
  --surface: #f8f8f6;
  --ink: #111111;
  --ink-2: #3f3f46;
  --muted: #71717a;
  --line: #e4e4e7;
  --accent: #0f766e;
  --accent-bg: #f0fdfa;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  font-family: "Pretendard Variable", "Pretendard", -apple-system, BlinkMacSystemFont, "Malgun Gothic", sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.7;
  word-break: keep-all;
  -webkit-font-smoothing: antialiased;
}
main { flex: 1; width: 100%; }
a { color: inherit; text-decoration: none; }
.wrap { max-width: 1120px; margin: 0 auto; padding: 0 20px; }
header {
  background: rgba(255,255,255,0.96);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--line);
  position: sticky;
  top: 0;
  z-index: 30;
}
.head-in {
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: 60px;
  padding: 8px 0;
  gap: 14px;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  font-weight: 800;
  font-size: 20px;
  letter-spacing: -0.03em;
  white-space: nowrap;
  flex-shrink: 0;
}
.brand small {
  font-size: 11px;
  font-weight: 600;
  color: var(--muted);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
nav { display: flex; gap: 18px; font-size: 14px; font-weight: 500; color: var(--ink-2); white-space: nowrap; overflow-x: auto; }
nav a { white-space: nowrap; }
nav a:hover { color: var(--ink); }

/* Top Editorial Manifesto Hook */
.manifesto {
  padding: 28px 0 22px;
  border-bottom: 1px solid var(--line);
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 20px;
  flex-wrap: wrap;
}
.manifesto h1 {
  margin: 0 0 6px;
  font-size: 26px;
  line-height: 1.3;
  letter-spacing: -0.03em;
  font-weight: 800;
}
.manifesto h1 em { font-style: normal; color: var(--accent); }
.manifesto p { margin: 0; font-size: 14px; color: var(--muted); }
.stat-strip { display: flex; gap: 18px; flex-wrap: wrap; }
.stat-item { border-left: 2px solid var(--line); padding-left: 12px; }
.stat-item strong { display: block; font-size: 16px; font-weight: 800; color: var(--ink); line-height: 1.2; }
.stat-item span { font-size: 11.5px; color: var(--muted); }

.verdict-pill {
  display: inline-block;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 4px;
  letter-spacing: -0.01em;
}
.vp-strong { background: #111111; color: #ffffff; }
.vp-pick { background: #f0fdfa; color: #0f766e; border: 1px solid #99f6e4; }
.vp-cond { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
.caution-hook {
  font-size: 12px;
  color: #b45309;
  background: #fffbeb;
  border-radius: 6px;
  padding: 6px 10px;
  margin: 0 0 14px;
  font-weight: 500;
}
.card .caution-hook {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.tag-bar { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 18px; align-items: center; }
.tag-chip {
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--ink-2);
  padding: 5px 12px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}
.tag-chip.active { background: var(--accent); color: #fff; border-color: var(--accent); }

/* Editorial Hero */
.hero-sec { padding: 24px 0 26px; border-bottom: 1px solid var(--line); }
.kicker {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: 8px;
}
.hero-card {
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  gap: 32px;
  align-items: center;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 28px;
}
.hero-card h1 {
  margin: 0 0 12px;
  font-size: 28px;
  line-height: 1.32;
  letter-spacing: -0.03em;
  font-weight: 800;
}
.hero-verdict {
  font-size: 15px;
  color: var(--ink-2);
  margin: 0 0 18px;
}
.hero-meta {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--muted);
  margin-bottom: 18px;
}
.price-tag { font-size: 17px; font-weight: 800; color: var(--ink); }
.rocket-tag {
  font-size: 11px;
  font-weight: 700;
  color: #1d4ed8;
  background: #eff6ff;
  border: 1px solid #dbeafe;
  padding: 2px 8px;
  border-radius: 4px;
}
.hero-img {
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 10px;
  height: 270px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  padding: 16px;
}
.hero-img img { max-width: 100%; max-height: 100%; object-fit: contain; }
.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--ink);
  color: #fff;
  padding: 10px 18px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
}
.btn-primary:hover { background: #27272a; }
.btn-outline {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #fff;
  color: var(--ink);
  border: 1px solid #d4d4d8;
  padding: 9px 15px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
}
.btn-outline:hover { border-color: var(--ink); background: var(--surface); }

/* Controls & Grid */
.bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 24px 0 18px;
}
.tabs { display: flex; gap: 6px; flex-wrap: wrap; }
.tab {
  background: transparent;
  border: 1px solid var(--line);
  padding: 7px 14px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-2);
  cursor: pointer;
}
.tab.active { background: var(--ink); color: #fff; border-color: var(--ink); }
.search-box {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1.5px solid var(--accent);
  border-radius: 999px;
  padding: 8px 16px;
  background: var(--accent-bg);
  color: var(--accent);
  min-width: 280px;
  box-shadow: 0 2px 8px rgba(15, 118, 110, 0.08);
  transition: background 0.15s, box-shadow 0.15s;
}
.search-box:focus-within {
  background: #fff;
  box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.16);
}
.search-box input { border: none; outline: none; font-size: 13.5px; font-weight: 500; width: 100%; font-family: inherit; background: transparent; color: var(--ink); }
.search-box input::placeholder { color: #52525b; }

.grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 22px;
  margin-bottom: 56px;
}
.card {
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 12px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: border-color 0.15s, transform 0.15s;
}
.card:hover { border-color: #a1a1aa; transform: translateY(-2px); }
.card-thumb {
  position: relative;
  height: 200px;
  background: #fff;
  border-bottom: 1px solid var(--line);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}
.thumb-corner-badge {
  position: absolute;
  top: 10px;
  left: 10px;
  padding: 2px 7px;
  border-radius: 4px;
  background: #dc2626;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: -0.01em;
  line-height: 1.4;
}
.card-thumb img { max-width: 100%; max-height: 100%; object-fit: contain; }
.card-body { padding: 18px; display: flex; flex-direction: column; flex: 1; }
.card-top {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  font-size: 11px;
  color: var(--muted);
  margin-bottom: 8px;
  font-weight: 600;
}
.card h2 {
  font-size: 16px;
  line-height: 1.45;
  margin: 0 0 8px;
  font-weight: 700;
  letter-spacing: -0.02em;
  word-break: keep-all;
  text-wrap: balance;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 2.9em;
}
.card-desc {
  font-size: 13px;
  line-height: 1.5;
  color: var(--muted);
  margin: 0 0 14px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  max-height: 3em;
}
.card-foot {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 8px;
  margin-top: auto;
  padding-top: 12px;
  border-top: 1px solid #f4f4f5;
  font-size: 14px;
}
.card-read { font-size: 12px; font-weight: 700; color: var(--accent); white-space: nowrap; }
.num-pill {
  display: inline-block;
  font-size: 11px;
  font-weight: 800;
  color: var(--ink);
  background: #f4f4f5;
  border: 1px solid #d4d4d8;
  border-radius: 4px;
  padding: 1px 6px;
  margin-right: 5px;
  letter-spacing: 0.02em;
}
.card-links {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed #ececef;
}
.mall-pill {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11.5px;
  font-weight: 700;
  padding: 4px 9px;
  border-radius: 6px;
  border: 1px solid #d4d4d8;
  background: #fff;
  color: var(--ink-2);
  white-space: nowrap;
  transition: border-color 0.15s, background 0.15s;
}
.mall-pill:hover { border-color: var(--ink); background: var(--surface); color: var(--ink); }
.mall-pill.cp { background: var(--ink); border-color: var(--ink); color: #fff; }
.mall-pill.cp:hover { background: #27272a; }
.mall-pill.toss { background: var(--accent-bg); border-color: #99f6e4; color: var(--accent); }
.mall-pill.toss:hover { border-color: var(--accent); }
.price-block { display: flex; flex-direction: column; gap: 2px; }
.price-line { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.price-msrp { font-size: 12px; color: #a1a1aa; text-decoration: line-through; font-weight: 500; }
.price-now { font-size: 19px; font-weight: 800; color: var(--ink); letter-spacing: -0.03em; }
.price-now.hero-lg { font-size: 22px; }
.discount-pill {
  display: inline-block;
  font-size: 11px;
  font-weight: 800;
  color: #dc2626;
  background: #fef2f2;
  border: 1px solid #fecaca;
  padding: 1px 6px;
  border-radius: 4px;
  line-height: 1.3;
}
.checked-at { font-size: 11px; color: #a1a1aa; font-weight: 500; }
.sec-h-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
  margin: 34px 0 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--ink);
}
.sec-h-row h2 { margin: 0; font-size: 18px; font-weight: 800; letter-spacing: -0.02em; }
.sec-h-note { font-size: 12px; color: var(--muted); font-weight: 500; }

/* Article Detail */
.article-wrap { max-width: 820px; margin: 0 auto; padding: 32px 0 64px; }
.crumb { font-size: 12px; color: var(--muted); margin-bottom: 14px; }
.back-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }
.back-row-bottom { margin-top: 32px; padding-top: 20px; border-top: 1px solid var(--border); margin-bottom: 0; }
.back-btn { display: inline-flex; align-items: center; gap: 6px; padding: 7px 13px; border-radius: 8px; background: #fff; border: 1px solid var(--border); color: var(--ink); font-size: 13px; font-weight: 700; cursor: pointer; text-decoration: none; font-family: inherit; }
.back-btn:hover { background: var(--surface); border-color: #a1a1aa; }
.article-title { font-size: 30px; line-height: 1.3; letter-spacing: -0.03em; margin: 0 0 12px; font-weight: 800; }
.verdict-box {
  background: var(--surface);
  border-left: 3px solid var(--ink);
  padding: 16px 20px;
  margin: 18px 0 24px;
  font-size: 15px;
  color: var(--ink);
  display: flex;
  align-items: center;
  gap: 16px;
}
.buy-gauge-wrap {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-shrink: 0;
  padding-right: 16px;
  border-right: 1px solid var(--border);
}
.buy-gauge {
  position: relative;
  width: 82px;
  height: 82px;
  flex-shrink: 0;
}
.buy-gauge svg { transform: rotate(-90deg); width: 82px; height: 82px; display: block; }
.buy-gauge-ring { transition: stroke-dashoffset 0.9s cubic-bezier(0.22, 1, 0.36, 1); }
.buy-gauge-val {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  line-height: 1.05;
}
.buy-gauge-val b { font-size: 20px; letter-spacing: -0.03em; }
.buy-gauge-val small { font-size: 10px; color: var(--muted); font-weight: 600; margin-top: 2px; }
.buy-signal-tag { display: inline-block; font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 999px; margin-bottom: 5px; }
.buy-signal-note { font-size: 11.5px; color: var(--muted); margin-top: 4px; line-height: 1.45; }
@media (max-width: 640px) {
  .verdict-box { flex-direction: column; align-items: flex-start; }
  .buy-gauge-wrap { width: 100%; border-right: none; border-bottom: 1px solid var(--border); padding-right: 0; padding-bottom: 12px; }
}
.score-row { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 24px; }
.score-chip {
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 8px 14px;
  font-size: 13px;
}
.score-chip strong { color: var(--accent); margin-left: 6px; font-size: 15px; }
.spec-extra { display: none; }
.specs-expanded .spec-extra { display: table-row; }
.spec-toggle-btn { margin-top: 8px; width: 100%; padding: 8px 12px; border: 1px solid var(--line); border-radius: 8px; background: var(--surface); color: var(--ink); font-size: 12.5px; font-weight: 700; cursor: pointer; font-family: inherit; }
.spec-toggle-btn:hover { background: #e4e4e7; }

.top-split {
  display: grid;
  grid-template-columns: 1fr 1.15fr;
  gap: 24px;
  align-items: start;
  margin-bottom: 32px;
}
.detail-img {
  border: 1px solid var(--line);
  border-radius: 12px;
  position: sticky;
  top: 84px;
  background: #fff;
  padding: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 260px;
}
.detail-img img { max-width: 100%; max-height: 260px; object-fit: contain; }

.sec-h {
  font-size: 18px;
  font-weight: 800;
  letter-spacing: -0.02em;
  margin: 34px 0 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--ink);
}
table.clean { width: 100%; border-collapse: collapse; font-size: 13.5px; }
table.wide { min-width: 560px; }
table.clean th, table.clean td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--line);
  text-align: left;
  vertical-align: middle;
}
table.clean th { background: var(--surface); font-weight: 700; color: var(--ink-2); white-space: nowrap; }
.price-list { display: flex; flex-direction: column; gap: 10px; }
.price-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 14px 16px;
  background: #fff;
}
.price-item-left { display: flex; flex-direction: column; gap: 3px; }
.price-item-right { display: flex; align-items: center; gap: 12px; flex-wrap: nowrap; white-space: nowrap; }
.price-cta { padding: 8px 14px; white-space: nowrap; min-width: 112px; justify-content: center; }
.price-sub-note { font-size: 13px; color: #71717a; font-weight: 500; }

.review-prose {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 18px 20px;
  font-size: 14.5px;
  color: var(--ink-2);
  margin-bottom: 16px;
}
.pc-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin: 14px 0; }
.pc-card { border: 1px solid var(--line); border-radius: 10px; padding: 18px; background: #fff; }
.pc-card h3 { margin: 0 0 12px; font-size: 14px; font-weight: 700; }
.pc-list { list-style: none; padding: 0; margin: 0; font-size: 13.5px; color: var(--ink-2); }
.pc-list li { display: flex; gap: 8px; align-items: flex-start; margin-bottom: 9px; }
.pc-list svg { flex-shrink: 0; margin-top: 3px; }

.chk-list { list-style: none; padding: 0; margin: 0; }
.chk-list li {
  display: flex;
  gap: 12px;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 10px;
  margin-bottom: 8px;
  font-size: 14px;
  background: #fff;
}
.chk-num {
  font-size: 12px;
  font-weight: 800;
  color: var(--accent);
  background: var(--accent-bg);
  padding: 2px 8px;
  border-radius: 4px;
  height: fit-content;
}

.disclosure {
  margin-top: 24px;
  padding: 12px 16px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 8px;
  font-size: 12px;
  color: var(--muted);
}

/* Quick-Buy Top Bar */
.quick-buy {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  background: #fff;
  border: 1px solid #d4d4d8;
  border-radius: 12px;
  padding: 14px 18px;
  margin: 0 0 22px;
}
.quick-buy-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

/* FAQ Accordion */
.faq-list { display: flex; flex-direction: column; gap: 8px; }
.faq-item {
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fff;
  overflow: hidden;
}
.faq-item summary {
  list-style: none;
  cursor: pointer;
  padding: 14px 16px;
  font-size: 14.5px;
  font-weight: 700;
  color: var(--ink);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.faq-item summary::-webkit-details-marker { display: none; }
.faq-item summary::after { content: "+"; font-size: 18px; font-weight: 500; color: var(--muted); flex-shrink: 0; }
.faq-item[open] summary::after { content: "−"; color: var(--accent); }
.faq-item[open] summary { border-bottom: 1px solid #f4f4f5; }
.faq-ans { padding: 13px 16px 15px; font-size: 13.8px; color: var(--ink-2); background: #fcfcfb; line-height: 1.7; }

/* Related Reviews */
.rel-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 12px; }
.rel-card {
  display: flex;
  flex-direction: column;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fff;
  overflow: hidden;
  transition: border-color 0.15s, transform 0.15s;
}
.rel-card:hover { border-color: #a1a1aa; transform: translateY(-2px); }
.rel-thumb { height: 120px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: center; padding: 10px; }
.rel-thumb img { max-width: 100%; max-height: 100%; object-fit: contain; }
#dropStripSec .rel-thumb { height: 195px; padding: 14px; }
#dropStripSec .rel-title { font-size: 14.5px; min-height: 2.8em; word-break: keep-all; text-wrap: balance; }
#dropStripSec .rel-price { font-size: 15.5px; }
.rel-body { padding: 12px; display: flex; flex-direction: column; gap: 6px; flex: 1; }
.rel-title { font-size: 13.5px; font-weight: 700; line-height: 1.4; color: var(--ink); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.rel-price { margin-top: auto; font-size: 13px; font-weight: 800; color: var(--ink); display: flex; align-items: baseline; gap: 5px; }

/* Mobile Sticky Bottom CTA Bar */
.mobile-sticky-bar { display: none; }

footer {
  border-top: 1px solid var(--line);
  background: var(--surface);
  padding: 28px 0;
  font-size: 12.5px;
  color: var(--muted);
}
.foot-in { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px; }

@media (max-width: 860px) {
  .hero-card, .top-split, .pc-grid { grid-template-columns: 1fr; }
  .hero-img { order: -1; height: 210px; }
  .detail-img { position: static; top: auto; }
  .grid { grid-template-columns: repeat(2, 1fr); gap: 16px; }
  .rel-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 640px) {
  html, body { overflow-x: hidden; }
  .wrap { padding: 0 14px; }
  .head-in { flex-direction: row; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 6px; padding: 10px 0; }
  nav { width: 100%; justify-content: center; gap: 16px; font-size: 13px; padding-bottom: 2px; overflow-x: auto; white-space: nowrap; -webkit-overflow-scrolling: touch; scrollbar-width: none; }
  nav::-webkit-scrollbar { display: none; }
  .manifesto { padding: 14px 0; gap: 10px; }
  .hero-sec { padding: 14px 0 18px; }
  .hero-card { padding: 14px; gap: 14px; border-radius: 12px; }
  .hero-img { height: 185px; padding: 12px; }
  .hero-card h1 { font-size: 20px; line-height: 1.32; }
  .hero-verdict { font-size: 14px; line-height: 1.55; }
  .hero-actions { gap: 8px; }
  .hero-actions .btn-primary, .hero-actions .btn-outline { padding: 9px 12px; font-size: 13px; }
  .bar { padding: 14px 0 12px; gap: 10px; }
  .tabs, .tag-bar { width: 100%; flex-wrap: nowrap; overflow-x: auto; -webkit-overflow-scrolling: touch; scrollbar-width: none; padding-bottom: 2px; }
  .tabs::-webkit-scrollbar, .tag-bar::-webkit-scrollbar { display: none; }
  .tab, .tag-chip { flex-shrink: 0; white-space: nowrap; }
  .search-box { width: 100%; padding: 9px 14px; }
  .search-box input { font-size: 16px; }
  .grid, .rel-grid { grid-template-columns: 1fr; gap: 14px; }
  .card-thumb { height: 160px; padding: 12px; }
  .drop-nav-btn { width: 36px !important; height: 36px !important; font-size: 16px !important; }
  #dropStripSec .rel-thumb { height: 165px; padding: 12px; }
  .card-body { padding: 14px; }
  .article-wrap { padding: 16px 0 40px; }
  .article-title { font-size: 21px; line-height: 1.32; }
  .detail-img { padding: 14px; }
  .detail-img img { max-height: 210px; }
  .sec-h { font-size: 16.5px; margin: 24px 0 10px; }
  .sec-h-row { flex-direction: column; align-items: flex-start; gap: 3px; }
  .review-prose, .pc-card { padding: 14px; }
  table.clean th, table.clean td { padding: 8px 10px; font-size: 13px; word-break: keep-all; }
  .price-item { padding: 12px; gap: 8px; }
  .price-item-right { width: 100%; justify-content: space-between; flex-wrap: wrap; white-space: normal; gap: 8px; padding-top: 8px; border-top: 1px dashed var(--line); }
  .price-cta { padding: 8px 12px; min-width: 94px; font-size: 13px; }
  .quick-buy { padding: 12px; }
  .quick-buy-actions { width: 100%; }
  .quick-buy-actions .btn-primary { flex: 1; justify-content: center; }
  .mobile-sticky-bar {
    display: flex;
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 40;
    background: rgba(255,255,255,0.97);
    backdrop-filter: blur(8px);
    border-top: 1px solid var(--line);
    padding: 10px 14px calc(10px + env(safe-area-inset-bottom));
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    box-shadow: 0 -4px 16px rgba(0,0,0,0.06);
  }
  body.has-sticky footer { padding-bottom: 92px; }
}
"""

def esc(s):
    return html.escape(str(s or ""))


def parse_price(val):
    if not val:
        return None
    nums = re.sub(r"[^\d]", "", str(val))
    return int(nums) if nums else None


def fmt_checked(ts):
    if not ts:
        return ""
    s = str(ts).strip()
    # "2026-12-01 14:55" -> "12.01 14:55"
    if len(s) >= 16 and s[4] == "-" and s[7] == "-":
        return f"{s[5:7]}.{s[8:10]} {s[11:16]}"
    return s


def discount_pct(msrp_str, cp_str):
    m, c = parse_price(msrp_str), parse_price(cp_str)
    if not m or not c or c >= m:
        return 0
    pct = round((m - c) / m * 100)
    return pct if 3 <= pct <= 75 else 0


def naver_aff_url(lk):
    u = str((lk or {}).get("naver") or "").strip()
    if not u or "search.shopping.naver.com/search/" in u:
        return ""
    return u


def compute_buy_signal(p):
    """Compute a 40-94% buy-recommendation score calibrated to badgeType, scores, and discount."""
    scores = [float(v) for v in (p.get("scores") or {}).values() if v is not None]
    avg = (sum(scores) / len(scores)) if scores else 4.2
    min_s = min(scores) if scores else avg
    # Calibrate 5-point scale strictly: 4.0 -> 65%, 4.5 -> 80%, 4.8 -> 89%
    base = 50.0 + (avg - 3.5) * 30.0
    if min_s <= 4.1:
        base -= 3.0
    b_type = p.get("badgeType", "pick")
    if b_type == "strong":
        base += 4.0
    elif b_type == "cond":
        base -= 8.0
    pct = discount_pct(p.get("msrp"), p.get("coupangPrice")) or 0
    bonus = min(4, max(0, pct // 8))
    cons = len(p.get("buyerCons") or [])
    pros = len(p.get("buyerPros") or [])
    penalty = 3 if cons > pros else 0
    val = int(round(max(40, min(94, base + bonus - penalty))))
    if val >= 80:
        return {"pct": val, "label": "구매 추천", "color": "#0f766e", "bg": "#ccfbf1", "sub": "장점과 가격 메리트가 뚜렷해요"}
    if val >= 65:
        return {"pct": val, "label": "조건부 추천", "color": "#b45309", "bg": "#fef3c7", "sub": "단점을 감안할 수 있다면 추천해요"}
    return {"pct": val, "label": "신중 보류", "color": "#dc2626", "bg": "#fee2e2", "sub": "단점·가격 비중이 커 대안 비교 권장"}


def render_buy_gauge_html(p):
    sig = compute_buy_signal(p)
    r = 34
    circ = 2 * 3.14159 * r
    offset = circ * (1 - sig["pct"] / 100.0)
    return f'''<div class="buy-gauge-wrap">
      <div class="buy-gauge" aria-label="구매 추천 지수 {sig["pct"]}% ({sig["label"]})">
        <svg viewBox="0 0 82 82">
          <circle cx="41" cy="41" r="{r}" fill="none" stroke="#e4e4e7" stroke-width="7"></circle>
          <circle class="buy-gauge-ring" cx="41" cy="41" r="{r}" fill="none" stroke="{sig["color"]}" stroke-width="7" stroke-linecap="round" stroke-dasharray="{circ:.2f}" stroke-dashoffset="{circ:.2f}" data-offset="{offset:.2f}"></circle>
        </svg>
        <div class="buy-gauge-val" style="color:{sig["color"]};"><b class="buy-gauge-num" data-target="{sig["pct"]}">0%</b><small>구매지수</small></div>
      </div>
      <div>
        <span class="buy-signal-tag" style="background:{sig["bg"]}; color:{sig["color"]};">{esc(sig["label"])}</span>
        <div class="buy-signal-note">{esc(sig["sub"])}<div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:6px;"><span style="background:#ccfbf1; color:#0f766e; padding:1px 7px; border-radius:999px; font-size:10.5px; font-weight:700;">● 80%↑ 추천</span><span style="background:#fef3c7; color:#b45309; padding:1px 7px; border-radius:999px; font-size:10.5px; font-weight:700;">● 65~79% 조건부</span><span style="background:#fee2e2; color:#dc2626; padding:1px 7px; border-radius:999px; font-size:10.5px; font-weight:700;">● 65%↓ 보류</span></div></div>
      </div>
      <script>
        (function(){{
          var ring = document.currentScript.parentElement.querySelector('.buy-gauge-ring');
          var num = document.currentScript.parentElement.querySelector('.buy-gauge-num');
          if (!ring || !num) return;
          var target = Number(num.getAttribute('data-target') || 0);
          var dest = ring.getAttribute('data-offset');
          requestAnimationFrame(function(){{
            requestAnimationFrame(function(){{ ring.style.strokeDashoffset = dest; }});
          }});
          var start = performance.now(), dur = 780;
          function tick(now){{
            var t = Math.min(1, (now - start) / dur);
            var ease = 1 - Math.pow(1 - t, 3);
            num.textContent = Math.round(target * ease) + '%';
            if (t < 1) requestAnimationFrame(tick);
          }}
          requestAnimationFrame(tick);
        }})();
      </script>
    </div>'''


def render_card_links(p):
    lk = p.get("links") or {}
    pills = []
    if lk.get("coupang"):
        pills.append(f'<a href="{esc(lk["coupang"])}" target="_blank" rel="nofollow sponsored noopener" class="mall-pill cp">쿠팡 ↗</a>')
    nv = naver_aff_url(lk)
    if nv:
        pills.append(f'<a href="{esc(nv)}" target="_blank" rel="nofollow sponsored noopener" class="mall-pill">네이버 ↗</a>')
    if lk.get("toss"):
        pills.append(f'<a href="{esc(lk["toss"])}" target="_blank" rel="nofollow sponsored noopener" class="mall-pill toss">토스쇼핑 ↗</a>')
    lp_lbl = lk.get("linkpriceLabel") or "제휴몰"
    if lk.get("linkprice"):
        pills.append(f'<a href="{esc(lk["linkprice"])}" target="_blank" rel="nofollow sponsored noopener" class="mall-pill">{esc(lp_lbl)} ↗</a>')
    ap_lbl = lk.get("adpickLabel") or "오픈마켓"
    if lk.get("adpick") and not (lk.get("linkprice") and ap_lbl == lp_lbl):
        pills.append(f'<a href="{esc(lk["adpick"])}" target="_blank" rel="nofollow sponsored noopener" class="mall-pill">{esc(ap_lbl)} ↗</a>')
    return f'<div class="card-links">{"".join(pills)}</div>' if pills else ""


def recent_price_drop(p):
    """Return (drop_amt, prev_price, drop_at_short) if price dropped within the last 72 hours."""
    try:
        amt = int(p.get("priceDropAmount") or 0)
    except Exception:
        amt = 0
    prev = str(p.get("prevCoupangPrice") or "").strip()
    at_str = str(p.get("priceDropAt") or "").strip()
    if amt <= 0 or not prev or not at_str:
        return None
    try:
        dt = datetime.strptime(at_str[:16], "%Y-%m-%d %H:%M")
        if (datetime.now() - dt).total_seconds() > 72 * 3600:
            return None
    except Exception:
        pass
    return (amt, prev, fmt_checked(at_str))


def get_best_offer(p):
    """Return (price_str, mall_label, is_coupang, checked_str) for the lowest priced linked mall."""
    lk = p.get("links") or {}
    cands = []
    def _num(v):
        ds = re.sub(r"[^\d]", "", str(v or ""))
        return int(ds) if ds else 0
    if lk.get("coupang") and _num(p.get("coupangPrice")):
        cands.append((_num(p.get("coupangPrice")), str(p.get("coupangPrice")), "쿠팡", True, fmt_checked(p.get("priceCheckedAt"))))
    for pk, default_lbl in (("naver", "네이버"), ("toss", "토스쇼핑"), ("linkprice", "제휴몰"), ("adpick", "오픈마켓")):
        has_link = bool(naver_aff_url(lk)) if pk == "naver" else bool(lk.get(pk))
        pv = str(lk.get(f"{pk}Price") or "").strip()
        if has_link and _num(pv):
            lbl = lk.get(f"{pk}Label") or default_lbl
            pd = str(lk.get(f"{pk}PriceDate") or "").strip() or fmt_checked(p.get("priceCheckedAt"))
            cands.append((_num(pv), pv, lbl, False, pd))
    if not cands:
        fallback = str(p.get("coupangPrice") or p.get("msrp") or "")
        return (fallback, "쿠팡", True, fmt_checked(p.get("priceCheckedAt")))
    cands.sort(key=lambda t: t[0])
    _, pstr, lbl, is_cp, chk = cands[0]
    return (pstr, lbl, is_cp, chk)


def render_price_block(p, mode="card"):
    best_p, best_lbl, is_cp, best_chk = get_best_offer(p)
    msrp = p.get("msrp", "")
    pct = discount_pct(msrp, best_p)
    # On cards, show clean date-only ("12.02 확인") to avoid repetitive minute stamps; hero/detail keep full time
    checked_disp = best_chk[:5] if (mode == "card" and len(best_chk) >= 5) else best_chk
    rk_label = "로켓배송" if mode == "hero" else "로켓"
    rk = f'<span class="rocket-tag">{rk_label}</span>' if (is_cp and p.get("isRocket")) else ""
    now_cls = "price-now hero-lg" if mode == "hero" else "price-now"
    msrp_html = f'<span class="price-msrp">{esc(msrp)}</span>' if pct > 0 else ""
    pct_html = f'<span class="discount-pill">{pct}%↓</span>' if pct > 0 else ""
    drop = recent_price_drop(p)
    drop_html = f'<span class="discount-pill" style="background:#fee2e2;color:#dc2626;">▼ {drop[0]:,}원</span>' if drop else ""
    mall_prefix = f'{esc(best_lbl)} 최저 · ' if not is_cp else ''
    chk_html = f'<span class="checked-at">{mall_prefix}{esc(checked_disp)} 확인</span>' if (mall_prefix or checked_disp) else ""
    return (
        f'<div class="price-block">'
        f'<div class="price-line">{msrp_html}<strong class="{now_cls}">{esc(best_p)}</strong>{pct_html}{drop_html}{rk}</div>'
        f'{chk_html}'
        f'</div>'
    )

def layout(site, title, desc, body_html, canonical_path="/", ld_json=None, body_cls=""):
    base = site["baseUrl"].rstrip("/")
    canonical = base + canonical_path
    ld_tag = f'<script type="application/ld+json">{json.dumps(ld_json, ensure_ascii=False)}</script>' if ld_json else ""
    b_attr = f' class="{esc(body_cls)}"' if body_cls else ""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{esc(canonical)}" />
  <link rel="icon" type="image/png" href="/assets/favicon.png" />
  <meta name="google-site-verification" content="Jf1EddXbU1SasXWr0PgY8LExEmYtsbLtgVSDlVWWygU" />
  <meta name="naver-site-verification" content="b598a7a58fd88c54d1255d2460d2e2f1af23650e" />
  <script>(function(){{try{{if(navigator.webdriver||localStorage.getItem('sk_ignore')==='1'){{var ob=navigator.sendBeacon&&navigator.sendBeacon.bind(navigator);if(ob)navigator.sendBeacon=function(u,d){{return String(u).indexOf('cloudflareinsights')!==-1?true:ob(u,d);}};var of=window.fetch;if(of)window.fetch=function(u,o){{return String(u&&u.url||u).indexOf('cloudflareinsights')!==-1?Promise.resolve(new Response('',{{status:204}})):of.apply(this,arguments);}};document.addEventListener('DOMContentLoaded',function(){{document.querySelectorAll('script[src*="cloudflareinsights"]').forEach(function(s){{s.remove();}});}});}}}}catch(e){{}}}})();</script>
  <script>(function(){{try{{if(/[?&](bot|sk_ignore)=1/.test(location.search)){{try{{localStorage.setItem('sk_ignore','1');}}catch(e){{}}return;}}if(navigator.webdriver||/HeadlessChrome|PhantomJS|Puppeteer|Playwright/i.test(navigator.userAgent||'')||localStorage.getItem('sk_ignore')==='1'||location.pathname.indexOf('/admin')===0)return;window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}window.gtag=gtag;gtag('js',new Date());gtag('config','G-3MNLPHVXXV');var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id=G-3MNLPHVXXV';document.head.appendChild(s);document.addEventListener('click',function(ev){{var a=ev.target&&ev.target.closest?ev.target.closest('a[rel~="sponsored"]'):null;if(!a||!a.href)return;var h='';try{{h=new URL(a.href).hostname;}}catch(e){{}}gtag('event','affiliate_click',{{link_host:h,link_url:a.href,page_path:location.pathname,link_text:(a.textContent||'').trim().slice(0,40)}});}},true);}}catch(e){{}}}})();</script>
  <link rel="stylesheet" as="style" crossorigin href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
  <style>{CSS}</style>
  {ld_tag}
</head>
<body{b_attr}>
  <header>
    <div class="wrap head-in">
      <a href="/" class="brand">{BRAND_LOGO_HTML}<span>{esc(site["name"])} <small>{esc(site["englishName"])}</small></span></a>
      <nav>
        <a href="/">리뷰 전체</a>
        <a href="/about/">편집 원칙</a>
        <a href="/privacy/">개인정보처리방침</a>
        <a href="/contact/">제보 · 문의</a>
        <span aria-hidden="true" style="width:1px; height:12px; background:#d4d4d8; align-self:center; flex-shrink:0;"></span>
        <a href="/admin/" rel="nofollow" style="color:#71717a;">관리자</a>
      </nav>
    </div>
  </header>
  <main class="wrap">{body_html}</main>
  <footer>
    <div class="wrap foot-in">
      <div><strong>{esc(site["name"])} ({esc(site["englishName"])})</strong> · {esc(site["tagline"])}</div>
      <div><a href="/about/">편집 원칙</a> · <a href="/privacy/">개인정보처리방침</a> · <a href="/contact/">문의</a> · <a href="/admin/" rel="nofollow">관리자</a></div>
    </div>
    <div class="wrap" style="margin-top:8px; font-size:11.5px; color:#a1a1aa;">{esc(site["ftcNotice"])}</div>
  </footer>
</body>
</html>"""

def build():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)
    site = data["site"]
    cats = {c["id"]: c for c in data["categories"]}
    all_products = data["products"]

    def has_affiliate_link(p):
        lk = p.get("links") or {}
        return any([
            str(lk.get("coupang") or "").strip(),
            naver_aff_url(lk),
            str(lk.get("toss") or "").strip(),
            str(lk.get("linkprice") or "").strip(),
            str(lk.get("adpick") or "").strip(),
        ])

    # Publish gate (single choke point, applies no matter who registered the product):
    # 1) must have a verified imageUrl, 2) must have at least one affiliate link.
    # Products failing the gate stay in products.json but are NOT rendered; they appear
    # automatically on the next build once a link is attached (add_affiliate_link triggers a build).
    held = [p for p in all_products if not has_affiliate_link(p)]
    for p in held:
        print(f"[HELD-NO-AFFILIATE] {p.get('id')} {p.get('title')} -> not published until an affiliate link exists")
    all_products = [p for p in all_products if not p.get("hidden")]
    products = [p for p in all_products
                if str(p.get("imageUrl") or "").strip().startswith("http") and has_affiliate_link(p)]
    if not products:
        products = [p for p in all_products if has_affiliate_link(p)] or all_products

    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST, exist_ok=True)
    if os.path.exists(ASSETS_DIR):
        shutil.copytree(ASSETS_DIR, os.path.join(DIST, "assets"))

    # Featured Hero: pick latest product with strong/pick badge (never 'cond' conditional)
    feat = next((p for p in products if p.get("badgeType") in ("strong", "pick")), products[0])
    fc = cats.get(feat["category"], {"name": feat["category"]})
    feat_price_html = render_price_block(feat, mode="hero")
    feat_img = f'<img src="{esc(feat["imageUrl"])}" alt="{esc(feat["modelName"])}" />' if feat.get("imageUrl") else ""
    last_sync_short = fmt_checked(site.get("lastPriceSync") or feat.get("priceCheckedAt")) or "매일"
    stat_first = f'<strong>{len(products)}건</strong><span>교차 검증 완료</span>' if len(products) >= 30 else '<strong>단점 우선</strong><span>실구매 불만 검증</span>'

    cat_btns = ['<button class="tab active" onclick="filterCat(\'all\', this)">전체</button>'] + [
        f'<button class="tab" onclick="filterCat(\'{esc(c["id"])}\', this)">{esc(c["name"])}</button>'
        for c in data["categories"]
    ]

    preferred_tags = ["재택·작업 효율", "1만원대 가성비", "1인 가구 필수", "겨울 방한"]
    present_tags = {t for p in products for t in p.get("tags", [])}
    active_tag_list = [t for t in preferred_tags if t in present_tags] + [
        t for t in sorted(present_tags) if t not in preferred_tags
    ]
    tag_btns = [
        f'<button class="tag-chip" onclick="filterTag(\'{esc(t)}\', this)">#{esc(t)}</button>'
        for t in active_tag_list
    ]

    cards = []
    for idx, p in enumerate(products):
        c = cats.get(p["category"], {"name": p["category"]})
        price_html = render_price_block(p, mode="card")
        img_tag = f'<img src="{esc(p["imageUrl"])}" alt="{esc(p["modelName"])}" loading="lazy" />' if p.get("imageUrl") else ""
        sig = compute_buy_signal(p)
        b_type = p.get("badgeType", "pick")
        b_cls = "vp-strong" if b_type == "strong" else ("vp-cond" if b_type == "cond" else "vp-pick")
        badge_html = f'<span class="verdict-pill {b_cls}">{esc(p.get("badge", "검증 완료"))}</span>'
        caution_html = f'<div class="caution-hook">{esc(p["cautionHook"])}</div>' if p.get("cautionHook") else ""
        tags_str = "|".join(p.get("tags", []))
        num_m = re.search(r"(\d+)", p["id"])
        code3 = num_m.group(1).zfill(3) if num_m else p["id"]
        code_int = str(int(num_m.group(1))) if num_m else code3
        search_txt = f'#{code3} {code3} {code_int} {p["id"]} {p["title"]} {p["brand"]} {p["modelName"]} {p.get("verdict","")} {tags_str}'.lower()
        hero_attr = ' data-hero="1" style="display:none;"' if p["id"] == feat["id"] else ''
        card_links_html = render_card_links(p)
        _pnum_s = re.sub(r"[^\d]", "", str(p.get("coupangPrice") or p.get("msrp") or ""))
        _pnum_v = int(_pnum_s) if _pnum_s else 0
        _disc_v = discount_pct(p.get("msrp"), p.get("coupangPrice"))
        _drop_info = recent_price_drop(p)
        _drop_v = _drop_info[0] if _drop_info else 0
        _corner_badge = '<span class="thumb-corner-badge">▼ 인하</span>' if _drop_v > 0 else ''
        _brand_txt = str(p.get("brand") or "").strip()
        _brand_html = f'<div style="font-size:11.5px; color:#71717a; font-weight:600; margin-bottom:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{esc(_brand_txt)}</div>' if _brand_txt else ''
        cards.append(f"""
        <article class="card"{hero_attr} data-idx="{idx}" data-price="{_pnum_v}" data-discount="{_disc_v}" data-drop="{_drop_v}" data-code="{esc(code3)}" data-code-int="{esc(code_int)}" data-url="/p/{esc(p["slug"])}/" data-cat="{esc(p["category"])}" data-tags="{esc(tags_str)}" data-search="{esc(search_txt)}">
          <a href="/p/{esc(p["slug"])}/" class="card-thumb">{_corner_badge}{img_tag}</a>
          <div class="card-body">
            <div class="card-top"><span><span class="num-pill">#{esc(code3)}</span>{esc(c["name"])} · {esc(p["releaseDate"])}</span>{badge_html}</div>
            {_brand_html}
            <h2><a href="/p/{esc(p["slug"])}/">{esc(p["title"])}</a></h2>
            <p class="card-desc">{esc(p.get("verdict", ""))}</p>
            {caution_html}
            <div class="card-foot">
              {price_html}
              <a href="/p/{esc(p["slug"])}/" class="card-read">분석 보기</a>
            </div>
            {card_links_html}
          </div>
        </article>""")

    feat_num_m = re.search(r"(\d+)", feat["id"])
    feat_code3 = feat_num_m.group(1).zfill(3) if feat_num_m else feat["id"]

    # Main-page price-drop strip (top 3 biggest recent drops)
    _all_drops = [(recent_price_drop(x), x) for x in products if x["id"] != feat["id"]]
    _all_drops = [(dr, x) for dr, x in _all_drops if dr]
    _all_drops.sort(key=lambda t: t[0][0], reverse=True)
    drop_count_total = sum(1 for x in products if recent_price_drop(x))
    _drop_strip_cards = []
    for _di, (dr, r) in enumerate(_all_drops):
        r_img = f'<img src="{esc(r["imageUrl"])}" alt="{esc(r["modelName"])}" loading="lazy" />' if r.get("imageUrl") else ""
        _init_hide = ' style="background:#fff; border-color:#fee2e2; display:none;"' if _di >= 3 else ' style="background:#fff; border-color:#fee2e2;"'
        _drop_strip_cards.append(f'''
            <a href="/p/{esc(r["slug"])}/" class="rel-card drop-slide"{_init_hide}>
              <div class="rel-thumb">{r_img}</div>
              <div class="rel-body">
                <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                  <span style="font-size:11px; color:#dc2626; font-weight:700;">▼ {dr[0]:,}원 인하</span>
                  <span style="font-size:10.5px; color:#71717a; font-weight:600;">{esc(cats.get(r["category"], {"name": r["category"]})["name"])}</span>
                </div>
                <div class="rel-title">{esc(r["title"])}</div>
                <div class="rel-price">{esc(r.get("coupangPrice") or r.get("msrp",""))}</div>
              </div>
            </a>''')
    _drop_pages = max(1, (len(_all_drops) + 2) // 3)
    _drop_nav = f'''<div style="display:flex; align-items:center; justify-content:center; gap:8px; margin-top:12px;">
            <button type="button" class="drop-nav-btn" onclick="shiftDropPage(-1)" aria-label="이전 상품" style="width:28px; height:28px; border-radius:999px; border:1px solid #fca5a5; background:#fff; color:#dc2626; font-weight:800; cursor:pointer; line-height:1;">‹</button>
            <span id="dropPageInfo" style="font-size:12px; color:#7f1d1d; font-weight:700; min-width:36px; text-align:center;">1 / {_drop_pages}</span>
            <button type="button" class="drop-nav-btn" onclick="shiftDropPage(1)" aria-label="다음 상품" style="width:28px; height:28px; border-radius:999px; border:1px solid #fca5a5; background:#fff; color:#dc2626; font-weight:800; cursor:pointer; line-height:1;">›</button>
          </div>''' if len(_all_drops) > 1 else ""
    drop_strip_html = f'''
    <section id="dropStripSec" style="margin:6px 0 26px; padding:16px 18px; background:#fef2f2; border:1px solid #fecaca; border-radius:14px;">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:12px; gap:8px; flex-wrap:wrap;">
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <span style="display:inline-block; padding:3px 8px; border-radius:999px; background:#dc2626; color:#fff; font-size:11px; font-weight:700; letter-spacing:0.02em;">PRICE DROP</span>
          <h2 style="margin:0; font-size:16px; font-weight:800; letter-spacing:-0.02em; color:#7f1d1d;">📉 최근 가격 내려간 신상</h2>
        </div>
        <button type="button" class="tag-chip" onclick="toggleQuick('drop')" style="font-size:11.5px; padding:4px 10px; background:#fff; border-color:#fca5a5; color:#dc2626;">전체 {drop_count_total}건 보기 →</button>
      </div>
      <div class="rel-grid">{"".join(_drop_strip_cards)}</div>
      {_drop_nav}
    </section>''' if _drop_strip_cards else ""

    index_body = f"""
    <section class="manifesto">
      <div style="display:flex; align-items:center; gap:14px;">
        {MAGPIE_HERO_HTML}
        <div>
          <h1>요즘 뜬 신제품, 사도 될 이유보다 <em>망설일 이유</em>부터 찾습니다.</h1>
          <p>출시 직후 신상의 스펙 · 매체 평가 · 실구매자 불만을 교차 검증해 살 만한 기준만 남깁니다.</p>
        </div>
      </div>
      <div class="stat-strip">
        <div class="stat-item">{stat_first}</div>
        <div class="stat-item"><strong style="color:#dc2626;">{drop_count_total}건</strong><span>최근 가격 인하</span></div>
        <div class="stat-item"><strong>{esc(last_sync_short)}</strong><span>최근 쿠팡가 확인</span></div>
      </div>
    </section>

    <section class="bar" style="padding-bottom:10px; margin-top:4px;">
      <div class="tabs">{"".join(cat_btns)}</div>
      <div class="search-box">
        {SVG_SEARCH}
        <input id="q" placeholder="번호(예: 008) · 제품명 · 브랜드 검색" oninput="applyFilter()" onkeydown="if(event.key==='Enter')openExactMatch()" />
      </div>
    </section>
    <div class="tag-bar">
      <span style="font-size:12px; color:#71717a; font-weight:600; margin-right:4px;">빠른 보기:</span>
      <label class="tag-chip quick-chip" data-q="drop" style="cursor:pointer; display:inline-flex; align-items:center; gap:5px;"><input type="checkbox" id="chkDrop" onchange="syncQuickChecks()" style="margin:0; accent-color:#18181b; cursor:pointer;" />📉 가격 인하만</label>
      <label class="tag-chip quick-chip" data-q="u30" style="cursor:pointer; display:inline-flex; align-items:center; gap:5px;"><input type="checkbox" id="chkU30" onchange="syncQuickChecks()" style="margin:0; accent-color:#18181b; cursor:pointer;" />💸 3만원 이하</label>
      <label class="tag-chip quick-chip" data-q="disc" style="cursor:pointer; display:inline-flex; align-items:center; gap:5px;"><input type="checkbox" id="chkDisc" onchange="toggleSortDisc(this.checked)" style="margin:0; accent-color:#18181b; cursor:pointer;" />🔥 할인율 높은순</label>
      <span style="width:1px; height:14px; background:#e4e4e7; margin:0 4px; flex-shrink:0;"></span>
      {"".join(tag_btns)}
    </div>

    <section id="heroSec" class="hero-sec">
      <div class="hero-card">
        <div>
          <div class="kicker">EDITOR'S PICK · #{esc(feat_code3)} · {esc(fc["name"])} · {esc(feat.get("badge", "추천"))}</div>
          <h2 style="margin:0 0 12px; font-size:25px; line-height:1.35; letter-spacing:-0.03em; font-weight:800;"><a href="/p/{esc(feat["slug"])}/">{esc(feat["title"])}</a></h2>
          <p class="hero-verdict">{esc(feat.get("verdict", ""))}</p>
          {f'<div class="caution-hook" style="display:inline-block;">{esc(feat["cautionHook"])}</div>' if feat.get("cautionHook") else ''}
          <div class="hero-meta" style="align-items:flex-end;">
            {feat_price_html}
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
            <a href="/p/{esc(feat["slug"])}/" class="btn-primary">전문 분석 읽기 {SVG_ARROW}</a>
            {f'<a href="{esc(feat["links"]["coupang"])}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline">쿠팡 {SVG_ARROW}</a>' if feat.get("links",{}).get("coupang") else ''}
            {f'<a href="{esc(naver_aff_url(feat.get("links")))}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline">네이버 {SVG_ARROW}</a>' if naver_aff_url(feat.get("links")) else ''}
            {f'<a href="{esc(feat["links"]["toss"])}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline" style="border-color:#99f6e4; color:#0f766e;">토스쇼핑 {SVG_ARROW}</a>' if feat.get("links",{}).get("toss") else ''}
            {f'<a href="{esc(feat["links"]["linkprice"])}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline">{esc(feat["links"].get("linkpriceLabel") or "제휴몰")} {SVG_ARROW}</a>' if feat.get("links",{}).get("linkprice") else ''}
            {f'<a href="{esc(feat["links"]["adpick"])}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline">{esc(feat["links"].get("adpickLabel") or "제휴특가")} {SVG_ARROW}</a>' if feat.get("links",{}).get("adpick") and not (feat.get("links",{}).get("linkprice") and (feat.get("links",{}).get("adpickLabel") or "제휴특가") == (feat.get("links",{}).get("linkpriceLabel") or "제휴몰")) else ''}
          </div>
        </div>
        <a href="/p/{esc(feat["slug"])}/" class="hero-img">{feat_img}</a>
      </div>
    </section>
    <div style="font-size:11.5px; color:#a1a1aa; margin:-4px 0 14px;">페이지 내 제휴 링크를 통해 구매 시 소정의 수수료를 제공받을 수 있으며, 판매가는 실시간 변동됩니다.</div>
    {drop_strip_html}
    <div id="filterBanner" style="display:none; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; margin:4px 0 14px; padding:10px 14px; background:#f4f4f5; border:1px solid #e4e4e7; border-radius:10px;">
      <span id="filterBannerText" style="font-size:13px; font-weight:700; color:#18181b;"></span>
      <button type="button" onclick="resetFilters()" class="btn-outline" style="cursor:pointer; padding:6px 12px; font-size:12.5px; background:#fff;">← 전체 화면으로 돌아가기</button>
    </div>

    <section id="grid" class="grid">{"".join(cards)}</section>
    <div id="emptyState" style="display:none; text-align:center; padding:48px 16px; color:#71717a; border:1px dashed #e4e4e7; border-radius:12px; margin-bottom:24px;">
      <p style="margin:0 0 12px; font-size:14px;">조건에 맞는 상품이 없습니다.</p>
      <button type="button" onclick="resetFilters()" class="btn-outline" style="cursor:pointer;">전체 상품 보기</button>
    </div>

    <script>
      let dropPage = 0;
      let dropPaused = false;
      function getDropPerPage() {{
        if (window.innerWidth <= 640) return 1;
        if (window.innerWidth <= 860) return 2;
        return 3;
      }}
      function renderDropPage() {{
        const slides = Array.from(document.querySelectorAll('#dropStripSec .drop-slide'));
        if (!slides.length) return;
        const per = getDropPerPage();
        const totalP = Math.max(1, Math.ceil(slides.length / per));
        dropPage = ((dropPage % totalP) + totalP) % totalP;
        const start = dropPage * per;
        slides.forEach((el, i) => {{
          el.style.display = (i >= start && i < start + per) ? 'flex' : 'none';
        }});
        const info = document.getElementById('dropPageInfo');
        if (info) info.textContent = (dropPage + 1) + ' / ' + totalP;
      }}
      function shiftDropPage(delta) {{
        dropPage += delta;
        renderDropPage();
      }}
      (function() {{
        const sec = document.getElementById('dropStripSec');
        if (!sec) return;
        sec.addEventListener('mouseenter', () => {{ dropPaused = true; }});
        sec.addEventListener('mouseleave', () => {{ dropPaused = false; }});
        let tx = 0, ty = 0;
        sec.addEventListener('touchstart', (e) => {{
          if (e.touches && e.touches[0]) {{
            tx = e.touches[0].clientX;
            ty = e.touches[0].clientY;
            dropPaused = true;
          }}
        }}, {{ passive: true }});
        sec.addEventListener('touchend', (e) => {{
          if (e.changedTouches && e.changedTouches[0]) {{
            const dx = e.changedTouches[0].clientX - tx;
            const dy = e.changedTouches[0].clientY - ty;
            if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) {{
              shiftDropPage(dx < 0 ? 1 : -1);
            }}
          }}
          dropPaused = false;
        }}, {{ passive: true }});
        let lastPer = getDropPerPage();
        window.addEventListener('resize', () => {{
          const curPer = getDropPerPage();
          if (curPer !== lastPer) {{
            lastPer = curPer;
            dropPage = 0;
            renderDropPage();
          }}
        }});
        renderDropPage();
        const totalSlides = sec.querySelectorAll('.drop-slide').length;
        if (totalSlides > 1) {{
          setInterval(() => {{
            if (!dropPaused && sec.style.display !== 'none' && totalSlides > getDropPerPage()) shiftDropPage(1);
          }}, 5000);
        }}
      }})();
      let activeCat = 'all';
      let activeTag = '';
      let chkDropOn = false;
      let chkU30On = false;
      let sortDisc = false;
      function toggleQuick(mode) {{
        const id = mode === 'drop' ? 'chkDrop' : 'chkU30';
        const cb = document.getElementById(id);
        if (cb) {{ cb.checked = !cb.checked; syncQuickChecks(); }}
      }}
      function syncQuickChecks() {{
        chkDropOn = !!(document.getElementById('chkDrop') && document.getElementById('chkDrop').checked);
        chkU30On = !!(document.getElementById('chkU30') && document.getElementById('chkU30').checked);
        const ld = document.querySelector('.quick-chip[data-q="drop"]');
        const lu = document.querySelector('.quick-chip[data-q="u30"]');
        if (ld) ld.classList.toggle('active', chkDropOn);
        if (lu) lu.classList.toggle('active', chkU30On);
        applyFilter();
      }}
      function toggleSortDisc(forceVal) {{
        sortDisc = (typeof forceVal === 'boolean') ? forceVal : !sortDisc;
        const cb = document.getElementById('chkDisc');
        if (cb && cb.checked !== sortDisc) cb.checked = sortDisc;
        const btn = document.querySelector('.quick-chip[data-q="disc"]');
        if (btn) btn.classList.toggle('active', sortDisc);
        const grid = document.getElementById('grid');
        if (!grid) return;
        const arr = Array.from(grid.querySelectorAll('.card'));
        arr.sort((a, b) => sortDisc
          ? (Number(b.dataset.discount || 0) - Number(a.dataset.discount || 0))
          : (Number(a.dataset.idx || 0) - Number(b.dataset.idx || 0)));
        arr.forEach(el => grid.appendChild(el));
        applyFilter();
      }}
      function setActiveTab(cat) {{
        activeCat = cat;
        document.querySelectorAll('.tab').forEach(b => {{
          const m = (b.getAttribute('onclick') || '').match(/'([^']+)'/);
          b.classList.toggle('active', !!(m && m[1] === cat));
        }});
      }}
      function setActiveTag(tag) {{
        activeTag = tag;
        document.querySelectorAll('.tag-chip').forEach(b => {{
          const m = (b.getAttribute('onclick') || '').match(/'([^']+)'/);
          b.classList.toggle('active', !!(tag && m && m[1] === tag));
        }});
      }}
      function filterCat(cat, btn) {{
        if (cat === 'all') {{
          resetFilters();
          return;
        }}
        setActiveTab(cat);
        if (activeTag) setActiveTag('');
        applyFilter();
      }}
      function filterTag(tag, btn) {{
        const next = (activeTag === tag) ? '' : tag;
        setActiveTag(next);
        if (next && activeCat !== 'all') setActiveTab('all');
        applyFilter();
      }}
      function resetFilters() {{
        document.getElementById('q').value = '';
        setActiveTab('all');
        setActiveTag('');
        chkDropOn = false;
        chkU30On = false;
        sortDisc = false;
        ['chkDrop', 'chkU30', 'chkDisc'].forEach(id => {{ const cb = document.getElementById(id); if (cb) cb.checked = false; }});
        document.querySelectorAll('.quick-chip').forEach(b => b.classList.remove('active'));
        const grid = document.getElementById('grid');
        if (grid) {{
          Array.from(grid.querySelectorAll('.card'))
            .sort((a, b) => Number(a.dataset.idx || 0) - Number(b.dataset.idx || 0))
            .forEach(el => grid.appendChild(el));
        }}
        applyFilter();
      }}
      function applyFilter() {{
        const raw = (document.getElementById('q').value || '').trim().toLowerCase();
        const q = raw.replace(/^#/, '');
        const isDefault = activeCat === 'all' && !activeTag && !chkDropOn && !chkU30On && !sortDisc && !q;
        const heroEl = document.getElementById('heroSec');
        if (heroEl) heroEl.style.display = isDefault ? '' : 'none';
        const dropEl = document.getElementById('dropStripSec');
        if (dropEl) dropEl.style.display = isDefault ? '' : 'none';
        const isNum = /^\d+$/.test(q);
        let shown = 0;
        document.querySelectorAll('#grid .card').forEach(el => {{
          if (isDefault && el.dataset.hero === '1') {{
            el.style.display = 'none';
            return;
          }}
          const okCat = activeCat === 'all' || el.dataset.cat === activeCat;
          const okTag = !activeTag || (el.dataset.tags || '').split('|').includes(activeTag);
          const okQuick = (!chkDropOn || Number(el.dataset.drop || 0) > 0)
            && (!chkU30On || (Number(el.dataset.price || 0) > 0 && Number(el.dataset.price || 0) <= 30000));
          const okQ = !q || (isNum ? (el.dataset.code === q.padStart(3, '0') || el.dataset.codeInt === String(parseInt(q, 10))) : el.dataset.search.includes(q));
          const vis = okCat && okTag && okQuick && okQ;
          el.style.display = vis ? 'flex' : 'none';
          if (vis) shown++;
        }});
        const emptyEl = document.getElementById('emptyState');
        if (emptyEl) emptyEl.style.display = shown === 0 ? 'block' : 'none';
        const fb = document.getElementById('filterBanner');
        const fbt = document.getElementById('filterBannerText');
        if (fb && fbt) {{
          if (isDefault) {{
            fb.style.display = 'none';
          }} else {{
            const parts = [];
            if (activeCat !== 'all') {{
              const tabBtn = document.querySelector('.tab.active');
              if (tabBtn) parts.push(tabBtn.textContent.trim());
            }}
            if (activeTag) parts.push('#' + activeTag);
            if (chkDropOn) parts.push('📉 가격 인하만');
            if (chkU30On) parts.push('💸 3만원 이하');
            if (sortDisc) parts.push('🔥 할인율 높은순');
            if (q) parts.push('검색: "' + raw + '"');
            fbt.textContent = (parts.length ? parts.join(' · ') + ' — ' : '') + shown + '건 표시 중';
            fb.style.display = 'flex';
          }}
        }}
      }}
      function openExactMatch() {{
        const visible = Array.from(document.querySelectorAll('#grid .card')).filter(el => el.style.display !== 'none');
        if (visible.length === 1 && visible[0].dataset.url) {{
          window.location.href = visible[0].dataset.url;
        }}
      }}
      (function() {{
        const params = new URLSearchParams(window.location.search);
        const cat = params.get('cat');
        const p = params.get('q');
        let changed = false;
        if (cat && document.querySelector(`.tab[onclick*="'${{cat}}'"]`)) {{
          setActiveTab(cat);
          changed = true;
        }}
        if (p) {{
          document.getElementById('q').value = p;
          changed = true;
        }}
        if (changed) applyFilter();
      }})();
    </script>"""

    with open(os.path.join(DIST, "index.html"), "w", encoding="utf-8") as f:
        f.write(layout(site, f'{site["name"]} ({site["englishName"]}) — 신제품 스펙·후기 교차 분석', site["tagline"], index_body, "/"))

    # Product Detail Pages (6-section expert layout)
    urls = [site["baseUrl"].rstrip("/") + "/"]
    for p in products:
        c = cats.get(p["category"], {"name": p["category"]})
        pdir = os.path.join(DIST, "p", p["slug"])
        os.makedirs(pdir, exist_ok=True)
        scores_html = "".join(f'<div class="score-chip">{esc(k)}<strong>{v} / 5.0</strong></div>' for k, v in p.get("scores", {}).items())
        specs_list = p.get("specs", [])
        specs_rows = "".join(
            f'<tr{(" class=" + chr(34) + "spec-extra" + chr(34) if idx >= 6 else "")}><th style="width:34%;">{esc(k)}</th><td>{esc(v)}</td></tr>'
            for idx, (k, v) in enumerate(specs_list)
        )
        specs_extra_cnt = max(0, len(specs_list) - 6)
        specs_toggle_html = (
            f'<button type="button" class="spec-toggle-btn" data-more="{specs_extra_cnt}" '
            f'onclick="var box=this.parentElement; var open=box.classList.toggle(\'specs-expanded\'); '
            f'this.textContent=open?\'▲ 핵심 스펙 접기\':\'▼ 나머지 \'+this.getAttribute(\'data-more\')+\'개 스펙 펼쳐보기\';">'
            f'▼ 나머지 {specs_extra_cnt}개 스펙 펼쳐보기</button>'
        ) if specs_extra_cnt > 0 else ""
        pros_li = "".join(f'<li>{SVG_CHECK}<span>{esc(x)}</span></li>' for x in p.get("buyerPros", []))
        cons_li = "".join(f'<li>{SVG_MINUS}<span>{esc(x)}</span></li>' for x in p.get("buyerCons", []))
        chk_li = "".join(f'<li><span class="chk-num">{str(i).zfill(2)}</span><span>{esc(x)}</span></li>' for i, x in enumerate(p.get("checkpoints", []), 1))
        alt_rows = "".join(
            f'<tr><td><strong>{esc(a[0])}</strong></td><td style="white-space:nowrap;">{esc((p.get("coupangPrice") or a[1]) if "본 제품" in str(a[0]) else a[1])}</td><td>{esc(a[2])}</td><td>{esc(a[3])}</td></tr>'
            for a in p.get("alternatives", [])
        )

        links = p.get("links", {})
        p_checked = fmt_checked(p.get("priceCheckedAt"))
        p_pct = discount_pct(p.get("msrp"), p.get("coupangPrice"))
        price_rows = []
        def _pnum(s):
            ds = re.sub(r"[^0-9]", "", str(s or ""))
            return int(ds) if ds else 0
        _all_p = {}
        if links.get("coupang") and _pnum(p.get("coupangPrice")):
            _all_p["coupang"] = _pnum(p.get("coupangPrice"))
        for _pk in ("naver", "toss", "linkprice", "adpick"):
            if (naver_aff_url(links) if _pk == "naver" else links.get(_pk)) and _pnum(links.get(f"{_pk}Price")):
                _all_p[_pk] = _pnum(links.get(f"{_pk}Price"))
        _min_p = min(_all_p.values()) if len(_all_p) >= 2 else 0
        def _price_display(plat_key, fallback="실시간 가격 확인"):
            pv = links.get(f"{plat_key}Price") or ""
            if not pv:
                return f'<span class="price-sub-note">{fallback}</span>'
            pd = links.get(f"{plat_key}PriceDate") or ""
            low = '<span class="discount-pill" style="background:#dcfce7;color:#15803d;">최저가</span>' if (_min_p and _all_p.get(plat_key) == _min_p) else ""
            dt = f'<span style="font-size:11px;color:#71717a;">{esc(pd)} 확인</span>' if pd else ""
            return f'<div style="display:flex;align-items:baseline;gap:6px;flex-wrap:wrap;justify-content:flex-end;"><strong style="font-size:16px;">{esc(pv)}</strong>{low}{dt}</div>'

        if links.get("coupang"):
            rk = '<span class="rocket-tag" style="margin-left:6px;">로켓배송</span>' if p.get("isRocket") else ""
            msrp_del = f'<span class="price-msrp">{esc(p.get("msrp"))}</span>' if p_pct > 0 else ""
            pct_tag = f'<span class="discount-pill">{p_pct}%↓</span>' if p_pct > 0 else ""
            cp_low = '<span class="discount-pill" style="background:#dcfce7;color:#15803d;">최저가</span>' if (_min_p and _all_p.get("coupang") == _min_p) else ""
            cp_is_min = (not _min_p) or (_all_p.get("coupang") == _min_p)
            cp_btn_txt = "최저가 보기" if cp_is_min else "가격 보기"
            price_rows.append(f'''<div class="price-item">
              <div class="price-item-left">
                <div><strong>쿠팡</strong>{rk}</div>
                <span style="font-size:12px; color:#71717a;">와우 무료배송 · 익일 도착 · 간편 반품{f" · {esc(p_checked)} 확인" if p_checked else ""}</span>
              </div>
              <div class="price-item-right">
                <div style="display:flex; align-items:baseline; gap:6px;">{msrp_del}<strong style="font-size:16px;">{esc(p.get("coupangPrice") or "실시간 확인")}</strong>{pct_tag}{cp_low}</div>
                <a href="{esc(links["coupang"])}" target="_blank" rel="nofollow sponsored noopener" class="btn-primary price-cta">{cp_btn_txt} {SVG_ARROW}</a>
              </div>
            </div>''')
        if naver_aff_url(links):
            price_rows.append(f'''<div class="price-item">
              <div class="price-item-left">
                <div><strong>네이버 쇼핑</strong></div>
                <span style="font-size:12px; color:#71717a;">네이버페이 기본·멤버십 추가 적립 · 스토어별 비교</span>
              </div>
              <div class="price-item-right">
                {_price_display("naver")}
                <a href="{esc(naver_aff_url(links))}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline price-cta">가격 확인 {SVG_ARROW}</a>
              </div>
            </div>''')
        if links.get("toss"):
            price_rows.append(f'''<div class="price-item">
              <div class="price-item-left">
                <div><strong>토스쇼핑</strong><span class="verdict-pill vp-pick" style="margin-left:6px;">특가 · 적립</span></div>
                <span style="font-size:12px; color:#71717a;">토스페이 결제 할인 · 포인트 적립 · 공동구매 특가</span>
              </div>
              <div class="price-item-right">
                {_price_display("toss")}
                <a href="{esc(links["toss"])}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline price-cta">가격 확인 {SVG_ARROW}</a>
              </div>
            </div>''')
        if links.get("linkprice"):
            lp_label = links.get("linkpriceLabel") or "제휴 온라인몰"
            price_rows.append(f'''<div class="price-item">
              <div class="price-item-left">
                <div><strong>{esc(lp_label)}</strong></div>
                <span style="font-size:12px; color:#71717a;">카드사 즉시할인 · 무이자 할부 · 제휴 포인트 적립</span>
              </div>
              <div class="price-item-right">
                {_price_display("linkprice")}
                <a href="{esc(links["linkprice"])}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline price-cta">가격 확인 {SVG_ARROW}</a>
              </div>
            </div>''')
        if links.get("adpick"):
            ap_label = links.get("adpickLabel") or "오픈마켓 제휴몰"
            price_rows.append(f'''<div class="price-item">
              <div class="price-item-left">
                <div><strong>{esc(ap_label)}</strong></div>
                <span style="font-size:12px; color:#71717a;">장바구니·카드 쿠폰 할인 · 멤버십 추가 혜택</span>
              </div>
              <div class="price-item-right">
                {_price_display("adpick")}
                <a href="{esc(links["adpick"])}" target="_blank" rel="nofollow sponsored noopener" class="btn-outline price-cta">가격 확인 {SVG_ARROW}</a>
              </div>
            </div>''')
        if links.get("official"):
            price_rows.append(f'''<div class="price-item">
              <div class="price-item-left">
                <div><strong>공식몰</strong></div>
                <span style="font-size:12px; color:#71717a;">정품 보증 · 제조사 공식 A/S</span>
              </div>
              <div class="price-item-right">
                <strong style="font-size:15px;">{esc(p.get("msrp", "-"))}</strong>
                <a href="{esc(links["official"])}" target="_blank" rel="nofollow noopener" class="btn-outline price-cta">가격 확인 {SVG_ARROW}</a>
              </div>
            </div>''')

        src_li = "".join(f'<li><a href="{esc(s["url"])}" target="_blank" rel="nofollow noopener" style="text-decoration:underline; color:#3f3f46;">{esc(s["name"])}</a></li>' for s in p.get("sources", []))

        # 1. Top Quick-Buy Price Bar (supports Coupang, Naver, LinkPrice, AdPick, Official)
        quick_buy_html = ""
        sticky_bar_html = ""
        primary_url = ""
        primary_cta = ""
        primary_sticky_cta = ""
        primary_note = ""
        if links.get("coupang"):
            primary_url = links["coupang"]
            primary_cta = "쿠팡에서 가격·후기·재고 보기"
            primary_sticky_cta = "가격·후기 보기"
            primary_note = "쿠팡 파트너스 활동으로 소정의 수수료를 제공받을 수 있으며, 가격은 실시간 변동됩니다."
        elif links.get("naver"):
            primary_url = links["naver"]
            primary_cta = "네이버에서 가격·후기·재고 보기"
            primary_sticky_cta = "가격·후기 보기"
            primary_note = "네이버 쇼핑 커넥트 등 제휴 링크를 통해 소정의 수수료를 제공받을 수 있으며, 가격은 실시간 변동됩니다."
        elif links.get("linkprice"):
            lp_nm = links.get("linkpriceLabel") or "제휴몰"
            primary_url = links["linkprice"]
            primary_cta = f"{lp_nm} 실시간 가격·재고 보기"
            primary_sticky_cta = f"{lp_nm} 보기"
            primary_note = "제휴 마케팅 링크를 통해 소정의 수수료를 제공받을 수 있으며, 가격은 실시간 변동됩니다."
        elif links.get("adpick"):
            ap_nm = links.get("adpickLabel") or "오픈마켓"
            primary_url = links["adpick"]
            primary_cta = f"{ap_nm} 실시간 가격·재고 보기"
            primary_sticky_cta = f"{ap_nm} 보기"
            primary_note = "제휴 마케팅 링크를 통해 소정의 수수료를 제공받을 수 있으며, 가격은 실시간 변동됩니다."
        elif links.get("official"):
            primary_url = links["official"]
            primary_cta = "공식몰 가격·옵션 보기"
            primary_sticky_cta = "공식몰 보기"
            primary_note = "제조사·브랜드 공식 판매처 기준이며, 가격은 실시간 변동됩니다."

        if primary_url:
            qb_price = render_price_block(p, mode="hero")
            quick_buy_html = f'''
            <div class="quick-buy">
              {qb_price}
              <div class="quick-buy-actions">
                <a href="{esc(primary_url)}" target="_blank" rel="nofollow sponsored noopener" class="btn-primary">{esc(primary_cta)} {SVG_ARROW}</a>
                <a href="#price-compare" class="btn-outline">판매처 비교</a>
              </div>
              <div style="width:100%; font-size:11px; color:#a1a1aa; border-top:1px solid #f4f4f5; padding-top:8px; margin-top:2px;">{esc(primary_note)}</div>
            </div>'''
            _bp, _blbl, _bcp, _bchk = get_best_offer(p)
            st_pct_v = discount_pct(p.get("msrp"), _bp)
            st_pct = f'<span class="discount-pill">{st_pct_v}%↓</span>' if st_pct_v > 0 else ""
            st_rk = '<span class="rocket-tag">로켓</span>' if (_bcp and p.get("isRocket") and links.get("coupang")) else ""
            sticky_bar_html = f'''
            <div class="mobile-sticky-bar">
              <div style="display:flex; flex-direction:column; gap:2px;">
                <div style="display:flex; align-items:baseline; gap:5px;">
                  <strong style="font-size:16px;">{esc(_bp)}</strong>{st_pct}{st_rk}
                </div>
                <span class="checked-at">{f"{esc(_blbl)} 최저 · " if not _bcp else ""}{f"{esc(_bchk)} 확인" if _bchk else "실시간 가격"}</span>
              </div>
              <a href="{esc(primary_url)}" target="_blank" rel="nofollow sponsored noopener" class="btn-primary" style="padding:9px 16px; white-space:nowrap;">{esc(primary_sticky_cta)} {SVG_ARROW}</a>
            </div>'''

        # 2. FAQ Section
        faqs = p.get("faqs") or []
        faq_section_html = ""
        if faqs:
            faq_items = "".join(
                f'<details class="faq-item"{" open" if idx == 0 else ""}><summary>Q. {esc(q)}</summary><div class="faq-ans">{esc(a)}</div></details>'
                for idx, (q, a) in enumerate(faqs)
            )
            faq_section_html = f'''
            <h2 class="sec-h">5. 구매 전 자주 묻는 질문 (FAQ)</h2>
            <div class="faq-list">{faq_items}</div>'''

        # 3. Related Reviews (same category first, up to 3)
        others = [x for x in products if x["id"] != p["id"]]
        others.sort(key=lambda x: (0 if x["category"] == p["category"] else 1))
        rel_cards = []
        for r in others[:3]:
            r_pct = discount_pct(r.get("msrp"), r.get("coupangPrice"))
            r_pct_html = f'<span class="discount-pill">{r_pct}%↓</span>' if r_pct > 0 else ""
            r_img = f'<img src="{esc(r["imageUrl"])}" alt="{esc(r["modelName"])}" loading="lazy" />' if r.get("imageUrl") else ""
            rel_cards.append(f'''
            <a href="/p/{esc(r["slug"])}/" class="rel-card">
              <div class="rel-thumb">{r_img}</div>
              <div class="rel-body">
                <span style="font-size:11px; color:#71717a; font-weight:600;">{esc(cats.get(r["category"], {"name": r["category"]})["name"])}</span>
                <div class="rel-title">{esc(r["title"])}</div>
                <div class="rel-price">{esc(r.get("coupangPrice") or r.get("msrp",""))}{r_pct_html}</div>
              </div>
            </a>''')
        related_html = f'''
        <h2 class="sec-h">함께 비교해 본 검증 신제품</h2>
        <div class="rel-grid">{"".join(rel_cards)}</div>''' if rel_cards else ""
        # 3-2. Recent price-drop recommendations (reuse exact .rel-grid CSS)
        drop_cands = [(recent_price_drop(x), x) for x in others if x["id"] not in {r["id"] for r in others[:3]}]
        drop_cands = [(dr, x) for dr, x in drop_cands if dr]
        drop_cands.sort(key=lambda t: t[0][0], reverse=True)
        drop_cards = []
        for dr, r in drop_cands[:3]:
            r_img = f'<img src="{esc(r["imageUrl"])}" alt="{esc(r["modelName"])}" loading="lazy" />' if r.get("imageUrl") else ""
            drop_cards.append(f'''
            <a href="/p/{esc(r["slug"])}/" class="rel-card" style="background:#fff; border-color:#fee2e2;">
              <div class="rel-thumb">{r_img}</div>
              <div class="rel-body">
                <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                  <span style="font-size:11px; color:#dc2626; font-weight:700;">▼ {dr[0]:,}원 인하</span>
                  <span style="font-size:10.5px; color:#71717a; font-weight:600;">{esc(cats.get(r["category"], {"name": r["category"]})["name"])}</span>
                </div>
                <div class="rel-title">{esc(r["title"])}</div>
                <div class="rel-price">{esc(r.get("coupangPrice") or r.get("msrp",""))}</div>
              </div>
            </a>''')
        if drop_cards:
            related_html += f'''
        <h2 class="sec-h">📉 최근 가격 내려간 신상</h2>
        <div class="rel-grid">{"".join(drop_cards)}</div>'''

        _brand_q = urllib.parse.quote(str(p.get("brand") or ""))
        back_bar_top = f'<div class="back-row"><button type="button" class="back-btn" onclick="if(history.length>1&&document.referrer){{history.back()}}else{{location.href=\'/\'}}">← 뒤로가기</button><a href="/?cat={esc(p["category"])}" class="back-btn">{esc(c["name"])} 더보기</a><a href="/" class="back-btn">전체 목록</a></div>'
        back_bar_bottom = f'<div class="back-row back-row-bottom"><button type="button" class="back-btn" onclick="if(history.length>1&&document.referrer){{history.back()}}else{{location.href=\'/\'}}">← 뒤로가기</button><a href="/?cat={esc(p["category"])}" class="back-btn">{esc(c["name"])} 더보기</a><a href="/" class="back-btn">전체 목록 →</a></div>'

        detail_body = f"""
        <article class="article-wrap">
          {back_bar_top}
          <div class="crumb"><a href="/">홈</a> &nbsp;/&nbsp; <a href="/?cat={esc(p["category"])}">{esc(c["name"])}</a> &nbsp;/&nbsp; <a href="/?q={esc(_brand_q)}">{esc(p["brand"])}</a></div>
          <div class="kicker">{esc(c["name"])} · UPDATED {esc(p.get("updatedAt", p["releaseDate"]))}</div>
          <h1 class="article-title">{esc(p["title"])}</h1>
          <div class="verdict-box">{render_buy_gauge_html(p)}<div>{MAGPIE_VERDICT_HTML} <strong>에디터 결론</strong> — {esc(p.get("verdict", ""))}</div></div>
          {quick_buy_html}
          <div class="score-row">{scores_html}</div>

          <div class="top-split">
            <div class="detail-img">{f'<img src="{esc(p["imageUrl"])}" alt="{esc(p["modelName"])}" />' if p.get("imageUrl") else ''}</div>
            <div>
              <h2 style="margin:0 0 10px; font-size:15px; font-weight:800;">핵심 스펙</h2>
              <table class="clean"><tbody>{specs_rows}</tbody></table>
              {specs_toggle_html}
            </div>
          </div>

          <h2 class="sec-h">1. 전문 매체 · 실구매자 후기 교차 분석</h2>
          <div class="review-prose"><strong>매체 · 리뷰어 평가 요약:</strong> {esc(p.get("mediaSummary", ""))}</div>
          <div class="pc-grid">
            <div class="pc-card">
              <h3 style="color:#15803d;">실사용자 후기 공통 장점</h3>
              <ul class="pc-list">{pros_li}</ul>
            </div>
            <div class="pc-card">
              <h3 style="color:#b91c1c;">실사용자 후기 공통 아쉬운 점</h3>
              <ul class="pc-list">{cons_li}</ul>
            </div>
          </div>
          <div class="review-prose" style="background:#fff;">
            <div><strong>추천 대상:</strong> {esc(p.get("recommendedFor", ""))}</div>
            <div style="margin-top:6px;"><strong>비추천 대상:</strong> {esc(p.get("notRecommendedFor", ""))}</div>
          </div>

          <h2 class="sec-h">2. 구매 전 필수 체크포인트</h2>
          <ul class="chk-list">{chk_li}</ul>

          {f'''<h2 class="sec-h">3. 동급 경쟁 모델 비교</h2>
          <div style="overflow-x:auto; -webkit-overflow-scrolling:touch;">
            <table class="clean wide">
              <thead><tr><th>모델</th><th>참고 가격대</th><th>핵심 특징</th><th>추천 용도</th></tr></thead>
              <tbody>{alt_rows}</tbody>
            </table>
          </div>''' if alt_rows else ''}

          <div id="price-compare" class="sec-h-row">
            <h2>{"4" if alt_rows else "3"}. 판매처별 가격 비교</h2>
            <span class="sec-h-note">{f"{esc(p_checked)} 기준 · " if p_checked else ""}판매처 가격 실시간 변동 가능</span>
          </div>
          {f'<div style="background:#f0fdf4;border:1px solid #bbf7d0;color:#15803d;border-radius:8px;padding:10px 14px;font-size:13px;font-weight:600;margin-bottom:10px;">📉 직전 확인가({esc(recent_price_drop(p)[1])}) 대비 <strong>{recent_price_drop(p)[0]:,}원 내려갔어요</strong> <span style="font-weight:400;color:#166534;">({esc(recent_price_drop(p)[2])} 확인)</span></div>' if recent_price_drop(p) else ''}
          <div class="price-list">{"".join(price_rows)}</div>
          {f'''<details style="margin-top:10px;border:1px solid var(--line);border-radius:8px;padding:8px 12px;background:#fff;font-size:12.5px;"><summary style="cursor:pointer;font-weight:600;color:var(--ink-2);">가격 하락 이력 ({len([h for h in (p.get("priceHistory") or []) if int(h.get("diff") or 0) < 0])}건)</summary><ul style="margin:8px 0 0;padding-left:18px;color:var(--ink-2);">{"".join(f"<li>{esc(fmt_checked(h.get('at')))} : {esc(h.get('from'))} → <strong>{esc(h.get('to'))}</strong> ({abs(int(h.get('diff') or 0)):,}원↓)</li>" for h in reversed(p.get("priceHistory") or []) if int(h.get("diff") or 0) < 0)}</ul></details>''' if [h for h in (p.get("priceHistory") or []) if int(h.get("diff") or 0) < 0] else ''}

          {faq_section_html}

          <div class="disclosure">{esc(site["ftcNotice"])}{" 이 포스팅은 토스쇼핑 쉐어링크 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다." if links.get("toss") else ""}</div>
          {f'<div style="margin-top:20px; font-size:12.5px; color:#71717a;"><strong>참고 출처:</strong><ul style="margin:6px 0 0; padding-left:18px;">{src_li}</ul></div>' if src_li else ''}

          {related_html}
          {back_bar_bottom}
        </article>{sticky_bar_html}"""

        product_ld = {
            "@type": "Product",
            "name": p["modelName"],
            "brand": {"@type": "Brand", "name": p["brand"]},
            "description": p.get("verdict", "")
        }
        graph = [product_ld]
        if faqs:
            graph.append({
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in faqs
                ]
            })
        ld = {"@context": "https://schema.org", "@graph": graph}
        canon = f'/p/{p["slug"]}/'
        urls.append(site["baseUrl"].rstrip("/") + canon)
        with open(os.path.join(pdir, "index.html"), "w", encoding="utf-8") as f:
            f.write(layout(site, f'{p["title"]} — {site["name"]}', p.get("verdict", ""), detail_body, canon, ld, body_cls="has-sticky" if sticky_bar_html else ""))

        # Short numeric redirect pages (/008/ and /8/) for SNS links
        num_m = re.search(r"(\d+)", p["id"])
        if num_m:
            code3 = num_m.group(1).zfill(3)
            code_int = str(int(num_m.group(1)))
            full_target = site["baseUrl"].rstrip("/") + canon
            redir_html = (
                f'<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8">'
                f'<meta name="robots" content="noindex, follow">'
                f'<link rel="canonical" href="{esc(full_target)}">'
                f'<meta http-equiv="refresh" content="0; url={esc(canon)}">'
                f'<title>{esc(p["title"])}</title>'
                f'<script>location.replace({json.dumps(canon)});</script>'
                f'</head><body><p><a href="{esc(canon)}">{esc(p["title"])} 이동 중...</a></p></body></html>'
            )
            for sc in {code3, code_int}:
                sdir_num = os.path.join(DIST, sc)
                os.makedirs(sdir_num, exist_ok=True)
                with open(os.path.join(sdir_num, "index.html"), "w", encoding="utf-8") as f:
                    f.write(redir_html)

    contact_api = "https://script.google.com/macros/s/AKfycbye1vDqQ9sjDAlgNMGHJ3v6ZpMSoQCkWAqW9iISmCI_smRrZOCfjJW41pVH7VUYv4Kt/exec"
    contact_form_html = f"""
    <article class="article-wrap">
      <div class="kicker">CONTACT</div>
      <h1 class="article-title">신제품 제보 및 정정 문의</h1>
      <p style="color:#52525b; margin-bottom:24px;">제품 스펙 정정 요청, 신제품 분석 제보, 제휴·협업 문의를 남겨주시면 확인 후 빠르게 답변드립니다.</p>
      <form id="contactForm" onsubmit="submitContact(event)" style="display:flex; flex-direction:column; gap:14px; background:#fff; border:1px solid #e4e4e7; border-radius:12px; padding:24px;">
        <input type="text" id="cHp" name="website" autocomplete="off" tabindex="-1" style="position:absolute; left:-9999px; opacity:0;" />
        <div>
          <label for="cCat" style="display:block; font-size:13px; font-weight:700; margin-bottom:6px;">문의 유형</label>
          <select id="cCat" style="width:100%; padding:10px 12px; border:1px solid #d4d4d8; border-radius:8px; font:inherit; font-size:14px; background:#fff;">
            <option value="신제품 분석 제보">신제품 분석 제보</option>
            <option value="스펙·가격 정정 요청">스펙·가격 정정 요청</option>
            <option value="제휴·협업 문의">제휴·협업 문의</option>
            <option value="기타 문의">기타 문의</option>
          </select>
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:12px;">
          <div>
            <label for="cName" style="display:block; font-size:13px; font-weight:700; margin-bottom:6px;">이름 또는 닉네임 <span style="font-weight:400; color:#71717a;">(선택)</span></label>
            <input id="cName" type="text" placeholder="예: 김신상콕" style="width:100%; padding:10px 12px; border:1px solid #d4d4d8; border-radius:8px; font:inherit; font-size:14px;" />
          </div>
          <div>
            <label for="cEmail" style="display:block; font-size:13px; font-weight:700; margin-bottom:6px;">회신받을 이메일 <span style="font-weight:400; color:#71717a;">(답변 필요 시)</span></label>
            <input id="cEmail" type="email" placeholder="example@email.com" style="width:100%; padding:10px 12px; border:1px solid #d4d4d8; border-radius:8px; font:inherit; font-size:14px;" />
          </div>
        </div>
        <div>
          <label for="cMsg" style="display:block; font-size:13px; font-weight:700; margin-bottom:6px;">문의 내용 <span style="color:#dc2626;">*</span></label>
          <textarea id="cMsg" rows="5" required minlength="5" placeholder="제보하실 제품명, 정정 내용, 또는 제휴 문의 내용을 적어주세요." style="width:100%; padding:10px 12px; border:1px solid #d4d4d8; border-radius:8px; font:inherit; font-size:14px; resize:vertical;"></textarea>
        </div>
        <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
          <button id="cBtn" type="submit" class="btn-primary" style="border:none; cursor:pointer;">문의 접수하기</button>
          <span id="cStatus" style="font-size:13px; font-weight:600;"></span>
        </div>
      </form>
      <script>
        async function submitContact(e) {{
          e.preventDefault();
          const btn = document.getElementById('cBtn');
          const st = document.getElementById('cStatus');
          const msg = document.getElementById('cMsg').value.trim();
          if (msg.length < 5) {{ st.style.color = '#dc2626'; st.textContent = '문의 내용을 5자 이상 입력해 주세요.'; return; }}
          btn.disabled = true; btn.textContent = '접수 중...';
          st.style.color = '#71717a'; st.textContent = '';
          const qs = new URLSearchParams({{
            action: 'contact_submit',
            category: document.getElementById('cCat').value,
            name: document.getElementById('cName').value.trim(),
            email: document.getElementById('cEmail').value.trim(),
            message: msg,
            hp: document.getElementById('cHp').value
          }});
          try {{
            await fetch('{contact_api}?' + qs.toString(), {{ mode: 'no-cors' }});
            st.style.color = '#0f766e';
            st.textContent = '문의가 정상 접수되었습니다. 확인 후 빠르게 답변드리겠습니다.';
            document.getElementById('contactForm').reset();
          }} catch (err) {{
            st.style.color = '#dc2626';
            st.textContent = '접수 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.';
          }} finally {{
            btn.disabled = false; btn.textContent = '문의 접수하기';
          }}
        }}
      </script>
    </article>"""

    static_pages = [
        ("about", "편집 원칙", f'<article class="article-wrap"><div class="kicker">ABOUT NEWPICK</div><h1 class="article-title">신상콕 편집 원칙</h1><p>신상콕(SinsangKok)은 새롭게 출시되거나 주목받는 소비재·IT·생활 신제품의 공식 스펙, 전문 매체 평가, 실사용자 후기를 교차 검증해 구매 전 꼭 필요한 정보만 정리하는 독립 제품 리서치 미디어입니다.</p><p>광고성 찬사를 배제하고, 모든 리뷰에 장점뿐 아니라 단점·구매 전 체크포인트·동급 대안 모델을 함께 제시합니다.</p></article>'),
        ("privacy", "개인정보처리방침", f'<article class="article-wrap"><div class="kicker">PRIVACY</div><h1 class="article-title">개인정보처리방침</h1><p>신상콕은 회원가입을 요구하지 않으며 이용자의 개인정보를 직접 수집·저장하지 않습니다. 온라인 문의를 통해 자발적으로 입력된 이름·이메일은 문의 답변 목적에만 사용 후 파기됩니다. 제휴 링크(쿠팡 파트너스, 네이버 쇼핑커넥트, 토스쇼핑, 링크프라이스, 애드픽 등) 이동 시 해당 외부 플랫폼의 정책이 적용됩니다.</p><p>문의: <a href="/contact/" style="text-decoration:underline; color:#0f766e; font-weight:600;">신상콕 온라인 문의 페이지</a></p></article>'),
        ("contact", "제보 · 문의", contact_form_html)
    ]
    static_back = '<div class="back-row"><button type="button" class="back-btn" onclick="if(history.length>1&&document.referrer){history.back()}else{location.href=\'/\'}">← 뒤로가기</button><a href="/" class="back-btn">홈으로</a></div>'
    for slug, label, body in static_pages:
        sdir = os.path.join(DIST, slug)
        os.makedirs(sdir, exist_ok=True)
        urls.append(f'{site["baseUrl"].rstrip("/")}/{slug}/')
        body_with_back = body.replace('<article class="article-wrap">', f'<article class="article-wrap">{static_back}', 1)
        with open(os.path.join(sdir, "index.html"), "w", encoding="utf-8") as f:
            f.write(layout(site, f'{label} — {site["name"]}', f'{site["name"]} {label}', body_with_back, f'/{slug}/'))

    today = datetime.now().strftime("%Y-%m-%d")
    sm_items = "\n".join(f"  <url><loc>{esc(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    with open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm_items}\n</urlset>\n')
    base_rss = site["baseUrl"].rstrip("/")
    rss_items = []
    for p in products[:50]:
        p_link = f'{base_rss}/p/{p["slug"]}/'
        p_date = str(p.get("updatedAt") or p.get("releaseDate") or today)[:10]
        try:
            pub_dt = datetime.strptime(p_date, "%Y-%m-%d").strftime("%a, %d %b %Y 09:00:00 +0900")
        except Exception:
            pub_dt = datetime.now().strftime("%a, %d %b %Y 09:00:00 +0900")
        rss_items.append(
            f'  <item>\n'
            f'    <title>{esc(p.get("title") or p.get("modelName", ""))}</title>\n'
            f'    <link>{esc(p_link)}</link>\n'
            f'    <guid>{esc(p_link)}</guid>\n'
            f'    <pubDate>{pub_dt}</pubDate>\n'
            f'    <description>{esc(p.get("verdict") or "")}</description>\n'
            f'  </item>'
        )
    rss_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        '<channel>\n'
        f'  <title>{esc(site["name"])} ({esc(site["englishName"])})</title>\n'
        f'  <link>{esc(base_rss)}/</link>\n'
        f'  <description>{esc(site["tagline"])}</description>\n'
        f'  <language>ko</language>\n'
        + "\n".join(rss_items) +
        '\n</channel>\n</rss>\n'
    )
    with open(os.path.join(DIST, "rss.xml"), "w", encoding="utf-8") as f:
        f.write(rss_xml)
    with open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f'User-agent: *\nAllow: /\nSitemap: {site["baseUrl"].rstrip("/")}/sitemap.xml\n')

    # Auto-generated /llms.txt for AI search engines & assistants (GEO/AEO)
    base_url = site["baseUrl"].rstrip("/")
    llms_lines = [
        f'# {site["name"]} ({site["englishName"]})',
        "",
        f'> {site["tagline"]}',
        "",
        "## 핵심 특징",
        "- 광고성 찬사를 배제하고 공식 스펙·실구매자 불만(단점)·동급 대안 모델을 교차 검증합니다.",
        "- 쿠팡 파트너스 공식 API로 확인한 실가격과 멀티 판매처 비교를 제공합니다.",
        "",
        "## 검증 신제품 리포트",
    ]
    for p in products:
        num_m = re.search(r"(\d+)", p["id"])
        code3 = num_m.group(1).zfill(3) if num_m else p["id"]
        cp_txt = p.get("coupangPrice") or p.get("msrp", "")
        caution = p.get("cautionHook") or ""
        llms_lines.append(
            f'- [#{code3} {p["brand"]} {p["modelName"]} ({p.get("badge", "검증 완료")})]({base_url}/p/{p["slug"]}/): '
            f'{p.get("verdict", "")} | 확인가: {cp_txt}' + (f' | 주의: {caution}' if caution else '')
        )
    llms_lines += [
        "",
        "## 안내 페이지",
        f'- [편집 원칙]({base_url}/about/)',
        f'- [개인정보처리방침]({base_url}/privacy/)',
        f'- [신제품 제보 및 정정 문의]({base_url}/contact/)',
        f'- [사이트맵]({base_url}/sitemap.xml)',
        "",
    ]
    with open(os.path.join(DIST, "llms.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(llms_lines))

    # Private admin dashboard (/admin/): PIN-protected visitor stats via ledger web app (noindex)
    path_names = {"/": "홈 (메인)", "/contact/": "문의 페이지", "/about/": "편집 원칙", "/privacy/": "개인정보처리방침", "/sns-drafts/": "SNS 초안함"}
    for p in products:
        nm = re.search(r"(\d+)", p["id"])
        c3 = nm.group(1).zfill(3) if nm else p["id"]
        path_names[f'/p/{p["slug"]}/'] = f'#{c3} {p["brand"]} {p["modelName"]}'
        path_names[f"/{c3}/"] = f"#{c3} 단축주소"
    admin_html = ADMIN_TEMPLATE.replace("__API__", "https://script.google.com/macros/s/AKfycbye1vDqQ9sjDAlgNMGHJ3v6ZpMSoQCkWAqW9iISmCI_smRrZOCfjJW41pVH7VUYv4Kt/exec").replace("__NAMES__", json.dumps(path_names, ensure_ascii=False))
    os.makedirs(os.path.join(DIST, "admin"), exist_ok=True)
    with open(os.path.join(DIST, "admin", "index.html"), "w", encoding="utf-8") as f:
        f.write(admin_html)

    print(f"BUILT {len(products)} editorial reviews + {len(static_pages)} trust pages + llms.txt + admin -> {DIST}")

ADMIN_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="robots" content="noindex, nofollow" />
<title>신상콕 관리자</title>
<script>(function(){try{var ob=navigator.sendBeacon&&navigator.sendBeacon.bind(navigator);if(ob)navigator.sendBeacon=function(u,d){return String(u).indexOf('cloudflareinsights')!==-1?true:ob(u,d);};document.addEventListener('DOMContentLoaded',function(){document.querySelectorAll('script[src*="cloudflareinsights"]').forEach(function(s){s.remove();});});}catch(e){}})();</script>
<style>
  body { margin:0; font-family:Pretendard,-apple-system,"Malgun Gothic",sans-serif; background:#f8f8f6; color:#111; padding:24px 16px 60px; }
  .wrap { max-width:900px; margin:0 auto; }
  h1 { font-size:22px; margin:0 0 4px; }
  .sub { font-size:13px; color:#71717a; margin:0 0 20px; }
  .box { background:#fff; border:1px solid #e4e4e7; border-radius:12px; padding:18px; margin-bottom:16px; }
  .box h2 { font-size:15px; margin:0 0 12px; }
  .login { display:flex; gap:8px; }
  input { flex:1; padding:10px 12px; border:1px solid #d4d4d8; border-radius:8px; font-size:14px; }
  button { background:#111; color:#fff; border:none; border-radius:8px; padding:10px 18px; font-weight:700; cursor:pointer; }
  .msg { font-size:13px; margin-top:10px; color:#dc2626; min-height:18px; }
  .cards { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; }
  .card { background:#f4f4f5; border-radius:10px; padding:12px; }
  .card b { display:block; font-size:22px; }
  .card span { font-size:12px; color:#52525b; }
  .bars { display:flex; align-items:flex-end; gap:6px; height:130px; padding-top:8px; }
  .bar { flex:1; background:#0f766e; border-radius:4px 4px 0 0; min-height:2px; position:relative; }
  .bar i { position:absolute; top:-16px; left:0; right:0; text-align:center; font-size:11px; font-style:normal; color:#52525b; }
  .labels { display:flex; gap:6px; font-size:10.5px; color:#71717a; margin-top:4px; }
  .labels span { flex:1; text-align:center; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  td { padding:7px 4px; border-bottom:1px solid #f4f4f5; }
  td.n { text-align:right; font-weight:700; width:60px; }
  .note { font-size:12px; color:#71717a; line-height:1.6; }
  @media (max-width:640px) { .cards { grid-template-columns:repeat(2,1fr); } }
</style>
</head>
<body>
<div class="wrap">
  <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap;">
    <div>
      <h1>신상콕 관리자</h1>
      <p class="sub" style="margin-bottom:0;">방문자 통계 (GA4 실제 방문 기준) · 이 페이지는 검색에 노출되지 않아요</p>
    </div>
    <a href="/" style="display:inline-block; padding:9px 14px; border-radius:8px; background:#fff; border:1px solid #d4d4d8; color:#18181b; text-decoration:none; font-size:13px; font-weight:700;">← 신상콕 홈으로</a>
  </div>
  <div style="height:18px;"></div>

  <div class="box" id="loginBox">
    <h2>관리자 비밀번호</h2>
    <div class="login">
      <input id="pin" type="password" placeholder="비밀번호 입력" autocomplete="off" onkeydown="if(event.key==='Enter')load()" />
      <button onclick="load()">보기</button>
    </div>
    <div class="msg" id="msg"></div>
  </div>

  <div id="dash" style="display:none;">
    <div class="box">
      <h2 style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">방문 요약 <span style="font-weight:400; font-size:12px; color:#71717a;" id="upd"></span><span style="margin-left:auto;display:inline-flex;gap:6px;"><span style="padding:4px 10px;border-radius:6px;border:1px solid #18181b;background:#18181b;color:#fff;font-size:12px;font-weight:600;">GA4 (정확)</span></span></h2>
      <div class="cards">
        <div class="card"><b id="cToday">-</b><span>오늘 방문</span></div>
        <div class="card"><b id="cYest">-</b><span>어제 방문</span></div>
        <div class="card"><b id="c7">-</b><span>최근 7일 방문</span></div>
        <div class="card"><b id="cV7">-</b><span>최근 7일 페이지 조회</span></div>
      </div>
    </div>
    <div class="box">
      <h2>일별 방문 (최근 14일)</h2>
      <div class="bars" id="bars"></div>
      <div class="labels" id="labels"></div>
    </div>
    <div class="box"><h2>많이 본 페이지</h2><table id="pages"></table></div>
    <div class="box"><h2>유입 경로</h2><table id="refs"></table></div>
    <div class="box"><h2>기기별 방문 (모바일 / PC / 태블릿)</h2><table id="devs"></table></div>
    <p class="note" id="srcNote">· ✓ 현재 브라우저는 방문자 통계에서 자동 제외 설정됐어요.<br>· GA4 실제 방문자(1:1 정확한 수치, 봇·비서 자동 제외) 기준이에요. (방금 연동한 경우 첫 데이터 반영까지 최대 몇 시간 걸릴 수 있어요.)<br>· 방문은 한 사람이 여러 페이지를 봐도 1번으로 세고, 조회는 페이지를 연 횟수예요.</p>
  </div>
</div>
<script>
  const API = "__API__";
  const NAMES = __NAMES__;
  let curSrc = 'ga4', lastPin = '';
  function esc(s){ return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
  function paintSrcBtn() {
    const g = document.getElementById('srcGa4'), c = document.getElementById('srcCf');
    if (!g || !c) return;
    g.style.background = curSrc === 'ga4' ? '#18181b' : '#fff';
    g.style.color = curSrc === 'ga4' ? '#fff' : '#52525b';
    g.style.borderColor = curSrc === 'ga4' ? '#18181b' : '#d4d4d8';
    c.style.background = curSrc === 'cf' ? '#18181b' : '#fff';
    c.style.color = curSrc === 'cf' ? '#fff' : '#52525b';
    c.style.borderColor = curSrc === 'cf' ? '#18181b' : '#d4d4d8';
  }
  function switchSrc(s) {
    if (curSrc === s) return;
    curSrc = s;
    paintSrcBtn();
    if (lastPin) load(lastPin);
  }
  async function load(overridePin) {
    const pin = (overridePin || document.getElementById('pin').value).trim();
    const msg = document.getElementById('msg');
    if (!pin) { msg.textContent = '비밀번호를 입력해 주세요.'; return; }
    lastPin = pin;
    document.getElementById('upd').textContent = '· 불러오는 중...';
    msg.style.color = '#71717a'; msg.textContent = '불러오는 중...';
    try {
      const res = await fetch(API, { method:'POST', headers:{'Content-Type':'text/plain;charset=utf-8'}, body: JSON.stringify({ action:'admin_stats', pin: pin, source: curSrc }) });
      const d = await res.json();
      if (!d.ok) { msg.style.color = '#dc2626'; msg.textContent = d.message || '불러오지 못했어요.'; document.getElementById('upd').textContent = '· ' + (d.message || '오류'); return; }
      try { localStorage.setItem('sk_ignore', '1'); } catch (e) {}
      paintSrcBtn();
      render(d);
      document.getElementById('loginBox').style.display = 'none';
      document.getElementById('dash').style.display = 'block';
    } catch (e) { msg.style.color = '#dc2626'; msg.textContent = '연결에 실패했어요. 잠시 뒤 다시 시도해 주세요.'; }
  }
  function est(n) { n = Number(n || 0); return n > 0 ? Math.max(1, Math.round(n / 10)) : 0; }
  function render(d) {
    const isGa4 = d.source === 'ga4';
    const val = function(n) { return isGa4 ? Number(n || 0) : est(n); };
    document.getElementById('upd').textContent = '· ' + d.updatedAt + ' 기준 (' + (isGa4 ? 'GA4' : 'Cloudflare') + ')';
    document.getElementById('srcNote').innerHTML = isGa4
      ? '· ✓ 현재 브라우저는 방문자 통계에서 자동 제외 설정됐어요.<br>· GA4 실제 방문자(1:1 정확한 수치, 봇·비서 자동 제외) 기준이에요. (방금 연동한 경우 첫 데이터 반영까지 최대 몇 시간 걸릴 수 있어요.)<br>· 방문은 한 사람이 여러 페이지를 봐도 1번으로 세고, 조회는 페이지를 연 횟수예요.'
      : '· ✓ 현재 브라우저는 방문자 통계에서 자동 제외 설정됐어요.<br>· Cloudflare 무료 Web Analytics의 10배 샘플링 추정치를 실제 건수(÷10)로 환산해 표시해요.<br>· 방문은 한 사람이 여러 페이지를 봐도 1번으로 세고, 조회는 페이지를 연 횟수예요.<br>· 날짜는 UTC 기준이라 한국 시간과 최대 9시간 차이가 날 수 있어요. 통계는 5분마다 갱신돼요.';
    const daily = (d.daily || []).map(x => ({ date: x.date, visits: val(x.visits), views: val(x.views) }));
    const last = daily.slice(-14);
    const today = last.length ? last[last.length-1] : null;
    const yest = last.length > 1 ? last[last.length-2] : null;
    const w = daily.slice(-7);
    document.getElementById('cToday').textContent = today ? today.visits : 0;
    document.getElementById('cYest').textContent = yest ? yest.visits : 0;
    document.getElementById('c7').textContent = w.reduce((a,x)=>a+x.visits,0);
    document.getElementById('cV7').textContent = w.reduce((a,x)=>a+x.views,0);
    const max = Math.max(1, ...last.map(x=>x.visits));
    document.getElementById('bars').innerHTML = last.map(x => '<div class="bar" style="height:' + Math.max(2, Math.round(x.visits/max*110)) + 'px"><i>' + x.visits + '</i></div>').join('');
    document.getElementById('labels').innerHTML = last.map(x => '<span>' + esc(x.date.slice(5)) + '</span>').join('');
    document.getElementById('pages').innerHTML = (d.pages||[]).map(x => '<tr><td>' + esc(NAMES[x.path] || x.path) + '<div style="font-size:11px;color:#a1a1aa;">' + esc(x.path) + '</div></td><td class="n">' + val(x.views) + '</td></tr>').join('') || '<tr><td>데이터 없음</td></tr>';
    document.getElementById('refs').innerHTML = (d.refs||[]).map(x => '<tr><td>' + esc(x.host) + '</td><td class="n">' + val(x.views) + '</td></tr>').join('') || '<tr><td>데이터 없음</td></tr>';
    const dLabels = { mobile: '모바일 📱', desktop: 'PC 💻', tablet: '태블릿 📱' };
    const devRows = d.devices || [];
    const devTot = devRows.reduce((a, x) => a + Number(x.visits || 0), 0) || 1;
    document.getElementById('devs').innerHTML = devRows.map(x => {
      const v = Number(x.visits || 0);
      const pct = Math.round(v / devTot * 100);
      return '<tr><td>' + esc(dLabels[x.name] || x.name) + '</td><td class="n" style="width:90px;">' + v + '명 (' + pct + '%)</td></tr>';
    }).join('') || '<tr><td>데이터 없음</td></tr>';
  }
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
