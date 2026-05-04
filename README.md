# Tech Stack Detector

A high-precision **Web Intelligence** engine that detects any technology across a list of URLs. It uses a 4-phase waterfall method (DNS → HTTP Headers → JSON API → Playwright browser) to minimize false positives and classifies every site as active, dead, or running a different stack — turning raw URL lists into qualified leads.

Detection rules are **fully config-driven**: adding a new technology requires only a YAML file, no code changes.

---

## Project Structure

```
tech-stack-detector/
├── engine/                        # Generic async waterfall engine
│   ├── core.py                    # Main runner — orchestrates phases, writes CSV
│   └── phases/
│       ├── dns.py                 # Phase 1: CNAME lookup
│       ├── headers.py             # Phase 2: HTTP response headers
│       ├── json_probe.py          # Phase 3: JSON endpoint probe
│       └── browser.py             # Phase 4: Playwright JS/HTML inspection
├── configs/                       # One YAML file per technology
│   ├── shopify.yaml
│   ├── woocommerce.yaml
│   ├── wordpress.yaml
│   ├── hubspot.yaml
│   └── cloudflare.yaml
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
pip install playwright aiohttp dnspython pyyaml

# Install headless browser binaries
playwright install
```

---

## Usage

```bash
# Detect Shopify across a URL list
python run.py --config configs/shopify.yaml --input data/sites.txt

# Detect WooCommerce, custom output path
python run.py --config configs/woocommerce.yaml --input data/sites.txt --output data/output/woo.csv

# Tune concurrency and timeout
python run.py --config configs/shopify.yaml --input data/sites.txt --concurrent 30 --timeout 25
```

**Input file** (`data/sites.txt`): one URL or domain per line. The engine auto-prepends `https://` to bare domains.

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
# configs/magento.yaml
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
python run.py --config configs/magento.yaml --input data/sites.txt
```

That's it.

---

## Built-in configs

| Config | Detects | Phases used |
|--------|---------|-------------|
| `shopify.yaml` | Shopify storefronts | DNS, Headers, JSON, Browser |
| `woocommerce.yaml` | WooCommerce stores | Headers, JSON, Browser |
| `wordpress.yaml` | WordPress sites | Headers, JSON, Browser |
| `hubspot.yaml` | HubSpot CMS / tracking | Headers, Browser |
| `cloudflare.yaml` | Cloudflare CDN | Headers only |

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

## Legal & Ethics

- **Server load**: Concurrency limits and timeouts prevent the tool from being mistaken for a DoS attack.
- **Privacy**: Only public technical metadata is analyzed. No personal data is extracted. **GDPR compliant**.

---

*Built to transform raw site lists into qualified leads for sales and research teams.*
