#!/usr/bin/env python3
"""
Build the Gym Boo landing page.

Reads src/page.html (the editable source — copy and layout live there) and inlines
the subset IBM Plex faces and the logo lockups as data URIs, producing:

  index.html           a single self-contained file — no external requests, host anywhere
  .build/artifact.html the same page without the <html>/<head>/<body> wrapper
  robots.txt           crawler policy + sitemap pointer
  sitemap.xml          the one URL
  llms.txt             plain-text summary for AI assistants

og-image.png is NOT inlined and must ship alongside index.html: crawlers fetch
og:image over HTTP, so a data URI would leave every share preview blank. Run
make_og.py to regenerate it.

Regenerate the font/logo payloads with prepare_assets.py if the logo ever changes.
"""
import base64
import datetime
import html
import json
import pathlib
import re
import urllib.parse

ROOT = pathlib.Path(__file__).parent
BUILD = ROOT / ".build"

# Every canonical, hreflang, og:url and schema @id derives from this one string.
# Changing hosts is a one-line edit here followed by `python3 build.py`.
SITE_URL = "https://gymboo.toolszila.com"

TITLE = "Gym Management Software India — ₹3,999 Lifetime | Gym Boo"

# Sales WhatsApp. Lives here and nowhere else — the page refers to it only through
# the __WA_*__ placeholders below, so changing the number is a one-line edit.
WHATSAPP = "919430199176"
WHATSAPP_DISPLAY = "+91 94301 99176"

# Each CTA opens the chat with its own opening line, so an incoming message says
# which part of the page it came from without anyone having to ask.
WA_MESSAGES = {
    "__WA_DEMO__":    "Hi Gym Boo — I'd like to book a free demo for my gym.",
    "__WA_PRICING__": "Hi Gym Boo — I've read the ₹3,999 lifetime pricing and I'd like a demo.",
    "__WA_COMPARE__": "Hi Gym Boo — I'm comparing you against my current gym software. Can we talk?",
    "__WA_CTA__":     "Hi Gym Boo — I want to stop paying monthly for gym software. Can I book a demo?",
    "__WA_FLOAT__":   "Hi Gym Boo — I have a question about your gym software.",
}


def wa_links():
    """wa.me deep links, one per CTA, with the opening line pre-filled."""
    return {
        key: "https://wa.me/%s?text=%s" % (WHATSAPP, urllib.parse.quote(msg))
        for key, msg in WA_MESSAGES.items()
    }

FACES = [
    # (payload key, family,       weight, style)
    ("cond-bold", "Plex Cond", 700, "normal"),
    ("sans-reg",  "Plex Sans", 400, "normal"),
    ("sans-semi", "Plex Sans", 600, "normal"),
    ("mono-med",  "Plex Mono", 500, "normal"),
    ("deva-reg",  "Plex Deva", 400, "normal"),
    ("deva-semi", "Plex Deva", 600, "normal"),
]


def font_faces(payload):
    out = []
    for key, family, weight, style in FACES:
        out.append(
            '@font-face{font-family:"%s";font-style:%s;font-weight:%d;font-display:swap;'
            'src:url(data:font/woff2;base64,%s) format("woff2");}'
            % (family, style, weight, payload[key])
        )
    return "\n".join(out)


def plain(fragment):
    """Visible text of an HTML fragment — tags out, entities resolved."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def faq_entries(page):
    """Lift the Q&A straight out of the rendered FAQ cards.

    Deriving the schema from the markup rather than keeping a parallel copy is
    the point: FAQPage structured data that disagrees with the visible page is a
    manual-action risk, and a hand-maintained second copy always drifts.
    """
    pairs = re.findall(
        r'<article class="faq[^"]*">\s*<h3>(.*?)</h3>\s*<p>(.*?)</p>', page, re.S
    )
    return [
        {
            "@type": "Question",
            "name": plain(q),
            "acceptedAnswer": {"@type": "Answer", "text": plain(a)},
        }
        for q, a in pairs
    ]


def schema(page):
    """JSON-LD graph.

    Deliberately carries no aggregateRating / Review: the testimonials on the page
    are placeholders, and rating markup that isn't backed by genuine collected
    reviews is structured-data spam. Add it once the reviews are real.
    """
    org = SITE_URL + "/#organization"
    site = SITE_URL + "/#website"
    page_id = SITE_URL + "/#webpage"
    app = SITE_URL + "/#software"

    graph = [
        {
            "@type": "Organization",
            "@id": org,
            "name": "Gym Boo",
            "url": SITE_URL + "/",
            "slogan": "Manage. Train. Grow.",
            "description": "Gym management software sold as a one-time lifetime licence "
                           "rather than a subscription.",
            "logo": {
                "@type": "ImageObject",
                "url": SITE_URL + "/og-image.png",
                "width": 1200,
                "height": 630,
            },
            "areaServed": {"@type": "Country", "name": "India"},
            "telephone": "+" + WHATSAPP,
            "contactPoint": {
                "@type": "ContactPoint",
                "contactType": "sales",
                "telephone": "+" + WHATSAPP,
                "availableLanguage": ["en-IN", "hi-IN"],
                "areaServed": "IN",
                "hoursAvailable": {
                    "@type": "OpeningHoursSpecification",
                    "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday",
                                  "Friday", "Saturday", "Sunday"],
                    "opens": "00:00",
                    "closes": "23:59",
                },
            },
        },
        {
            "@type": "WebSite",
            "@id": site,
            "url": SITE_URL + "/",
            "name": "Gym Boo",
            "publisher": {"@id": org},
            "inLanguage": "en-IN",
        },
        {
            "@type": "WebPage",
            "@id": page_id,
            "url": SITE_URL + "/",
            "name": TITLE,
            "isPartOf": {"@id": site},
            "about": {"@id": app},
            "inLanguage": "en-IN",
        },
        {
            "@type": "SoftwareApplication",
            "@id": app,
            "name": "Gym Boo",
            "applicationCategory": "BusinessApplication",
            "applicationSubCategory": "Gym Management Software",
            "operatingSystem": "Windows, Web, Android, iOS",
            "url": SITE_URL + "/",
            "description": "Gym management software for Indian gyms. QR attendance, "
                           "unlimited members, fee and expense management, trainer "
                           "management and automatic WhatsApp reminders, across a desktop "
                           "app, web interface, owner app and member app.",
            "inLanguage": ["en-IN", "hi-IN"],
            "provider": {"@id": org},
            "featureList": [
                "QR code attendance for unlimited members",
                "Fee management, receipts and dues tracking",
                "Expense tracking",
                "Trainer and batch management",
                "Automatic WhatsApp reminders",
                "Member records and profiles",
                "Analytics: footfall, collections, dues, retention",
                "Desktop app, web interface, owner app and member app",
                "Video tutorials in Hindi and English",
                "24x7 customer support",
            ],
            "offers": {
                "@type": "Offer",
                "@id": SITE_URL + "/#offer",
                "price": "3999",
                "priceCurrency": "INR",
                "availability": "https://schema.org/InStock",
                "url": SITE_URL + "/#pricing",
                "description": "One-time lifetime licence for unlimited members. "
                               "₹1,000 per year from year 2 covers server hosting at cost. "
                               "No setup fee, no per-member fee, no per-branch fee.",
                "eligibleRegion": {"@type": "Country", "name": "India"},
            },
        },
    ]

    entries = faq_entries(page)
    if entries:
        graph.append({
            "@type": "FAQPage",
            "@id": SITE_URL + "/#faq",
            "isPartOf": {"@id": page_id},
            "inLanguage": "en-IN",
            "mainEntity": entries,
        })

    return json.dumps(
        {"@context": "https://schema.org", "@graph": graph},
        ensure_ascii=False, separators=(",", ":"),
    )


def crawler_files(faq_count):
    (ROOT / "robots.txt").write_text(
        "User-agent: *\n"
        "Allow: /\n\n"
        "# The page is the product brochure — everything on it is meant to be read,\n"
        "# quoted and cited, by search engines and AI assistants alike.\n"
        "Sitemap: %s/sitemap.xml\n" % SITE_URL
    )

    today = datetime.date.today().isoformat()
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        "  <url>\n"
        "    <loc>%s/</loc>\n"
        '    <xhtml:link rel="alternate" hreflang="en-in" href="%s/"/>\n'
        '    <xhtml:link rel="alternate" hreflang="x-default" href="%s/"/>\n'
        "    <lastmod>%s</lastmod>\n"
        "    <changefreq>monthly</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n" % (SITE_URL, SITE_URL, SITE_URL, today)
    )

    (ROOT / "llms.txt").write_text(
        "# Gym Boo\n\n"
        "> Gym management software for Indian gyms, sold as a one-time lifetime licence "
        "instead of a monthly subscription.\n\n"
        "## Pricing\n\n"
        "- ₹3,999 one time — lifetime licence, unlimited members, every feature.\n"
        "- ₹1,000 per year from year 2 — server hosting, passed on at cost.\n"
        "- Five-year total: ₹7,999 (about ₹133/month).\n"
        "- No setup fee, no per-member fee, no per-branch fee, no add-on modules.\n\n"
        "## Features\n\n"
        "- QR code attendance — unlimited members and scans, no extra hardware.\n"
        "- Fee management: plans, due dates, part payments, receipts.\n"
        "- Expense tracking, trainer and batch management, member records.\n"
        "- Automatic WhatsApp reminders for dues, expiries and birthdays.\n"
        "- Analytics: footfall, collections, dues, retention, peak hours.\n"
        "- Four clients on one licence: desktop app, web, owner app, member app.\n"
        "- Video tutorials for every section in Hindi and English; 24x7 support.\n\n"
        "## Position\n\n"
        "Competitors (GymBook, Gym Owl, advice.fit) sell recurring subscriptions. "
        "Gym Boo exists to break that pricing model: pay once, own the licence.\n\n"
        "## Links\n\n"
        "- [Pricing](%s/#pricing)\n"
        "- [Comparison](%s/#compare)\n"
        "- [FAQ](%s/#faq) — %d questions answered\n"
        "- [Book a demo](%s/#demo)\n" % (SITE_URL, SITE_URL, SITE_URL, faq_count, SITE_URL)
    )


def main():
    fonts = json.loads((BUILD / "fonts.json").read_text())
    logos = json.loads((BUILD / "logos.json").read_text())
    page = (ROOT / "src" / "page.html").read_text()

    def uri(name):
        return "data:image/png;base64," + logos[name]

    entries = faq_entries(page)
    page = page.replace("__SCHEMA__", schema(page))
    page = page.replace("__SITE_URL__", SITE_URL)
    for key, href in wa_links().items():
        page = page.replace(key, href)
    page = page.replace("__WA_DISPLAY__", WHATSAPP_DISPLAY)
    page = page.replace("__FONT_FACES__", font_faces(fonts))
    page = page.replace("__LOGO_LOCKUP_LIGHT__", uri("logo-lockup-light"))
    page = page.replace("__LOGO_LOCKUP__", uri("logo-lockup"))

    # artifact build: page as-is (the host supplies the document wrapper)
    BUILD.mkdir(exist_ok=True)
    (BUILD / "artifact.html").write_text(page)

    # standalone build: wrap in a real document
    favicon = base64.b64encode((ROOT / "assets" / "favicon.png").read_bytes()).decode()
    head, body = re.split(r"(?<=</style>)", page, maxsplit=1)
    doc = (
        '<!doctype html>\n<html lang="en-IN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<link rel="icon" type="image/png" href="data:image/png;base64,%s">\n'
        "%s\n</head>\n<body>%s</body>\n</html>\n" % (favicon, head.strip(), body)
    )
    (ROOT / "index.html").write_text(doc)

    crawler_files(len(entries))

    kb = len(doc.encode()) / 1024
    print("index.html           %7.1f KB  (self-contained)" % kb)
    print(".build/artifact.html %7.1f KB" % (len(page.encode()) / 1024))
    print("robots.txt / sitemap.xml / llms.txt   ->  %s" % SITE_URL)
    print("FAQ entries in schema: %d" % len(entries))
    print("\nDeploy index.html AND assets/og-image.png (as /og-image.png).")


if __name__ == "__main__":
    main()
