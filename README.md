# Shao's Blog

Source for https://tienshaoku.github.io — built with [Zola](https://www.getzola.org) (pinned to 0.23.6 in CI) and the [tabi](https://github.com/welpo/tabi) theme, deployed by GitHub Actions on every push to `main`. Comments use [giscus](https://giscus.app) backed by this repo's Discussions.

## Clone

```sh
git clone --recurse-submodules https://github.com/tienshaoku/tienshaoku.github.io.git
```

(Already cloned without the theme? `git submodule update --init`.)

## Write a post

Create `content/blog/<slug>.md`:

```toml
+++
title = "My post"
date = 2026-11-29
description = "One-line summary shown in listings and the feed."
draft = true   # remove (or set false) to publish

[taxonomies]
tags = ["rust"]
+++

Intro paragraph.

<!-- more -->

The rest of the post.
```

`draft = true` keeps it out of the deployed site; `zola serve --drafts` previews drafts locally.

## Preview

```sh
zola serve   # http://127.0.0.1:1111, live reload
```

## Publish

```sh
git add . && git commit -m "New post" && git push
```

The **Deploy to GitHub Pages** workflow builds and deploys in about a minute (`gh run watch` to follow it).

## Update the theme

```sh
git submodule update --remote themes/tabi
zola build   # check it still builds; tabi releases can need config changes
git commit -am "Update tabi" && git push
```

If a new tabi release needs a newer Zola, bump `ZOLA_VERSION` in `.github/workflows/deploy.yml` too.

## Moderate comments

Comments live in this repo's **Discussions** tab (category: Announcements), one discussion per post path. Edit, hide, lock, or delete them there.

## Custom domain (later)

```sh
gh api -X PUT repos/tienshaoku/tienshaoku.github.io/pages -f cname=<domain>
```

Then set `base_url` in `zola.toml` to the new domain. Don't add a `CNAME` file — Actions-based deploys ignore it.
