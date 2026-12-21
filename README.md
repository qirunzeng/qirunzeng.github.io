# Qirun Zeng — Academic Website

A small, independent academic website built with Jekyll and hosted on GitHub Pages.

The site uses no external theme, UI framework, icon library, web font, analytics script, or JavaScript dependency. Its layouts, components, native CSS, and visual system are maintained directly in this repository. The Ruby dependencies are limited to the static-site build and local preview.

## Local preview

```sh
bundle install
bash scripts/preview.sh
```

Then open `http://127.0.0.1:4000`.

The preview command updates CSS/JS content versions before starting Jekyll.
After editing CSS or JS during a preview session, run
`python3 scripts/update_assets.py` again so the browser requests the new version.
Commit `_data/assets.json` alongside asset changes. The content check rejects a
stale manifest; ordinary content or metrics updates keep the asset URLs stable.

## Verification

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
bundle exec ruby scripts/check_site.rb
```

The `Check Site` workflow runs on pushes and pull requests. It checks publication
IDs and references, asset versions, and both Scholar states. Temporary builds
are inspected for local links/resources, anchors, accessibility labels, page
metadata, JSON-LD, sitemap entries, and disabled Scholar information. The checks
use no external APIs and leave tracked content unchanged.

The two snapshot workflows share a write concurrency group. A common commit
helper rebases onto the current remote branch and retries a racing push up to
three times. A conflicting edit fails without overwriting the remote; local Git
tests cover unchanged snapshots, concurrent content edits, a racing push, and
snapshot conflicts.

## Content

| Edit | Source | Rendered by |
| --- | --- | --- |
| Homepage introduction | `index.md`, ordinary Markdown below the front matter | `_layouts/home.html` |
| Selected paper IDs/order and Service | `index.md`, front matter | `_layouts/home.html` |
| Name, role, affiliation, default search description, contact links | `_data/profile.yml` | Shared layout and profile component |
| News, newest first | `_data/news.yml` | `_includes/news.html`, used on the homepage and `/news/` |
| Papers, authors, venues and resource links | `_data/publications.yml` | `publications.html` and `_includes/publication.html` |
| Research tools and paper repositories | `_data/projects.yml` | `projects.html` and `_includes/project-icon.html` |
| Courses and teaching materials | `_data/teaching.yml` | `teaching.html` and `_includes/teaching-item.html` |

Projects showcases Qirun’s own repositories with direct contributions.
Collaborators’ code links stay on Publications. To feature a research project,
add its `paper_id`, name, category and short description. Projects reads the repository,
paper URL and venue from the publication. A local `icon` path takes priority over
the category symbol. Unrecognized categories use a generic code symbol.
The tool icons are the original 128 px assets from
[VenueRank Lens](https://github.com/qirunzeng/VenueRank-Lens/blob/main/WebExtension/icons/icon-128.png)
and [OpenReview Alert](https://github.com/qirunzeng/OpenReview-Alert/blob/main/extension/icon128.png).

Write the homepage introduction paragraphs together in `index.md`, using
blank lines to separate paragraphs and ordinary Markdown for links. The homepage
renders that body once, without combining research/advisor fields.
The `selected_publications` list above it contains publication IDs from
`_data/publications.yml`; list order controls homepage order. Service entries
live beside that list because they belong to the homepage.

The rendering chain is `index.md` → `_layouts/home.html` →
`_layouts/default.html`. The homepage layout defines section order and markup;
the default layout defines the shared header, sidebar, metadata and footer.
`publications.html`, `teaching.html`, and `news.html` are the corresponding
page entry points. `_includes/` contains reusable rendering components.
Page-specific descriptions override the default description in `profile.yml`.
`_config.yml` holds site/build settings and navigation.

Each paper's `url` in `_data/publications.yml` is its shared paper address.
The title uses it directly, and conference/arXiv badges use `paper: true`
instead of storing another URL:

```yaml
- id: "werewolf"
  url: "https://aclanthology.org/2026.findings-emnlp.2427"
  # Other publication fields…
  links:
    - label: "EMNLP'2026"
      paper: true
```

In News `text`, use Markdown references such as
`[WEREWOLF][paper:werewolf]` or
`[**Full paper title**][paper:werewolf]`. The News template resolves these references from publication IDs.
Changing the paper's `url` updates its title, paper badges, and News links on
the next build. Code links keep their own repository URLs, and DOI links are
generated from the paper's `doi` identifier.

After adding a paper or editing its title, run:

```sh
bundle exec ruby scripts/sync_publications.rb
```

The command derives the citation collector's paper list and each citation-page
entry point from `_data/publications.yml`, in conference/journal/preprint order.
The author platform IDs remain in `_data/citation_sources.json`; its `papers`
array and the HTML entry points under `citations/` are generated outputs.
Commit those outputs with the publication edit. Repeated synchronization leaves
unchanged files untouched. `--check` reports stale outputs without writing, and
the regular content check runs it automatically. Review existing links before
removing a publication or changing its stable ID.

## Google Scholar metrics

Quick switch: edit `_data/features.json` and set `"scholar_enabled": false` to
disable Scholar, or `true` to re-enable it (the default). This single switch hides
both Scholar profile links, citation/h-index/i10-index metrics, source/date, and each paper's
"Cited by" link. Publication counts and venue breakdowns remain visible.
The fetcher exits successfully before any network request or snapshot write when
disabled, including manual runs. The scheduled workflow skips refresh, data
commits, rebuild requests, and alert recovery; existing data and alerts are kept.
Commit and push the switch change for GitHub Actions to read it; the visibility
change takes effect on the next Pages build. Restart local `jekyll serve` if
needed. Use JSON booleans `true`/`false`, without quotes.

The original Google-only snapshots remain in `_data/scholar.yml` and
`_data/publication_citations.json`. The `Update Scholar Metrics` workflow runs
daily at 09:23 Hong Kong time, with a recovery window at 21:23. Scheduled runs
skip network requests if a successful check is already recorded for that UTC
date; manual dispatch always attempts a refresh when enabled. It validates the profile identity and all three
metrics before atomically replacing the data file, commits the verified data,
and explicitly requests a Pages rebuild.

The fetcher prefers the public Scholar profile, then falls back to the
open-source BTH Google Scholar mirror because Google blocks GitHub-hosted runner
IPs. The mirror response must contain a configured known publication; h-index
and i10-index are independently derived from its publication citation counts.
For a more reliable primary source, add a repository Actions secret named
`SERPAPI_KEY`. Citation-list collection also consumes this account's quota. A total failure,
malformed response, wrong profile, truncated publication list, or unexpected
metric decrease fails the workflow without changing the stored values. The
failure job opens and assigns a durable GitHub Issue, comments on repeated
failures, and the next successful run closes the alert.

The switch does not change the provider URLs or parsing behavior. HTTP 403/429
immediately falls through to the next source. Actions allows up to three complete
provider rounds with a 60-second pause between failed rounds; local runs use one
round by default. Identity checks and metric-decrease checks are never bypassed.
These retries can recover transient outages but cannot guarantee access when all
providers remain blocked. A successful run from a trusted local connection can
also refresh the snapshots with `python3 scripts/update_scholar.py`; review and
push both data files afterward. Never update `last_checked_at` by hand.

Run the same checks locally with:

```sh
python3 -m unittest discover -s tests -p "test_*.py" -v
python3 scripts/update_scholar.py --check-only
```

If Scholar legitimately corrects a metric downward, run the workflow manually
with `allow_decrease` enabled after checking the public profile.

## Combined citation metrics

Publications and the citation overview show citations and h-index from
`_data/combined_citations.json`. The source label links to both profiles and to
`/citations/`, which lists papers and their citation counts. Each paper has its
own `/citations/<paper-id>/` page containing deduplicated citing works and their
sources, with previous/next paper navigation. Per-paper Cited by links open that
paper's page using the same combined count. Google-only snapshots
remain available for source checks. The Semantic Scholar sidebar mark uses the
locally embedded Simple Icons path, alongside 36px desktop link rows. Mobile
links retain 44px click targets.

`Update Combined Citations` runs every Monday at 10:13 Hong Kong time and can
also be dispatched manually. It reuses `SERPAPI_KEY`; an optional
`SEMANTIC_SCHOLAR_KEY` selects the Academic Graph API when available. No
Semantic Scholar key is required: by default the collector reads the structured
responses used by its public author and citing-paper pages. This public website
interface can change; schema, identity, pagination, count and duplicate checks
fail closed if it does. Complete paginated Google citing lists and Semantic
Scholar citing lists cover every publication in `_data/citation_sources.json`.
A typical refresh uses one author request plus one request per nonzero Google
citing list, with extra requests when lists require pagination. No paid quota
or additional service is enabled automatically.

Deduplication uses DOI/arXiv identifiers and exact normalized titles with
matching first-author initials/surnames and compatible years. Shared identifiers can
join renamed versions transitively. Ambiguous titles without author evidence
or with conflicting years fail the refresh for review. Citations are counted
per cited publication; one citing work referencing two of the author's papers
contributes once to each. The combined h-index is recomputed from those counts.
This source union includes self-citations.

Source rows and counts are retained so the entire union can be reproduced with
`python3 scripts/update_citation_union.py --check-only`. Collection, completeness
checks and deduplication all finish before one atomic snapshot write. A failure
retains the previous snapshot and its date, and fails the Actions run. The
shared Scholar switch hides both sources, metrics and citation records and
skips union network collection.

New publications can be published before the next citation refresh. Their
citation pages and publication links show a pending-update state. A verified
zero-citation record retains its zero-citation state. When coverage is partial,
both statistics views show the number of covered papers out of the current
publication total; totals and h-index describe the verified records and keep
the actual snapshot date. The offline check allows pending IDs while verifying
all existing records, source identities and derived metrics. Online collection
still requires complete coverage before replacing the snapshot. Title edits
retain existing records by stable publication ID; page titles come from the
publication list.

## Design and performance

The site follows Apple HIG principles of hierarchy, alignment, consistent
spacing, and progressive disclosure. Theme tokens reference Chengheng's
`AppTheme.qml`: white surfaces and #236782 accents in light mode, charcoal
#1e1e1e surfaces and #86b9cf accents in dark mode, with shared neutral borders,
6px control radii and 8px portrait/brand radii. Navigation uses a muted selected
background and profile links use compact hover rows. The profile uses a 160px
portrait, a two-line affiliation/role block, and Contact / Research & Project
groups. Icons share a 20px alignment column and 16px artwork; rows are 36px
on desktop and at least 44px on touch screens. At 56.25em and below the groups
follow the main content in reading order. Links wrap into columns as space allows.
The homepage moves the portrait beside the name and role, using the same
`_includes/portrait.html` and image as the desktop sidebar. Other narrow pages
show a small portrait with the affiliation above the contact links.
The site uses system fonts, native HTML disclosures,
local SVG icons, and no external fonts, frameworks, or runtime dependencies.
Light and dark themes share semantic color tokens, visible keyboard focus,
increased contrast and reduced-motion support. The theme follows the system
until someone overrides it. Switching back to the current system appearance
clears the override. The header is a solid surface, without glass,
card shadows, or entrance animations.

The homepage order is introduction, Selected Publications, Recent News,
and Service. The introduction paragraphs are authored together
in `index.md`, followed by the sections rendered by the homepage layout.
The three selected paper IDs and their order live in `index.md`.
No one-line paper summaries or repeated Publications/Email buttons are shown.
Teaching remains a separate page.

News entries use required `text` for the full archive and optional `home_text`
for the latest three homepage updates. Both views read `_data/news.yml`.
A missing or empty `home_text` falls back to `text`. Both support `[label][paper:publication-id]` references and
are validated by the content check. The archive always retains complete news.
Service groups reviewer work under Conference Reviewer and Journal Reviewer. In `index.md`,
`service.conference` lists years and venues, and `service.journal` lists journal
names without years. The groups stack on narrow screens. Page content and native
disclosures work without JavaScript.

All pages share a 1120px maximum shell, a 200px desktop profile column,
and a 40px column gap. At 56.25em and below they use one column, with profile links
following the main content. Horizontal gutters are 24px, or 16px on phones.
The desktop profile stays in view while scrolling. In very short windows the
header and profile scroll with the page. The mobile header includes the QZ
home mark, navigation and theme control, with wrapping for enlarged text.
Navigation keeps 44px touch targets and 32px desktop controls.
Citation overviews use compact paper rows and individual pages share the same
title, source, list and pagination spacing. The theme control updates browser
chrome from the active CSS canvas color.
The footer aligns with the main column and has one top separator.

CSS tokens define spacing (4/8/12/16/24/32/48px), type, weights (400/500/600),
radii, and separators. Page titles use 32px on desktop and 28px on phones;
section headings use 20px/18px, paper and course titles 17px, body text 16px,
secondary information 13px/14px, and tags 12px. Section gaps are 32px/24px.
Heading-to-content spacing is 12px. Dividers appear only below the header,
between adjacent publications or courses, and above the footer; adjacent
entries have 12px padding on each side of their divider. Section headings,
news and service use alignment and whitespace instead.

Paper, Code, and course-material tags share transparent backgrounds, muted
borders, and a 28px minimum height at every viewport width. Touch devices
reserve 8px above and below each linked tag for a 44px tap target.
The publications page initially shows the title, full author list, and venue
with a 4px gap between lines.
The full list places resource tags after the venue and the homepage places
them after the paper title. On phones they start a separate row. Elsewhere tags align
right when they share that line with text, and align left when they wrap onto
an empty line. The native script measures the final line after layout and on
resize. With JavaScript disabled, the browser handles wrapping.
A native Details disclosure reveals dates, DOIs, citations, and
the full abstract together, with identical spacing on desktop and mobile.
Publication statistics use equal-width columns across the main content,
with at most two columns on narrow phones and venue details expanded on demand.
Their 20px values and muted 13px labels remain distinct from page headings.
The citation overview pairs its two metrics with a wrapping source/date line.
The homepage introduction contains no citation metrics. Scholar visibility still
uses the shared feature switch. Decorative number circles and timeline
markers are removed.

Email uses the single `email` field in `_data/profile.yml`.
With JavaScript, clicking Copy email in the profile
copies the address and displays confirmation through one full-row
control, without a trailing arrow. Its tooltip and accessible name expose the
full address. Copying tries the Clipboard
API and then selection-based copying; if both fail, the address is shown for
manual copying. Without JavaScript, the Email link opens the mail handler.

Platform icons use brand colors, including Scholar blues, arXiv red and ORCID
green. Email uses the Chengheng theme accent. GitHub uses its monochrome mark.
Semantic Scholar, arXiv and ORCID use lighter tints in dark mode, and GitHub uses white.
The color references are maintained in [Simple Icons metadata](https://github.com/simple-icons/simple-icons/blob/develop/data/simple-icons.json).

Social metadata uses the existing portrait; the sitemap contains content pages
only. Maintenance scripts and tests are excluded from the published output.
