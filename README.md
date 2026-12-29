# Qirun Zeng — Academic Website

A small, independent academic website built with Jekyll and hosted on GitHub Pages.

The site uses no external theme, UI framework, icon library, web font, analytics script, or JavaScript dependency. Its layouts, components, and styles are maintained directly in this repository. The Ruby dependencies are limited to the static-site build and local preview.

## Local preview

```sh
bundle install
bash scripts/preview.sh
```

Then open `http://127.0.0.1:4000`.

The preview command updates CSS/JS content versions before starting Jekyll.
After editing SCSS or JS during a preview session, run
`python3 scripts/update_assets.py` again so the browser requests the new version.
Commit `_data/assets.json` alongside asset changes. The site check rejects a
stale manifest. Content and metrics updates keep these asset URLs stable.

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
| Selected paper IDs/order and Service | `index.md`, front matter | `_includes/selected-publications.html` and `_includes/service.html` |
| Name, role, affiliation, default search description, contact links | `_data/profile.yml` | Shared layout and profile component |
| News, newest first | `_data/news.yml` | `_includes/news.html`, used on the homepage and `/news/` |
| Papers, authors, venues and resource links | `_data/publications.yml` | `publications.html` and `_includes/publication.html` |
| Research tools and paper repositories | `_data/projects.yml` | `_includes/project.html` and `_includes/project-icon.html` |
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
`_data/publications.yml`. List order controls homepage order. Service entries
live beside that list because they belong to the homepage.

The rendering chain is `index.md` → `_layouts/home.html` →
`_layouts/default.html`. The homepage layout orders the sections.
The default layout defines the shared header, profile, metadata and footer.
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

The homepage shows the latest three news items. Use optional `home_text` for a
short version. The archive always uses `text`. Both fields support references such as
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

The layout borrows the data-driven publication lists of
[Minimal Light](https://github.com/yaoyao-liu/minimal-light/blob/master/_includes/publications.md),
the narrow reading column of Typora’s
[Newsprint](https://github.com/typora/typora-default-themes/blob/master/themes/newsprint.css),
and the separation of primary and secondary information in
[Oh My Zsh Refined](https://github.com/ohmyzsh/ohmyzsh/blob/master/themes/refined.zsh-theme).
Jekyll builds the entire site from local files. These references add no runtime dependencies.

### Editing the layout

| Area | Includes or layout | Styles in `_sass/` |
| --- | --- | --- |
| Palette, typography, section headings, resource links | `section-heading.html`, `resource-link.html` | `_base.scss` |
| Navigation and profile | `site-header.html`, `profile.html`, `portrait.html`, `icon.html` | `_shell.scss`, `_profile.scss` |
| Introduction, news, reviewing | `_layouts/home.html`, `news.html`, `service.html` | `_home.scss` |
| Selected and full publications | `selected-publications.html`, `publication-group.html`, `publication.html`, `publication-details.html` | `_publications.scss` |
| Projects and teaching | `project.html`, `project-icon.html`, `teaching-item.html` | `_projects.scss`, `_teaching.scss` |
| Metrics and citations | `publication-stats.html`, `combined-stats.html`, `citation-counts.html` | `_records.scss` |
| Printed pages | Shared markup | `_print.scss` |

Edit the partials in `_sass/` and register new ones in `assets/css/main.scss`.
Jekyll compiles them into a single compressed `/assets/css/main.css`. The asset
manifest covers the entry point and all partials. Run
`python3 scripts/update_assets.py --check` to verify it without writing.

### Reading and interaction

The name and role come from `_data/profile.yml`. One portrait serves all
screen sizes. At 56.25em and below, the homepage places the portrait and
profile links above the introduction. Other pages move the profile below
the main content. The teaching page groups courses by institution and
shows a shared department once when it applies to every course.

The introduction and abstracts use a serif font with a 69ch line limit.
Container queries move resource links to the side when their own section
has room. The default layout stacks them beneath the text. Tags keep a
28px minimum height with extra touch space on coarse pointers. Paper details
and venue counts use native HTML disclosures.

The small `assets/js/site.js` handles theme changes and email copying.
The theme follows system appearance until a visitor selects an override.
The email control falls back to showing the address if copying fails.
With JavaScript disabled, the original email link opens the mail handler.
All publications, projects, and course materials remain accessible.
