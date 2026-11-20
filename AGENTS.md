# Instructions for agents

This repository is an SEO toolkit: a Python command line tool (`seoranker/`, run through
`run.py`) and a set of skills (`skills/*/SKILL.md`).

## Using it for a user's SEO request

1. Read `skills/seo/SKILL.md`. It lists every command and routes each kind of request to
   the skill that covers it.
2. Read that skill's `SKILL.md` and follow it.
3. Run commands from this repository's root:

   ```
   python run.py <command> ...      # python3 where python is missing
   ```

   Where a skill writes `python "${CLAUDE_PLUGIN_ROOT}/run.py"`, `${CLAUDE_PLUGIN_ROOT}`
   is this repository's root.

## Rules

- Measure with the tool before advising, and quote its evidence.
- Take the score from `audit.json`. Do not compute or adjust it yourself.
- Report what was not measured. Never estimate rankings, traffic, search volume,
  backlinks or Core Web Vitals.
- Never invent facts about a business: prices, hours, addresses, ratings, awards.
- The crawler obeys robots.txt and waits between requests. Do not work around either.
- Audits are read-only. Change a site's files only when asked, then re-run the check.
- Ask before anything outward-facing: `indexnow --send`, Places API calls billed to the
  user's key, publishing or posting anywhere.
- Decline fake or incentivised reviews, review gating, doorway pages, hidden text and
  bought links, and offer the legitimate alternative.

## Working on this repository

- Standard library only. Do not add dependencies.
- Python 3.10 compatible. Must run on Windows, macOS and Linux.
- Every check lives in `REGISTRY` in `seoranker/checks.py`. A check returns
  `(status, evidence)` with status `pass`, `warn`, `fail` or `na`.
- A check that cannot be measured returns `na`; it must never return `fail` or `pass` for
  lack of data.
- Thresholds need a source or an explicit "convention" or "judgement" label in
  `docs/METHODOLOGY.md`. No statistics without a source.
- Generators emit only what their input contains.
- Run `python -m unittest discover -s tests` before finishing. Tests must stay offline.
