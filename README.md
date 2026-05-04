# Search-String-Web: Shopify Detector & Lead Qualifier

A **Web Intelligence** tool that detects Shopify usage at scale with high precision. It uses a 4-level waterfall detection method to minimize false positives and classifies every site as active, dead, or running a competing technology — turning raw URL lists into qualified leads.

---

## Project Structure

```
search-string-web/
├── src/
│   └── shopify_detector.py    # Main async parallel engine (production-ready)
├── data/
│   ├── siti.txt               # Input file — one URL per line
│   ├── sample_output.csv      # Example output
│   └── output/                # Generated reports are saved here
├── .old/                      # Deprecated engine versions (kept for reference)
│   ├── v1_cerca_stringa.py    # V1: Basic synchronous text search
│   ├── v2_cerca_stringa_pro.py      # V2: 4-phase fingerprinting
│   ├── v3_cerca_stringa_proDEBUG.py # V3: V2 with verbose debug logging
│   └── v4_cerca_shopify.py    # V4: Async engine, simpler output format
├── LICENSE
└── README.md
```

---

## Requirements

Python 3.10+. Install dependencies:

```bash
pip install playwright aiohttp dnspython requests

# Install headless browser binaries (required for Playwright)
playwright install
```

---

## Usage

### 1. Prepare input

Add the URLs to analyze in `data/siti.txt`, one per line. Plain domains work too — the script automatically prepends `https://`:

```
allbirds.com
www.example.com
https://another-store.com
```

### 2. Run

Execute from the project root:

```bash
python src/shopify_detector.py
```

The engine processes **20 sites in parallel** by default (configurable via `CONCURRENT_LIMIT`). Hundreds of sites can be analyzed in minutes.

---

## 4-Phase Detection (Waterfall Method)

Each site is tested in order of speed and computational cost. Detection stops at the first positive result.

| # | Phase | Description |
|---|-------|-------------|
| 1 | **DNS Lookup** | Checks CNAME records for direct `myshopify.com` pointers. Fastest, zero cost. |
| 2 | **HTTP Headers** | Inspects server response headers for Shopify signatures (e.g. `X-Shopify-Stage`) without downloading the full page. |
| 3 | **JSON API Probe** | Attempts `/products.json` — confirms Shopify even on headless storefronts. |
| 4 | **JavaScript / Browser RAM** | Uses Playwright to load the page in a headless browser and checks for `window.Shopify` in memory. Catches heavily customized implementations. |

---

## Output

Results are saved to `data/output/report_shopify.csv` (UTF-8 with BOM, semicolon-delimited for direct Excel compatibility).

| Column | Values |
|--------|--------|
| `URL` | The analyzed site address |
| `USA SHOPIFY` | `SI` (confirmed) or `NO` |
| `METODO RILEVAMENTO` | Which detection phase succeeded (DNS, Headers, JSON API, JavaScript, HTML Source) |
| `STATO SITO` | `Attivo`, `Attivo (Altra Tecnologia)`, `Sito Inesistente/Scaduto`, `Errore Connessione (Sito Morto)`, `Timeout (Sito Lentissimo)` |

A summary is printed to the console at the end:

```
========================================
📊 RECAP FINALE ANALISI
========================================
✅ Siti Shopify Trovati:     42
🔍 Concorrenti (Altra Tech): 31
💀 Siti Morti/Offline:       7
📈 Totale Analizzati:        100
⏱️ Tempo Impiegato:          94.3 secondi
📂 Report salvato in:        data/output/report_shopify.csv
========================================
```

> **Business value:** Sites marked `NO` with status `Attivo (Altra Tecnologia)` are migration opportunities (e.g. WooCommerce or Wix stores). Dead sites are filtered automatically so the sales team doesn't waste time on them.

---

## Configuration

Edit the constants at the top of `src/shopify_detector.py`:

| Constant | Default | Description |
|----------|---------|-------------|
| `CONCURRENT_LIMIT` | `20` | Max sites processed in parallel |
| `TIMEOUT_SECONDS` | `20` | Per-site timeout |
| `FILE_INPUT` | `data/siti.txt` | Input URL list |
| `FILE_OUTPUT` | `data/output/report_shopify.csv` | Output report path |

---

## Legal & Ethics

- **Server load**: Concurrency limits and timeouts are in place to avoid being mistaken for a DoS attack.
- **Privacy**: Only public technical metadata is analyzed. No personal data is extracted. **GDPR compliant**.

---

*Built to transform raw site lists into qualified leads for sales teams.*
