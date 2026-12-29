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
stale manifest. Content updates keep these asset URLs stable.

## Verification

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
bundle exec ruby scripts/check_site.rb
```

The `Check Site` workflow runs on pushes and pull requests. It validates paper
IDs, project ownership, news references and asset versions, then builds a clean
copy of the site. The rendered checks cover section order, links, anchors,
resource labels, redirects, metadata, JSON-LD and the sitemap. These checks
are offline and leave the working tree unchanged.

## Content

| Edit | Source | Rendered by |
| --- | --- | --- |
| Homepage introduction | `index.md`, ordinary Markdown below the front matter | `_layouts/home.html` |
| Selected paper IDs/order and Service | `index.md`, front matter | `_includes/selected-publications.html` and `_includes/service.html` |
| Name, role, affiliation, default search description, contact links | `_data/profile.yml` | Shared layout and profile component |
| News, newest first | `_data/news.yml` | `_includes/news.html`, used on the homepage and `/news/` |
| Papers, authors, venues and resource links | `_data/publications.yml` | `publications.html` and `_includes/publication.html` |
| Software and paper repositories | `_data/projects.yml` | `projects.html` and `_includes/project.html` |
| Courses and teaching materials | `_data/teaching.yml` | `teaching.html` and `_includes/teaching-item.html` |

Projects lists Qirun’s own repositories with direct contributions. Collaborators’
code links stay on Publications. Each row links the project name to GitHub.
The tabular layout takes inspiration from [Yufeng He’s project list](https://github.com/he-yufeng#projects).
Set an explicit `anchor` to keep a row’s URL stable when renaming it.
Research code rows use `name`, `description` and `paper_id`. The repository,
venue and paper URL come from the publication. Only tools with their own
artwork specify a local `icon`. For software, `setup` is a fragment or path
relative to the repository. The optional `action` controls the link label.
The extension icons are the original 128 px assets from
[VenueRank Lens](https://github.com/qirunzeng/VenueRank-Lens/blob/main/WebExtension/icons/icon-128.png)
and [OpenReview Alert](https://github.com/qirunzeng/OpenReview-Alert/blob/main/extension/icon128.png).
[Chengheng](https://github.com/qirunzeng/Chengheng-Releases) uses the
64 px PNG included in the macOS app icon.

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

Add papers directly to `conference`, `preprints` or `journal` in
`_data/publications.yml`. The three filters and section titles read the
`groups` list. Within each group, `pin_to_top: true` puts a paper first.
The default view skips empty sections. A selected empty section explains
why it has no entries. Filtering uses native radio inputs and CSS. Older
browsers show the full list.

The two Scholar profile links are ordinary links in `_data/profile.yml`.
Citation collection has been retired. Existing `/citations/` URLs redirect
to Publications or the corresponding paper. New papers need only a stable
ID in the publication list.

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
| Navigation and profile | `site-header.html`, `profile.html`, `profile-identity.html`, `portrait.html`, `icon.html` | `_shell.scss`, `_profile.scss` |
| Introduction, news, reviewing | `_layouts/home.html`, `news.html`, `service.html` | `_home.scss` |
| Selected and full publications | `selected-publications.html`, `publication-group.html`, `publication.html`, `publication-details.html` | `_publications.scss` |
| Projects and teaching | `project.html`, `teaching-item.html` | `_projects.scss`, `_teaching.scss` |
| Printed pages | Shared markup | `_print.scss` |

Edit the partials in `_sass/` and register new ones in `assets/css/main.scss`.
Jekyll compiles them into a single compressed `/assets/css/main.css`. The asset
manifest covers the entry point and all partials. Run
`python3 scripts/update_assets.py --check` to verify it without writing.

### Reading and interaction

The name and role come from `_data/profile.yml`. One portrait serves all
screen sizes. At 56.25em and below, each page starts with the same centered
portrait and name, followed by the contact links. Each subpage keeps its own
title as the only main heading. The teaching page groups courses by institution and
shows a shared department once when it applies to every course.

The introduction and abstracts use a serif font with a 69ch line limit.
Container queries move resource links to the side when their own section
has room. The default layout stacks them beneath the text. Tags keep a
28px minimum height with extra touch space on coarse pointers. Paper details
use native HTML disclosures.

The small `assets/js/site.js` handles theme changes and email copying.
The theme follows system appearance until a visitor selects an override.
The email control falls back to showing the address if copying fails.
With JavaScript disabled, the original email link opens the mail handler.
All publications, projects, and course materials remain accessible.
