# Contributing

## Setup

```
git clone <this-repo-url>
cd seo-ranker
python -m unittest discover -s tests -v
```

There is nothing to install. Python 3.10 or newer.

## Ground rules

1. **No dependencies.** The standard library only. This is what lets the tool run
   anywhere with one command.
2. **Deterministic.** The same input gives the same output. Anything that needs judgement
   belongs in a skill, not in the scorer.
3. **Unmeasured is not failed.** A check that lacks data returns `na`.
4. **Sourced.** A new threshold comes with a source, or is labelled convention or
   judgement in `docs/METHODOLOGY.md`. No statistics without a source, in code or skills.
5. **Nothing invented.** Generators output only what they were given.
6. **Polite.** The crawler obeys robots.txt, rate-limits, and identifies itself.
7. **Tested offline.** No test may touch the network beyond `127.0.0.1`.

## Adding a check

1. Add an entry to `REGISTRY` in `seoranker/checks.py`:
   `"my_check": (category, weight, scope, title, fix)`. Scope is `page`, `site` or `cross`.
2. Return `(status, evidence)` for it from `page_checks` (page), `site_checks` in
   `audit.py` (site) or `cross_checks` (cross). Evidence states what was found, with the
   value.
3. Add a test with a passing and a failing case.
4. Document the threshold in `docs/METHODOLOGY.md`.
5. If the change alters scores for existing sites, bump `scoring_version` in `audit.py`.

## Adding data

- AI crawlers: `seoranker/data/ai_crawlers.json`. Include the operator's documentation
  URL; the token must be the one the operator publishes.
- Schema types: `seoranker/data/schema_types.json`. `required` follows Google's
  documentation for the rich result.
- Directories: `seoranker/data/citations.json`. Add a country by its ISO 3166-1 alpha-2
  code in lower case. Only directories that real customers use.

## Adding or editing a skill

A skill is `skills/<name>/SKILL.md` with `name` and `description` frontmatter. The
description lists the phrases a user would say. Keep the body to what an agent needs:
the commands, how to read the output, the judgement the tool cannot make, and what not to
do. Add the skill to the routing table in `skills/seo/SKILL.md` and to the README.

## Pull requests

Say what changed and how you checked it. Include the test output.
