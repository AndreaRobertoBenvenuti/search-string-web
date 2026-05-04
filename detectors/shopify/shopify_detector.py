import asyncio
import aiohttp
import dns.asyncresolver
import csv
import os
import time
from urllib.parse import urlparse
from playwright.async_api import async_playwright

# --- CONFIGURAZIONE ---
CONCURRENT_LIMIT = 20  
TIMEOUT_SECONDS = 20   
FILE_INPUT = "detectors/shopify/data/siti.txt"
FILE_OUTPUT = "detectors/shopify/data/output/report_shopify.csv"

async def verifica_shopify_full(url, semaphore):
    async with semaphore:
        if not url.startswith("http"):
            url = "https://" + url
        
        dominio = urlparse(url).netloc.replace("www.", "")
        headers_richiesta = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

        stato_connessione = "Attivo"
        metodo = "Nessuno"
        usa_shopify = "NO"

        # --- FASE 1: DNS ---
        try:
            resolver = dns.asyncresolver.Resolver()
            risposte = await resolver.resolve(dominio, 'CNAME')
            for rdata in risposte:
                if 'myshopify.com' in str(rdata.target).lower():
                    return url, "SI", "DNS (Puntamento Diretto)", "Attivo"
        except dns.resolver.NXDOMAIN:
            return url, "NO", "Nessuno", "Sito Inesistente/Scaduto"
        except:
            pass

        # --- FASE 2 & 3: Headers e Products.json ---
        try:
            async with aiohttp.ClientSession(headers=headers_richiesta) as session:
                async with session.get(url, timeout=TIMEOUT_SECONDS, allow_redirects=True) as resp:
                    # Controllo Headers
                    for h_name, h_val in resp.headers.items():
                        if 'shopify' in h_name.lower() or 'shopify' in h_val.lower():
                            return url, "SI", "HTTP Headers (Firma Server)", "Attivo"
                
                    # Controllo Products.json
                    url_json = url.rstrip("/") + "/products.json"
                    async with session.get(url_json, timeout=TIMEOUT_SECONDS) as resp_json:
                        if resp_json.status == 200:
                            try:
                                dati = await resp_json.json()
                                if 'products' in dati:
                                    return url, "SI", "JSON API (Porta di Servizio)", "Attivo"
                            except: pass
        except aiohttp.ClientConnectorError:
            return url, "NO", "Nessuno", "Errore Connessione (Sito Morto)"
        except asyncio.TimeoutError:
            return url, "NO", "Nessuno", "Timeout (Sito Lentissimo)"
        except:
            pass

        # --- FASE 4: Playwright ---
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, timeout=TIMEOUT_SECONDS * 1000)
                
                # Controllo RAM JS
                is_js = await page.evaluate("typeof window.Shopify !== 'undefined'")
                if is_js:
                    await browser.close()
                    return url, "SI", "JavaScript (Memoria Browser)", "Attivo"
                
                # Controllo HTML
                content = (await page.content()).lower()
                indizi = ["cdn.shopify.com", "shopify.theme", "myshopify.com"]
                for i in indizi:
                    if i in content:
                        await browser.close()
                        return url, "SI", "HTML Source (Codice Pagina)", "Attivo"
                
                await browser.close()
        except:
            pass

        return url, "NO", "Nessuno", "Attivo (Altra Tecnologia)"

async def main():
    start_time = time.time()
    try:
        with open(FILE_INPUT, "r") as f:
            lista_siti = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"❌ Errore: File {FILE_INPUT} non trovato.")
        return

    os.makedirs(os.path.dirname(FILE_OUTPUT), exist_ok=True)
    semaphore = asyncio.Semaphore(CONCURRENT_LIMIT)
    risultati_finali = []

    print(f"🚀 Analisi di {len(lista_siti)} siti in corso...")

    # Apertura file con utf-8-sig per compatibilità totale con Excel
    with open(FILE_OUTPUT, mode="w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.writer(csv_file, delimiter=';') # Usiamo il punto e virgola, più amato da Excel in Italia
        writer.writerow(["URL", "USA SHOPIFY", "METODO RILEVAMENTO", "STATO SITO"])

        tasks = [verifica_shopify_full(sito, semaphore) for sito in lista_siti]
        
        for task in asyncio.as_completed(tasks):
            url, shopify, metodo, stato = await task
            writer.writerow([url, shopify, metodo, stato])
            risultati_finali.append({"shopify": shopify, "stato": stato})
            csv_file.flush()
            
            icona = "🛍️" if shopify == "SI" else "❌"
            print(f"{icona} {url} -> {stato}")

    # --- GENERAZIONE RECAP FINALE ---
    totale = len(lista_siti)
    si_shopify = sum(1 for r in risultati_finali if r['shopify'] == "SI")
    no_shopify_attivi = sum(1 for r in risultati_finali if r['shopify'] == "NO" and r['stato'] == "Attivo (Altra Tecnologia)")
    siti_morti = sum(1 for r in risultati_finali if "Morto" in r['stato'] or "Inesistente" in r['stato'] or "Timeout" in r['stato'])
    durata = round(time.time() - start_time, 2)

    recap = f"""
{"="*40}
📊 RECAP FINALE ANALISI
{"="*40}
✅ Siti Shopify Trovati:     {si_shopify}
🔍 Concorrenti (Altra Tech): {no_shopify_attivi}
💀 Siti Morti/Offline:       {siti_morti}
📈 Totale Analizzati:        {totale}
⏱️ Tempo Impiegato:          {durata} secondi
📂 Report salvato in:        {FILE_OUTPUT}
{"="*40}
"""
    print(recap)

if __name__ == "__main__":
    asyncio.run(main())