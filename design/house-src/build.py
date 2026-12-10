"""Assemble the three self-contained house-world mockups from the parts in src/.

Reads themes.json at build time, so a change to the theme values only needs a rebuild.
Usage: python3 build.py   (writes design/directions/house-*.html and copies design/directions to the scratch dist)
"""
import html
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / 'src'
REPO = Path('/Users/joaogoncalves-tribe/Workspace/memory')
OUT = REPO / 'design' / 'directions'
DIST = HERE / 'dist'

FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&amp;'
    'family=Instrument+Serif:ital@0;1&amp;family=Inter:wght@400;500;600&amp;'
    'family=JetBrains+Mono:wght@400;500&amp;'
    'family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&amp;display=swap">'
)

themes = json.loads((OUT / 'assets/house/themes.json').read_text())['themes']
DEFAULT = next(t for t in themes if t['id'] == 'riso-ink')


def default_vars(t):
    keys = ['ground', 'card', 'ink', 'dim', 'accent', 'rest', 'on']
    out = ''.join(f'--{k}:{t[k]};' for k in keys)
    out += (f"--title-font:'{t['title_font']}';--title-weight:{t['title_weight']};"
            f"--title-stretch:{t['title_stretch']};--title-case:{t['title_case']};--label-font:'{t['label_font']}';")
    return out


def esc(s):
    return html.escape(s, quote=False)


def brandify(s):
    """Escape text and wrap the two brand names in their chips."""
    s = esc(s)
    s = s.replace('Tribe AI', '<span class="brand">Tribe AI</span>')
    s = re.sub(r'BRIDGE IN(?! Operating System)', '<span class="brand bi">BRIDGE IN</span>', s)
    return s


# ---------- About: experience rows from content/cv.md ----------
LEADS = {
    'Tribe AI': "Building production AI systems side-by-side with Fortune 1000 teams as part of Tribe's forward-deployed model.",
    'BRIDGE IN': 'Building the BRIDGE IN Operating System from the ground up, and operating a 14-agent AI orchestration system that plans, implements, tests, and delivers full-stack features end-to-end with minimal human intervention.',
    'Altium': 'Directing the team that built a production RAG assistant inside the Valispace requirements platform, surfaced to roughly 200 enterprise customers. I owned the architecture and the technical calls.',
    'Valispace|Head of Technology & Interim CTO': 'Positioned Valispace, a fast-growing startup, as an attractive asset for a $20M acquisition by Altium, and directed all due diligence to ensure a frictionless transaction.',
    'Valispace|Head of DevOps': 'Owned a robust continuous integration and deployment pipeline that accelerated time-to-market for software releases by 88.89%.',
    'Valispace|Senior Developer': 'Developed, maintained, and improved both the backend REST API and the Frontend app.',
}
MONTHS = {m: m[:3] for m in ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                              'September', 'October', 'November', 'December']}


def short_dates(s):
    for full, short in MONTHS.items():
        s = s.replace(full, short)
    return s


def parse_roles():
    cv = (REPO / 'content/cv.md').read_text()
    exp = cv.split('## Experience', 1)[1].split('\n## ', 1)[0]
    roles = []
    for block in re.split(r'\n### ', exp)[1:]:
        lines = [l for l in block.strip().split('\n') if l.strip() and l.strip() != '---']
        company, role = [x.strip() for x in lines[0].split(' — ', 1)]
        m = re.match(r'\*\*(.+?)\*\*\s*·\s*(.+)', lines[1])
        dates, place = m.group(1), m.group(2)
        bullets = [l[2:].strip() for l in lines[2:] if l.startswith('- ')]
        badges = []
        for l in lines[2:]:
            if l.startswith('[badges]'):
                badges = [b.strip() for b in l[len('[badges]'):].split('·')]
        roles.append(dict(company=company, role=role, dates=dates, place=place, bullets=bullets, badges=badges))
    return roles


def roles_html():
    main, early = [], []
    roles = parse_roles()
    i = 0
    for r in roles:
        lead = LEADS.get(r['company']) or LEADS.get(f"{r['company']}|{r['role']}")
        if lead:
            tags = ''.join(f'<li class="tag">{esc(b)}</li>' for b in r['badges'])
            n = len(r['bullets'])
            det = ''
            if n > 1:
                det = (f'<details><summary><span>All {n} points</span></summary><ul class="dash">'
                       + ''.join(f'<li>{brandify(b)}</li>' for b in r['bullets']) + '</ul></details>')
            main.append(
                f'        <li class="role" style="--i:{i}">'
                f'<p class="when lbl">{esc(short_dates(r["dates"]))}<span>{esc(r["place"])}</span></p>'
                f'<div class="what"><h3 class="t">{brandify(r["company"])}</h3><p class="rl">{esc(r["role"])}</p></div>'
                f'<div class="how"><p class="lead">{brandify(lead)}</p>'
                f'<ul class="tags" aria-label="Highlights">{tags}</ul>{det}</div></li>')
            i += 1
        else:
            years = re.findall(r'\d{4}', r['dates'])
            early.append(
                f'        <li style="--i:{len(early)}"><span class="lbl">{years[0] if years[0] == years[-1] else years[0] + " – " + years[-1]}</span>'
                f'<b>{esc(r["company"])}<small>{esc(r["role"])}</small></b><p>{esc(r["bullets"][0])}</p></li>')
    return '\n'.join(main), '\n'.join(early)


# ---------- Posts list rows from the built posts.json and the post sources ----------
# First sentence of each post, used as its title. The site's own titles are cut at 120 characters.
TITLES = {
    '07-the-nurse-is-the-only-one': 'The nurse is the only one of the 22 jobs I scored with no pillar below 7.',
    '04-fde-culture-not-title': 'Forward-deployed engineers at most companies are "usually a negative signal at this point," Sam Jones said this week on Sourcery, and he said it "with respect for anyone that has that title."',
    '03-post-quantum-already-hybrid': '73% of human connections to Cloudflare already use a hybrid key agreement that pairs classical X25519 with ML-KEM, and today Matthew Prince said the company is pulling its finish line forward from 2029 to 2027.',
    '02-models-surpassed-engineers': 'Four engineers I respect said in the last few days that a model now beats them at their own speciality.',
    '25-ascii-mmorpg-artist': '"I\'m not a coder at all, I\'m an artist, so Claude handles all the code," Ansenjeo wrote, and then he posted a clip of a rider standing under a waterfall made of symbols.',
    '24-mailroom-sit-with-the-work': 'A mailroom step that took five minutes per letter became two API calls after a senior developer sat and watched the work.',
    '23-p-vs-np-agents-email': 'A mathematician gets an email from an agent saying there may be a gap in a paper they already published.',
    '20-anthropic-fde-learning-path': "Anthropic's new Forward Deployed Engineer path has 11 courses and about 9.5 hours of material, and it ends with a single document: a pilot plan for one customer use case.",
    '19-openai-jagged-frontier-ideas': 'In seven months, the share of two-to-four-hour research tasks that agents finish on their own at OpenAI went from 23% to 46%.',
    '18-robot-nature-documentary': 'One of these three robot arms has no eyes, one follows a single rule and one learned from 115 human demonstrations, and together they keep an orange ball moving in a loop that never ends.',
    '17-hugging-face-pybot-agent-swarm': 'One thousand AI agents spent a week writing 630,000 lines of if-else statements, and the result chats about as well as a 360 million parameter model.',
    '13-claude-meetings-capture-niche': 'Claude Meetings, announced by Anthropic last night, takes one more niche: the AI meeting notetaker.',
}
# Three posts show a house-theme chart as their thumbnail.
CHARTS = {
    '07-the-nurse-is-the-only-one': ('four-shapes', 'Radar charts of four jobs scored on four pillars'),
    '04-fde-culture-not-title': ('floor-and-ceiling', 'Two cards: the floor and the ceiling of workforce AI training'),
    '19-openai-jagged-frontier-ideas': ('contribution', 'Bar chart of agent and team shipping in one month'),
}
MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MONTH_FULL = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
              'October', 'November', 'December']


def posts_html():
    posts = json.loads((DIST / 'posts/posts.json').read_text())
    picked = [p for p in posts if p['slug'] in TITLES][:12]
    assert len(picked) == 12, len(picked)
    rows, last_month, i = [], None, 0
    tag_counts = {}
    for n, p in enumerate(picked):
        y, m, d = p['date'].split('-')
        for t in p['tags']:
            tag_counts[t] = tag_counts.get(t, 0) + 1
        month_key = f'{y}-{m}'
        if month_key != last_month:
            count = sum(1 for q in picked if q['date'].startswith(month_key))
            rows.append(f'<li class="mon" data-month="{month_key}"><h2 class="lbl"><b>{MONTH_FULL[int(m)]} {y}</b></h2>'
                        f'<span class="lbl">{count} posts</span></li>')
            last_month = month_key
        slug = p['slug']
        href = 'house-post.html' if n == 0 else f"..{p['url']}"
        house = ' data-house' if n == 0 else ''
        if slug in CHARTS:
            chart, alt = CHARTS[slug]
            thumb = (f'<div class="th chart"><img data-chart="{chart}" src="assets/house/chart-{DEFAULT["id"]}-{chart}.webp" '
                     f'alt="{esc(alt)}" width="1600" height="900" loading="lazy" decoding="async"></div>')
        elif p['media']:
            # posts.json names some video posters with the wrong extension, so look for the file that exists.
            mdir = DIST / p['url'].strip('/') / 'media'
            if not (mdir / p['media']).exists():
                alt_files = sorted(mdir.glob(Path(p['media']).stem + '.*'))
                assert alt_files, p['slug']
                p['media'] = alt_files[0].name
            thumb = (f'<div class="th"><img src="..{p["url"]}media/{p["media"]}" alt="" loading="lazy" decoding="async"></div>')
        else:
            thumb = ''
        tags = ''.join(f'<li class="tag">{esc(t)}</li>' for t in p['tags'])
        essay = ''
        if n == 0:
            essay = ('<p class="from"><i class="sw2" style="--wg:#16231b;--wa:#f0b354" aria-hidden="true"></i>'
                     '<span>From the essay <em>The Nurse Is Harder to Replace Than the Neurosurgeon</em></span></p>')
        cls = 'post lead' if n == 0 else 'post'
        if not thumb:
            cls += ' bare'
        rows.append(
            f'<li class="{cls} rv" data-tags="{esc(" ".join(p["tags"]))}" data-month="{month_key}">'
            f'<a class="card" href="{href}"{house}>'
            f'<div class="dt"><b class="t">{d}</b><span class="lbl">{MON[int(m)]} {y}</span></div>'
            f'<div class="bd">'
            + ('<p class="lbl new"><b>Latest</b></p>' if n == 0 else '') +
            f'<h3 class="ti nt"><span>{esc(TITLES[slug])}</span></h3>'
            f'<p class="pv">{esc(p["preview"])}</p>{essay}'
            f'<div class="mt"><ul class="tags" aria-label="Tags">{tags}</ul><span class="lbl">{esc(p["reading_time"])}</span></div>'
            f'</div>{thumb}<span class="go" aria-hidden="true">→</span></a></li>')
    top = sorted(tag_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    chips = ''.join(f'<button type="button" class="chip" data-tag="{esc(t)}" aria-pressed="false">{esc(t)}<i>{c}</i></button>'
                    for t, c in top if c > 1)
    return '\n'.join(rows), chips


def build():
    shared_css = (SRC / 'shared.css').read_text().replace('/*DEFAULT_VARS*/', default_vars(DEFAULT))
    head_js = (SRC / 'head.js').read_text().replace('/*THEMES_JSON*/[]', json.dumps(themes, ensure_ascii=False))
    parts = {
        'FONTS': FONTS,
        'SHARED_CSS': shared_css,
        'HEAD_JS': head_js,
        'SHARED_JS': (SRC / 'shared.js').read_text(),
        'CHROME': (SRC / 'chrome.html').read_text(),
        'FOOTER': (SRC / 'footer.html').read_text(),
        'DEFAULT_ID': DEFAULT['id'],
        'HTML_ATTRS': (f'data-theme="{DEFAULT["id"]}" data-family="{DEFAULT["family"]}"'
                       + (' data-mono' if DEFAULT['accent'].lower() == DEFAULT['ink'].lower() else '')),
    }
    parts['ROLES'], parts['EARLIER'] = roles_html()
    if (SRC / 'posts.html').exists():
        parts['POST_ROWS'], parts['TAG_CHIPS'] = posts_html()
    for name in ['about', 'posts', 'post']:
        src = SRC / f'{name}.html'
        if not src.exists():
            continue
        page = src.read_text()
        for k, v in parts.items():
            page = page.replace('{{' + k + '}}', v)
        left = re.findall(r'\{\{[A-Z_]+\}\}', page)
        assert not left, left
        page = page.replace('<meta name="theme-color" content="#e7e9dd">',
                            f'<meta name="theme-color" content="{DEFAULT["ground"]}">')
        (OUT / f'house-{name}.html').write_text(page)
        print('wrote', OUT / f'house-{name}.html', len(page))
    dst = DIST / '_directions'
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(OUT, dst)


if __name__ == '__main__':
    build()
