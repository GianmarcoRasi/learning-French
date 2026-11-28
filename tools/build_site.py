#!/usr/bin/env python3
"""Build the lessons website, to read and listen to the lessons on a phone.

Every lesson in lessons/french-only/, lessons/french-italian/ and
lessons/french-english/ becomes an HTML page, with an index of its sections on the
side, and each 🎧 link to a track becomes a small play button at the left of the
heading above it. The texts of the listening exercises are folded, to listen
before reading.
The audio files are copied next to the pages, with the same relative paths
as in the repository, so the links in the lessons keep working.

The site is published on GitHub Pages by .github/workflows/pages.yml.

Usage:
    python tools/build_site.py              # writes _site/
    python tools/build_site.py --out DIR
"""

import argparse
import html
import re
import shutil
import unicodedata
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent.parent
# (folder, link on the home page, link in the bar of the lesson pages)
VERSIONS = [
    ("french-only", "Seulement en français", "Français"),
    ("french-italian", "Con l'italiano", "Italiano"),
    ("french-english", "With English", "English"),
]

# The stories: lessons/<version>/histoire-<genre>-<title>.md, listed on the home
# page after lesson STORIES_AFTER, by genre, in this order.
STORIES_AFTER = 5
GENRES = [
    ("fantastique", "Fantastique (<em>Fantasy</em>)"),
    ("policiere", "Policier (<em>Giallo</em>) (<em>Mystery</em>)"),
    ("science-fiction", "Science-fiction (<em>Fantascienza</em>) (<em>Sci-fi</em>)"),
    ("amour", "Amour (<em>Romantico</em>) (<em>Romance</em>)"),
]

KOFI = "https://ko-fi.com/qwark992"
SUPPORT = {
    "french-only": (
        f'<p class="support">Ce cours te plaît ? '
        f'<a href="{KOFI}">☕ Offre-moi un café</a></p>'
    ),
    "french-italian": (
        f'<p class="support">Ce cours te plaît ? (<em>Ti piace questo corso?</em>) '
        f'<a href="{KOFI}">☕ Offre-moi un café</a> (<em>Offrimi un caffè</em>)</p>'
    ),
    "french-english": (
        f'<p class="support">Ce cours te plaît ? (<em>Do you like this course?</em>) '
        f'<a href="{KOFI}">☕ Offre-moi un café</a> (<em>Buy me a coffee</em>)</p>'
    ),
}

# A paragraph that is only a 🎧 link to a track, as written in the lessons.
AUDIO_LINK = re.compile(r'<p>🎧 <a href="([^"]+\.mp3)">([^<]+)</a></p>')
LESSON_LINK = re.compile(r'href="([^":]+)\.md"')
HEADING = re.compile(r"<h([1-4])>(.*?)</h\1>", re.S)
# A heading followed by the 🎧 link of its track.
HEADING_AUDIO = re.compile(r'<h([1-4]) id="([^"]+)">((?:(?!</h[1-4]>).)*)</h\1>\s*<p>🎧 <a href="([^"]+\.mp3)">[^<]+</a></p>', re.S)
# A listen block: its heading and track, then the text, folded.
LISTEN_BLOCK = re.compile(
    r'(<!--\s*audio:listen\b.*?-->\s*<h[1-4]>.*?</h[1-4]>\s*(?:<p>🎧 .*?</p>)?)(.*?)(<!--\s*/audio\s*-->)', re.S
)
TEXT_LABEL = {
    "french-only": "Le texte",
    "french-italian": "Le texte (<em>Il testo</em>)",
    "french-english": "Le texte (<em>The text</em>)",
}
PLAY_ICON = (
    '<svg class="i-play" viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3.5v9l7.5-4.5z"/></svg>'
    '<svg class="i-pause" viewBox="0 0 16 16" aria-hidden="true"><path d="M4.5 3.5h2.5v9H4.5zM9 3.5h2.5v9H9z"/></svg>'
)

STYLE = """
:root {
  --bg: #fbfaf7; --fg: #1f2328; --muted: #656d76; --accent: #1f4fa3;
  --card: #ffffff; --line: #e3e1db; --em: #5b6470;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #15171b; --fg: #e6e6e6; --muted: #9aa0a8; --accent: #8db4ff;
    --card: #1e2127; --line: #30343c; --em: #a9b0ba;
  }
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; background: var(--bg); color: var(--fg);
  font: 18px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
main { max-width: 720px; margin: 0 auto; padding: 0 16px 64px; }
h1, h2, h3, h4 { scroll-margin-top: calc(var(--bar-h, 56px) + 12px); }
a { color: var(--accent); }
em { color: var(--em); }
h1 { font-size: 1.6em; line-height: 1.25; margin: 0.6em 0 0.4em; }
h2 { font-size: 1.3em; line-height: 1.3; margin-top: 2em; }
h3 { font-size: 1.1em; line-height: 1.35; margin-top: 1.8em; }
li { margin: 0.25em 0; }
hr { border: 0; border-top: 1px solid var(--line); margin: 2em 0; }
table { border-collapse: collapse; width: 100%; display: block; overflow-x: auto; }
th, td { border: 1px solid var(--line); padding: 6px 10px; text-align: left; }
details {
  background: var(--card); border: 1px solid var(--line); border-radius: 10px;
  padding: 8px 14px; margin: 1.5em 0;
}
summary { cursor: pointer; padding: 6px 0; }
audio { display: block; width: 100%; margin: 0.6em 0 1em; }
details.text { background: none; border-style: dashed; }
details.text summary { color: var(--muted); }
details.text[open] summary { margin-bottom: 0.4em; }
.has-play { display: flex; gap: 10px; align-items: flex-start; }
.play {
  --p: 0; flex: none; position: relative; width: 30px; height: 30px; padding: 0;
  margin-top: 0.05em; border: 0; border-radius: 50%; cursor: pointer; color: var(--accent);
  background: conic-gradient(var(--accent) calc(var(--p) * 1%), var(--line) 0);
}
h1 .play { margin-top: 0.12em; }
.play::before {
  content: ""; position: absolute; inset: 2px; border-radius: 50%; background: var(--card);
}
.play svg { position: relative; width: 14px; height: 14px; fill: currentColor; display: block; margin: auto; }
.play .i-pause, .play.on .i-play { display: none; }
.play.on .i-pause { display: block; }
.play:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.toc {
  position: fixed; z-index: 3; top: 0; bottom: 0; left: 0; width: min(320px, 85vw);
  overflow-y: auto; padding: 12px 16px 32px; background: var(--card);
  border-right: 1px solid var(--line); font-size: 15px; line-height: 1.35;
  transform: translateX(-105%); transition: transform 0.2s ease; visibility: hidden;
}
.toc.open { transform: none; visibility: visible; }
.toc-head { display: flex; align-items: center; font-weight: 600; margin-bottom: 8px; }
.toc-head span { flex: 1; }
.toc button {
  font: inherit; color: var(--fg); background: none; border: 0; padding: 4px 8px; cursor: pointer;
}
.toc ol { list-style: none; margin: 0; padding: 0; }
.toc ol ol { padding-left: 14px; }
.toc li { margin: 0; }
.toc a {
  display: block; padding: 5px 8px; border-left: 2px solid transparent;
  color: var(--muted); text-decoration: none;
}
.toc > ol > li > a { color: var(--fg); font-weight: 600; margin-top: 6px; }
.toc a:hover { color: var(--accent); }
.toc a.active { color: var(--accent); border-left-color: var(--accent); }
.toc a.playing::after { content: " ♪"; color: var(--accent); }
.toc-backdrop { position: fixed; inset: 0; z-index: 2; background: rgba(0, 0, 0, 0.35); }
.toc-backdrop[hidden] { display: none; }
@media (min-width: 1140px) {
  .toc {
    z-index: 0; top: var(--bar-h, 56px); width: calc(50vw - 360px - 24px); max-width: 300px;
    transform: none; visibility: visible; background: none; border-right: 0; padding-top: 20px;
  }
  .toc-head button, #toc-open, .toc-backdrop { display: none; }
}
.bar {
  position: sticky; top: 0; z-index: 1; background: var(--bg);
  border-bottom: 1px solid var(--line);
}
.bar div {
  max-width: 720px; margin: 0 auto; padding: 10px 16px;
  display: flex; gap: 8px; align-items: center; font-size: 15px;
}
.bar a { text-decoration: none; white-space: nowrap; }
.bar .grow { flex: 1; }
@media (max-width: 350px) { .bar div { gap: 5px; font-size: 13px; } }
.bar [hidden] { display: none; }
.bar .now { flex-wrap: wrap; padding-top: 0; color: var(--muted); font-size: 14px; }
.bar .now span { min-width: 0; }
.bar .now audio { margin: 0; }
.bar button {
  cursor: pointer; font: inherit; color: var(--fg); background: var(--card);
  border: 1px solid var(--line); border-radius: 8px; padding: 4px 8px;
  white-space: nowrap;
}
.lessons { list-style: none; padding: 0; }
.lessons li {
  background: var(--card); border: 1px solid var(--line); border-radius: 12px;
  padding: 14px 16px; margin: 12px 0;
}
.lessons .title { font-weight: 600; display: block; margin-bottom: 6px; }
.lessons a { display: inline-block; margin: 4px 16px 4px 0; }
.note { color: var(--muted); font-size: 15px; }
.support { margin-top: 3em; text-align: center; font-size: 15px; color: var(--muted); }
"""

# The index on the side lists the sections (h2) and subsections (h3) of the
# lesson and highlights the one being read. On wide screens it stays at the
# left of the text; on phones the ☰ button of the top bar opens it.
#
# Every track plays in a single player in the top bar, which shows the time and
# lets you move in the track. The play button of a heading plays (or pauses)
# the track of that section; the play-all button plays the tracks of the lesson
# one after the other. Phones keep a page playing with the screen off only if it
# is the same audio element, and refuse to start another one in the background.
# The lock screen gets play/pause, previous/next and ±10 s buttons (Media Session).
# The speed button sets the speed (remembered between visits).
#
# The last position heard (track and time) is remembered for each lesson, also
# after the page is closed: when playback is interrupted (a call, the browser
# closing the page) the play-all button becomes "Reprendre" and goes on from
# there, a few seconds earlier.
SCRIPT = """
const player = document.getElementById('player');
const bar = document.querySelector('.bar');
const speeds = [1, 0.85, 0.7, 1.15];
const speedButton = document.getElementById('speed');
let speed = 1;
try { speed = parseFloat(localStorage.getItem('speed')) || 1; } catch (e) {}
function applySpeed() {
  speedButton.textContent = speed + '×';
  player.defaultPlaybackRate = speed;
  player.playbackRate = speed;
}
speedButton.addEventListener('click', () => {
  speed = speeds[(speeds.indexOf(speed) + 1) % speeds.length];
  try { localStorage.setItem('speed', speed); } catch (e) {}
  applySpeed();
});
player.addEventListener('play', () => { player.playbackRate = speed; });
applySpeed();

// The height of the top bar, for the index and the headings scrolled to.
function setBarHeight() {
  document.documentElement.style.setProperty('--bar-h', bar.offsetHeight + 'px');
}
setBarHeight();
if ('ResizeObserver' in window) new ResizeObserver(setBarHeight).observe(bar);

const toc = document.getElementById('toc');
const tocLinks = toc ? [...toc.querySelectorAll('a')] : [];

(() => {
  const open = document.getElementById('toc-open');
  if (!toc) { if (open) open.hidden = true; return; }
  const backdrop = document.getElementById('toc-backdrop');
  const wide = window.matchMedia('(min-width: 1140px)');
  function show(on) {
    toc.classList.toggle('open', on);
    backdrop.hidden = !on;
    open.setAttribute('aria-expanded', on);
  }
  open.addEventListener('click', () => show(!toc.classList.contains('open')));
  backdrop.addEventListener('click', () => show(false));
  document.getElementById('toc-close').addEventListener('click', () => show(false));
  document.addEventListener('keydown', e => { if (e.key === 'Escape') show(false); });
  tocLinks.forEach(a => a.addEventListener('click', () => show(false)));

  const heads = tocLinks.map(a => document.getElementById(decodeURIComponent(a.hash.slice(1))));
  let active = -1, queued = false;
  function spy() {
    queued = false;
    const y = bar.offsetHeight + 40;
    let i = 0;
    heads.forEach((h, k) => { if (h && h.getBoundingClientRect().top <= y) i = k; });
    if (i === active) return;
    if (active >= 0) tocLinks[active].classList.remove('active');
    active = i;
    const a = tocLinks[i];
    a.classList.add('active');
    // Keep the highlighted line visible in the index, without moving the page.
    if (wide.matches) {
      const top = a.offsetTop, bottom = top + a.offsetHeight;
      if (top < toc.scrollTop + 40) toc.scrollTop = top - 40;
      else if (bottom > toc.scrollTop + toc.clientHeight - 40) toc.scrollTop = bottom - toc.clientHeight + 40;
    }
  }
  addEventListener('scroll', () => {
    if (!queued) { queued = true; requestAnimationFrame(spy); }
  }, { passive: true });
  addEventListener('resize', spy);
  spy();
})();

(() => {
  const buttons = [...document.querySelectorAll('main .play')];
  const all = document.getElementById('all');
  const now = document.getElementById('now');
  const nowTitle = document.getElementById('now-title');
  if (!buttons.length) { all.hidden = true; return; }
  const BACK = 3;  // seconds replayed when resuming
  const key = 'position:' + location.pathname;
  let index = -1;      // the track loaded in the player
  let single = false;  // playing one section only, not the whole lesson
  // Each track is named after the heading of its section.
  const heads = buttons.map(b => b.closest('.has-play'));
  const names = heads.map(h => h.querySelector('.h-text').textContent.trim());

  function save(i, t) {
    try { localStorage.setItem(key, JSON.stringify({ i, t })); } catch (e) {}
  }
  function saved() {
    try {
      const p = JSON.parse(localStorage.getItem(key));
      if (p && buttons[p.i]) return p;
    } catch (e) {}
    return null;
  }
  function forget() {
    try { localStorage.removeItem(key); } catch (e) {}
  }

  function update() {
    const p = saved();
    const playing = !player.paused;
    all.textContent = playing ? '⏸ Pause' : p ? '▶ Reprendre' : '▶ Tout';
    const i = playing || !p ? index : p.i;
    now.hidden = i < 0;
    player.hidden = index < 0;
    if (i >= 0) nowTitle.textContent = (i + 1) + '/' + buttons.length + ' · ' + names[i];
    buttons.forEach((b, k) => {
      const on = playing && k === index;
      b.classList.toggle('on', on);
      b.setAttribute('aria-label', (on ? 'Pause : ' : 'Écouter : ') + names[k]);
    });
    const id = playing && index >= 0 ? heads[index].id : null;
    tocLinks.forEach(a => a.classList.toggle('playing', a.hash === '#' + id));
  }

  function progress(i, value) {
    buttons[i].style.setProperty('--p', value);
  }

  function show(i) {
    if (!document.hidden) heads[i].scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function play(i, t, one) {
    single = one;
    if (i !== index || player.error) {
      if (index >= 0) progress(index, 0);
      index = i;
      player.src = buttons[i].dataset.src;
    }
    // play() first, while still in the tap that asked for it.
    player.play().catch(update);
    if (t) {
      if (player.readyState >= 1) player.currentTime = t;
      else player.addEventListener('loadedmetadata', () => { player.currentTime = t; }, { once: true });
    }
    if ('mediaSession' in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: names[i], artist: document.title, album: 'Apprendre le français',
      });
    }
    if (!one) show(i);
    update();
  }

  function resume() {
    const p = saved() || { i: 0, t: 0 };
    play(p.i, Math.max(0, p.t - BACK), false);
  }

  all.addEventListener('click', () => {
    if (!player.paused) player.pause();
    else resume();
  });
  document.getElementById('restart').addEventListener('click', () => play(0, 0, false));

  buttons.forEach((b, i) => b.addEventListener('click', () => {
    if (i !== index) play(i, 0, true);
    else if (!player.paused) player.pause();
    else player.play().catch(update);
  }));

  player.addEventListener('timeupdate', () => {
    if (index < 0 || !(player.currentTime > 0)) return;
    save(index, player.currentTime);
    if (player.duration) progress(index, (100 * player.currentTime / player.duration).toFixed(1));
  });
  player.addEventListener('ended', () => {
    if (!single && index + 1 < buttons.length) {
      play(index + 1, 0, false);
      return;
    }
    if (index + 1 < buttons.length) save(index + 1, 0);
    else forget();
    progress(index, 0);
    index = -1;
    update();
  });
  ['play', 'pause', 'error'].forEach(e => player.addEventListener(e, update));

  // Back to the page: show the section that is playing.
  document.addEventListener('visibilitychange', () => {
    if (!player.paused && !single && index >= 0) show(index);
  });

  if ('mediaSession' in navigator) {
    const on = (action, handler) => {
      try { navigator.mediaSession.setActionHandler(action, handler); } catch (e) {}
    };
    on('play', () => { if (index >= 0) player.play(); else resume(); });
    on('pause', () => player.pause());
    on('previoustrack', () => play(Math.max(0, index - 1), 0, false));
    on('nexttrack', () => { if (index + 1 < buttons.length) play(index + 1, 0, false); });
    on('seekbackward', () => { player.currentTime = Math.max(0, player.currentTime - 10); });
    on('seekforward', () => { player.currentTime += 10; });
  }

  update();
})();
"""


def page(title, body, home, bar="", script=""):
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#1f4fa3">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Français">
<link rel="manifest" href="{home}manifest.webmanifest">
<title>{html.escape(title)}</title>
<style>{STYLE}</style>
</head>
<body>
{bar}
<main>
{body}
</main>
{script}
</body>
</html>
"""


def lesson_title(text):
    match = re.search(r"^# (.+)$", text, re.M)
    return match.group(1) if match else ""


def slug(text, used):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60] or "section"
    if base[0].isdigit():
        base = "s" + base   # an id usable in CSS
    name, n = base, 2
    while name in used:
        name, n = f"{base}-{n}", n + 1
    used.add(name)
    return name


def plain_heading(inner):
    """The text of a heading, without its translation: for the index."""
    inner = re.sub(r"<!--.*?-->", "", inner, flags=re.S)
    inner = re.sub(r"\s*\(<em>.*?</em>\)", "", inner, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", inner)).strip()


def play_button(src, inner):
    return (f'<button class="play" type="button" data-src="{src}">{PLAY_ICON}</button>'
            f'<span class="h-text">{inner}</span>')


def render_lesson(md, text, version):
    """The lesson as HTML, and the index of its sections."""
    body = md.render(text)
    # The texts of the listening exercises, folded: listen first, then read.
    body = LISTEN_BLOCK.sub(
        lambda m: f'{m.group(1)}\n<details class="text"><summary>{TEXT_LABEL[version]}</summary>\n'
        f'{m.group(2).strip()}\n</details>\n{m.group(3)}',
        body,
    )
    # An id on each heading, for the index.
    used, toc = set(), []

    def add_id(m):
        level, inner = int(m.group(1)), m.group(2)
        name = slug(plain_heading(inner), used)
        if level in (2, 3):
            toc.append((level, name, plain_heading(inner)))
        return f'<h{level} id="{name}">{inner}</h{level}>'

    body = HEADING.sub(add_id, body)
    # The track of a section: a play button at the left of its heading.
    body = HEADING_AUDIO.sub(
        lambda m: f'<h{m.group(1)} id="{m.group(2)}" class="has-play">'
        f'{play_button(m.group(4), m.group(3))}</h{m.group(1)}>',
        body,
    )
    body = AUDIO_LINK.sub(lambda m: f'<p class="has-play">{play_button(m.group(1), m.group(2))}</p>', body)
    return LESSON_LINK.sub(r'href="\1.html"', body), toc


def toc_html(toc):
    """The index: the sections, each with its subsections."""
    if not toc:
        return ""
    out, open_sub = [], False
    for level, name, label in toc:
        link = f'<a href="#{name}">{html.escape(label)}</a>'
        if level == 3 and out:
            if not open_sub:
                out[-1] = out[-1].removesuffix("</li>") + "<ol>"
                open_sub = True
            out.append(f"<li>{link}</li>")
            continue
        if open_sub:
            out.append("</ol></li>")
            open_sub = False
        out.append(f"<li>{link}</li>")
    if open_sub:
        out.append("</ol></li>")
    return (
        '<aside class="toc" id="toc" aria-label="Sommaire">'
        '<div class="toc-head"><span>Sommaire</span>'
        '<button id="toc-close" type="button" aria-label="Fermer">✕</button></div>'
        f'<ol>{"".join(out)}</ol></aside>'
        '<div class="toc-backdrop" id="toc-backdrop" hidden></div>'
    )


def build(out):
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "audio", out / "audio")

    md = MarkdownIt("commonmark", {"typographer": False}).enable("table")
    lessons = {}
    for version, _, _ in VERSIONS:
        for path in sorted((ROOT / "lessons" / version).glob("*.md")):
            text = path.read_text(encoding="utf-8")
            title = lesson_title(text)
            # The plain-text title, for the browser tab and the lesson list.
            plain = re.sub(r"[*_]", "", title)
            lessons.setdefault(path.stem, {})[version] = plain

            others = "".join(
                f'<a href="../{other}/{path.stem}.html">{label}</a>'
                for other, _, label in VERSIONS
                if other != version and (ROOT / "lessons" / other / path.name).exists()
            )
            bar = (
                '<nav class="bar"><div>'
                '<button id="toc-open" type="button" aria-label="Sommaire"'
                ' aria-controls="toc" aria-expanded="false">☰</button>'
                '<a href="../../index.html">← Leçons</a>'
                '<span class="grow"></span>'
                f"{others}"
                '<button id="all" type="button">▶ Tout</button>'
                '<button id="speed" type="button" aria-label="Vitesse">1×</button>'
                "</div>"
                '<div class="now" id="now" hidden>'
                '<span id="now-title" class="grow"></span>'
                '<button id="restart" type="button">⏮ Début</button>'
                '<audio id="player" controls preload="auto" hidden></audio>'
                "</div></nav>"
            )
            content, toc = render_lesson(md, text, version)
            body = content + SUPPORT[version]
            bar += toc_html(toc)
            target = out / "lessons" / version / f"{path.stem}.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(page(plain, body, "../../", bar, f"<script>{SCRIPT}</script>"), encoding="utf-8")

    def item(stem, titles):
        # The French title, without the translation, which differs in each version.
        name = re.sub(r"\s*\(.*\)$", "", titles.get("french-only") or next(iter(titles.values())))
        name = re.sub(r"^Histoire .*? — ", "", name)   # the genre is in the heading
        links = "".join(
            f'<a href="lessons/{version}/{stem}.html">{label}</a>'
            for version, label, _ in VERSIONS
            if version in titles
        )
        return f'<li><span class="title">{html.escape(name)}</span>{links}</li>'

    lessons_html = [item(stem, titles) for stem, titles in sorted(lessons.items())
                    if not stem.startswith("histoire-")]
    stories_html = ""
    for key, heading in GENRES:
        stories = [item(stem, titles) for stem, titles in sorted(lessons.items())
                   if stem.startswith(f"histoire-{key}-")]
        if stories:
            stories_html += f'<h3>{heading}</h3><ul class="lessons">{"".join(stories)}</ul>'
    if stories_html:
        stories_html = (
            "<h2>Histoires</h2>"
            '<p class="note">Des histoires plus longues, à lire après la leçon '
            f"{STORIES_AFTER}. (<em>Racconti più lunghi, da leggere dopo la lezione "
            f"{STORIES_AFTER}.</em>) (<em>Longer stories, to read after lesson "
            f"{STORIES_AFTER}.</em>)</p>" + stories_html
        )
    # The stories come right after the lesson they are written for.
    split = sum(1 for stem in lessons if re.match(r"\d+-", stem) and int(stem.split("-")[0]) <= STORIES_AFTER)
    index = (
        "<h1>Apprendre le français</h1>"
        '<p class="note">Un cours de français pour les italiens et les anglophones. '
        "(<em>Un corso di francese per italiani.</em>) "
        "(<em>A French course for English speakers.</em>)</p>"
        f'<h2>Leçons</h2><ul class="lessons">{"".join(lessons_html[:split])}</ul>'
        + stories_html
        + (f'<h2>Suite des leçons</h2><ul class="lessons">{"".join(lessons_html[split:])}</ul>'
           if lessons_html[split:] else "")
        + SUPPORT["french-italian"]
    )
    (out / "index.html").write_text(page("Apprendre le français", index, ""), encoding="utf-8")
    (out / "manifest.webmanifest").write_text(
        '{"name": "Apprendre le français", "short_name": "Français",'
        ' "start_url": "./index.html", "display": "standalone",'
        ' "background_color": "#fbfaf7", "theme_color": "#1f4fa3"}\n',
        encoding="utf-8",
    )
    # Serve the files as they are, without Jekyll.
    (out / ".nojekyll").write_text("")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "_site")
    args = parser.parse_args()
    build(args.out)
    print(f"Site written to {args.out}")


if __name__ == "__main__":
    main()
