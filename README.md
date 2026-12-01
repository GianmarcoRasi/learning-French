# Learning French

A French course for Italian and English speakers, to learn to speak and write French from scratch.

**Read and listen to the course on its website: <https://gianmarcorasi.github.io/learning-French/>**

## Lessons

1. **Bonjour !** — greetings, *tu* and *vous*, introducing yourself, nationalities, the verb *être*
2. **Qu'est-ce que c'est ?** — numbers 0–20, nasal vowels, articles and gender, *c'est* and *il y a*, the verb *avoir*, age
3. **Ma famille** — family, possessives, *-er* verbs and *aimer*, negation, questions with *est-ce que* and *si*
4. **Ma journée** — numbers 21–69, telling the time, days of the week, reflexive verbs, the verb *faire*
5. **En ville** — numbers 70–100, places in town, the verb *aller*, *au* / *à la*, the near future, asking the way

Each lesson is written in three versions: with the Italian translation, with the English
translation, and French only. On the website they are one page per lesson, where you choose
the translation; the markdown files are in [`lessons/`](lessons).

After lesson 5 come a **summary** of lessons 1–5, in tables, and a page of **writing
exercises** for lessons 1–5; there will be one of each every five lessons.

## Stories

Longer stories to read and listen to after lesson 5, one for each genre: *La clé d'argent*
(fantasy), *La Dame en bleu* (mystery), *Ada sait tout* (sci-fi) and *Le café de huit heures*
(romance). They are told in the present, with the words and grammar of lessons 1–5; the few new
words are listed at the start. Each story has four chapters, each with its track and questions,
and a writing exercise at the end.

A story is a lesson file named `histoire-<genre>-<title>.md` (genres: `fantastique`, `policiere`,
`science-fiction`, `amour`), written like the lessons and with audio made the same way. The website
lists the stories after lesson 5, grouped by genre (`GENRES` and `STORIES_AFTER` in
`tools/build_site.py`). In the stories, the narration has its own voice: `Narration=m` (or `f`)
in the voices of a `listen` block is the voice of the lines without a speaker.

## Support

If the course helps you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/qwark992) ☕

## Reading and listening on a phone

The lessons are also published as a website: <https://gianmarcorasi.github.io/learning-French/>.
On the phone, use *Add to Home Screen* (Safari's share menu, or Chrome's ⋮ menu) to open it like
an app.

On each lesson page:

- **The index** (*Sommaire*) lists the sections and highlights the one you are reading. On a wide
  screen it stays at the left of the text; on a phone, the **☰** button opens it.
- **The translation** is chosen with the small **IT** / **EN** / **FR** button: Italian, English,
  or French only. The button at the right of a heading changes the translation of that section
  (and of its subsections), in the text and in its track; the one in the top bar, or on the
  title, changes it for the whole lesson, and is remembered for the next lessons.
- **▶ next to a heading** plays the track of that section, in the translation shown, in the player of the top bar, where
  you can move in the track. Tap it again to pause.
- **The texts to listen to** (dialogues, stories) are folded, so you can listen before reading:
  tap *Le texte* to open them.
- **The solution** of each exercise is right below it, folded: tap *Solution* to open it.
- The **▶ Tout** button at the top plays all the audio of the lesson, one track after the other,
  and the **1×** button changes the speed of the audio.

*Tout* keeps playing with the screen off, and can be paused, resumed or moved to the
previous or next track from the lock screen. If it is interrupted (a call, or the
browser closing the page), the button becomes **▶ Reprendre** and goes on from where
it stopped, a few seconds earlier; the position is remembered for each lesson, also
after closing the page. **⏮ Début** starts again from the first track.

The site is built by [`tools/build_site.py`](tools/build_site.py) and published by
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) on every push to `main`.
To build it locally:

```sh
pip install -r requirements.txt
python tools/build_site.py      # writes _site/
```

The site puts the three versions of a lesson on one page, section by section, so the versions
must keep the same headings (and the same tracks): the build stops if they differ. The old
addresses of each version (`lessons/<version>/<lesson>.html`) still work: they open the lesson
page with that translation chosen.

## How each lesson works

Every lesson is a markdown file in [`lessons/french-italian/`](lessons/french-italian),
for Italian speakers, and in [`lessons/french-english/`](lessons/french-english), for English
speakers. It has two parts:

1. **Apprenons (Impariamo, Let's learn)** — new words, concepts and rules. The voice reads every
   word or sentence in French, then in the translation, then says the French again and leaves
   a pause for you to repeat aloud. It asks you to repeat only once, at the start of the track. The part ends with pen-and-paper
   exercises, the last of which reviews the whole lesson.
2. **Lire et écouter (Leggere e ascoltare, Read and listen)** — dialogues, stories and sentences.
   Listen first without reading (the track plays the French only), then listen again
   line by line with the translation, then read the text and answer the questions.

The solution of each exercise is right below it, folded inside a *Solution* box (`<details>`).
Inside an audio block, the box is not read aloud.

Conventions used in the text:

- Everything is written in French — explanations and instructions included — and each
  sentence is followed by its Italian (or English) translation in *(italic between parentheses)*.
- New words are in **bold**.
- Headings are translated too.
- The whole lesson has audio, except the solutions.

### Summary and writing pages

Every five lessons there are two more pages, written like the lessons (Italian and English
versions, French-only version generated) but without audio:

- **Résumé** (`resume-01-05.md`): everything the five lessons teach, in tables — words,
  conjugations, rules with an example. The lessons themselves have no summary tables.
- **Écriture** (`ecriture-01-05.md`): the writing exercises, one for each lesson and a last one on
  all five, each with an example as its solution.

The website lists them right after the last lesson of their block.

### English version

The English version is the same lesson, block for block, with the same tracks, but it is
not a word-for-word copy: where the Italian lesson compares French with Italian (genders,
*son* / *sa* and the possessives, *au* and *al*…), the English one compares it with English.
When you change a lesson, change both versions.

### French-only version

Each lesson also comes in a French-only version, with its own audio, in
[`lessons/french-only/`](lessons/french-only): the same lesson without the Italian
translations, to go through it again once you have listened to it a couple of times.
Drills go French → "Répète" → French → pause, and dialogues are played once, in French.
Only the Italian sentences of the translation exercise are kept.

The French-only version is generated from the Italian lesson file: never edit it by hand.
Text that only makes sense in one version is marked in the main file:

```markdown
<!-- bilingual -->
Only in the version with translations.
<!-- /bilingual -->
<!-- french-only
Only in the French-only version.
-->
```

## Audio

The tracks live in [`audio/french-italian/`](audio/french-italian) and
[`audio/french-english/`](audio/french-english), one folder per lesson, and in
[`audio/french-only/`](audio/french-only) for the French-only version. They are generated from the
lesson text by [`tools/make_audio.py`](tools/make_audio.py) with Google's Chirp 3 HD voices
(Cloud Text-to-Speech), so they follow the lesson whenever it changes. Set `GOOGLE_TTS_API_KEY`
to a key with the Text-to-Speech API enabled (the first million characters each month are free;
a full rebuild reads about 170,000). Only new or changed sentences are sent again, thanks to the
cache in `.audio-cache/`. Voices without `Chirp3-HD` in their name fall back to the free
Microsoft voices of [edge-tts](https://github.com/rany2/edge-tts).
Behind a proxy with its own certificate (as in the Claude cloud sessions), set `SSL_CERT_FILE` to it.

The parts to read aloud are marked in the markdown with HTML comments, invisible when
the page is rendered:

```markdown
<!-- audio:repeat 01-salutations -->
### 1. Les salutations (*I saluti*)

On salue de façon différente selon la personne. (*Si saluta in modo diverso secondo la persona.*)

- **Bonjour.** (*Buongiorno.*) — On le dit toute la journée. (*Si dice per tutto il giorno.*)
<!-- /audio -->

<!-- audio:listen 08-au-cafe | Léa=f; Tom=m -->
- **Léa :** Salut, Tom ! (*Ciao, Tom!*)
<!-- /audio -->
```

- Text is read in French, *(italic in parentheses)* in Italian or English. The voice of
  the translation never says French words: when a translation quotes French (in **bold**,
  or a group of letters in `code`), it is followed by a comment with what to say instead,
  which refers to the French without saying it. The comment is tagged `it:` in the Italian
  lessons and `en:` in the English ones, and is invisible on the page:

  ```markdown
  On utilise **vous**. (*Si usa **vous**.*)<!-- it: Si dà del voi. -->
  On utilise **vous**. (*You use **vous**.*)<!-- en: You use the formal word. -->
  ```

  `make_audio.py` stops with an error if a translation quotes French and has no such
  comment. A single letter in `code` needs none: the voice says the letter. The voices of
  each language are in `TRANSLATIONS`, at the top of `tools/make_audio.py`.
- Each sentence is synthesized on its own and followed by a short gap, because the
  voices pause too long at a full stop. The pause sizes are constants at the top of
  `tools/make_audio.py`.
- `repeat` blocks: drill items (list items starting with `**French** (*Italiano*)`)
  get the French → Italian → notes → French again → pause pattern; everything
  else is read through. "Écoute et répète" is said once per track, before its first drill.
- `listen` blocks: played once in French only, then line by line with the translation.
  Speakers get a female (`f`) or male (`m`) voice.
- Blocks with the same name go into one track (for example a dialogue and its questions).

To regenerate the audio (needs Python 3, `ffmpeg` and internet access):

```sh
pip install -r requirements.txt
python tools/make_audio.py                              # all lessons
python tools/make_audio.py lessons/french-italian/01-bonjour.md        # one lesson
python tools/make_audio.py lessons/french-english/01-bonjour.md        # one lesson, English version
python tools/make_audio.py --only 08-au-cafe            # one track
python tools/make_audio.py --dry-run lessons/french-italian/01-bonjour.md   # show what would be read
```

The same command writes the French-only lesson files (from the Italian lessons). Generated clips are cached in
`.audio-cache/`, so re-running after a small edit only synthesizes the sentences that changed.
