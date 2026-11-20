---
name: seo-ecommerce
description: E-commerce SEO - product and category pages, Product schema and merchant listings, faceted navigation, variants, out-of-stock and discontinued products, Merchant Center feeds. Use for "product page SEO", "category pages", "Shopify SEO", "WooCommerce SEO", "faceted navigation", "product schema", "Google Shopping".
---

# E-commerce

Start with `python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --max-pages 200 --out seo-out`.
Watch `duplicate_content`, `canonical`, `unique_titles`, `schema_required` and
`orphan_pages`: shops fail these more than any other kind of site.

## Product pages

- Title: `<Product name> <key attribute> | <Brand>`. Unique per product.
- Own description, not the manufacturer's text every other shop uses. Cover what a buyer
  asks: size, material, compatibility, what is in the box, delivery, returns.
- Price, availability, delivery and returns visible without clicking.
- Several real images with alt text; video where it helps.
- Reviews collected on the page.
- `Product` schema with `name`, `image`, `description`, `sku`, `brand`, `gtin` where one
  exists, and `offers` (`price`, `priceCurrency`, `availability`, `url`). Add
  `shippingDetails` and `hasMerchantReturnPolicy`. `aggregateRating` and `review` only for
  reviews shown on the page. Values must equal the visible ones. Validate with
  `schema <product-url>`.

## Variants

One URL per product, with variants (size, colour) selected on the page, unless a variant
has its own search demand ("red running shoes"). Variant URLs that exist canonicalise to
the main product, or are marked up with `ProductGroup`.

## Category pages

These usually carry the most valuable queries.

- A short, useful introduction above or below the grid: what the range is, how to choose.
- Clean names and URLs (`/running-shoes/`), a clear hierarchy, breadcrumbs with schema.
- Link to subcategories and best-sellers in the HTML itself.
- Pagination: each page self-canonical and crawlable (`?page=2`), never canonicalised to
  page one.

## Faceted navigation

Filters multiply URLs without end. Decide per facet:

- **Has search demand** (brand, a main type): give it a clean, indexable URL, link to it,
  put it in the sitemap.
- **No demand** (sort order, price sliders, multi-select combinations): keep it out of
  the index. Best is not to create crawlable links at all; otherwise canonical to the
  unfiltered category, and block pure crawl traps in robots.txt.
- Never mix `noindex` and a robots.txt block on the same URLs: a blocked page's `noindex`
  is never seen.

## Stock and lifecycle

| Situation | Do |
|---|---|
| Out of stock, returning | Keep the page at 200, mark `OutOfStock`, offer alternatives or a notification |
| Discontinued, has a successor | 301 to the successor |
| Discontinued, no successor | 301 to the closest category if useful, else 404/410 |
| Seasonal | Keep one evergreen URL and update it each year |

## Platform notes

- **Shopify:** products are reachable under `/collections/x/products/y` and
  `/products/y`; make sure internal links use the canonical `/products/` form. Edit
  robots.txt through the `robots.txt.liquid` template.
- **WooCommerce:** watch tag archives, attribute archives and `?orderby=` parameters for
  duplicate and thin pages.

## Merchant Center

Free product listings need a feed. Feed values (price, availability, GTIN, images) must
match the landing page and its schema, or items are disapproved. Check the Diagnostics
tab for mismatches.

## Measure

Search Console filtered to product and category URL patterns; the Merchant listings and
Product snippets reports for schema problems; revenue per landing page in analytics.
