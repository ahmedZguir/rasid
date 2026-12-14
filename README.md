# RASID project page

The homepage for *RASID: Rapid Assessment and Situation Intelligence for Disasters* (AAAI 2027, IAAI track). A static site: plain HTML, CSS and JavaScript, no framework, no build step needed to serve it. It reads fine with JavaScript turned off.

```
index.html          the page (generated from tools/index.template.html, see below)
style.css           all styles
main.js             scroll story, phone steps, screenshot tabs and pins, map toggle and tooltip,
                    slider, count-up, lightbox, copy button
assets/
  img/              screenshots, photo and the full system diagram as WebP (several widths each)
  diagram/          51 small WebP icons used by the scroll story
  fonts/            Newsreader, IBM Plex Sans, IBM Plex Mono, subset woff2 files
  og.png            1200x630 social card
  favicon.svg, favicon-32.png, apple-touch-icon.png
  rasid-iaai-2027.pdf   compressed copy of the paper (the "Paper" link)
tools/              optional: page template, chart and map generator, data, font subsetter
```

## Page order

Title (with Paper, Code and Cite links), then a short plain-language intro ("What is RASID?"), then the scroll story (the hook), the two product screens, five numbered experiments, a plain-language conclusion, all results tables, and the citation.

## What moves, and how

- **Title.** Two twelve-pointed star rosettes in the manner of Islamic star patterns, the same figure repeated at four scales. On the left, the six labelled points are RASID's reporting channels (web, Android, iOS, WhatsApp, SMS, voice); blue signals run from each to the maroon heart. On the right, the points are what RASID gives back (damage, loss, displaced, priority, blindspots, assistant) and maroon signals run out to them. The pattern draws itself in once, signals run three rounds while the title is on screen, and pointing at a channel sends its report in and an answer out. Under 1200 px wide only one small rosette shows, above the title, without labels. The Arabic word راصد traces itself in gold and then fills in maroon; it is drawn from Amiri's outlines as SVG paths (`tools/arabic_path.py`), so no Arabic font is downloaded.
- **Star motif.** The eight-pointed star (two squares) from the rosette marks the experiment numbers, the experiment index, the scroll rail's steps and the admin tour's progress, and a band of nested stars on a double rail sits before the conclusion and before the citation.
- **How a report travels.** The system diagram from the RASID deck, rebuilt as HTML. The section is pinned while you scroll. The camera glides from one part of the system to the next (eased every frame, so wheel and trackpad jumps stay smooth) and each step's pieces pop in, in build order, before the view pulls back to the whole system. A rail on the right shows a mouse cue, the steps and how far along you are; on phones the cue sits in the bottom corner with dots under the text. Without JavaScript it shows the full diagram as one image with the steps as a list.
- **Two screens, one system.** Two pinned tours, labelled RASID Community and RASID Admin. In the first, scrolling steps through the citizen app: the highlighted step and the phone screen change together (click a step to jump to it). In the second, scrolling tours the coordinator Dashboard and then the Analysis view, zooming the screenshot to each numbered callout; the Dashboard/Analysis switch above it shows where you are and jumps to either view.
- **Experiments.** A sticky index (1 to 5) follows the experiment you are reading. Each experiment states its test, data and measure, then its figure, then the result. The province map switches once between citizen reports and official inspections and shows ranks on hover; chart dots name themselves on hover; a slider recomputes the z-score (illustrative counts, labelled so); bars and result numbers animate in once.
- With reduced motion on, everything is shown in its final state and the scroll story changes steps without animating.

## Run it locally

```sh
cd rasid-site
python3 -m http.server 8000
# open http://localhost:8000
```

Use a server rather than `file://`, so fonts and images load as they will on GitHub Pages.

## Deploy to GitHub Pages

1. Create a repository (for example `rasid`) and push this folder to it as the repository root.
2. In the repository: Settings, Pages, "Deploy from a branch", branch `main`, folder `/ (root)`.
3. The site will be at `https://<user>.github.io/rasid/`. Search `tools/index.template.html` (and `index.html`) for `YOUR-USERNAME` (canonical, `og:url`, `og:image`, `twitter:image`) and put in the real URL. Social cards need absolute URLs.
4. `.nojekyll` makes GitHub serve every file as is.

## Edit the copy

`index.html` is written by `tools/build.py` from `tools/index.template.html`, which inserts the scroll story, the map and the charts. Edit the template, then run

```sh
python3 tools/build.py
```

If you never plan to regenerate, you can edit `index.html` directly and ignore `tools/`.

- Story steps (tagline, sentence, camera frame): `tools/data/story.json`.
- Map values: `tools/data/damage-maps.json` (the printed log10 counts in Fig. 3). Outlines: `tools/data/turkiye-provinces.json`.
- Loss scatter: `tools/data/province-agreement.json`.
- Bars and the trade-off chart: the numbers sit in `geocode_bars()`, `vlm_bars()`, `chat_bars()` and `tradeoff()` in `tools/build.py`.
- Results tables: `tools/data/tables.html`. Citation: `tools/data/bib.html`.

## Change the diagram

`tools/src/rasid-diagram.html` is the deck slide, with its icons in `tools/src/blobs/`. `python3 tools/diagram.py` (needs Playwright and Chrome) converts it to `tools/data/diagram-scene.html`, measures the camera box for each step into `tools/data/diagram-camera.json`, writes the icons to `assets/diagram/` and renders the still `assets/img/diagram-full-*.webp`. Then run `tools/build.py`. A step is defined by the last build number it shows (`data-b` in the scene), a tagline and one sentence.

## Links

The Paper link points to the compressed PDF in `assets/`. The Code link points to https://github.com/ahmedZguir/rasid.

## Social card and icons

`tools/og.html` is the social card layout. With the folder served on port 8765, a Playwright screenshot of it at 1200x630 refreshes `assets/og.png`.

## Fonts and licences

Newsreader (Production Type), IBM Plex Sans and IBM Plex Mono are under the SIL Open Font License 1.1, subset with `tools/subset_fonts.py` to the characters the page uses. Re-run it if you add copy with new characters. The Arabic word in the title is drawn from Amiri (also SIL Open Font License 1.1) by `tools/arabic_path.py`, which needs `pip install uharfbuzz fonttools brotli` and takes a folder holding `amiri-arabic-400-normal.woff2` (from the `@fontsource/amiri` package) as its argument.
