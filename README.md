# Shao's Blog

Source for https://tienshaoku.github.io — built with [Zola](https://www.getzola.org) (pinned to 0.23.6 in CI) and the [tabi](https://github.com/welpo/tabi) theme, deployed by GitHub Actions on every push to `main`. Comments use [giscus](https://giscus.app) backed by this repo's Discussions.

- **Write**: add `content/blog/<slug>/index.md`:

  ```toml
  +++
  title = "My post"
  date = 2026-11-29
  description = "One-line summary shown in listings and the feed."
  draft = true   # remove to publish

  [taxonomies]
  tags = ["rust"]
  +++

  Intro paragraph.

  <!-- more -->

  The rest of the post.
  ```

- **Preview**: `zola serve` (http://127.0.0.1:1111, live reload); add `--drafts` to include `draft = true` posts.
- **Publish**: a regular commit and push to `main`; the Pages workflow deploys in about a minute.
- **Custom domain (later)**: `gh api -X PUT repos/tienshaoku/tienshaoku.github.io/pages -f cname=<domain>`, then set `base_url` in `zola.toml`. No `CNAME` file needed with Actions deploys.
