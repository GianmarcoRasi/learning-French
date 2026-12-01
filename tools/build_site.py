#!/usr/bin/env python3
"""Build the lessons website, to read and listen to the lessons on a phone.

Each lesson is written in three versions (lessons/french-italian/,
lessons/french-english/ and lessons/french-only/), with the same headings and
the same tracks. The site makes a single page of each lesson, with the three
versions of every section side by side: the button at the right of each heading
chooses the translation of that section (Italian, English, or French only), and
the one in the top bar, or on the title, chooses it for the whole lesson (and is
remembered). The page has an index of its sections on the side, and each 🎧 link
to a track becomes a small play button at the left of the heading above it,
which plays the track of the translation shown. The texts of the listening
exercises are folded, to listen before reading.
The audio files are copied with the same relative paths as in the repository.
The old addresses of the versions (lessons/<version>/<lesson>.html) redirect to
the lesson page, with that translation chosen.

Every five lessons there is a summary page (resume-<first>-<last>.md) and a
page of writing exercises (ecriture-<first>-<last>.md), written like the
lessons; the home page lists them right after their last lesson.

The site is published on GitHub Pages by .github/workflows/pages.yml.

Usage:
    python tools/build_site.py              # writes _site/
    python tools/build_site.py --out DIR
"""

import argparse
import hashlib
import html
import re
import shutil
import unicodedata
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent.parent
# (folder, code, short label on the buttons, name in the list of the button)
VERSIONS = [
    ("french-italian", "it", "IT", "Italiano"),
    ("french-english", "en", "EN", "English"),
    ("french-only", "fr", "FR", "Seulement en français"),
]
CODE = {version: code for version, code, _, _ in VERSIONS}
# The translation shown before the reader chooses one: English, or Italian when
# the browser speaks Italian (set by HEAD_SCRIPT).
DEFAULT = "en"

# The stories: lessons/<version>/histoire-<genre>-<title>.md, listed on the home
# page after lesson STORIES_AFTER, by genre, in this order.
STORIES_AFTER = 5
GENRES = [
    ("fantastique", "Fantastique (<em>Fantasy</em>)"),
    ("policiere", "Policier (<em>Giallo</em>) (<em>Mystery</em>)"),
    ("science-fiction", "Science-fiction (<em>Fantascienza</em>) (<em>Sci-fi</em>)"),
    ("amour", "Amour (<em>Romantico</em>) (<em>Romance</em>)"),
]

# The review pages of each block of five lessons: resume-01-05 (the summary
# tables) and ecriture-01-05 (the writing exercises), listed after lesson 5.
REVIEW = re.compile(r"^(?P<kind>resume|ecriture)-(?P<first>\d+)-(?P<last>\d+)$")
REVIEW_ORDER = ["resume", "ecriture"]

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
# A link to a lesson: ../<version>/<lesson>.md, or <lesson>.md.
LESSON_LINK = re.compile(r'href="(?:\.\./([a-z-]+)/)?([^":/]+)\.md"')
HEADING = re.compile(r"<h([1-4])>(.*?)</h\1>", re.S)
# A heading with its translation, as the page is cut into sections at each one.
HEADING_START = re.compile(r"<h([1-4])[ >]")
# A heading followed by the 🎧 link of its track.
HEADING_AUDIO = re.compile(r'<h([1-4])>((?:(?!</h[1-4]>).)*)</h\1>\s*<p>🎧 <a href="([^"]+\.mp3)">[^<]+</a></p>', re.S)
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
@media (min-width: 1000px) {
  /* Wide windows: the index is a column on the left and the lesson takes the
     rest of the width (up to --cap); the pair is centred only when the window
     is wider than both. ☰ folds and unfolds the index. */
  :root {
    --toc-w: 280px; --cap: 940px;
    --side: max(0px, (100vw - var(--toc-w) - var(--cap) - 32px) / 2);
  }
  .toc {
    z-index: 0; top: var(--bar-h, 56px); left: var(--side); width: var(--toc-w);
    transform: none; visibility: visible; background: none; padding-top: 20px;
    transition: none;
  }
  .toc ~ main, body:has(.toc) .bar div {
    max-width: calc(var(--cap) + 32px);
    margin-left: calc(var(--side) + var(--toc-w)); margin-right: auto;
  }
  .toc-folded .toc { display: none; }
  .toc-folded .toc ~ main, .toc-folded body:has(.toc) .bar div {
    margin-left: auto; margin-right: auto;
  }
  .toc-backdrop { display: none; }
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
.seg { scroll-margin-top: calc(var(--bar-h, 56px) + 12px); }
/* Each section holds its three versions; only the chosen one is shown. */
.seg > .v { display: none; }
html[data-lang="it"] .seg:not([data-show]) > .v[data-lang="it"],
html[data-lang="en"] .seg:not([data-show]) > .v[data-lang="en"],
html[data-lang="fr"] .seg:not([data-show]) > .v[data-lang="fr"],
.seg[data-show="it"] > .v[data-lang="it"],
.seg[data-show="en"] > .v[data-lang="en"],
.seg[data-show="fr"] > .v[data-lang="fr"] { display: block; }
.hd { display: flex; gap: 10px; align-items: flex-start; }
.hd .h-text { flex: 1; min-width: 0; }
.lang-btn {
  flex: none; cursor: pointer; font: 600 12px/1 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  letter-spacing: 0.03em; color: var(--muted); background: var(--card);
  border: 1px solid var(--line); border-radius: 999px; padding: 6px 8px 6px 10px; margin-top: 0.1em;
  white-space: nowrap;
}
h1 .lang-btn { margin-top: 0.2em; }
.lang-btn::after { content: " ▾"; font-size: 10px; }
.lang-btn:hover, .lang-btn[aria-expanded="true"] { color: var(--accent); border-color: var(--accent); }
.lang-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.bar .lang-btn { font-size: 13px; padding: 5px 8px 5px 10px; margin: 0; border-radius: 8px; color: var(--fg); }
.lang-menu {
  position: fixed; z-index: 5; margin: 0; padding: 4px; list-style: none; min-width: 210px;
  background: var(--card); border: 1px solid var(--line); border-radius: 10px;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.18); font-size: 15px; line-height: 1.3;
}
.lang-menu[hidden] { display: none; }
.lang-menu .scope { padding: 6px 10px 4px; color: var(--muted); font-size: 12px; }
.lang-menu li[role="option"] {
  display: flex; gap: 10px; padding: 8px 10px; border-radius: 6px; cursor: pointer;
}
.lang-menu li[role="option"] b { width: 22px; color: var(--muted); font-size: 12px; padding-top: 2px; }
.lang-menu li[role="option"]:hover, .lang-menu li.focus { background: var(--bg); }
.lang-menu li[aria-selected="true"] { color: var(--accent); }
.lang-menu li[aria-selected="true"]::after { content: "✓"; margin-left: auto; }
.lessons a.title { display: block; text-decoration: none; margin: 0; }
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
  const wide = window.matchMedia('(min-width: 1000px)');
  const root = document.documentElement;
  // Narrow windows: the index slides in over the page.
  function show(on) {
    toc.classList.toggle('open', on);
    backdrop.hidden = !on;
    sync();
  }
  // Wide windows: the index is a column that can be folded away.
  function fold(on) {
    root.classList.toggle('toc-folded', on);
    try { localStorage.setItem('tocFolded', on ? '1' : '0'); } catch (e) {}
    sync();
  }
  function sync() {
    const visible = wide.matches ? !root.classList.contains('toc-folded') : toc.classList.contains('open');
    open.setAttribute('aria-expanded', visible);
    open.title = visible ? 'Replier le sommaire' : 'Afficher le sommaire';
  }
  function toggle(on) { wide.matches ? fold(!on) : show(on); }
  open.addEventListener('click', () => toggle(open.getAttribute('aria-expanded') !== 'true'));
  backdrop.addEventListener('click', () => show(false));
  document.getElementById('toc-close').addEventListener('click', () => toggle(false));
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !wide.matches) show(false); });
  tocLinks.forEach(a => a.addEventListener('click', () => { if (!wide.matches) show(false); }));
  wide.addEventListener('change', () => { if (wide.matches) show(false); else sync(); });
  sync();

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

// The translation shown in a section: its own choice, or the one of the page.
const root = document.documentElement;
function shownLang(seg) { return seg.dataset.show || root.dataset.lang; }

// The translation buttons. The one at the right of a heading chooses the
// translation of that section and of its subsections; the one of the title and
// the one of the top bar choose it for the whole lesson, and it is remembered.
(() => {
  const LANGS = {
    it: ['IT', 'Italiano', 'Questa sezione', 'Tutta la lezione'],
    en: ['EN', 'English', 'This section', 'The whole lesson'],
    fr: ['FR', 'Seulement en français', '', ''],
  };
  const segs = [...document.querySelectorAll('main .seg')];
  const barButton = document.getElementById('lang');
  const menu = document.createElement('ul');
  menu.className = 'lang-menu';
  menu.setAttribute('role', 'listbox');
  menu.hidden = true;
  document.body.append(menu);
  let opener = null;

  function isGlobal(btn) {
    const seg = btn.closest('.seg');
    return !seg || seg.dataset.level === '1';
  }
  // A section and its subsections.
  function scope(seg) {
    const level = +seg.dataset.level, out = [seg];
    for (let i = segs.indexOf(seg) + 1; i < segs.length && +segs[i].dataset.level > level; i++) out.push(segs[i]);
    return out;
  }
  function labelBar() {
    if (!barButton) return;
    const l = LANGS[root.dataset.lang];
    barButton.textContent = l[0];
    barButton.setAttribute('aria-label', 'Traduction : ' + l[1]);
  }

  function setLang(lang, seg) {
    // Keep the section being read where it is on the screen.
    const top = bar.offsetHeight;
    const anchor = seg || segs.find(s => s.getBoundingClientRect().bottom > top + 1);
    const before = anchor ? anchor.getBoundingClientRect().top : 0;
    let changed;
    if (!seg) {
      root.dataset.lang = lang;
      try {
        localStorage.setItem('lang', lang);
        if (lang !== 'fr') localStorage.setItem('translation', lang);
      } catch (e) {}
      segs.forEach(s => delete s.dataset.show);
      changed = segs;
      labelBar();
    } else {
      changed = scope(seg);
      changed.forEach(s => {
        if (lang === root.dataset.lang) delete s.dataset.show;
        else s.dataset.show = lang;
      });
    }
    if (anchor) window.scrollBy(0, anchor.getBoundingClientRect().top - before);
    document.dispatchEvent(new CustomEvent('langchange', { detail: changed }));
  }

  function options() { return [...menu.querySelectorAll('[role="option"]')]; }

  function open(btn) {
    opener = btn;
    const seg = btn.closest('.seg');
    const global = isGlobal(btn);
    const current = global ? root.dataset.lang : shownLang(seg);
    const page = LANGS[root.dataset.lang];
    const label = global ? ['Toute la leçon', page[3]] : ['Cette section', page[2]];
    menu.innerHTML = `<li class="scope" role="presentation">${label[0]}${label[1] ? ` (<em>${label[1]}</em>)` : ''}</li>` +
      Object.entries(LANGS).map(([k, l]) =>
        `<li role="option" tabindex="-1" data-lang="${k}" aria-selected="${k === current}"><b>${l[0]}</b><span>${l[1]}</span></li>`
      ).join('');
    menu.hidden = false;
    const r = btn.getBoundingClientRect();
    const w = menu.offsetWidth, h = menu.offsetHeight;
    menu.style.left = Math.max(8, Math.min(r.right - w, innerWidth - w - 8)) + 'px';
    menu.style.top = (r.bottom + 6 + h > innerHeight && r.top - 6 - h > 0 ? r.top - 6 - h : r.bottom + 6) + 'px';
    btn.setAttribute('aria-expanded', 'true');
    const opts = options();
    (opts.find(o => o.dataset.lang === current) || opts[0]).focus({ preventScroll: true });
  }

  function close(focusBack) {
    if (!opener) return;
    menu.hidden = true;
    opener.setAttribute('aria-expanded', 'false');
    if (focusBack) opener.focus({ preventScroll: true });
    opener = null;
  }

  function choose(lang) {
    const btn = opener, seg = btn.closest('.seg'), global = isGlobal(btn);
    close(false);
    setLang(lang, global ? null : seg);
    // The button that was pressed is now hidden with its version: focus the new one.
    const next = btn === barButton ? barButton
      : seg.querySelector(`:scope > .v[data-lang="${shownLang(seg)}"] .lang-btn`);
    if (next) next.focus({ preventScroll: true });
  }

  document.addEventListener('click', e => {
    const btn = e.target.closest('.lang-btn');
    if (btn) {
      const again = btn === opener;
      close(false);
      if (!again) open(btn);
      return;
    }
    const option = e.target.closest('.lang-menu [role="option"]');
    if (option) { choose(option.dataset.lang); return; }
    if (opener && !menu.contains(e.target)) close(false);
    const link = e.target.closest('a[data-set-lang]');
    if (link) {
      e.preventDefault();
      let lang = link.dataset.setLang;
      if (lang === 'tr') {
        try { lang = localStorage.getItem('translation'); } catch (e) {}
        if (!/^(it|en)$/.test(lang || '')) lang = /^it\b/i.test(navigator.language || '') ? 'it' : 'en';
      }
      setLang(lang, null);
    }
  });
  menu.addEventListener('keydown', e => {
    const opts = options(), i = opts.indexOf(document.activeElement);
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      opts[(i + (e.key === 'ArrowDown' ? 1 : opts.length - 1)) % opts.length].focus({ preventScroll: true });
    } else if (e.key === 'Home' || e.key === 'End') {
      e.preventDefault();
      opts[e.key === 'Home' ? 0 : opts.length - 1].focus({ preventScroll: true });
    } else if ((e.key === 'Enter' || e.key === ' ') && i >= 0) {
      e.preventDefault();
      choose(opts[i].dataset.lang);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      close(true);
    } else if (e.key === 'Tab') {
      close(true);
    }
  });
  addEventListener('resize', () => close(false));
  addEventListener('scroll', () => { if (opener && !menu.contains(document.activeElement)) close(false); }, { passive: true });
  labelBar();
})();

(() => {
  const all = document.getElementById('all');
  const now = document.getElementById('now');
  const nowTitle = document.getElementById('now-title');
  // A track: the n-th play button of a section, in each of its versions.
  const tracks = [];
  document.querySelectorAll('main .seg').forEach(seg => {
    const versions = [...seg.querySelectorAll(':scope > .v')];
    const n = Math.max(0, ...versions.map(v => v.querySelectorAll('.play').length));
    for (let k = 0; k < n; k++) {
      tracks.push({ seg, k, buttons: versions.map(v => v.querySelectorAll('.play')[k]).filter(Boolean) });
    }
  });
  if (!tracks.length) { all.hidden = true; return; }
  const BACK = 3;  // seconds replayed when resuming
  const key = 'position:' + location.pathname;
  let index = -1;      // the track loaded in the player
  let loaded = '';     // its file: the version of the track shown when it started
  let single = false;  // playing one section only, not the whole lesson

  // The button of a track in the version shown, its file and its name (the heading).
  function button(i) {
    const t = tracks[i];
    const v = t.seg.querySelector(`:scope > .v[data-lang="${shownLang(t.seg)}"]`);
    return (v && v.querySelectorAll('.play')[t.k]) || t.buttons[0];
  }
  function src(i) { return button(i).dataset.src; }
  function nameOf(b) { return b.closest('.has-play').querySelector('.h-text').textContent.trim(); }
  function name(i) { return nameOf(button(i)); }

  function save(i, t) {
    try { localStorage.setItem(key, JSON.stringify({ i, t, src: loaded })); } catch (e) {}
  }
  function saved() {
    try {
      const p = JSON.parse(localStorage.getItem(key));
      if (p && tracks[p.i]) return p;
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
    if (i >= 0) nowTitle.textContent = (i + 1) + '/' + tracks.length + ' · ' + name(i);
    tracks.forEach((t, k) => t.buttons.forEach(b => {
      const on = playing && k === index && b.dataset.src === loaded;
      b.classList.toggle('on', on);
      b.setAttribute('aria-label', (on ? 'Pause : ' : 'Écouter : ') + nameOf(b));
    }));
    const id = playing && index >= 0 ? tracks[index].seg.id : null;
    tocLinks.forEach(a => a.classList.toggle('playing', a.hash === '#' + id));
  }

  function progress(i, value) {
    tracks[i].buttons.forEach(b => b.style.setProperty('--p', b.dataset.src === loaded ? value : 0));
  }

  function show(i) {
    if (!document.hidden) tracks[i].seg.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function play(i, t, one) {
    single = one;
    if (i !== index || loaded !== src(i) || player.error) {
      if (index >= 0) progress(index, 0);
      index = i;
      loaded = src(i);
      player.src = loaded;
    }
    // play() first, while still in the tap that asked for it.
    player.play().catch(update);
    if (t) {
      if (player.readyState >= 1) player.currentTime = t;
      else player.addEventListener('loadedmetadata', () => { player.currentTime = t; }, { once: true });
    }
    if ('mediaSession' in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: name(i), artist: document.title, album: 'Apprendre le français',
      });
    }
    if (!one) show(i);
    update();
  }

  function resume() {
    const p = saved() || { i: 0, t: 0 };
    // The position is kept only in the same version of the track.
    const same = !p.src || p.src === src(p.i);
    play(p.i, same ? Math.max(0, p.t - BACK) : 0, false);
  }

  all.addEventListener('click', () => {
    if (!player.paused) player.pause();
    else resume();
  });
  document.getElementById('restart').addEventListener('click', () => play(0, 0, false));

  tracks.forEach((t, i) => t.buttons.forEach(b => b.addEventListener('click', () => {
    if (i !== index || loaded !== b.dataset.src) play(i, 0, true);
    else if (!player.paused) player.pause();
    else player.play().catch(update);
  })));

  // Another translation chosen for the section playing: go on in that version.
  document.addEventListener('langchange', e => {
    if (index >= 0 && e.detail.includes(tracks[index].seg) && loaded !== src(index)) {
      if (!player.paused) play(index, 0, single);
      else { progress(index, 0); index = -1; }
    }
    update();
  });

  player.addEventListener('timeupdate', () => {
    if (index < 0 || !(player.currentTime > 0)) return;
    save(index, player.currentTime);
    if (player.duration) progress(index, (100 * player.currentTime / player.duration).toFixed(1));
  });
  player.addEventListener('ended', () => {
    if (!single && index + 1 < tracks.length) {
      play(index + 1, 0, false);
      return;
    }
    progress(index, 0);
    loaded = '';
    if (index + 1 < tracks.length) save(index + 1, 0);
    else forget();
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
    on('nexttrack', () => { if (index + 1 < tracks.length) play(index + 1, 0, false); });
    on('seekbackward', () => { player.currentTime = Math.max(0, player.currentTime - 10); });
    on('seekforward', () => { player.currentTime += 10; });
  }

  update();
})();
"""


# Before the page is drawn: the translation chosen (in the address, as the old
# pages of the versions send it, or remembered), so that the page does not
# change under the reader's eyes.
HEAD_SCRIPT = """
(function () {
  var l = null, ok = /^(it|en|fr)$/;
  try {
    var q = new URLSearchParams(location.search).get('lang');
    if (ok.test(q || '')) {
      l = q;
      localStorage.setItem('lang', q);
      if (q !== 'fr') localStorage.setItem('translation', q);
      history.replaceState(null, '', location.pathname + location.hash);
    } else {
      l = localStorage.getItem('lang');
    }
  } catch (e) {}
  if (!ok.test(l || '')) l = /^it\\b/i.test(navigator.language || '') ? 'it' : '%s';
  document.documentElement.dataset.lang = l;
  try {
    if (localStorage.getItem('tocFolded') === '1') document.documentElement.classList.add('toc-folded');
  } catch (e) {}
})();
""" % DEFAULT


def page(title, body, home, bar="", script="", head=""):
    return f"""<!doctype html>
<html lang="fr" data-lang="{DEFAULT}">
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
{head}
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
    inner = re.sub(r'<button class="lang-btn".*?</button>', "", inner, flags=re.S)
    inner = re.sub(r"\s*\(<em>.*?</em>\)", "", inner, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", inner)).strip()


def play_button(src, inner):
    return (f'<button class="play" type="button" data-src="{src}">{PLAY_ICON}</button>'
            f'<span class="h-text">{inner}</span>')


def lang_button(version):
    _, code, short, name = next(v for v in VERSIONS if v[0] == version)
    return (f'<button class="lang-btn" type="button" aria-haspopup="listbox" aria-expanded="false"'
            f' aria-label="Traduction : {name}">{short}</button>')


def render_version(md, text, version, stem):
    """One version of the lesson as HTML, cut into sections, one per heading:
    a list of (heading level, or 0 for the text before the first heading, HTML)."""
    body = md.render(text)
    # The pages are in lessons/, the tracks in audio/<version>/.
    body = body.replace('href="../../audio/', 'href="../audio/')
    # The texts of the listening exercises, folded: listen first, then read.
    body = LISTEN_BLOCK.sub(
        lambda m: f'{m.group(1)}\n<details class="text"><summary>{TEXT_LABEL[version]}</summary>\n'
        f'{m.group(2).strip()}\n</details>\n{m.group(3)}',
        body,
    )
    button = lang_button(version)
    # The track of a section: a play button at the left of its heading, and
    # the translation button at the right of every heading.
    body = HEADING_AUDIO.sub(
        lambda m: f'<h{m.group(1)} class="hd has-play">'
        f'{play_button(m.group(3), m.group(2))}{button}</h{m.group(1)}>',
        body,
    )
    body = HEADING.sub(
        lambda m: f'<h{m.group(1)} class="hd"><span class="h-text">{m.group(2)}</span>{button}</h{m.group(1)}>',
        body,
    )
    body = AUDIO_LINK.sub(lambda m: f'<p class="has-play">{play_button(m.group(1), m.group(2))}</p>', body)

    # A link to another version of this lesson chooses that translation for the
    # page; a link to another lesson goes to its page.
    def link(m):
        other, name = m.group(1), m.group(2)
        if name == stem and other in CODE:
            # From the French-only version: back to the translation read before.
            code = "tr" if version == "french-only" and other != version else CODE[other]
            return f'href="?lang={CODE[other]}" data-set-lang="{code}"'
        return f'href="{name}.html"'

    body = LESSON_LINK.sub(link, body)
    starts = [m.start() for m in HEADING_START.finditer(body)]
    parts = [body[a:b] for a, b in zip([0] + starts, starts + [len(body)])]
    sections = [(0, parts[0])] + [(int(p[2]), p) for p in parts[1:]]
    for _, part in sections:
        if part.count("<details") != part.count("</details>"):
            raise SystemExit(f"{version}/{stem}: a heading inside a folded box")
    return sections


def render_lesson(md, stem):
    """The lesson as HTML, with the versions of each section side by side, and
    the index of its sections."""
    versions = {}
    for version, _, _, _ in VERSIONS:
        path = ROOT / "lessons" / version / f"{stem}.md"
        if path.exists():
            versions[version] = render_version(md, path.read_text(encoding="utf-8"), version, stem)
    shapes = {version: [level for level, _ in sections] for version, sections in versions.items()}
    first = next(iter(versions))
    for version, shape in shapes.items():
        if shape != shapes[first]:
            raise SystemExit(f"{stem}: the headings of {version} differ from those of {first}")

    used, toc, out = set(), [], []
    for i, level in enumerate(shapes[first]):
        inner = ""
        attrs = f' data-level="{level}"'
        if level:
            heading = HEADING_START.sub("", versions[first][i][1].split("</h", 1)[0], count=1)
            label = plain_heading(heading.split(">", 1)[-1])
            name = slug(label, used)
            attrs = f' id="{name}"' + attrs
            if level in (2, 3):
                toc.append((level, name, label))
        for version, sections in versions.items():
            content = sections[i][1].strip()
            if content:
                inner += f'<div class="v" data-lang="{CODE[version]}">\n{content}\n</div>\n'
        if inner:
            out.append(f'<div class="seg"{attrs}>\n{inner}</div>')
    return "\n".join(out), toc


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
        '<button id="toc-close" type="button" aria-label="Replier">✕</button></div>'
        f'<ol>{"".join(out)}</ol></aside>'
        '<div class="toc-backdrop" id="toc-backdrop" hidden></div>'
    )


def redirect(target):
    """A page that sends to another address (the old pages of the versions)."""
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={target}">
<link rel="canonical" href="{target.split('?')[0]}">
<title>Apprendre le français</title>
<script>location.replace({target!r} + location.hash);</script>
</head>
<body><p><a href="{target}">{target}</a></p></body>
</html>
"""


AUDIO_URL = re.compile(r'(href|data-src)="\.\./(audio/[^"?]+\.mp3)"')


def versioned_audio(text):
    """Add ?v=<hash of the file> to each track URL, so that browsers load a
    rebuilt track instead of the copy they have in their cache."""
    def add(m):
        digest = hashlib.sha1((ROOT / m[2]).read_bytes()).hexdigest()[:10]
        return f'{m[1]}="../{m[2]}?v={digest}"'
    return AUDIO_URL.sub(add, text)


def build(out):
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "audio", out / "audio")

    md = MarkdownIt("commonmark", {"typographer": False}).enable("table")
    lessons = {}
    for version, _, _, _ in VERSIONS:
        for path in sorted((ROOT / "lessons" / version).glob("*.md")):
            title = lesson_title(path.read_text(encoding="utf-8"))
            # The plain-text title, for the browser tab and the lesson list.
            lessons.setdefault(path.stem, {})[version] = re.sub(r"[*_]", "", title)
            # The old address of this version goes to the lesson page.
            old = out / "lessons" / version / f"{path.stem}.html"
            old.parent.mkdir(parents=True, exist_ok=True)
            old.write_text(redirect(f"../{path.stem}.html?lang={CODE[version]}"), encoding="utf-8")

    bar = (
        '<nav class="bar"><div>'
        '<button id="toc-open" type="button" aria-label="Sommaire"'
        ' aria-controls="toc" aria-expanded="false">☰</button>'
        '<a href="../index.html">← Leçons</a>'
        '<span class="grow"></span>'
        '<button id="lang" class="lang-btn" type="button" aria-haspopup="listbox"'
        ' aria-expanded="false" aria-label="Traduction">EN</button>'
        '<button id="all" type="button">▶ Tout</button>'
        '<button id="speed" type="button" aria-label="Vitesse">1×</button>'
        "</div>"
        '<div class="now" id="now" hidden>'
        '<span id="now-title" class="grow"></span>'
        '<button id="restart" type="button">⏮ Début</button>'
        '<audio id="player" controls preload="auto" hidden></audio>'
        "</div></nav>"
    )
    support = "".join(
        f'<div class="v" data-lang="{CODE[version]}">{SUPPORT[version]}</div>' for version, _, _, _ in VERSIONS
    )
    for stem, titles in lessons.items():
        content, toc = render_lesson(md, stem)
        body = content + f'\n<div class="seg" data-level="0">{support}</div>'
        # The French title, without the translation, for the browser tab.
        title = re.sub(r"\s*\(.*\)$", "", titles.get("french-only") or next(iter(titles.values())))
        target = out / "lessons" / f"{stem}.html"
        target.write_text(
            versioned_audio(page(title, body, "../", bar + toc_html(toc), f"<script>{SCRIPT}</script>",
                                 f"<script>{HEAD_SCRIPT}</script>")),
            encoding="utf-8",
        )

    def item(stem, titles):
        # The French title, without the translation, which differs in each version.
        name = re.sub(r"\s*\(.*\)$", "", titles.get("french-only") or next(iter(titles.values())))
        name = re.sub(r"^Histoire .*? — ", "", name)   # the genre is in the heading
        return f'<li><a class="title" href="lessons/{stem}.html">{html.escape(name)}</a></li>'

    # The lessons, each followed by the review pages (summary, then writing)
    # of the block of lessons that ends with it.
    def after(stem):
        m = REVIEW.match(stem)
        return (int(m["last"]), 1, REVIEW_ORDER.index(m["kind"])) if m else (int(stem.split("-")[0]), 0, 0)

    course = sorted((stem for stem in lessons if re.match(r"\d+-", stem) or REVIEW.match(stem)), key=after)
    lessons_html = [item(stem, lessons[stem]) for stem in course]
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
    split = sum(1 for stem in course if after(stem)[0] <= STORIES_AFTER)
    index = (
        "<h1>Apprendre le français</h1>"
        '<p class="note">Un cours de français pour les italiens et les anglophones. '
        "(<em>Un corso di francese per italiani.</em>) "
        "(<em>A French course for English speakers.</em>)</p>"
        '<p class="note">Dans chaque leçon, le bouton <b>IT</b> / <b>EN</b> / <b>FR</b> choisit la traduction. '
        "(<em>In ogni lezione, il pulsante sceglie la traduzione: italiano, inglese, o solo francese.</em>) "
        "(<em>In each lesson, the button chooses the translation: Italian, English, or French only.</em>)</p>"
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
