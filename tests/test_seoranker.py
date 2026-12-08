"""Offline tests. Run: python -m unittest discover -s tests -v"""
import functools
import html
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

from seoranker import audit, checks, citability, drift, fix, geogrid, gsc, keywords, llmstxt, local, logs, pagegen, render, robots, schema, sitemap, trend
from seoranker.fetch import Response
from seoranker.htmlparse import parse

ROOT = Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "examples" / "pages.json").read_text(encoding="utf-8"))
BIZ = json.loads((ROOT / "examples" / "business.json").read_text(encoding="utf-8"))


class RobotsTests(unittest.TestCase):
    def test_grouped_agents_share_rules(self):
        r = robots.parse("User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n")
        self.assertFalse(r.allowed("GPTBot", "/"))
        self.assertFalse(r.allowed("claudebot", "/page"))   # case-insensitive
        self.assertTrue(r.allowed("PerplexityBot", "/"))

    def test_longest_match_and_allow_wins_ties(self):
        r = robots.parse("User-agent: *\nDisallow: /shop\nAllow: /shop/sale\nDisallow: /a\nAllow: /a\n")
        self.assertFalse(r.allowed("x", "/shop/cart"))
        self.assertTrue(r.allowed("x", "/shop/sale/1"))
        self.assertTrue(r.allowed("x", "/a"))

    def test_wildcards_and_empty_disallow(self):
        r = robots.parse("User-agent: *\nDisallow:\nDisallow: /*.pdf$\n")
        self.assertTrue(r.allowed("x", "/"))
        self.assertFalse(r.allowed("x", "/files/a.pdf"))
        self.assertTrue(r.allowed("x", "/files/a.pdf?x=1"))

    def test_specific_group_replaces_star(self):
        r = robots.parse("User-agent: *\nDisallow: /\n\nUser-agent: Googlebot\nAllow: /\n")
        self.assertTrue(r.blocks_everything("*"))
        self.assertTrue(r.allowed("Googlebot", "/"))

    def test_query_string_rules_apply_to_crawl_targets(self):
        r = robots.parse("User-agent: *\nDisallow: /*?sort=\n")
        self.assertTrue(r.allowed("seo-ranker", audit.robots_target("https://x.example/shop")))
        self.assertFalse(r.allowed("seo-ranker", audit.robots_target("https://x.example/shop?sort=price")))

    def test_crawl_delay_follows_the_applicable_group(self):
        self.assertEqual(robots.parse("User-agent: *\nCrawl-delay: 3\n").crawl_delay("seo-ranker"), 3.0)
        r = robots.parse("User-agent: *\nCrawl-delay: 3\n\nUser-agent: seo-ranker\nAllow: /\n")
        self.assertEqual(r.crawl_delay("seo-ranker"), 0.0)   # own group, no delay asked
        self.assertEqual(robots.parse("User-agent: *\nCrawl-delay: soon\n").crawl_delay("x"), 0.0)
        self.assertEqual(robots.parse("User-agent: *\nCrawl-delay: 99999\n").crawl_delay("x"), 120.0)

    def test_generated_file_round_trips(self):
        text = robots.generate("https://x.example/sitemap.xml", ["/admin"], block_training=True)
        r = robots.parse(text)
        self.assertFalse(r.allowed("GPTBot", "/"))            # training crawler blocked
        self.assertTrue(r.allowed("OAI-SearchBot", "/"))      # AI search kept
        self.assertFalse(r.allowed("OAI-SearchBot", "/admin"))
        self.assertEqual(r.sitemaps, ["https://x.example/sitemap.xml"])


class ParserTests(unittest.TestCase):
    HTML = """<html lang="en"><head><title> A  title </title><meta name="description" content="d">
    <link rel="canonical" href="/p"><script type="application/ld+json">{"@graph":[{"@type":"WebSite","@id":"#w","name":"n","url":"u",
    "publisher":{"@id":"#missing"}}]}</script></head><body><nav><a href="/nav">Nav</a></nav>
    <h1>Main</h1><p>Body text here.</p><noscript><img src="pixel.gif"></noscript><img src="a.jpg" alt="x">
    <h2>What is it?</h2><p>It is a thing.</p><a href="https://other.example/">out</a><script>var hidden=1</script></body></html>"""

    def test_extraction(self):
        p = parse(self.HTML, "https://site.example/p")
        self.assertEqual(p.title, "A title")
        self.assertEqual(p.canonical, "https://site.example/p")
        self.assertEqual(p.headings, [(1, "Main"), (2, "What is it?")])
        self.assertEqual(len(p.images), 1)                     # noscript pixel ignored
        self.assertNotIn("hidden", p.text)
        self.assertNotIn("Nav", p.main_text)
        self.assertIn("Nav", p.text)
        self.assertEqual([a["internal"] for a in p.anchors], [True, False])
        self.assertEqual(p.blocks[-1][0], "What is it?")

    def test_dangling_id_is_reported(self):
        p = parse(self.HTML, "https://site.example/p")
        self.assertEqual(schema.validate(p.nodes())["dangling_ids"], ["#missing"])


class SchemaTests(unittest.TestCase):
    def test_generated_business_node_is_valid(self):
        node = schema.organization_node(BIZ)
        v = schema.validate([node, schema.website_node(BIZ)])
        self.assertEqual(v["missing_required"], [])
        self.assertEqual(v["dangling_ids"], [])
        self.assertTrue(schema.is_local(node))

    def test_nothing_is_invented(self):
        node = schema.organization_node({"name": "X", "url": "https://x.example"})
        self.assertEqual(set(node), {"@type", "@id", "name", "url"})

    def test_missing_required_retired_and_self_serving(self):
        v = schema.validate([{"@type": "Product"}, {"@type": "HowTo", "name": "x"},
                             {"@type": "Dentist", "name": "D", "address": "1 St", "aggregateRating": {"@type": "AggregateRating", "ratingValue": 5}}])
        self.assertEqual(v["missing_required"][0]["properties"], ["name", "offers or review or aggregateRating"])
        self.assertEqual(v["retired"][0]["type"], "HowTo")
        self.assertEqual(v["self_serving_rating"], ["Dentist"])


class RegressionTests(unittest.TestCase):
    """False positives found by auditing real sites."""

    def test_catalogue_offer_needs_no_price(self):
        catalogue = {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "CRM build"}}
        self.assertEqual(schema.validate([catalogue])["missing_required"], [])
        self.assertEqual(schema.validate([{"@type": "Offer", "url": "u"}])["missing_required"][0]["properties"], ["price"])

    def test_service_area_business_needs_no_street_or_map(self):
        node = {"@type": "ProfessionalService", "name": "Dev", "telephone": "+91 99999 00000",
                "address": {"@type": "PostalAddress", "addressLocality": "Thrissur"}, "areaServed": [{"@type": "City", "name": "Kochi"}]}
        html = f'<html><body><p>Dev, Thrissur. 99999 00000</p><script type="application/ld+json">{json.dumps(node)}</script></body></html>'
        out = checks.local_checks(parse(html, "https://x.example/"))
        self.assertEqual(out["local_schema"][0], "warn")           # only opening hours missing
        self.assertIn("opening hours", out["local_schema"][1])
        self.assertNotIn("address", out["local_schema"][1].replace("service-area", ""))
        self.assertEqual(out["map_link"][0], "na")
        self.assertNotIn("geo_precision", out)


    def test_technical_vocabulary_alone_does_not_fail_readability(self):
        jargon = "Kubernetes orchestrates containerised infrastructure automatically. Observability instrumentation aggregates distributed telemetry continuously. "
        run_on = ("Kubernetes orchestrates containerised infrastructure automatically and observability instrumentation aggregates distributed telemetry "
                  "continuously while authentication middleware validates cryptographic credentials asynchronously across heterogeneous environments. ")
        for text, expected in ((jargon * 12, "warn"), (run_on * 6, "fail")):
            html = f'<html lang="en"><head><title>t</title></head><body><p>{text}</p></body></html>'
            res = Response(url="https://x.example/p", final_url="https://x.example/p", status=200, text=html, size=len(html), headers={})
            self.assertEqual(checks.page_checks(res, parse(html, res.final_url), is_home=False)["readability"][0], expected)


class CitabilityTests(unittest.TestCase):
    def test_direct_answer_beats_vague_passage(self):
        good = citability.score_passage("How much does a loaf cost?", "A country loaf is priced at 220 rupees and weighs about 750 grams. "
                                        "The bakery sells it from 7 am every day at 14 Harbour Lane, and it usually sells out by noon on weekends. " * 1)
        bad = citability.score_passage("", "This is something that might perhaps be interesting to some people, and it could arguably matter in today's world "
                                           "for reasons that we will explore later on in this article as we go along together.")
        self.assertGreater(good["score"], bad["score"] + 30)

    def test_short_blocks_are_ignored(self):
        self.assertEqual(citability.score_page([("h", "too short")])["passages"], 0)


class FileFormatTests(unittest.TestCase):
    def test_llms_round_trip(self):
        text = llmstxt.generate("Site", "A summary.", {"Pages": [{"title": "Home", "url": "https://x.example/", "desc": "The home page."}]}, facts=["Open daily"])
        self.assertTrue(llmstxt.validate(text)["valid"], llmstxt.validate(text))

    def test_llms_problems(self):
        v = llmstxt.validate("Intro sentence\n\n## Home\n\n[Home](/home): relative and not a list item\n")
        self.assertFalse(v["valid"])
        self.assertEqual(len(v["issues"]), 3)

    def test_sitemap_round_trip(self):
        xml = sitemap.generate(["https://x.example/", {"loc": "https://x.example/a?b=1&c=2", "lastmod": "2026-01-02"}], "2026-01-01")
        parsed = sitemap.parse(xml)
        self.assertEqual(parsed["kind"], "urlset")
        self.assertEqual(parsed["urls"][1], {"loc": "https://x.example/a?b=1&c=2", "lastmod": "2026-01-02"})
        self.assertEqual(sitemap.bad_lastmods([{"loc": "u", "lastmod": "01/02/2026"}]), ["u"])
        self.assertEqual(sitemap.parse("<html>")["kind"], "invalid")


class GeoGridTests(unittest.TestCase):
    def test_plan_is_centred_and_spaced(self):
        pts = geogrid.plan(10.0, 76.0, size=3, spacing_km=1.0)
        self.assertEqual(len(pts), 9)
        centre = next(p for p in pts if p["row"] == 1 and p["col"] == 1)
        self.assertEqual((centre["lat"], centre["lng"]), (10.0, 76.0))
        self.assertGreater(pts[0]["lat"], centre["lat"])       # row 0 is north
        self.assertAlmostEqual((pts[0]["lat"] - centre["lat"]) * 110.574, 1.0, places=2)

    def test_stats_render_compare(self):
        with tempfile.TemporaryDirectory() as d:
            pts = geogrid.plan(10.0, 76.0, size=2)
            for p, rank in zip(pts, ["1", "3", "", "12"]):
                p["rank"] = rank
            pts[2]["rank"] = "0"
            geogrid.write_csv(pts, f"{d}/a.csv")
            a = geogrid.read_csv(f"{d}/a.csv")
            s = geogrid.stats(a)
            self.assertEqual((s["solv"], s["found"], s["atrp"]), (50.0, 3, round((1 + 3 + 21 + 12) / 4, 2)))
            self.assertIn("20+", geogrid.render(a))
            for p in pts:
                p["rank"] = "2"
            geogrid.write_csv(pts, f"{d}/b.csv")
            c = geogrid.compare(a, geogrid.read_csv(f"{d}/b.csv"))
            self.assertEqual((c["improved"], c["declined"], c["solv_change"]), (3, 1, 50.0))

    def test_blank_rank_is_unmeasured(self):
        with tempfile.TemporaryDirectory() as d:
            geogrid.write_csv(geogrid.plan(10.0, 76.0, size=2), f"{d}/a.csv")
            self.assertEqual(geogrid.stats(geogrid.read_csv(f"{d}/a.csv"))["measured"], 0)

    def test_find_rank(self):
        places = [{"id": "a", "displayName": {"text": "Other"}}, {"id": "b", "displayName": {"text": "Harbour Lane Bakery Kochi"}}]
        self.assertEqual(geogrid.find_rank(places, business="harbour lane bakery"), 2)
        self.assertEqual(geogrid.find_rank(places, place_id="a"), 1)
        self.assertEqual(geogrid.find_rank(places, business="nobody"), geogrid.NOT_FOUND)


class LocalTests(unittest.TestCase):
    def test_nap_match_tolerates_formatting(self):
        html = "<p>HARBOUR LANE BAKERY, 14 Harbour Ln, Kochi 682 001. Call 098470 00000</p>"
        r = local.nap_check(BIZ, html)
        self.assertTrue(r["consistent"], r)

    def test_nap_mismatch(self):
        r = local.nap_check(BIZ, "<p>Harbour Lane Bakery, 99 Other Road, Kochi 682001. 91111 22222</p>")
        self.assertEqual(sorted(r["mismatches"]), ["phone", "street"])

    def test_citation_plan_uses_country(self):
        plan = local.citation_plan(BIZ)
        self.assertIn("Justdial", plan)
        self.assertNotIn("Better Business Bureau", plan)


class MiscTests(unittest.TestCase):
    def test_keyword_clusters(self):
        r = keywords.cluster(["sourdough bread kochi", "best sourdough bread in kochi", "buy cake online", "Sourdough Bread Kochi"])
        self.assertEqual(r["keywords"], 3)
        self.assertEqual(r["topics"][0]["size"], 2)
        self.assertEqual(r["topics"][0]["intent"], "local")   # "in kochi"
        self.assertEqual(keywords.intent("buy cake online"), "transactional")

    def test_log_analysis(self):
        lines = ['1.1.1.1 - - [20/Nov/2026:10:00:00 +0000] "GET /a?x=1 HTTP/1.1" 200 512 "-" "Mozilla/5.0 (compatible; GPTBot/1.2; +https://openai.com/gptbot)"',
                 '1.1.1.2 - - [20/Nov/2026:10:00:01 +0000] "GET /gone HTTP/1.1" 404 0 "-" "Mozilla/5.0 (compatible; Googlebot/2.1)"',
                 '1.1.1.3 - - [20/Nov/2026:10:00:02 +0000] "GET / HTTP/1.1" 200 9 "-" "Mozilla/5.0 Chrome/120"', "garbage"]
        with tempfile.TemporaryDirectory() as d:
            Path(d, "access.log").write_text("\n".join(lines), encoding="utf-8")
            r = logs.analyse(str(Path(d, "access.log")))
        self.assertEqual((r["lines"], r["parsed"], r["bot_hits"]), (4, 3, 2))
        self.assertEqual({b["bot"]: b["error_rate"] for b in r["bots"]}, {"GPTBot": 0.0, "Googlebot": 1.0})
        self.assertEqual(r["bots"][0]["top_paths"][0][0] if r["bots"][0]["bot"] == "GPTBot" else "/a", "/a")

    def test_registry_is_consistent(self):
        for cid, (cat, weight, scope, title, fix) in checks.REGISTRY.items():
            self.assertIn(cat, checks.CATEGORY_WEIGHTS, cid)
            self.assertIn(scope, ("site", "page", "cross"), cid)
            self.assertTrue(weight > 0 and title and fix, cid)

    def test_page_checks_flag_a_bare_page(self):
        html = "<html><head><title>x</title></head><body><p>hello</p></body></html>"
        res = Response(url="https://x.example/p", final_url="https://x.example/p", status=200, text=html, size=len(html), headers={})
        out = checks.page_checks(res, parse(html, res.final_url), is_home=False)
        for cid in ("canonical", "viewport", "lang", "meta_description", "h1", "jsonld_present", "open_graph"):
            self.assertEqual(out[cid][0], "fail", cid)
        self.assertEqual(out["status_ok"][0], "pass")


class NewFeatureTests(unittest.TestCase):
    def test_title_streamed_into_body_is_read(self):
        html = '<html><head><meta charset="utf-8"></head><body><svg><title>icon</title></svg><div hidden><title>Real title</title></div></body></html>'
        p = parse(html, "https://x.example/")
        self.assertEqual(p.title, "Real title")
        self.assertTrue(p.title_in_body)

    def test_superlative_claims(self):
        html = '<html><head><title>Best plumber in Pune | No. 1 service</title><meta name="description" content="Best practices for pipes."></head><body><h1>Plumbing</h1></body></html>'
        found = checks.claims(parse(html, "https://x.example/"))
        self.assertEqual(found, ["title: best, no. 1"])

    def test_required_one_of(self):
        v = schema.validate([{"@type": "Product", "name": "Loaf", "offers": {"@type": "Offer", "price": "220"}}])
        self.assertEqual(v["missing_required"], [])
        v = schema.validate([{"@type": "AggregateRating", "ratingValue": 4.5}])
        self.assertEqual(v["missing_required"][0]["properties"], ["ratingCount or reviewCount"])

    def test_render_parity(self):
        def s(words, all_words=None, **kw):
            return {"title": "t", "canonical": "c", "description": "d", "schema_types": [], "words": words, "all_words": all_words or words, **kw}
        self.assertEqual(render.parity(s(40), s(1000))[0], "fail")
        self.assertEqual(render.parity(s(800), s(1000))[0], "pass")
        self.assertEqual(render.parity(s(900), s(140))[0], "warn")          # visitors see far less than crawlers
        self.assertEqual(render.parity(s(10), s(20))[0], "na")

    def test_gsc_analysis(self):
        rows = [{"keys": ["sourdough kochi", "https://x/a"], "clicks": 2, "impressions": 400, "ctr": 0.005, "position": 3.0},
                {"keys": ["cake kochi", "https://x/b"], "clicks": 5, "impressions": 300, "ctr": 0.016, "position": 9.0},
                {"keys": ["cake kochi", "https://x/c"], "clicks": 4, "impressions": 250, "ctr": 0.016, "position": 11.0},
                {"keys": ["brand", "https://x/"], "clicks": 90, "impressions": 100, "ctr": 0.9, "position": 1.0}]
        a = gsc.analyse(rows)
        self.assertEqual(a["totals"], {"clicks": 101, "impressions": 1050})
        self.assertEqual([q["query"] for q in a["low_ctr"]], ["sourdough kochi"])
        self.assertEqual([q["query"] for q in a["striking_distance"]], ["cake kochi"])
        self.assertEqual(a["cannibalisation"][0]["query"], "cake kochi")
        self.assertIn("Cannibalisation (1)", gsc.markdown("sc-domain:x", a))

    def test_trend(self):
        with tempfile.TemporaryDirectory() as d:
            for i, score in enumerate((70, 82)):
                folder = Path(d, f"run{i}")
                folder.mkdir()
                (folder / "audit.json").write_text(json.dumps({
                    "tool": "seo-ranker", "audited_at": f"2026-1{i}-01T00:00:00+00:00", "url": "https://x/", "score": score,
                    "pages_audited": 3, "scoring_version": 1, "categories": {"technical": {"score": score}}, "findings": []}), encoding="utf-8")
            t = trend.collect(d)
        self.assertEqual([r["score"] for r in t["runs"]], [70, 82])
        self.assertIn("+12 points", trend.markdown(t))
        self.assertIn("<svg", trend.html(t))


class WideRunRegressionTests(unittest.TestCase):
    """False positives found by auditing 30 public sites."""

    def run_page(self, html, url="https://x.example/p", status=200, **kw):
        res = Response(url=url, final_url=url, status=status, text=html, size=len(html), headers={}, **kw)
        return checks.page_checks(res, parse(html, url), is_home=False)

    def test_lowercase_hreflang_is_valid(self):
        html = ('<html lang="en"><head><link rel="alternate" hreflang="en-gb" href="https://x.example/p">'
                '<link rel="alternate" hreflang="af-za" href="https://x.example/af/p">'
                '<link rel="alternate" hreflang="x-default" href="https://x.example/p"></head><body></body></html>')
        self.assertEqual(self.run_page(html)["hreflang"][0], "pass")

    def test_identical_duplicate_canonicals_are_not_a_failure(self):
        same = '<link rel="canonical" href="https://x.example/p"><link rel="canonical" href="https://x.example/p">'
        diff = '<link rel="canonical" href="https://x.example/p"><link rel="canonical" href="https://x.example/q">'
        self.assertEqual(self.run_page(f"<html><head>{same}</head></html>")["canonical"][0], "pass")
        self.assertEqual(self.run_page(f"<html><head>{diff}</head></html>")["canonical"][0], "fail")

    def test_rate_limited_page_is_unmeasured(self):
        out = self.run_page("<html></html>", status=429)
        self.assertEqual(out["status_ok"][0], "na")
        self.assertEqual(len(out), 1)

    def test_short_page_without_app_shell_is_not_a_rendering_problem(self):
        short = '<html><head><script src="/a.js"></script></head><body><p>Essays</p></body></html>'
        shell = '<html><head><script src="/a.js"></script></head><body><div id="root"></div></body></html>'
        self.assertEqual(self.run_page(short)["ssr_content"][0], "pass")
        self.assertEqual(self.run_page(shell)["ssr_content"][0], "fail")

    def test_headings_in_navigation_do_not_break_order(self):
        html = '<html><body><nav><h2>Contents</h2></nav><main><h1>Title</h1><h2>Part</h2></main></body></html>'
        self.assertEqual(self.run_page(html)["heading_order"][0], "pass")

    def test_one_stylesheet_is_not_render_blocking(self):
        html = '<html><head><link rel="stylesheet" href="/a.css"><link rel="stylesheet" href="/b.css"></head></html>'
        self.assertEqual(self.run_page(html)["render_blocking"][0], "pass")
        sync = '<html><head>' + '<script src="/s.js"></script>' * 3 + '</head></html>'
        self.assertEqual(self.run_page(sync)["render_blocking"][0], "fail")

    def test_ttfb_is_used_for_response_time(self):
        out = self.run_page("<html></html>", elapsed_ms=2500, ttfb_ms=300)
        self.assertEqual(out["response_time"][0], "pass")

    def test_faq_text_saying_your_business_is_not_a_placeholder(self):
        faq = {"@type": "Question", "name": "How do I accept payments for your business?",
               "acceptedAnswer": {"@type": "Answer", "text": "Set up your business account first."}}
        self.assertEqual(schema.validate([faq])["placeholders"], [])
        self.assertTrue(schema.validate([{"@type": "Organization", "name": "Your Business Name", "url": "u"}])["placeholders"])

    def test_gzip_and_feed_sitemaps(self):
        import gzip as gz
        xml = sitemap.generate(["https://x.example/a"], "2026-01-01")
        self.assertEqual(sitemap.parse(gz.compress(xml.encode()))["urls"][0]["loc"], "https://x.example/a")
        rss = '<rss version="2.0"><channel><item><link>https://x.example/post</link></item></channel></rss>'
        self.assertEqual(sitemap.parse(rss)["kind"], "feed")
        self.assertEqual(sitemap.parse(rss)["urls"][0]["loc"], "https://x.example/post")

    def test_headlines_on_articles_are_not_business_claims(self):
        html = ('<html><head><title>The best films of 2026</title><script type="application/ld+json">'
                '{"@type": "NewsArticle", "headline": "x"}</script></head><body><h1>The best films</h1></body></html>')
        self.assertNotIn("claims", self.run_page(html, url="https://x.example/culture/best-films"))
        self.assertEqual(checks.claims(parse("<title>The best way to bake bread</title>", "https://x.example/")), [])

    def test_page_canonicalised_elsewhere_is_not_a_duplicate(self):
        body = "<p>" + "Same words on both pages about the same product. " * 40 + "</p>"
        a = f'<html><head><title>Home</title><link rel="canonical" href="https://x.example/"></head><body>{body}</body></html>'
        b = f'<html><head><title>Home</title><link rel="canonical" href="https://x.example/"></head><body>{body}</body></html>'
        pages = {u: (Response(url=u, final_url=u, status=200, text=h, size=len(h), headers={}), parse(h, u))
                 for u, h in (("https://x.example/", a), ("https://x.example/homepage", b))}
        cross = audit.cross_checks(pages, {}, {"link_checks": 0, "timeout": 5, "delay": 0, "allow_private": True, "start": "https://x.example/"}, False)
        self.assertNotEqual(cross["unique_titles"][0], "fail")
        self.assertNotEqual(cross["duplicate_content"][0], "fail")


class FetchTests(unittest.TestCase):
    def test_compressed_body_is_capped_after_decompression(self):
        import gzip
        from seoranker.fetch import fetch
        bomb = gzip.compress(b"\0" * (20 * 1024 * 1024))   # ~20 KB on the wire, 20 MB inflated

        class Bomb(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Content-Length", str(len(bomb)))
                self.end_headers()
                self.wfile.write(bomb)

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Bomb)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            res = fetch(f"http://127.0.0.1:{server.server_address[1]}/", allow_private=True, max_bytes=1024 * 1024)
        finally:
            server.shutdown()
            server.server_close()
        self.assertTrue(res.truncated)
        self.assertLessEqual(len(res.body), 1024 * 1024)


class EndToEndTests(unittest.TestCase):
    """Generate the example site, serve it on localhost, audit it."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        handler = functools.partial(Quiet, directory=str(cls.dir))
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        spec = json.loads(json.dumps(SPEC).replace("https://harbourlane.example", cls.base))
        cls.written = pagegen.build(spec, str(cls.dir))
        links = "".join(f'<a href="/{p["slug"]}/">{p["anchor"]}</a> ' for p in spec["pages"])
        first = (cls.dir / spec["pages"][0]["slug"] / "index.html").read_text(encoding="utf-8")
        home = first.replace(f'{cls.base}/{spec["pages"][0]["slug"]}/', f"{cls.base}/").replace("<main>", f"<main><p>{links}</p>")
        home = home.replace(spec["pages"][0]["title"], "Harbour Lane Bakery | Bread and Cakes in Kochi")
        home = home.replace(html.escape(spec["pages"][0]["description"]), html.escape(BIZ["description"]))
        (cls.dir / "index.html").write_text(home, encoding="utf-8")
        cls.result = audit.run(cls.base, max_pages=5, delay=0, allow_private=True)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def status(self, cid):
        return next(f["status"] for f in self.result["findings"] if f["id"] == cid)

    def test_generator_output(self):
        self.assertEqual(len(self.written), 5)
        self.assertEqual(pagegen.check_spec(SPEC), [])

    def test_generated_pages_pass_the_checks_they_control(self):
        self.assertEqual(self.result["pages_audited"], 3)
        for cid in ("canonical", "title", "meta_description", "h1", "heading_order", "jsonld_present", "schema_required", "schema_ids",
                    "open_graph", "robots_txt", "sitemap", "llms_txt", "ai_search_bots", "soft_404", "local_schema", "nap_visible",
                    "tel_link", "map_link", "broken_links", "unique_titles", "unique_descriptions", "answer_structure", "citability", "word_count"):
            self.assertEqual(self.status(cid), "pass", f"{cid}: {next(f['evidence'] for f in self.result['findings'] if f['id'] == cid)}")

    def test_unmeasured_checks_do_not_count(self):
        self.assertIn("core_web_vitals", self.result["unmeasured"])
        perf = self.result["categories"]["performance"]
        self.assertLess(perf["weight"], perf["nominal_weight"])
        self.assertGreaterEqual(self.result["score"], 80)

    def test_plain_http_is_reported(self):
        self.assertEqual(self.status("https"), "fail")

    def test_thin_spec_is_refused(self):
        thin = {"business": BIZ, "pages": [{"slug": "a", "title": "Short", "description": "x", "h1": "A", "lead": "few words"}]}
        self.assertGreaterEqual(len(pagegen.check_spec(thin)), 3)
        with self.assertRaises(SystemExit):
            pagegen.build(thin, str(self.dir / "thin"))

    def test_fix_writes_files_for_findings(self):
        worse = json.loads(json.dumps(self.result))
        for f in worse["findings"]:
            if f["id"] in ("soft_404", "security_headers", "llms_txt"):
                f["status"] = "fail"
        worse["pages"][0]["fails"] = ["canonical", "open_graph"]
        worse["pages"][0]["description"] = ""
        with tempfile.TemporaryDirectory() as d:
            written = fix.build(worse, d, stack="firebase")
            self.assertIn("404.html", written)
            self.assertIn("llms.txt", written)
            self.assertIn("hosting/firebase.json.snippet", written)
            head = Path(d, "head-tags.html").read_text(encoding="utf-8")
            self.assertIn('rel="canonical"', head)
            self.assertIn("TODO", head)                      # missing description is not invented
            self.assertIn("Strict-Transport-Security", Path(d, "hosting/firebase.json.snippet").read_text(encoding="utf-8"))
            self.assertTrue(llmstxt.validate(Path(d, "llms.txt").read_text(encoding="utf-8"))["links"] >= 3)

    def test_drift_detects_regression(self):
        worse = json.loads(json.dumps(self.result))
        for f in worse["findings"]:
            if f["id"] == "canonical":
                f.update(status="fail", earned=0.0)
        worse["score"] -= 4
        d = drift.compare(self.result, worse)
        self.assertEqual([r["id"] for r in d["regressions"]], ["canonical"])
        self.assertEqual(d["score_change"], -4)
        self.assertIn("Regressions (1)", drift.markdown(d))


if __name__ == "__main__":
    unittest.main()
