# The Writing Loop

The procedure for the scheduled writing run. Written to be followed by Claude with no
human in the room, so it is explicit about the things that are easy to get wrong.

**Runs:** weekly, Saturday 10:00 local.
**Writes:** the next three queue entries, dated for the following week.
**Ships:** on the scheduled date, unless Imran says otherwise in the meantime.
**Works in:** `D:\Projects\veiled-antiquity`, a git repo whose remote is
https://github.com/TheGildedOne/TheGildedOne.github.io. Imran has authorised pushing
directly to `main` without asking.
**Touches:** posts and the files this procedure names. Never the site's design, schedule or
structure.

This file is the whole procedure. The scheduled task's prompt only points here, so when the
two seem to disagree, this file wins.

---

## Why the timing is safe

Posts are committed with **future dates**. `build.py --live` only publishes what has come
due, so a post written on Saturday for the following Monday sits in the repo, visible to
Imran, for days before any reader sees it.

That buffer is the whole safety model. It means the loop can run unattended without any
single run being able to put something wrong in front of an audience the same day.

**Never write a post dated within 48 hours.** If the queue has slipped and the next slot is
tomorrow, skip that slot and write for the one after.

---

## Commands: how not to stall

**Nobody is at the machine to approve anything.** Any shell command that needs approval stops
the run dead until Imran happens to look. The project settings now ask for auto mode, but
do not count on that: keep to the list below as if every unlisted command will stall. That
happened in nearly every run before the list existed: 4 hours on a compound `ls | sed | tr`
on 2026-10-10 (the whole run was lost), 4.5 hours on `python <scratchpad script> && git diff`
on 2026-10-17. Each stall looked like a success in the run history.

- **Read and change files with the file tools, not the shell.** Read, Grep and Glob to look;
  Edit and Write to change, including `content/queue.json` (edit the JSON directly rather
  than writing a script to do it).
- **Every part of a shell command must be on the list below.** A chain (`&&`, `;`, `|`) is
  only as allowed as its least-allowed part, and one unlisted piece stalls the lot.
- **Need some Python to inspect or transform data?** Use `python -c "..."`, which is allowed.
  Do not write a script file and run it.
- WebSearch and WebFetch are allowed for any site.

Allowed shell commands: `git pull / status / diff / log / show / fetch / add / commit / push`,
`python build.py`, `python check.py`, `python tools/<any script this file names>` (with or
without arguments), `python -c "..."`, `ls`, `cat`, `head`, `tail`, `wc`, `grep`, `sort`,
`uniq`, `cut`, `tr`, `awk`, `sed -n`, `echo`, `date`, `pwd`, `cd`, `curl -s`. Anything else:
find a way to do it with these or with the file tools.

---

## Procedure

### 1. Check the state

```bash
cd D:\Projects\veiled-antiquity && git pull
python tools/next_slots.py 3
```

Gives you what to write, the slots to write into, and the exact `date` value for the first.
If the queue is empty, stop and tell Imran — do not invent topics to fill a schedule.

### 1a. Read this week's SEO report

```bash
python tools/seo_data.py report
```

Search Console data, the indexing check and the log of page changes live in the private repo
`TheGildedOne/veiled-antiquity-data`, not here: this repo is public, and Imran wants nothing
piling up on his machine. A GitHub job refreshes them every Friday evening (19:23 UTC) and writes
this report; the command prints it without saving anything. Its sections feed steps 1b
(topic ideas), 7c (pages to improve, and how earlier changes went) and 8 (indexing).

Check the date on its first line. It should be yesterday (Friday) or today. If it is older, or
a section says the key is missing, the weekly job failed: carry on with the writing, and say so at the top of your report.

### 1b. Top up the queue if it is running low

`next_slots.py` prints a **QUEUE LOW** warning when fewer than six topics remain. When you
see it, add new entries to `content/queue.json` until there are at least sixteen — about five
weeks of publishing — *before* you start writing this batch.

This is the one step that keeps the site self-sustaining, and it is also the easiest place to
wreck it. A weak topic is worse than a gap: it publishes, it ranks for nothing, and it dilutes
what the site is about.

**First, ask the data what to write.** Before inventing topics, read the **NEW TOPIC IDEAS**
section of this week's report (step 1a). It is `gsc_topics.py`'s output, run on GitHub that
morning against fresh Search Console data. When there is data, an `ORPHAN` result is the best
topic signal available:
a query the site already earns impressions for through a page that is not about it. That is
demand you have measured rather than guessed.

Proposals are candidates, not decisions — they still have to clear all five criteria below.
`gsc_topics.py` also refuses queries matching its blocked-terms list regardless of traffic,
because the highest-volume queries in this niche are exactly the ones that would wreck the
site's position.

**Then check that people search for it.** Every new entry's `keyword` must be a phrase
Google's autocomplete recognises:

```bash
python tools/keyword_demand.py "oracle of dodona" "dodona oracle lead tablets"
```

`YES` means people type it. `no` means almost nobody does, and the fix is nearly always a
shorter, plainer phrase rather than a different topic: the suggestions it prints are where to
look. The keyword is **one phrase a person would type**, usually two to four words. It is not a
list of the post's subjects. `palladium rome vesta` is three topics; `palladium statue` is a
search.

This rule exists because it went wrong for two months without anyone noticing. The first 24
posts targeted real phrases. Of the next 29, 23 targeted glued-together ones nobody types, and
their titles followed: a post about the Library of Pergamon never said "Library of Pergamon".
All were retitled on 2026-10-01 before they published.

A topic with no searchable phrase at all can still go in if it is good, but **no more than one
in four** of a top-up, and say which ones in your report. The site needs both: pieces people
are looking for, and pieces only this site would write.

**Every new topic must clear all five:**

1. **A specific object, site, text, or event** — not a theme. "The Piacenza Liver" works.
   "Etruscan religion" does not.
2. **At least three modern scholarly sources you can actually name**, plus a primary source.
   If you cannot name them before writing, you cannot verify them afterwards — drop it.
3. **It fits one of the four existing categories.** If it needs a fifth, it does not belong.
4. **It cross-links to at least two posts that already exist.** A post nothing links to is a
   post nobody reaches. Name the links in the `angle` field.
5. **There is something genuinely unresolved in it** — a contested reading, a gap in the
   evidence, a popular story the sources do not support. That tension is the article. A topic
   where everything is settled produces an encyclopedia entry, and nobody reads those.

**Hard limits.** No speculative or fringe framing — no lost civilisations, no suppressed
ancient technology, no ancient aliens, however much traffic it would draw. Nothing that
duplicates an existing post's subject. Nothing that requires a language or body of scholarship
you cannot actually check.

Write each entry with `slug`, `title`, `keyword`, `category`, `"status": "pending"` and an
`angle` of one or two sentences saying what the piece argues and which existing posts it links
to. **List every topic you added at the top of your report** — new topics are the highest-risk
thing this loop does unsupervised, and they should be the first thing a human sees.

### 2. Research before writing

Search for each topic. **Do not write from memory.** The failure mode here is a confident
paragraph about an excavation that did not happen, and it is not detectable by rereading
your own prose.

For each post, establish before drafting:
- The primary ancient sources, with book and section numbers
- The modern scholarship, with real authors, titles and years
- Where scholars actually disagree — that disagreement is usually the article's spine
- At least one concrete physical object, site or document to anchor the opening

### 3. Write it

Each post is `content/posts/NN-slug.html`, numbered after the last one. Read two or three
existing posts first and match their structure exactly: a JSON metadata header between
`<!--META` and `META-->`, then the HTML body.

Follow the house voice. Imran rejected an early batch for missing it. This list is the
reference (a fuller note used to live in Claude's memory and did not survive the October
2026 move to a new folder):

- **Open with a scene, an object or a person.** Never a thesis statement.
- **No methodology asides.** Do not explain to the reader how carefully you are working.
- **End sections on the concrete detail, not the moral.** Trust the reader to draw it.
- Short paragraphs, contractions, a joke where one genuinely fits.
- **~1,000 words.** 1,300 is too long unless it has earned it.
- Say "we don't know" plainly where that is the answer. It is usually the better story.

**Sound like a person wrote it.** Imran asked for this on 2026-12-30, for every post from then
on. It should read like somebody who finds this fascinating telling a friend about it, not like
a well-made summary. Do not go back and rewrite older posts for this.

Mostly that means breaking patterns. A reader spots a machine by its regularity, and these are
the habits counted in the 30 newest posts that day:

| Habit | How often | Instead |
| --- | --- | --- |
| Ending a paragraph on a short, clipped line for effect | 27 of 30 posts, 78 times | Twice a post at most. Let most paragraphs just stop when they are done |
| Listing things in threes | 28 of 30 posts | Two things, or four, or pick the best one and describe it properly |
| "Nobody knows", "No one can say" | 17 of 30 posts | Once a post. Otherwise say who tried, and what went wrong |

And while drafting:

- **Vary the rhythm.** Put a long, wandering sentence next to a short one. Sections should not
  all be the same length or all open the same way.
- **Have a reaction.** Say which theory seems weak, which detail is funny, what is odd about
  the evidence. An opinion about the evidence is welcome. An invented fact never is.
- **Use the plain word**, contractions, and the odd "which is strange, because" that people
  actually say. Start a sentence with "And" or "But" when it wants one.
- **Follow a tangent once**, if it is a good one. One odd detail that does not serve the
  argument does more for the voice than any amount of polish.
- **Avoid the stock phrases:** "not X, but Y", "it's worth noting", "a testament to", "sheds
  light on", "in a world where", "the real story is", "tapestry", "delve". No summing-up
  paragraph at the end.
- **Do not open the way the last three posts opened.** If they all began with an excavation date,
  begin with a person, a quotation or an object.

Then read the draft through once as a stranger, and rewrite any sentence nobody would say aloud.

**What this never means.** No made-up personal experience: no visits, no memories, no "when I
first saw it". No deliberate mistakes. No claim that a particular person wrote the piece. The
sourcing rules, the single-source rule and the citation gate all come first, and a livelier
sentence that overstates the evidence is a worse sentence.

**No em dashes.** Imran asked for this on 2026-08-13, after 461 of them piled up across the
first 29 posts. Enforced by `check.py` for any post dated 2026-09-14 or later; the 16 posts
published before that are grandfathered and must not be retro-edited.

This is a rewrite instruction, not a find-and-replace one. Do **not** substitute a hyphen or
an en dash: that looks worse and still fails the check. Recast the sentence instead. The em
dash was doing one of three jobs, and each has a better replacement:

| It was doing this | Use instead |
| --- | --- |
| Dropping in an aside | Commas, or brackets if it is a true parenthesis |
| Pivoting for effect | A full stop. The pause is usually stronger as two sentences |
| Expanding on a noun | A colon |

En dashes stay. They carry number and date ranges (`440&ndash;430 BCE`, `432d&ndash;438d`),
which is correct typography and not what was being complained about.

Watch the parts that are easy to forget: the `dek`, the `description`, the FAQ answers, and
the **image caption in `tools/fetch_images.py`** — `check.py` checks all four.

**The single-source rule — this is where posts go wrong.** A famous anecdote is famous because
it is a good story, not because it is well attested. Before you narrate one as events, ask: how
many ancient writers report this, how long after the fact, and does anyone who *should* have
mentioned it fail to? If the answer is one source, or one source contradicted by silence
elsewhere, **say so in the body of the post** — not only in the FAQ, and not by quietly
attributing it ("Plutarch says…") and moving on. Attribution is not a caveat; a reader skims
past it.

Two failures caught in review, as the pattern to watch for: Plutarch is the only source for
Philip II meeting Olympias at Samothrace, and the chronology barely allows it. Josephus is the
only source for the Paulina scandal, and Tacitus and Suetonius record the same expulsion
without it. Both were written up as narrative before being corrected.

You may still open with the story — it is a good hook. Follow it immediately with what the
evidence actually supports.

Structural requirements, all enforced by `check.py`:
- JSON metadata header matching the existing posts exactly
- `seo_title` ≤ 62 characters, `description` ≤ 158
- 5 FAQ entries phrased as questions people actually type
- 4–6 sources, real ones
- 2–4 hand-written internal links to existing posts
- `related` listing 2–3 slugs
- every word of `focus_keyword` appears in the `seo_title` or `description`

**The search title is not the headline.** `title` is the headline on the page and the subject
line of the email, and it can be as oblique as the house voice likes ("The Well That Answered
in Oak"). `seo_title` is what Google shows, and it has one job: say the thing people search
for, in their words, near the front ("Fortuna Primigenia at Praeneste: The Oracle of Lots").
Set `focus_keyword` to the phrase `keyword_demand.py` confirmed for the queue entry, and build
the `seo_title` around it. `check.py` enforces that the words are there; it cannot tell
whether the phrase is one people type, which is why the queue step checks that first.

### 4. Add an image

```bash
# add the slug and search terms to PICKS in tools/fetch_images.py, then:
python tools/fetch_images.py
python tools/optimise_images.py
python tools/modern_images.py         # responsive AVIF — most of the page weight
python tools/make_share_images.py     # social preview cards
```

All four are required. Skipping `modern_images.py` ships a post whose hero image is roughly
eight times heavier than it needs to be on a phone.

**At least 1200px wide.** The hero renders at 700px CSS, so anything smaller is visibly
soft on a phone. `check.py` enforces this for posts dated 2026-10-20 or later. Commons
usually has a large version; if the only image of an object is small, pick a different
object rather than shipping a blurry one.

Ancient material only — the object, the site, or the manuscript. **No Renaissance paintings,
no modern reconstructions, no artists' impressions.** Public domain or CC only; the credit
lines render automatically and must not be stripped.

### 4b. Consider the Start Here page

Almost everything about a new post wires itself up — nav, sitemap, RSS, related posts,
prev/next, schema, analytics, the signup block, the home page, its topic page and All Articles. **The one exception is `/start-here/`**,
which is hand-curated in the `START_HERE` list at the top of `build.py`.

If a new post genuinely belongs in one of those sections, add it to that section's list as a
`(slug, teaser line)` pair. If it doesn't fit any of them, leave it alone — the page is
valuable *because* it's a selection rather than a list of everything. Don't add posts just to
keep it current, and don't let any one section grow past four entries.

**The teaser line must be about that post alone and must read on its own.** Each section's
blurb is assembled from the lines of whichever of its posts are live, so any line can be
missing on a given day. Never write a line that depends on another line, or on a post that
hasn't published. Until 2026-09-14 each section had one blurb written for its full list, and
the page spent weeks teasing articles readers couldn't click.

### 5. Verify the citations — this gate is not optional

```bash
python tools/verify_sources.py
```

Every modern book is checked against Open Library. **If anything comes back unconfirmed,
resolve it before committing.** Either fix the citation or remove it. Do not commit a post
with an unverified book in it.

A fabricated source is the single failure that would destroy this site's position. It is
also exactly the mistake an LLM makes without noticing.

It now checks **journal articles as well as books**: modern books go to Open Library,
quoted article titles go to Crossref and then OpenAlex. Articles used to be skipped, which
was the larger hole, because a convincing article title, journal and year is trivial to
invent and impossible to catch by reading. A journal named with no quoted article title is
still skipped, since there is nothing falsifiable to look up.

Expect book chapters and pre-1990 European journals to come back NOT FOUND even when they
are perfectly real: Crossref indexes neither well. Confirm those by hand and add them to
`VERIFIED_BY_HAND` in the script with a note on how you checked, rather than deleting a good
citation to make the gate go quiet.

**A real book that comes back NOT FOUND goes in `ISBN_FOR` first, not `VERIFIED_BY_HAND`.**
The title search misses plenty of books Open Library holds (long subtitles, French titles,
quotation marks in the title). Add the title and its ISBN to `ISBN_FOR` and re-run: the script
looks the ISBN up itself and passes the citation only if the record that comes back carries
that title. That is a check. A note in `VERIFIED_BY_HAND` is a claim, written by the same run
that added the citation, and the oldest one in the file turned out to quote an ISBN that does
not exist. Use `VERIFIED_BY_HAND` only when the ISBN lookup says Open Library has no record,
or the work has no ISBN (a chapter, an old journal article). The script refuses to run if a
note quotes an ISBN with a wrong check digit, or if a book sits in both lists.

**If you do add a `VERIFIED_BY_HAND` entry, check the page numbers too.** Nothing verifies
them. On 2026-08-23 a run added a real Faraone chapter with the wrong page range and a note
claiming the author's CV confirmed that range. It did not.

The script reports two kinds of failure and they mean opposite things:

- **NOT FOUND** — Open Library answered and had nothing close. Treat as a possible
  fabrication. Confirm the book independently or cut it. This is the one that matters.
- **UNREACHABLE** — the lookup failed even after three retries. That is a statement about
  the network, not about the citation. Re-run it. Open Library times out often enough that
  a single run's failures are close to random; two consecutive runs will usually disagree
  about which titles failed.

Never resolve an UNREACHABLE by assuming the book is fine because you remember it. Re-run
until you get an answer, or verify it against another catalogue and say in your report that
you did.

### 6. Build and validate

```bash
python build.py && python check.py
```

Both must pass clean. `check.py` covers links, images, alt text, SEO tag lengths, JSON-LD
and heading structure.

It also enforces **2 to 4 in-body internal links per post**. It did not until 2026-08-23,
despite this file claiming it did, which is how a post shipped with none. If it fails here,
add a real contextual link rather than deleting the check.

### 7. Commit, push, and mark the queue

Flip each written entry in `content/queue.json` from `"pending"` to `"written"`.

```bash
git add -A && git commit -m "Add posts for w/c <date>" && git push
```

If `git push` fails because GitHub is not signed in, do not retry or change credentials.
Leave the commits in place locally and tell Imran to run `gh auth login` and
`gh auth setup-git`, then push.

### 7b. Backfill internal links across the archive

Links are hand-written at write time, so a post can only ever link to what existed when it
was written. Without this step the August posts can never link forward to the October ones,
and the gap widens every week.

**First, make each new post reachable.** Add one entry per new slug to `ALIASES` in
`tools/backfill_links.py`: the term a later post would actually reach for, not the title.
"kykeon", not "The Kykeon Question: Was the Eleusinian Sacrament a Drug?".

The one rule that matters is **no ambiguity**. Every phrase must point at exactly one post.
Bare "Delphi" is deliberately absent because two posts are about Delphi; "the Pythia" and
"ethylene" separate them cleanly. If you cannot find an unambiguous term, add nothing. A
missing alias costs a link; a wrong one sends readers somewhere the anchor did not promise.

```bash
python tools/backfill_links.py            # dry run, read what it proposes
python tools/backfill_links.py --apply
python build.py && python check.py
git add -A && git commit -m "Backfill internal links for w/c <date>" && git push
```

The "Continue the descent" block does part of this on its own: when a new post lists an older
one in `related`, the older page starts linking forward to it. So choose `related` with that in
mind, and prefer posts whose readers would want the new one.

**Commit this separately from the posts.** It edits posts that are already public, so it is
the one step with no future-date buffer behind it, and a separate commit is what makes it
revertable on its own.

Read the dry run before applying. The tool cannot alter your prose (it wraps existing text
in an anchor and refuses to save if the tag-stripped text changed by so much as a character),
but it can still link a phrase to a post that is a poor fit for it. That is a judgement call
and it is yours. If a proposal is wrong, tighten or remove the alias rather than accepting it.

### 7c. Improve one existing page

A new post takes months to rank. A page already sitting at position 8 can reach page one in
weeks, so each run also spends a little effort on one page that is nearly there.

Take the top page under **PAGES TO IMPROVE** in the report. It ranks published posts by how
close they are to page one and how often Google shows them, lists what people typed to find
each, and skips any page changed in the last six weeks so two changes never blur into one
measurement. If the list is empty, skip this step and say so.

Make that page answer the phrase people are typing, within these limits:

- **`seo_title` and `description`**: rebuild them around that phrase, as step 3 describes.
  This is usually the whole fix, and always is for a page marked "seen near the top but
  nobody clicks".
- **At most one FAQ entry** added or reworded so it asks the query in the searcher's words.
- **At most one short paragraph**, and only if the post genuinely does not answer what people
  are searching for. Every rule in step 3 applies (voice, single-source rule, no em dashes),
  and it adds no claim you have not verified.
- **Never** the `title`, slug, date, sources, or anything else.

```bash
python build.py && python check.py
python tools/seo_data.py log <slug> "<what changed, and the phrase it targets>"
git add -A && git commit -m "Tune search snippet for <slug>" && git push
```

Its own commit, for the same reason as 7b: it changes a live page with no buffer. **Log every
change**: an unlogged one can never be judged, and it muddles the measurement of the next.

**Then read RESULTS OF EARLIER CHANGES.** It compares each logged page's month before the
change with a month starting a month after it, and gives a verdict: HELPED, HURT, MIXED, or no
clear change. Since 2026-12-30 it judges a page against how the untouched pages moved over the
same weeks, because the whole site is growing and nearly everything looked like a success.
Verdicts quoted in reports before that date used the old method. Put each new verdict in
your report. When three or more results point the same way (putting the phrase first in the
`seo_title` keeps helping, say, or new FAQ entries never do), propose it to Imran as a rule for
this file. Do not edit this file yourself: a rule drawn from small numbers deserves a human
look before it binds every future run.

### 8. Report to Imran

Short. Titles, dates, word counts, anything uncertain, how many queue entries remain, any
links the backfill added, the page you improved in 7c and what you changed, and any new
verdicts on earlier changes.

**End with the indexing line.** Copy the `INDEXING` line from the report's INDEXING section,
plus any page it lists under WRONG ADDRESS or NOT INDEXED.

That check asks Google whether each live page is actually indexed at its real address.
Nothing else does, and on 2026-10-01 ten of twenty-four posts were not: seven were indexed
only at the newsletter's tracking-tagged address, for weeks, with every other check green.
The loop cannot fix a page Google has not picked up (requesting indexing needs Imran, signed
in to Search Console), so the job here is only to make sure he sees it. If the section says
the credentials are missing, say so, because it means nobody is watching.

**Flag explicitly** if you cut a claim for lack of evidence, if a source was hard to
confirm, or if two sources contradict each other. Those are the things worth a human
glance, and burying them in a tidy summary is how the safety model quietly stops working.

### 9. Clean up

```bash
python build.py --clean
```

Last of all. It removes the built site (`dist/`, about 60 MB), which only check.py needed.
GitHub builds its own copy to publish, so nothing is lost. Imran wants as little as possible
kept on his machine: never leave scratch files, copies or downloads behind either.

---

## If this loop stops running

On 2026-08-22 the task fired and wrote nothing. The cause was not the code: the
working folder configured on the scheduled task, `D:\proof&Rebook`, had been
deleted. The task could not start, but the trigger still recorded a completed run
and the site kept publishing from its backlog, so nothing surfaced for a week.

Two things follow.

**The task's working folder must be `D:\Projects\veiled-antiquity`.** It is the repo the
loop actually works in, so it cannot go stale while there is any work to do. If the
task chat shows *"Working folder no longer exists"*, or the run history shows
**Skipped**, that is this failure.

**How to actually fix it (corrected 2026-08-22).** The folder picker did not work:
clicking it opened forked conversations and left the folder unchanged. The fix that
*did* work was to delete the task and recreate it **from a session already running in
`D:\Projects\veiled-antiquity`**, because a new task inherits the working folder of whatever
session creates it. That inheritance is the whole mechanism, so it cuts both ways:
recreating from a session in the wrong folder just reproduces the bug while looking
like a repair. Check the session's `pwd` before recreating.

The prompt lives at `~/.claude/scheduled-tasks/veiled-antiquity-writing-loop/SKILL.md`
and is left on disk when a task is deleted, so it can be copied straight back in.
`update_scheduled_task` still has no working-folder parameter; the folder is app
state and cannot be set from a session by any other route.

**`tools/check_runway.py` now guards against the silent version.** It runs as its
own job in the publish workflow, on GitHub's machines rather than Imran's, and fails
the run when fewer than 35 days of scheduled posts remain. A failed run emails him.
It is deliberately independent of the deploy job: a warning about the future must
never stop today's post going out.

---

## Stop and ask rather than guessing

- Queue empty, or fewer entries than slots
- A citation that cannot be verified and cannot be replaced
- A topic that turns out to rest on one contested paper
- Anything that would require changing the site's structure, design or schedule
- Anything touching money: affiliate tags, ad code, consent banners

---

## What this loop must never do

- Publish same-day. The buffer is the safety model.
- Invent a source, a date, an excavation, or a scholar.
- Quietly drop a topic because it turned out to be hard. Say so instead.
- Lean speculative for traffic. "Lost civilisations" gets clicks and costs the audience
  this site is actually for.
- Strip an image credit. CC BY and CC BY-SA require attribution as a licence condition.
