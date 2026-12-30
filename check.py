#!/usr/bin/env python3
"""Post-build validation: internal links, JSON-LD, and required SEO tags."""
import json
import re
import sys
from pathlib import Path

DIST = Path(__file__).parent / "dist"
errors, checked = [], 0

# Files dropped in public/ land at the site root untouched (search-engine
# verification files and the like). They are not pages and have no SEO tags,
# so they are not validated as pages.
GENERATED_AT_ROOT = {"index.html", "404.html"}
pages = [p for p in sorted(DIST.rglob("*.html"))
         if p.parent != DIST or p.name in GENERATED_AT_ROOT]
posts_dir = DIST / "posts"
slugs = {p.name for p in posts_dir.iterdir() if p.is_dir()} if posts_dir.exists() else set()

for page in pages:
    rel = page.relative_to(DIST).as_posix()
    html = page.read_text(encoding="utf-8")

    # 1. required SEO tags
    for label, pattern in [
        ("<title>", r"<title>[^<]{10,}</title>"),
        ("meta description", r'<meta name="description" content="[^"]{20,}"'),
        ("canonical", r'<link rel="canonical" href="https://[^"]+"'),
        ("og:title", r'<meta property="og:title"'),
        ("h1", r"<h1[^>]*>"),
    ]:
        if not re.search(pattern, html):
            errors.append(f"{rel}: missing {label}")
        checked += 1

    # exactly one h1
    if len(re.findall(r"<h1[^>]*>", html)) != 1:
        errors.append(f"{rel}: expected exactly one <h1>")

    # 2. JSON-LD parses
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL):
        checked += 1
        try:
            json.loads(block)
        except json.JSONDecodeError as e:
            errors.append(f"{rel}: invalid JSON-LD ({e})")

    # 3. every image resolves, has alt, and is dimensioned (no layout shift)
    for tag in re.findall(r"<img\b[^>]*>", html):
        checked += 1
        src = re.search(r'src="([^"]+)"', tag)
        if not src:
            errors.append(f"{rel}: <img> with no src")
            continue
        if src.group(1).startswith("/"):
            if not (DIST / src.group(1).lstrip("/")).exists():
                errors.append(f"{rel}: missing image {src.group(1)}")
        if 'alt="' not in tag:
            errors.append(f"{rel}: <img> missing alt ({src.group(1)})")
        if 'width="' not in tag or 'height="' not in tag:
            errors.append(f"{rel}: <img> missing width/height ({src.group(1)})")

    # 3a. block tags balance. Browsers silently repair an unclosed <p>, so a
    # malformed post looks fine locally and ships broken structure to crawlers.
    for tag in ("p", "ul", "ol", "li", "figure", "section", "blockquote", "picture"):
        opens = len(re.findall(rf"<{tag}[\s>]", html))
        closes = len(re.findall(rf"</{tag}>", html))
        checked += 1
        if opens != closes:
            errors.append(f"{rel}: unbalanced <{tag}> ({opens} open, {closes} close)")

    # 3b. every srcset candidate resolves (a typo here fails silently in the browser)
    for srcset in re.findall(r'srcset="([^"]+)"', html):
        for candidate in srcset.split(","):
            url = candidate.strip().split()[0]
            checked += 1
            if url.startswith("/") and not (DIST / url.lstrip("/")).exists():
                errors.append(f"{rel}: missing srcset image {url}")

    # 3c. Post pages must actually use the derived image variants. These degrade
    # silently — if the manifest loses its avif/share keys the templates simply
    # stop emitting them, every other check still passes, and the site quietly
    # serves 8x heavier heroes and plain photos as social previews.
    if rel.startswith("posts/"):
        checked += 2
        if "image/avif" not in html:
            errors.append(f"{rel}: no AVIF <source> — image manifest is probably missing "
                          f"avif keys (re-run tools/modern_images.py)")
        og = re.search(r'<meta property="og:image" content="([^"]+)"', html)
        if og and not og.group(1).endswith("-share.jpg"):
            errors.append(f"{rel}: og:image is not a share card ({og.group(1).split('/')[-1]}) "
                          f"— re-run tools/make_share_images.py")

    # 3d. The home page's lead image is the first thing a phone paints there, and
    # it shipped as a bare 596 KB JPEG for eight weeks because 3c only looks at posts.
    if rel == "index.html" and 'class="lead-img"' in html:
        checked += 1
        if not re.search(r'<picture><source type="image/avif"[^>]*><img class="lead-img"', html):
            errors.append("index.html: lead image has no AVIF <source>, so phones "
                          "download the full-size JPEG")

    # 4. social preview image is an absolute URL that exists locally
    og = re.search(r'<meta property="og:image" content="([^"]+)"', html)
    if og:
        checked += 1
        if not og.group(1).startswith("https://"):
            errors.append(f"{rel}: og:image is not absolute")
        else:
            local = og.group(1).split("/", 3)[-1]
            if not (DIST / local).exists():
                errors.append(f"{rel}: og:image target missing ({local})")

    # 5. internal links resolve
    for href in re.findall(r'href="(/[^"#?]*)', html):
        checked += 1
        if href.startswith("/static/"):
            target = DIST / href.lstrip("/")
            if not target.exists():
                errors.append(f"{rel}: dead asset {href}")
        elif href.startswith("/posts/"):
            slug = href.strip("/").split("/", 1)[1]
            if slug not in slugs:
                errors.append(f"{rel}: dead post link {href}")
        elif href in ("/", "/start-here/", "/archive/", "/about/", "/contact/", "/privacy/",
                      "/disclosure/", "/feed.xml", "/sitemap.xml", "/robots.txt"):
            pass
        elif href.startswith("/category/"):
            if not (DIST / href.strip("/")).exists():
                errors.append(f"{rel}: dead category link {href}")
        else:
            errors.append(f"{rel}: unrecognised internal link {href}")

# 6. every post is listed on the All Articles page and on one topic page.
#
# The home page used to list every post and this checked that. Since 2026-12-30 it
# shows only recent ones, so these two pages are what keep older posts reachable.
# The home page has the opposite rule now: it must not creep back into a full index.
listing = (DIST / "archive" / "index.html").read_text(encoding="utf-8")
topic_pages = "".join(p.read_text(encoding="utf-8")
                      for p in sorted((DIST / "category").glob("*/index.html")))
for slug in slugs:
    checked += 2
    if f'<a href="/posts/{slug}/"><time' not in listing:
        errors.append(f"archive/index.html: post not listed: {slug}")
    if f'class="card-link" href="/posts/{slug}/"' not in topic_pages:
        errors.append(f"category pages: post not listed on any topic: {slug}")
home = (DIST / "index.html").read_text(encoding="utf-8")
checked += 1
on_home = len(set(re.findall(r'href="/posts/([a-z0-9-]+)/"', home)))
if on_home > 12:
    errors.append(f"index.html: links {on_home} posts, the front page should stay at 12 or fewer")

# 6b. no markup showing as text.
#
# Until 2026-12-30 seven live posts showed readers "&mdash;" or "<em>" spelled out,
# because entities and tags in the metadata were escaped a second time.
for page in pages:
    html = re.sub(r"<script\b.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.DOTALL)
    checked += 1
    seen_raw = re.findall(r"&amp;#?\w+;|&lt;/?(?:em|strong|a|i|b)\b", html)
    if seen_raw:
        errors.append(f"{page.relative_to(DIST).as_posix()}: raw markup visible to readers "
                      f"({', '.join(sorted(set(seen_raw)))})")
for _slug, _img_data in json.loads((Path(__file__).parent / "content" / "images.json")
                                   .read_text(encoding="utf-8")).items():
    checked += 1
    _credit = _img_data.get("credit", "")
    if "\n" in _credit or len(_credit) > 120 or re.search(r"^(.{4,})\1$", _credit):
        errors.append(f"images.json: garbled credit for {_slug}: {_credit[:60]!r}")

# 7. no em dashes from this date on.
#
# Imran flagged the em dash as an overused tic on 2026-08-13: 461 of them across
# the 29 posts written by then. The rule originally applied only to posts written
# afterwards, which meant a gate of 2026-10-13.
#
# That left a trap. Thirteen posts were already written and queued but not yet
# published, so they sat below the gate and went out with em dashes intact well
# into October. Imran spotted one in the live Isis post on 2026-09-11 and
# reasonably asked whether the rule had ever been applied.
#
# So on 2026-09-11 those thirteen (14 Sep to 12 Oct, 223 em dashes) were recast
# by hand, and the gate moved back to cover them. Recast, not substituted: each
# one became a comma, colon, bracket or full stop as the sentence required.
#
# The 16 posts already public keep theirs. Rewriting prose readers have seen buys
# nothing, and the diff would be large and pointless.
#
# Catches the &mdash; entity and a literal em dash. En dashes are untouched -
# they carry number and date ranges ("440-430 BCE"), which is correct typography
# and not the habit being complained about.
EM_DASH_FREE_FROM = "2026-09-14"
KEYWORD_IN_TITLE_FROM = "2026-09-30"
META_RE = re.compile(r"^<!--META\s*(\{.*?\})\s*META-->", re.DOTALL)
IMAGES_MANIFEST = {}
_img = Path(__file__).parent / "content" / "images.json"
if _img.exists():
    IMAGES_MANIFEST = json.loads(_img.read_text(encoding="utf-8"))
CAPTIONS = {k: (v.get("caption") or "") for k, v in IMAGES_MANIFEST.items()}

for source in sorted((Path(__file__).parent / "content" / "posts").glob("*.html")):
    m = META_RE.match(source.read_text(encoding="utf-8"))
    if not m:
        continue
    meta = json.loads(m.group(1))

    # 7a. The metadata rules WRITING-LOOP.md has always credited to this file.
    #
    # It did not check any of them. build.py prints "! seo_title long" and carries
    # on, and nobody reads build output, so a post could ship with a truncated
    # search result and every gate would still be green. Audited 2026-09-02: the
    # whole archive already complies, so these are enforced for every post rather
    # than grandfathered from a date.
    #
    # Sources: the target in the house rules is 4-6. The hard floor is 4, because
    # that is the credibility claim the site makes. The ceiling here is 8 rather
    # than 6 deliberately: delphi-gases-hypothesis cites 7, being the claim, its
    # defence and two rebuttals plus a book and two ancient sources, and deleting
    # a real citation to satisfy a style guideline would be the wrong repair.
    all_slugs = {json.loads(META_RE.match(s.read_text(encoding="utf-8")).group(1))["slug"]
                 for s in (Path(__file__).parent / "content" / "posts").glob("*.html")
                 if META_RE.match(s.read_text(encoding="utf-8"))}
    for label, value, lo, hi in [
        ("seo_title chars", len(meta.get("seo_title", "")), 1, 62),
        ("description chars", len(meta.get("description", "")), 1, 158),
        ("faq entries", len(meta.get("faq", [])), 5, 5),
        ("sources", len(meta.get("sources", [])), 4, 8),
        ("related slugs", len(meta.get("related", [])), 2, 3),
    ]:
        checked += 1
        if not lo <= value <= hi:
            errors.append(f"{source.name}: {label} = {value}, must be "
                          f"{lo if lo == hi else f'{lo}-{hi}'}")
    for field in ("dek", "focus_keyword", "category", "tags"):
        checked += 1
        if not meta.get(field):
            errors.append(f"{source.name}: empty or missing '{field}'")
    for rel in meta.get("related", []):
        checked += 1
        if rel not in all_slugs:
            errors.append(f"{source.name}: related points at unknown slug '{rel}'")

    # 7b. The search title has to carry the phrase the post is aiming at.
    #
    # focus_keyword is not printed anywhere on the site; it only means something
    # if the words are in the title and description Google shows. From the 25th
    # post on the keywords had turned into three topics glued together
    # ("library of pergamon alexandria rivalry") and the titles drifted with
    # them: that post's title never said "Library of Pergamon". Whether a phrase
    # is one people type is tools/keyword_demand.py's job and needs the network;
    # this half is checkable offline, so it is checked.
    #
    # Gated from the first post that could still be fixed before Google had
    # indexed it. Earlier titles were tuned by hand against real search data.
    if meta.get("date", "") >= KEYWORD_IN_TITLE_FROM:
        checked += 1
        shown = (meta.get("seo_title", "") + " " + meta.get("description", "")).lower()
        absent = [w for w in meta.get("focus_keyword", "").lower().split() if w not in shown]
        if absent:
            errors.append(f"{source.name}: focus_keyword '{meta.get('focus_keyword')}' is not in "
                          f"the seo_title or description (missing: {', '.join(absent)}). Put the "
                          f"phrase people search for in the title, or pick the phrase they do "
                          f"use: python tools/keyword_demand.py \"<phrase>\"")

    if meta.get("date", "") < EM_DASH_FREE_FROM:
        continue

    checked += 1
    body = source.read_text(encoding="utf-8")
    hits = body.count("&mdash;") + body.count("—")
    if hits:
        errors.append(f"{source.name}: {hits} em dash(es) - not allowed in posts "
                      f"from {EM_DASH_FREE_FROM}. Recast with a comma, colon, "
                      f"bracket or full stop; do not swap in a hyphen or en dash.")

    caption = CAPTIONS.get(meta.get("slug"), "")
    checked += 1
    if "&mdash;" in caption or "—" in caption:
        errors.append(f"{meta['slug']}: em dash in image caption (tools/fetch_images.py PICKS)")

    # 8. in-body internal links.
    #
    # WRITING-LOOP.md has always said check.py enforced 2-4 of these. It did not:
    # section 5 above only verifies that links which exist resolve, so a post with
    # no links at all passed every check. The Apuleius post shipped on 2026-08-23
    # with zero, and nothing noticed.
    #
    # Only the body is counted. The related and prev/next blocks are generated by
    # build.py for every post, so counting rendered output would score a post with
    # no hand-written links as if it had several.
    #
    # Same date gate as the em-dash rule: earlier posts are grandfathered, and
    # tools/backfill_links.py is the way to raise those.
    body_only = source.read_text(encoding="utf-8").split("META-->", 1)[1]
    n_links = len(re.findall(r'href="/posts/', body_only))
    checked += 1
    if n_links < 2:
        errors.append(f"{source.name}: {n_links} in-body internal link(s), needs 2-4. "
                      f"Link an existing phrase to a related post; "
                      f"tools/backfill_links.py can suggest one.")
    elif n_links > 4:
        errors.append(f"{source.name}: {n_links} in-body internal links, house rule is 2-4.")

# 8. hero images must be big enough for the slot they fill.
#
# The article column renders the hero at 700px CSS, so a retina screen wants
# 1400px of pixels. Nothing checked this, and the Saturday run of 15 Aug picked
# a 500px coin photo: fine on the Commons page, soft on the site. Two older
# posts have the same problem.
#
# Cutoff is set past the 15 Aug batch on purpose. This is here to stop the
# problem recurring, not to invalidate posts already written and committed, and
# re-sourcing those is a judgement call rather than something a gate should force.
MIN_HERO_W = 1200
BIG_ENOUGH_FROM = "2026-10-20"

for source in sorted((Path(__file__).parent / "content" / "posts").glob("*.html")):
    m = META_RE.match(source.read_text(encoding="utf-8"))
    if not m:
        continue
    meta = json.loads(m.group(1))
    if meta.get("date", "") < BIG_ENOUGH_FROM:
        continue
    img = IMAGES_MANIFEST.get(meta.get("slug"))
    if not img:
        continue
    checked += 1
    w = int(img.get("width") or 0)
    if w < MIN_HERO_W:
        errors.append(f"{meta['slug']}: hero image is only {w}px wide, needs "
                      f"{MIN_HERO_W}px+ (it renders at 700px CSS, so half that "
                      f"is visibly soft on a phone). Pick a larger Commons file.")

# 9. Start Here curation.
#
# START_HERE is hand-edited, including by the Saturday writing loop (step 4b), and
# every mistake in it used to be silent: a mistyped slug simply never appeared,
# and a section could grow past the four-article limit WRITING-LOOP.md sets
# without anything noticing. Checked against content/posts rather than dist, so
# an article that is written but not yet published still counts as valid.
sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402

_post_slugs = {p["slug"] for p in build.load_posts()}
for _heading, _intro, _items, _outro in build.START_HERE:
    _label = re.sub(r"<[^>]+>|&\w+;", "", _heading)
    checked += 1
    if len(_items) > 4:
        errors.append(f"START_HERE '{_label}': {len(_items)} articles, the limit is 4")
    _texts = [_heading, _intro, _outro]
    for _item in _items:
        _slug, _hook = (_item, "") if isinstance(_item, str) else _item
        _texts.append(_hook)
        checked += 1
        if _slug not in _post_slugs:
            errors.append(f"START_HERE '{_label}': no post with slug '{_slug}'")
    for _t in _texts:
        checked += 1
        if "\u2014" in _t or "&mdash;" in _t:
            errors.append(f"START_HERE '{_label}': em dash in its copy")

# 10. Analytics must go through the consent check.
#
# Until 2026-09-14 Google Analytics loaded on every page for everyone and set
# cookies for UK and EEA visitors without asking. It now loads only from
# static/consent.js. Each way that could quietly break gets a rule: a page that
# loads Google's script directly skips the question, a missing banner leaves the
# script nothing to show, a missing footer button leaves no way to change your
# mind, and a region dropped from the script stops the backstop for that country.
GA4_ID = build.MONETISATION["ga4_id"]
CONSENT_REGIONS = ("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO "
                   "SK SI ES SE IS LI NO GB CH").split()
if GA4_ID:
    consent_js = DIST / "static" / "consent.js"
    checked += 1
    if not consent_js.exists():
        errors.append("static/consent.js missing: analytics consent cannot run")
    else:
        js_src = consent_js.read_text(encoding="utf-8")
        for code in CONSENT_REGIONS:
            checked += 1
            if f'"{code}"' not in js_src:
                errors.append(f"static/consent.js: region {code} missing from REGIONS")
    for page in pages:
        rel = page.relative_to(DIST).as_posix()
        html = page.read_text(encoding="utf-8")
        checked += 4
        if "googletagmanager.com" in html:
            errors.append(f"{rel}: loads Google Analytics directly, skipping the consent check")
        if f'<script src="/static/consent.js" data-ga="{GA4_ID}"></script>' not in html:
            errors.append(f"{rel}: consent script missing, or not given the GA4 id")
        if not all(s in html for s in ('id="consent"', 'data-consent="granted"',
                                       'data-consent="denied"')):
            errors.append(f"{rel}: consent banner missing or missing a button")
        if "data-consent-open" not in html:
            errors.append(f"{rel}: no Cookie settings button, so nobody can change their mind")
    # Only <main> counts: the footer button says "Cookie settings" on every page,
    # so searching the whole file would pass even if the policy never mentioned it.
    privacy_page = DIST / "privacy" / "index.html"
    checked += 1
    privacy_main = re.search(r"<main\b.*?</main>", privacy_page.read_text(encoding="utf-8"),
                             re.DOTALL) if privacy_page.exists() else None
    if not privacy_main or "Cookie settings" not in privacy_main.group(0):
        errors.append("privacy/index.html: does not tell visitors about Cookie settings")

# 11. No ads until a certified consent platform exists.
#
# The banner above covers analytics only. Google requires a certified consent
# platform before serving ads to UK and EEA visitors, so switching AdSense on is
# blocked here rather than left to a comment someone might not read. Remove this
# rule in the same commit that wires the platform in.
checked += 1
if build.MONETISATION["adsense_client"]:
    errors.append("adsense_client is set, but no certified consent platform exists. The "
                  "cookie banner covers analytics only. Wire in a Google-certified CMP first.")

# 12. The sitemap tells the truth about when each page changed.
#
# Until 2026-10-01 every URL carried one shared <lastmod>, the date of the newest
# post, so the whole site claimed to change three times a week. Google stops
# trusting lastmod once it catches it being wrong, and the site was not short of
# crawl problems: ten of twenty-four live posts had never been fetched at their
# real address. build.py now dates each URL separately; these rules stop it
# sliding back to a single stamp, and stop a post claiming a change before it
# was published.
sitemap_file = DIST / "sitemap.xml"
checked += 1
if not sitemap_file.exists():
    errors.append("sitemap.xml missing")
else:
    entries = re.findall(r"<url><loc>([^<]+)</loc><lastmod>(\d{4}-\d{2}-\d{2})</lastmod>",
                         sitemap_file.read_text(encoding="utf-8"))
    locs = sitemap_file.read_text(encoding="utf-8").count("<loc>")
    checked += 2
    if len(entries) != locs:
        errors.append(f"sitemap.xml: {locs - len(entries)} URL(s) without a dated <lastmod>")
    if len(slugs) >= 5 and len({d for _, d in entries}) < 3:
        errors.append("sitemap.xml: nearly every URL has the same <lastmod>. Each page "
                      "should carry its own date (build.py git_last_modified).")
    published = {p["slug"]: p["dt"].date().isoformat() for p in build.load_posts()}
    for loc, lastmod in entries:
        m = re.search(r"/posts/([a-z0-9-]+)/$", loc)
        if not m:
            continue
        checked += 1
        if lastmod < published.get(m.group(1), ""):
            errors.append(f"sitemap.xml: {m.group(1)} says it last changed {lastmod}, "
                          f"before it was published")
    for loc, _ in entries:
        checked += 1
        if "?" in loc or not loc.endswith("/"):
            errors.append(f"sitemap.xml: {loc} is not a clean canonical address")

# 13. Structured data Google reads the site from.
#
# The home page must declare the WebSite (that is where Google takes the site
# name from) and post breadcrumbs must point at real pages. Both were wrong until
# 2026-10-01 and nothing noticed, because rule 2 only checks that the JSON parses.
def _graph(page_path):
    block = re.search(r'<script type="application/ld\+json">(.*?)</script>',
                      page_path.read_text(encoding="utf-8"), re.DOTALL)
    data = json.loads(block.group(1)) if block else {}
    return data.get("@graph", [data])

checked += 1
if "WebSite" not in {g.get("@type") for g in _graph(DIST / "index.html")}:
    errors.append("index.html: no WebSite in the structured data")
for slug in sorted(slugs):
    graph = {g.get("@type"): g for g in _graph(posts_dir / slug / "index.html")}
    article = graph.get("BlogPosting", {})
    checked += 2
    if not article.get("dateModified", "") >= article.get("datePublished", "x"):
        errors.append(f"posts/{slug}: dateModified missing or earlier than datePublished")
    for crumb in graph.get("BreadcrumbList", {}).get("itemListElement", []):
        target = crumb.get("item", "")
        local = target.replace(build.SITE["url"], "").strip("/")
        if "#" in target or not (DIST / local / "index.html").exists():
            errors.append(f"posts/{slug}: breadcrumb points at {target}, which is not a page")

print(f"{len(pages)} pages, {checked} assertions.")
if errors:
    print(f"\n{len(errors)} PROBLEM(S):")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("All checks passed.")
