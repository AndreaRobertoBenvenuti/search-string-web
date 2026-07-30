# Tech Stack Detector

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Playwright](https://img.shields.io/badge/Playwright-async-orange?logo=playwright&logoColor=white)
![Technologies](https://img.shields.io/badge/Technologies-45%2B-purple)
![Async](https://img.shields.io/badge/Concurrency-async%2Fawait-teal)
![Anti-DDoS](https://img.shields.io/badge/Anti--DDoS-built--in-red)

A high-precision **Web Intelligence** engine that detects any technology across a list of URLs. It uses a 4-phase waterfall method (DNS → HTTP Headers → JSON API → Playwright browser) to minimize false positives and classifies every site as active, dead, or running a different stack — turning raw URL lists into qualified leads.

Detection rules are **fully config-driven**: adding a new technology requires only a YAML file, no code changes.

---

## Project Structure

```
tech-stack-detector/
├── engine/                        # Generic async waterfall engine
│   ├── core.py                    # Main runner — orchestrates phases, writes CSV
│   ├── rate_limiter.py            # Per-domain rate limiting
│   └── phases/
│       ├── dns.py                 # Phase 1: CNAME lookup
│       ├── headers.py             # Phase 2: HTTP response headers (with retry/backoff)
│       ├── json_probe.py          # Phase 3: JSON endpoint probe (with retry/backoff)
│       └── browser.py             # Phase 4: Playwright JS/HTML inspection (stealth mode)
├── configs/                       # Detection rules, one YAML per technology
│   ├── ecommerce/                 # Shopify, WooCommerce, Magento, PrestaShop, BigCommerce, OpenCart, Squarespace
│   ├── cms/                       # WordPress, Drupal, Joomla, Webflow, Ghost, Wix, Squarespace
│   ├── crm_marketing/             # HubSpot, Salesforce, Marketo, Klaviyo, Mailchimp, ActiveCampaign, Brevo
│   ├── analytics/                 # GA4, GTM, Mixpanel, Hotjar, Segment, Amplitude, Heap
│   ├── support/                   # Zendesk, Intercom, Freshdesk, Drift, Crisp, Tidio
│   ├── infrastructure/            # Cloudflare, Vercel, Netlify, Fastly, AWS CloudFront, AWS S3
│   ├── payments/                  # Stripe, PayPal, Klarna, Adyen, Scalapay
│   └── advertising/               # Meta Pixel, Google Ads, LinkedIn Insight, TikTok, Microsoft Ads
├── detectors/
│   └── shopify/                   # Original standalone Shopify detector (kept for reference)
│       ├── shopify_detector.py
│       └── data/
├── data/
│   └── output/                    # Generated reports land here
├── .old/                          # Deprecated engine versions
├── run.py                         # CLI entrypoint
├── LICENSE
└── README.md
```

---

## Requirements

Python 3.10+:

```bash
pip install -r requirements.txt

# Install headless browser binaries
playwright install
```

---

## Usage

```bash
# Detect Shopify across a URL list
python run.py --config configs/ecommerce/shopify.yaml --input detectors/shopify/data/siti.txt

# Detect WooCommerce, custom output path
python run.py --config configs/ecommerce/woocommerce.yaml --input detectors/shopify/data/siti.txt --output data/output/woo.csv

# Detect HubSpot or Intercom
python run.py --config configs/crm_marketing/hubspot.yaml --input detectors/shopify/data/siti.txt
python run.py --config configs/support/intercom.yaml --input detectors/shopify/data/siti.txt

# Polite mode — safe for scanning unknown/public sites
python run.py --config configs/ecommerce/shopify.yaml --input detectors/shopify/data/siti.txt \
    --concurrent 10 --delay-min 1 --delay-max 3 --domain-gap 2 --respect-robots

# Fast mode — trusted lists, no repeated domains
python run.py --config configs/ecommerce/shopify.yaml --input detectors/shopify/data/siti.txt \
    --concurrent 30 --timeout 25
```

**Input file**: one URL or domain per line. The engine auto-prepends `https://` to bare domains. The bundled list lives at `detectors/shopify/data/siti.txt` (100 domains) — add new targets by appending a line. Any path works; `--input` is not tied to the config you pass.

**Output**: a semicolon-delimited CSV (UTF-8 with BOM for direct Excel compatibility) saved to `data/output/<tech>.csv` by default.

---

## 4-Phase Detection (Waterfall)

Each site is tested in order of speed and cost. Detection stops at the first positive result.

| # | Phase | How it works |
|---|-------|-------------|
| 1 | **DNS** | Checks CNAME records for configured targets (e.g. `myshopify.com`). Fastest, zero cost. |
| 2 | **HTTP Headers** | Inspects response headers for configured patterns without downloading the full page. |
| 3 | **JSON API Probe** | Hits a configured endpoint (e.g. `/products.json`) and checks for an expected key. Catches headless storefronts. |
| 4 | **Browser (Playwright)** | Loads the page in a headless browser, checks a JS global and/or HTML patterns. Catches heavily customized implementations. |

---

## Output columns

| Column | Values |
|--------|--------|
| `URL` | The analyzed site |
| `USES <TECH>` | `YES` or `NO` |
| `DETECTION METHOD` | Which phase succeeded (`DNS`, `HTTP Headers`, `JSON API`, `JavaScript/Browser`) |
| `SITE STATUS` | `Active`, `Active (Other Technology)`, `Dead Domain (NXDOMAIN)`, `Connection Error (Site Down)`, `Timeout (Site Too Slow)` |

> **Business value:** Sites marked `NO` with status `Active (Other Technology)` are migration opportunities. Dead sites are filtered automatically so your team doesn't waste time on them.

---

## Adding a new technology

Create a YAML file in `configs/`. All fields are optional — only include the phases that apply.

```yaml
# configs/ecommerce/magento.yaml
name: Magento

rules:
  headers:
    contains:
      - x-magento-
      - mage-

  browser:
    js_global: window.Magento
    html_contains:
      - /static/frontend/
      - mage/translate
```

Then run:

```bash
python run.py --config configs/ecommerce/magento.yaml --input detectors/shopify/data/siti.txt
```

That's it.

---

## Built-in configs (35 technologies)

### `ecommerce/`
| Config | Detects | Phases |
|--------|---------|--------|
| `shopify.yaml` | Shopify | DNS, Headers, JSON, Browser |
| `woocommerce.yaml` | WooCommerce | Headers, JSON, Browser |
| `magento.yaml` | Magento | Headers, Browser |
| `prestashop.yaml` | PrestaShop | Headers, Browser |
| `bigcommerce.yaml` | BigCommerce | DNS, Headers, Browser |
| `opencart.yaml` | OpenCart | Browser |
| `squarespace_commerce.yaml` | Squarespace Commerce | Browser |

### `cms/`
| Config | Detects | Phases |
|--------|---------|--------|
| `wordpress.yaml` | WordPress | Headers, JSON, Browser |
| `drupal.yaml` | Drupal | Headers, Browser |
| `joomla.yaml` | Joomla | Headers, Browser |
| `webflow.yaml` | Webflow | Headers, Browser |
| `ghost.yaml` | Ghost | Headers, Browser |
| `squarespace.yaml` | Squarespace | Browser |
| `wix.yaml` | Wix | DNS, Headers, Browser |

### `crm_marketing/`
| Config | Detects | Phases |
|--------|---------|--------|
| `hubspot.yaml` | HubSpot | Headers, Browser |
| `salesforce.yaml` | Salesforce / Pardot | Headers, Browser |
| `marketo.yaml` | Marketo | Browser |
| `klaviyo.yaml` | Klaviyo | Browser |
| `mailchimp.yaml` | Mailchimp | Browser |
| `activecampaign.yaml` | ActiveCampaign | Browser |
| `brevo.yaml` | Brevo (ex Sendinblue) | Browser |

### `analytics/`
| Config | Detects | Phases |
|--------|---------|--------|
| `google_analytics.yaml` | Google Analytics GA4 | Browser |
| `google_tag_manager.yaml` | Google Tag Manager | Browser |
| `mixpanel.yaml` | Mixpanel | Browser |
| `hotjar.yaml` | Hotjar | Browser |
| `segment.yaml` | Segment | Browser |
| `amplitude.yaml` | Amplitude | Browser |
| `heap.yaml` | Heap | Browser |

### `support/`
| Config | Detects | Phases |
|--------|---------|--------|
| `zendesk.yaml` | Zendesk | Browser |
| `intercom.yaml` | Intercom | Browser |
| `freshdesk.yaml` | Freshdesk / Freshchat | Browser |
| `drift.yaml` | Drift | Browser |
| `crisp.yaml` | Crisp | Browser |
| `tidio.yaml` | Tidio | Browser |

### `infrastructure/`
| Config | Detects | Phases |
|--------|---------|--------|
| `cloudflare.yaml` | Cloudflare | Headers |
| `vercel.yaml` | Vercel | Headers |
| `netlify.yaml` | Netlify | Headers |
| `fastly.yaml` | Fastly | Headers |
| `aws_cloudfront.yaml` | AWS CloudFront | Headers |
| `aws_s3.yaml` | AWS S3 | Headers |

### `payments/`
| Config | Detects | Phases |
|--------|---------|--------|
| `stripe.yaml` | Stripe | Browser |
| `paypal.yaml` | PayPal | Browser |
| `klarna.yaml` | Klarna | Browser |
| `adyen.yaml` | Adyen | Browser |
| `scalapay.yaml` | Scalapay | Browser |

### `advertising/`
| Config | Detects | Phases |
|--------|---------|--------|
| `meta_pixel.yaml` | Meta Pixel (Facebook) | Browser |
| `google_ads.yaml` | Google Ads | Browser |
| `linkedin_insight.yaml` | LinkedIn Insight Tag | Browser |
| `tiktok_pixel.yaml` | TikTok Pixel | Browser |
| `microsoft_ads.yaml` | Microsoft Ads (Bing) | Browser |

---

## Configuration reference

```yaml
name: My Technology        # Human-readable label used in output and summary

rules:
  dns:
    cname_contains:        # List of strings to match against CNAME targets
      - example.com

  headers:
    contains:              # List of strings matched against header name+value
      - x-powered-by-mytech

  json_probe:
    endpoint: /api/check   # Path appended to the site URL
    key_exists: data       # Top-level JSON key that must be present

  browser:
    js_global: window.MyLib          # JS expression evaluated in browser context
    html_contains:                   # List of strings searched in page HTML
      - mytech-script.js
```

---

## Politeness & Anti-DDoS Perception

The engine includes several mechanisms to avoid being perceived as aggressive traffic:

| Mechanism | Flag | Default | What it does |
|-----------|------|---------|-------------|
| **Realistic headers** | built-in | always on | Sends full browser header set (Accept, Sec-Fetch-*, etc.) instead of a bare User-Agent |
| **UA rotation** | built-in | always on | Picks a random User-Agent (Chrome Win/Mac, Firefox, Safari) per request |
| **Playwright stealth** | built-in | on if `playwright-stealth` installed | Patches `navigator.webdriver`, canvas fingerprint, and other headless signals |
| **Jitter delay** | `--delay-min` / `--delay-max` | 0s | Random sleep before each request — breaks the perfectly regular timing pattern |
| **Per-domain gap** | `--domain-gap` | 0s | Minimum seconds between requests to the same domain — prevents hammering shared CDNs |
| **Retry on 429/503** | built-in | always on | Honors `Retry-After` header and retries up to 3× with exponential backoff |
| **robots.txt** | `--respect-robots` | off | Skips URLs disallowed by robots.txt |

**Recommended presets:**

```bash
# Polite — unknown lists, public internet
--concurrent 10 --delay-min 1 --delay-max 3 --domain-gap 2 --respect-robots

# Balanced — internal/trusted lists
--concurrent 20 --delay-min 0.5 --delay-max 1.5 --domain-gap 1

# Fast — controlled environment, no repeated domains
--concurrent 30
```

---

## Legal & Ethics

- **Server load**: Built-in concurrency limits, jitter, and per-domain throttling prevent the tool from being mistaken for a DoS attack.
- **Privacy**: Only public technical metadata is analyzed. No personal data is extracted. **GDPR compliant**.

---

*Built to transform raw site lists into qualified leads for sales and research teams.*
