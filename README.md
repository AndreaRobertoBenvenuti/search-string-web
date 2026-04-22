# 🚀 Search-String-Web: Shopify Detector & Lead Qualifier

Questo progetto è uno strumento avanzato di **Web Intelligence** progettato per identificare l'utilizzo della tecnologia **Shopify** su larga scala. A differenza dei tool commerciali standard, il sistema utilizza un approccio a "cascata" (Waterfall) su 4 livelli per massimizzare la precisione e minimizzare i falsi positivi, distinguendo tra siti attivi, siti che usano altre tecnologie e siti "morti" (offline).

---

## 📂 Struttura del Progetto

Il progetto riflette l'evoluzione tecnologica dello sviluppo, dalla semplice ricerca testuale all'analisi asincrona parallela di livello enterprise:

```text
search-string-web
├─ .structure.md
├─ LICENSE
├─ README.md
└─ src
   ├─ cerca_stringa.py           # V1: Ricerca testuale semplice (0 cost)
   ├─ cerca_stringa_pro.py       # V2: Identikit di indizi (Fingerprinting)
   ├─ cerca_stringa_proDEBUG.py  # V3: Versione con log dettagliati di debug
   └─ robusto
      ├─ cerca_shopify.py        # V4: Motore ASINCRO-PARALLELO definitivo
      ├─ cerca_shopify_other.py  # Permette di identificare anche altre piattaforme 
      ├─ risultati_shopify.csv   # Report finale generato per Excel
      └─ siti.txt                # Lista degli URL di input (uno per riga)
```

---

## 🛠️ Requisiti Tecnici

Il progetto richiede **Python 3.10+**. Per installare le dipendenze necessarie, esegui i seguenti comandi nel terminale:

```bash
# Installazione delle librerie core
pip install playwright aiohttp dnspython requests

# Installazione dei browser invisibili (necessario per Playwright)
playwright install
```

---

## 🧠 Le 4 Fasi di Rilevamento (Metodo Waterfall)

Per garantire la massima affidabilità e velocità, lo script `cerca_shopify.py` esegue i test in ordine di efficienza energetica e computazionale:

| # | Fase | Descrizione |
|---|------|-------------|
| 1 | **DNS Lookup** 🛰️ | Verifica i record CNAME del dominio per individuare puntamenti diretti ai server `myshopify.com`. È la fase più veloce. |
| 2 | **HTTP Headers** 📧 | Analizza le risposte del server alla ricerca di firme tecniche (es. `X-Shopify-Stage`) senza scaricare l'intera pagina. |
| 3 | **JSON API Probing** 🔑 | Tenta di accedere al catalogo pubblico tramite l'endpoint `/products.json`. Se risponde, conferma Shopify anche in architetture "Headless". |
| 4 | **JavaScript & RAM** 🧪 | Utilizza Playwright per caricare il sito in un browser invisibile e interroga la memoria RAM per rilevare l'oggetto `window.Shopify`. Fondamentale per i siti più protetti. |

---

## 🚀 Utilizzo

### 1. Preparazione Input

Inserisci gli URL da analizzare nel file `src/robusto/siti.txt`. Lo script accetta domini semplici (es. `azienda.com`) e aggiunge automaticamente il protocollo `https://`.

### 2. Esecuzione

Lancia lo script posizionandoti nella cartella principale del progetto:

```bash
python src/robusto/cerca_shopify.py
```

Il sistema processa di default **20 siti in parallelo**, permettendo di analizzare centinaia di siti in pochissimi minuti.

---

## 📊 Interpretazione del Report Finale

Il file `report_shopify_avanzato.csv` viene generato con codifica `utf-8-sig` e separatore `;` per una compatibilità perfetta con **Microsoft Excel**.

| Colonna | Significato |
|---------|-------------|
| `URL` | L'indirizzo del sito analizzato. |
| `USA SHOPIFY` | `SI` (confermato) o `NO`. |
| `METODO RILEVAMENTO` | Indica quale fase ha avuto successo (DNS, Headers, JSON, JavaScript, ecc.). |
| `STATO SITO` | `Attivo`, `Sito Inesistente`, `Errore Connessione` o `Timeout`. |

> **💡 Valore di Business:** I siti contrassegnati come `NO` ma con stato `Attivo (Altra Tecnologia)` rappresentano opportunità di migrazione (es. siti su WooCommerce o Wix). I siti "Morti" vengono automaticamente filtrati per non far perdere tempo al team commerciale.

---

## ⚖️ Note Legali ed Etiche

- **Rispetto dei Server:** Lo script implementa timeout e limiti di concorrenza per evitare di essere scambiato per un attacco DoS.
- **Privacy:** Il sistema analizza solo metadati tecnologici pubblici. Non vengono estratti dati personali sensibili (**GDPR Compliant**).

---

*Sviluppato per trasformare liste di siti grezze in lead qualificati per il team commerciale.*