"""어두운 버전(v2) 만들기 — 라이트 버전(기본) 내용을 그대로 가져와 v2/ 를 새로 씁니다.

    python tools/build_v2.py          (site 폴더에서 실행)

라이트 버전만 고치면 됩니다. 이 스크립트가 아래를 라이트 버전에서 읽어 옵니다.
  - 소개 글·기본 정보 ............ index.html
  - 관심 분야·역량·이력·활동 본문 ... interest/ strength/ history/ activity/
  - 활동 하이라이트(사진 있는 활동) .. activity/ 의 카메라 표시 활동 + history/ 의 사진 버튼, 사진은 assets/site.js 의 G 목록
  - 프로젝트 목록·TOP N ............ projects/index.html 카드 순서
  - 프로젝트 상세 페이지 ............ projects/<폴더>/index.html → 어두운 색으로 바꿔 v2/projects/<폴더>/
GitHub에 올리면(.github/workflows/pages.yml) 이 스크립트가 자동으로 돌아 v2를 다시 만든 뒤 배포합니다.
표준 라이브러리만 씁니다.
"""
import os, re, sys, html as H

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.path.join(SITE, "v2")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def rd(p):
    return open(os.path.join(SITE, p), encoding="utf-8").read()

def wr(p, s):
    p = os.path.join(V2, p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)

def text(s):
    """태그를 지운 글자"""
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", s))).strip()

# ───────── 라이트 버전에서 읽기 ─────────
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;800&display=swap" rel="stylesheet">')
ACT = rd("activity/index.html")
DIALOG = "<dialog" + ACT.split("<dialog", 1)[1].split("</dialog>", 1)[0] + "</dialog>"

# 사진 목록 (assets/site.js 의 var G)
JS = rd("assets/site.js")
G = {}
for key, title, body in re.findall(r"(\w+): \{t:'([^']*)'(?:, link:'[^']*')?, p:\[(.*?\])\]\}", JS, re.S):
    G[key] = {"t": title, "p": re.findall(r"\['([^']+)','([^']*)'\]", body)}

# 하이라이트 카드: 대표 사진과 짧은 이름 (여기 없는 새 활동은 첫 사진과 활동 목록의 이름·설명을 그대로 씀)
COVER = {"schedule": "images/gallery/schedule/04.jpg", "intern": "images/gallery/intern/02.jpg",
         "council": "images/gallery/council/05.jpg"}
def _n(g):
    return len(G[g]["p"]) if g in G else 0
HL_SHORT = {
    "cm": ("무영CM 경진대회", f"혁신상 · 사진 {_n('cm')}"),
    "schedule": ("공정관리 경진대회", f"PERT·CPM 일정 계산 · 사진 {_n('schedule')}"),
    "road": ("도로경관디자인 대전", f"AI 활용 부문 출품 · 사진 {_n('road')}"),
    "intern": ("풍경채 현장 인턴십", f"제일건설 · 사진 {_n('intern')}"),
    "academy": ("차세대 건설리더 아카데미", f"23기 수료 · 사진 {_n('academy')}"),
    "council": ("2025 건축학부 학생회장", f"로고 · 당선증 · 신입생 OT · 사진 {_n('council')}"),
}

# 활동 목록
rows =re.findall(r'<li class="act([^"]*)" data-c="(\w+)">(.*?)</li>', ACT, re.S)
N_ACT = len(rows)
HIGHLIGHT = []  # (사진 키, 대표 사진, 제목, 설명, BEST)
for cls, cat, inner in rows:
    m = re.search(r'data-g="(\w+)">(.*?)</button>', inner)
    if not m or m.group(1) not in G:
        continue
    g, name = m.group(1), text(m.group(2))
    small = re.search(r"<small>(.*?)</small>", inner)
    res = re.findall(r'<span class="chip ([^"]*)">(.*?)</span>', inner.split('class="res"', 1)[1]) if 'class="res"' in inner else []
    bits = [text(small.group(1))] if small else []
    bits += [text(t) for c, t in res]
    bits.append(f"사진 {len(G[g]['p'])}")
    best = any(c.split()[0] == "r" for c, t in res)
    t, d = HL_SHORT.get(g, (name, " · ".join(b for b in bits if b)))
    HIGHLIGHT.append((g, COVER.get(g, G[g]["p"][0][0]), t, d, best))
for g in re.findall(r'class="gbtn" data-g="(\w+)"', rd("history/index.html")):
    if g in G:
        t, d = HL_SHORT.get(g, (G[g]["t"], f"사진 {len(G[g]['p'])}"))
        HIGHLIGHT.append((g, COVER.get(g, G[g]["p"][0][0]), t, d, False))

# 프로젝트 목록 (projects/index.html 카드 순서)
SHORT = {  # 포스터에 쓸 짧은 이름·설명·그림 설명 (없으면 카드 제목·설명을 그대로 씀)
    "cm-proposal": ("LNG 냉열 데이터센터 CM 제안서", "무영CM 경진대회 혁신상 · 팀 프로젝트", "광양 동호안 데이터센터 부지 조감도"),
    "winter-concrete": ("영하 환경 콘크리트 연구", "발열팩 분말로 수화 반응 촉진 · 캡스톤", "콘크리트 시편 사진"),
    "osc-dmp": ("OSC Digital Module Passport", "모듈 생애주기 데이터 관리 아이디어 · 아카데미", ""),
    "rest-area": ("두 번 멈추는 휴게소", "도로경관디자인 대전 · AI 활용 부문 출품", "휴게소 앞 방호 벤치 투시도 (생성형 AI 이미지)"),
    "ai-apps": ("AI 활용 프로젝트", "첫 삽 캡스톤 · LRFD 놀이터 · 지예건설", "지예건설 게임 화면"),
}
THUMB = {"cm-proposal": "aerial.jpg", "winter-concrete": "specimens.jpg", "osc-dmp": None,
         "rest-area": "render.jpg", "ai-apps": "jiye-play.jpg"}
PLIST = rd("projects/index.html")
PROJ = []  # slug, 이름, 설명, 썸네일(사이트 기준 경로 또는 None), 그림 설명
for art in re.findall(r'<article class="win proj.*?</article>', PLIST, re.S):
    slug = re.search(r'href="([\w-]+)/"', art).group(1)
    title = text(re.search(r"<h3>(.*?)</h3>", art, re.S).group(1))
    desc = text(re.search(r"<p>(.*?)</p>", art, re.S).group(1))
    nm, ds, alt = SHORT.get(slug, (title, desc if len(desc) <= 40 else desc[:38] + "…", ""))
    if slug in THUMB:
        th = THUMB[slug]
    else:
        m = re.search(r'src="img/([^"]+)"', rd(f"projects/{slug}/index.html"))
        th = m.group(1) if m else None
    PROJ.append((slug, nm, ds, f"projects/{slug}/img/{th}" if th else None, alt))
N_PROJ = len(PROJ)

# 소개 글
IDX = rd("index.html")
about = IDX.split('<div class="about', 1)[1].split("</div>", 1)[0]
SAY = re.search(r"<strong>(.*?)</strong>", about, re.S).group(1)
SAY = re.sub(r'<span class="hl">(.*?)</span>\s*', r"<em>\1</em><br>", SAY)
PARAS = [re.sub(r"</?em>", lambda m: m.group(0).replace("em", "b"), p) for p in re.findall(r"<p>(.*?)</p>", about, re.S)]
facts = dict((text(a), text(b)) for a, b in re.findall(r"<dt>(.*?)</dt><dd[^>]*>(.*?)</dd>", IDX.split('<dl class="facts">', 1)[1].split("</dl>", 1)[0], re.S))
FACTS = [("학교 · 학과", f"{facts.get('학교', '')} {facts.get('학과', '')}".strip())] + \
        [(k, facts[k]) for k in ("졸업", "희망 직무", "관심 분야") if k in facts]

# ───────── 공통 틀 ─────────
PAGES = [  # key, 폴더, 메뉴, 배너 그림(사이트 기준), 홈 카드 설명
    ("intro", "", "소개", "images/gallery/intern/03.jpg", ""),
    ("interest", "interest/", "관심 분야", "projects/cm-proposal/img/aerial.jpg", "건설사업관리 · 공정관리 · 디지털 건설"),
    ("strength", "strength/", "역량", "images/gallery/council/05.jpg", "리더십 · 책임감 · 건설사업관리"),
    ("history", "history/", "이력", "images/gallery/intern/02.jpg", "학력과 4년 동안 맡은 자리"),
    ("activity", "activity/", "활동", "images/gallery/cm/04.jpg", f"대회 · 대외 · 교내 활동 {N_ACT}개와 사진"),
    ("projects", "projects/", "프로젝트", "projects/rest-area/img/render.jpg", f"직접 진행한 프로젝트 {N_PROJ}개"),
    ("contact", "contact/", "연락", "images/gallery/cm/03.jpg", "함께 성장하고 싶은 이유와 이메일"),
]
NAME = {k: n for k, _, n, *_ in PAGES}
ARROW = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true"><path d="M4 12h16M14 6l6 6-6 6"/></svg>')

def poster(slug, nm):
    if slug == "osc-dmp":
        return '<div class="poster-text" aria-hidden="true"><b>OSC</b><span>Digital Module<br>Passport</span></div>'
    first, _, rest = nm.partition(" ")
    return f'<div class="poster-text" aria-hidden="true"><b>{first}</b><span>{rest}</span></div>'

def header(cur, v2root, root):
    nav = "".join(f'<a href="{(v2root + p) or "./"}"' + (' class="on" aria-current="page"' if k == cur else "") + f">{n}</a>"
                  for k, p, n, *_ in PAGES)
    path = dict((k, p) for k, p, *_ in PAGES)[cur]
    return f"""<header class="oh">
  <div class="inner">
    <a class="logo" href="{v2root or './'}" aria-label="곽지예 홈">KWAK JIYE</a>
    <nav class="onav" aria-label="주요 메뉴">{nav}</nav>
    <div class="oact"><a class="obtn line" href="{root}{path}" title="밝은 기본 버전으로 보기">Light ver.</a><a class="obtn red" href="{v2root}contact/">Contact</a></div>
  </div>
</header>"""

def footer(v2root, root):
    nav = "".join(f'<a href="{(v2root + p) or "./"}">{n}</a>' for k, p, n, *_ in PAGES)
    return f"""<footer class="ofoot">
  <div class="owrap">
    <div><a class="logo" href="{v2root or './'}">KWAK JIYE</a><p>현장을 이해하고 사람을 이끄는, 차세대 건설리더를 꿈꿉니다.<br><a href="mailto:wldp2003@naver.com">wldp2003@naver.com</a></p></div>
    <nav aria-label="사이트 메뉴">{nav}<a href="{root}">Light ver.</a></nav>
    <p class="copy2">© 2026 곽지예. All rights reserved.</p>
  </div>
</footer>"""

def page(cur, v2root, root, title, desc, body, dlg=False, proj=None):
    dp = f' data-proj="{proj}"' if proj else ""
    return f"""<!DOCTYPE html>
<html lang="ko" data-root="{root}"{dp}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#0b0b0c">
{FONTS}
<link rel="stylesheet" href="{root}assets/site.css">
<link rel="stylesheet" href="{v2root}assets/v2.css">
</head>
<body>
{header(cur, v2root, root)}

<main>
{body}
</main>

{footer(v2root, root)}
{(chr(10) + DIALOG + chr(10)) if dlg else ""}
<script src="{root}assets/site.js"></script>
<script src="{v2root}assets/v2.js"></script>
</body>
</html>
"""

def ask(ph, btn):
    return (f'<form class="ask" action="mailto:wldp2003@naver.com" method="get">'
            f'<input type="text" name="body" placeholder="{ph}" aria-label="{ph}">'
            f'<button type="submit">{btn}{ARROW}</button></form>')

def rail(title, tiles, label):
    return f"""      <h3 class="rowt">{title}</h3>
      <div class="rail">
        <div class="track" aria-label="{label}">
{chr(10).join(tiles)}
        </div>
        <button type="button" class="more" aria-label="{label} 더 보기">{ARROW}</button>
      </div>"""

# ───────── 메인 (소개) ─────────
R, V = "../", ""
WALL = [["intern3.jpg", "gantt.svg", "aerial.jpg", "specimens.jpg", "crane.svg", "render.jpg", "cooling.jpg", "truss.svg"],
        ["section.svg", "intern1.jpg", "module.jpg", "jiye.jpg", "gantt.svg", "siteplan.jpg", "hardening.jpg", "crane.svg"],
        ["aerial.jpg", "truss.svg", "intern2.jpg", "section-ra.jpg", "section.svg", "render.jpg", "specimens.jpg", "cooling.jpg"],
        ["crane.svg", "hardening.jpg", "siteplan.jpg", "gantt.svg", "intern3.jpg", "module.jpg", "truss.svg", "jiye.jpg"],
        ["render.jpg", "section.svg", "cooling.jpg", "intern1.jpg", "aerial.jpg", "crane.svg", "section-ra.jpg", "specimens.jpg"]]

def wall():
    rows_ = []
    for i, r in enumerate(WALL):
        imgs = "".join(f'<img src="img/wall/{f}" alt="" loading="eager" decoding="async">' for f in r * 2)
        rows_.append(f'<div class="wrow{" rev" if i % 2 else ""}" style="--t:{70 + i * 12}s">{imgs}</div>')
    return '<div class="wall" aria-hidden="true">' + "".join(rows_) + "</div>"

top = []
for i, (slug, nm, ds, th, alt) in enumerate(PROJ, 1):
    img = f'<img src="{R}{th}" alt="" loading="lazy">' if th else poster(slug, nm)
    top.append(f'<a href="projects/{slug}/" aria-label="TOP {i}. {nm}"><span class="no" aria-hidden="true">{i}</span>'
               f'<span class="post">{img}<span class="nm">{nm}</span></span></a>')
page_tiles = [f'          <a class="tile" href="{p}"><img src="{R}{bg}" alt="" loading="lazy">'
              f'<span class="tt"><b>{n}</b><span>{ds}</span></span></a>' for k, p, n, bg, ds in PAGES[1:]]
act_tiles = [f'          <button type="button" class="tile" data-g="{g}">' + ('<span class="best">BEST</span>' if best else "") +
             f'<img src="{R}{img}" alt="" loading="lazy"><span class="tt"><b>{t}</b><span>{s}</span></span></button>'
             for g, img, t, s, best in HIGHLIGHT]
facts_html = "\n".join(f"            <div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in FACTS)
paras_html = "\n".join(f'          <p class="t">{p}</p>' for p in PARAS)

home = f"""  <section class="hero" aria-label="소개">
    {wall()}
    <div class="in">
      <p class="pre">전남대학교 건축학부 건축공학전공 · 4학년</p>
      <h1><span class="fill-in">현장을 이해하고 사람을 이끄는</span><br><span class="fill-in" style="--d:.5s">차세대 건설리더, 곽지예</span></h1>
      <p class="sub">건설사업관리(CM)와 본사 사업관리 직무를 준비하고 있습니다.</p>
      {ask("곽지예에게 궁금한 점이 있다면", "메일 보내기")}
    </div>
    <span class="scroll-cue" aria-hidden="true">SCROLL</span>
  </section>

  <section class="osec skyl" id="star">
    <div class="sky" aria-hidden="true"></div>
    <div class="owrap">
      <h2 class="otitle c"><span class="fill-in">오늘의 주인공은?</span></h2>
      <div class="star">
        <div>
          <div class="pf"><img src="{R}images/profile.jpg" width="622" height="800" alt="곽지예 증명사진"></div>
          <p class="cap">건축공학전공 <b>곽지예</b></p>
        </div>
        <div>
          <p class="say">{SAY}</p>
{paras_html}
          <dl class="sfacts">
{facts_html}
          </dl>
        </div>
      </div>
    </div>
  </section>

  <section class="osec" id="top5">
    <div class="owrap">
      <span class="pill">TOP {N_PROJ}</span>
      <h2 class="otitle" style="margin-top:12px"><span class="fill-in">직접 진행한 프로젝트</span></h2>
      <p class="osub">포스터를 누르면 프로젝트 상세 페이지로 들어갑니다.</p>
      <div class="top5">
        {''.join(top)}
      </div>
    </div>
  </section>

  <section class="osec" id="series">
    <div class="owrap">
      <h2 class="otitle c"><span class="fill-in">곽지예의 베스트 시리즈</span></h2>
{rail("더 알아보기 · 페이지별로 들어가 보세요", page_tiles, "페이지 목록")}
{rail("활동 하이라이트 · 누르면 사진을 볼 수 있어요", act_tiles, "활동 사진")}
    </div>
  </section>

  <section class="thanks" aria-label="마무리">
    <div class="bg" style="background-image:url('{R}images/gallery/cm/03.jpg')" aria-hidden="true"></div>
    <div>
      <p class="pre">끝까지 봐 주셔서 감사합니다</p>
      <h2><span class="fill-in">Thank you</span></h2>
      <p>미래를 이끄는 차세대 건설리더가 되겠습니다.</p>
      {ask("더 궁금한 점이 있다면", "질문하기")}
    </div>
  </section>"""
wr("index.html", page("intro", V, R, "곽지예 — 차세대 건설리더를 꿈꾸는 건축공학도 (Dark ver.)",
                      "현장을 이해하고 사람을 이끄는, 차세대 건설리더를 꿈꿉니다. 전남대학교 건축학부 건축공학전공 곽지예.",
                      home, dlg=True, proj="projects/"))

# ───────── 하위 페이지 ─────────
R, V = "../../", "../"

def banner(key, i, title, lead):
    bg = dict((k, b) for k, _, _, b, _ in PAGES)[key]
    return f"""  <section class="banner">
    <div class="bg" style="background-image:url('{R}{bg}')" aria-hidden="true"></div>
    <div class="owrap">
      <nav class="crumb2" aria-label="현재 위치"><a href="{V}">곽지예</a> › {NAME[key]}</nav>
      <span class="pill">EP.{i:02d} {NAME[key]}</span>
      <h1><span class="fill-in">{title}</span></h1>
      <p class="lead2">{lead}</p>
    </div>
  </section>"""

def pager(key):
    keys = [p[0] for p in PAGES]
    i = keys.index(key)
    out = []
    if i > 0:
        k, p, n, *_ = PAGES[i - 1]
        out.append(f'<a class="pv" href="{V}{p}"><small>← 이전</small><b>{n}</b></a>')
    if i < len(PAGES) - 1:
        k, p, n, *_ = PAGES[i + 1]
        out.append(f'<a class="nx" href="{V}{p}"><small>다음 →</small><b>{n}</b></a>')
    return '<nav class="pager" aria-label="페이지 넘기기">' + "".join(out) + "</nav>"

for i, key in enumerate(["interest", "strength", "history", "activity"], 1):
    sec = rd(f"{key}/index.html").split('<section class="first"', 1)[1]
    title = re.sub(r"<img[^>]*>", "", re.search(r'<h1 class="pt">(.*?)</h1>', sec).group(1))
    lead = re.search(r'<p class="lead">(.*?)</p>', sec).group(1)
    content = sec.split('<p class="lead">', 1)[1].split("</p>", 1)[1]
    content = content.split('<nav class="pager"', 1)[0].rstrip()
    body = banner(key, i, title, lead) + f"""
  <section class="body2">
    <div class="wrap">{content}
      {pager(key)}
    </div>
  </section>"""
    wr(f"{key}/index.html", page(key, V, R, f"{NAME[key]} — 곽지예 (Dark ver.)", lead, body,
                                 dlg="data-g=" in content, proj="../projects/"))

# 프로젝트 목록
eps = []
for i, (slug, nm, ds, th, alt) in enumerate(PROJ, 1):
    img = f'<img src="{R}{th}" alt="" loading="lazy">' if th else poster(slug, nm)
    data = f' data-img="{R}{th}" data-alt="{alt}"' if th else ""
    eps.append(f'<li><a class="ep{" on" if i == 1 else ""}" href="{slug}/"{data}><span class="th">{img}</span>'
               f'<span><small>EP.{i:02d}</small><b>{nm}</b><span>{ds}</span></span></a></li>')
feat = next((p for p in PROJ if p[3]), PROJ[0])
body = banner("projects", 5, "직접 진행한 프로젝트", "카드를 누르면 프로젝트별 상세 페이지로 이동합니다.") + f"""
  <section class="body2">
    <div class="owrap">
      <div class="series">
        <div class="feat"><img src="{R}{feat[3]}" alt="{feat[4]}"></div>
        <ul class="list">
          {''.join(eps)}
        </ul>
      </div>
      <div class="wrap" style="padding:0">{pager("projects")}</div>
    </div>
  </section>"""
wr("projects/index.html", page("projects", V, R, "프로젝트 — 곽지예 (Dark ver.)", f"직접 진행한 프로젝트 {N_PROJ}개", body))

# 연락
body = f"""  <section class="thanks" style="min-height:100vh">
    <div class="bg" style="background-image:url('{R}images/gallery/cm/03.jpg')" aria-hidden="true"></div>
    <div>
      <p class="pre">함께 성장하고 싶어요</p>
      <h1 style="font-size:clamp(30px,4.6vw,48px);font-weight:800;letter-spacing:-.04em;line-height:1.3;margin:10px 0"><span class="fill-in">미래를 이끄는 차세대 건설리더가 되겠습니다</span></h1>
      <p>현장을 이해하고 사람을 이끄는 건설사업관리자로 함께 성장하고 싶습니다.</p>
      <p style="margin-top:10px"><a href="mailto:wldp2003@naver.com" style="color:#fff;font-weight:700;border-bottom:1px solid #fff">wldp2003@naver.com</a></p>
      {ask("더 궁금한 점이 있다면", "질문하기")}
      <div class="wrap" style="max-width:560px;padding:0">{pager("contact")}</div>
    </div>
  </section>"""
wr("contact/index.html", page("contact", V, R, "연락 — 곽지예 (Dark ver.)",
                              "현장을 이해하고 사람을 이끄는 건설사업관리자로 함께 성장하고 싶습니다.", body))

# ───────── 프로젝트 상세: 라이트 페이지를 어두운 색으로 ─────────
DARK_CSS = """
:root{--accent:#e5262e;--ink:#f2f2f2;--sub:#a1a1a6;--line:#2a2a2d;--face:#1a1a1d;--white:#0e0e10;
--red:#ff5a52;--orange:#ffa630;--green:#35d058;--red-ink:#ff7a73;--orange-ink:#ffb85c;--green-ink:#5ee07c;
--red-soft:#3a1716;--orange-soft:#3a2912;--green-soft:#12301b;--shadow:0 8px 24px rgba(0,0,0,.45)}
html,body{background:#0b0b0c;color-scheme:dark}
.glow,.lights{display:none}
.head{background:rgba(11,11,12,.9);border-bottom-color:#1f1f22}
.brand{color:var(--accent);font-size:21px;font-weight:800;letter-spacing:-.03em}
.nav a.on{color:#fff}
.back{background:transparent;border-color:rgba(255,255,255,.6);border-radius:4px;color:#fff}
.back:hover{border-color:#fff}
.win,.stats,.ncard,.tbl-wrap,.compare>div,.flow>div,.grades div,.pn a{background:#141416}
.bar{background:#1b1b1e}
.chip.line{background:transparent;border-color:#3a3a3e;color:#c8c8cc}
.btn.solid{background:var(--accent);border-color:var(--accent);color:#fff;border-radius:4px}
.btn.ghost{background:transparent;border-color:rgba(255,255,255,.6);color:#fff;border-radius:4px}
figure.fig .frame,.shots .frame{border-color:#2a2a2d}
.label::before{background:var(--dot,var(--accent))}
h1{background:linear-gradient(90deg,#fff 0 50%,#5b5b60 50% 100%);background-size:200% 100%;background-position:0 0;-webkit-background-clip:text;background-clip:text;color:transparent;animation:wipe 1.1s cubic-bezier(.4,0,.2,1) both}
@keyframes wipe{from{background-position:100% 0}to{background-position:0 0}}
@media (prefers-reduced-motion:reduce){h1{animation:none;background:none;color:#fff;-webkit-background-clip:border-box;background-clip:border-box}}
"""

def darken(src, slug):
    s = src.replace("</style>", DARK_CSS + "</style>", 1)
    s = re.sub(r'<a class="brand" href="../../" aria-label="곽지예 홈으로">.*?</a>',
               '<a class="brand" href="../../" aria-label="곽지예 홈으로">KWAK JIYE</a>', s, count=1, flags=re.S)
    s = re.sub(r"(<footer>.*?<b>).*?(곽지예</b>)", r"\1\2", s, count=1, flags=re.S)
    s = re.sub(r'(src|href)="(img/|play/)', lambda m: f'{m.group(1)}="../../../projects/{slug}/{m.group(2)}', s)
    s = s.replace('<meta property="og:type" content="article">',
                  '<meta property="og:type" content="article">\n<meta name="theme-color" content="#0b0b0c">', 1)
    s = s.replace(f'<a class="back dk" href="../../v2/projects/{slug}/">Dark ver.</a>',
                  f'<a class="back dk" href="../../../projects/{slug}/">Light ver.</a>')
    s = s.replace(f'<a href="../../v2/projects/{slug}/">Dark ver.</a>',
                  f'<a href="../../../projects/{slug}/">Light ver.</a>')
    s = s.replace('src="../../assets/', 'src="../../../assets/')
    return s

for slug, *_ in PROJ:
    wr(f"projects/{slug}/index.html", darken(rd(f"projects/{slug}/index.html"), slug))

print(f"v2 완료 — 활동 {N_ACT}개(사진 {len(HIGHLIGHT)}개), 프로젝트 {N_PROJ}개")
