import asyncio
import aiohttp
import dns.asyncresolver
import csv
from urllib.parse import urlparse
from playwright.async_api import async_playwright

# --- CONFIGURAZIONE ---
CONCURRENT_LIMIT = 20  # Numero di siti analizzati contemporaneamente
TIMEOUT_SECONDS = 30   # Tempo massimo per ogni fase di analisi
FILE_INPUT = "src/robusto/siti.txt" # Percorso relativo dalla cartella root
FILE_OUTPUT = "src/robusto/risultati_shopify.csv"

async def verifica_shopify_full(url, semaphore):
    async with semaphore:
        if not url.startswith("http"):
            url = "https://" + url
        
        dominio = urlparse(url).netloc.replace("www.", "")
        headers_richiesta = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

        # FASE 1: DNS
        try:
            resolver = dns.asyncresolver.Resolver()
            risposte = await resolver.resolve(dominio, 'CNAME')
            for rdata in risposte:
                if 'myshopify.com' in str(rdata.target).lower():
                    return url, "SI", "DNS"
        except:
            pass

        # FASE 2 & 3: Headers e Products.json
        try:
            async with aiohttp.ClientSession(headers=headers_richiesta) as session:
                async with session.get(url, timeout=TIMEOUT_SECONDS) as resp:
                    for h_name, h_val in resp.headers.items():
                        if 'shopify' in h_name.lower() or 'shopify' in h_val.lower():
                            return url, "SI", "Headers"
                
                url_json = url.rstrip("/") + "/products.json"
                async with session.get(url_json, timeout=TIMEOUT_SECONDS) as resp_json:
                    if resp_json.status == 200:
                        dati = await resp_json.json()
                        if 'products' in dati:
                            return url, "SI", "JSON/API"
        except:
            pass

        # FASE 4: Playwright
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, timeout=TIMEOUT_SECONDS * 1000)
                
                is_js = await page.evaluate("typeof window.Shopify !== 'undefined'")
                if is_js:
                    await browser.close()
                    return url, "SI", "JavaScript"
                
                content = (await page.content()).lower()
                indizi = ["cdn.shopify.com", "shopify.theme", "myshopify.com"]
                for i in indizi:
                    if i in content:
                        await browser.close()
                        return url, "SI", "HTML_Source"
                
                await browser.close()
        except:
            pass

        return url, "NO", "Nessuno"

async def main():
    # Caricamento siti (puoi sostituire con una lista manuale se preferisci)
    # Esempio manuale: lista_siti = ["https://allbirds.com", "https://zara.com"]
    try:
        with open(FILE_INPUT, "r") as f:
            lista_siti = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"⚠️ Errore: Crea un file '{FILE_INPUT}' con un URL per riga.")
        return

    semaphore = asyncio.Semaphore(CONCURRENT_LIMIT)
    
    print(f"🚀 Avvio scansione di {len(lista_siti)} siti...")
    print(f"📊 Risultati salvati in tempo reale su: {FILE_OUTPUT}")

    # Prepariamo il file CSV con l'intestazione
    with open(FILE_OUTPUT, mode="w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["URL", "Usa_Shopify", "Metodo_Rilevamento"])

        # Creiamo i task
        tasks = [verifica_shopify_full(sito, semaphore) for sito in lista_siti]
        
        # Eseguiamo i task man mano che finiscono per scrivere subito nel CSV
        for task in asyncio.as_completed(tasks):
            url, risultato, metodo = await task
            writer.writerow([url, risultato, metodo])
            csv_file.flush() # Forza la scrittura su disco immediata
            
            # Feedback veloce in console
            status_icon = "✅" if risultato == "SI" else "❌"
            print(f"{status_icon} Analizzato: {url}")

    print("\n✅ Scansione completata con successo!")

if __name__ == "__main__":
    asyncio.run(main())