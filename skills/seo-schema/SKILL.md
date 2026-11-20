---
name: seo-schema
description: Structured data (JSON-LD) - validate what a page has, generate Organization, LocalBusiness, WebSite, WebPage, BreadcrumbList, FAQ, Product, Article, Menu and Service markup, fix dangling @id references and retired types. Use for "add schema", "structured data", "rich results", "JSON-LD", "schema errors".
---

# Structured data

## Validate

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" schema <url>
```

Reports the types found, JSON parse errors, missing required and recommended properties,
`@id` references that point at nothing on the page, placeholder text left in, retired
rich-result types, and review markup a business placed on itself.

## Generate the organisation graph

Fill in a profile like `examples/business.json` with facts the user confirms, then:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" schema --generate business.json
```

It writes a `WebSite` node and an `Organization` or `LocalBusiness` node joined by `@id`.
Only fields present in the profile are emitted. Put the output in the `<head>` of the
home page, in the HTML itself rather than injected by JavaScript.

## Rules

1. **Mark up only what is visible on the page.** Schema that describes content users
   cannot see is a structured-data policy violation.
2. **Every `@id` you reference must be defined on the same page.** A crawler reads one
   page at a time. Repeat the organisation node on each page that points at it.
3. **Use the most specific type** (`Dentist`, `Bakery`, `Plumber`, not just
   `LocalBusiness`); several types are fine as an array.
4. **Facts must match everywhere**: the same name, address, phone, coordinates and hours
   in the schema, the visible page, llms.txt and the business profile.
5. **No self-awarded stars.** `aggregateRating` or `review` on your own `LocalBusiness` or
   `Organization` is ignored by Google for rich results. Product and recipe reviews
   collected on the page are fine.
6. **No invented values.** No fake ratings, review counts, prices or offer catalogues. A
   price of 0 means free: omit `offers` when there is no price.
7. **Coordinates** come from the pin of the business's own listing, to five decimals.

## Which types for which page

| Page | Types |
|---|---|
| Home | `WebSite` + `Organization` or `LocalBusiness` subtype, with `sameAs` to real profiles |
| Service or topic page | `WebPage` + `BreadcrumbList` + organisation node; `Service` where it fits |
| Article | `Article`/`BlogPosting` with `author` (a `Person` with a URL), `datePublished`, `dateModified`, `image` |
| Product | `Product` with `offers` (`price`, `priceCurrency`, `availability`), `brand`, `sku`, `image` |
| Menu | `Menu` > `MenuSection` > `MenuItem` with `offers` |
| FAQ on a page | `FAQPage` mirroring the visible questions |
| Video | `VideoObject` with `thumbnailUrl`, `uploadDate`, `duration` |
| Event, Job, Recipe, Course | The matching type; each has required properties in `seoranker/data/schema_types.json` |

Ambiguous brand names: add `alternateName` for misspellings and `disambiguatingDescription`
to say what the business is. State what it is; do not repeat what it is not.

## Retired rich results

Google has withdrawn rich results for several types (`HowTo`, FAQ, `SpecialAnnouncement`,
`ClaimReview`, `VehicleListing`, `EstimatedSalary`, `LearningVideo`, `CourseInfo`, the
sitelinks search box). The markup stays valid and harmless, and FAQ markup still gives
assistants clean question-answer pairs. Do not promise a rich result from these, and do not
tell users to remove them. The list changes: check Google's search gallery before quoting
it to a client.

## Test

After deploying, run the command above again, then Google's Rich Results Test on the live
URL for eligibility. The validator here checks structure; only Google's tool confirms a
rich result.
