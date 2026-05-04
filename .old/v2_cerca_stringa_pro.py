import requests
import dns.resolver
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

def verifica_shopify_supremo(url):
    print(f"\n🚀 Inizio indagine TOTALE su: {url}")
    
    # Pulizia dell'URL per capire qual è il vero dominio da cercare
    if not url.startswith("http"):
        url = "https://" + url
        
    dominio = urlparse(url).netloc.replace("www.", "")

    headers_richiesta = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

    # ==========================================
    # FASE 1: I RECORD DNS (Il Radar a lunghissimo raggio)
    # ==========================================
    print("   👉 Fase 1: Interrogo l'Anagrafe di Internet (DNS)...")
    try:
        # Chiediamo a Internet a chi è "intestato" tecnicamente il sito (Record CNAME)
        risposte = dns.resolver.resolve(dominio, 'CNAME')
        for rdata in risposte:
            if 'myshopify.com' in str(rdata.target).lower():
                print(f"   ✅ BINGO FASE 1! Il dominio punta fisicamente a Shopify ({rdata.target}).")
                return True
    except Exception:
        # Nessun CNAME o bloccato da Cloudflare, non ci arrendiamo e passiamo alla Fase 2
        print("   ❌ Fase 1 Fallita: Dietro scudo Cloudflare o nessun CNAME visibile.")

    # ==========================================
    # FASE 2: HTTP HEADERS (Il Citofono)
    # ==========================================
    print("   👉 Fase 2: Controllo gli HTTP Headers (La bussata al server)...")
    try:
        risposta = requests.get(url, headers=headers_richiesta, timeout=10)
        for nome_header, valore_header in risposta.headers.items():
            if 'shopify' in nome_header.lower() or 'shopify' in valore_header.lower():
                print(f"   ✅ BINGO FASE 2! Trovato Shopify negli Header ({nome_header}).")
                return True
        print("   ❌ Fase 2 Fallita: Nessuna firma negli Header della risposta.")
    except Exception as e:
        print(f"   ⚠️ Errore Fase 2: {e}")

    # ==========================================
    # FASE 3: IL "CHEAT CODE" (La Porta di Servizio JSON)
    # ==========================================
    print("   👉 Fase 3: Tento il Cheat Code (/products.json)...")
    try:
        url_json = url.rstrip("/") + "/products.json"
        risposta_json = requests.get(url_json, headers=headers_richiesta, timeout=10)
        
        # Se la pagina esiste (200) e il server ci restituisce un file di testo JSON
        if risposta_json.status_code == 200:
            try:
                dati = risposta_json.json()
                if 'products' in dati:
                    print("   ✅ BINGO FASE 3! Ho forzato la cassaforte e trovato il catalogo Shopify.")
                    return True
            except ValueError:
                pass # Non era un file JSON valido
        print("   ❌ Fase 3 Fallita: Porta di servizio chiusa o non esistente.")
    except Exception as e:
        print(f"   ⚠️ Errore Fase 3: {e}")

    # ==========================================
    # FASE 4: IL "CATERPILLAR" (HTML + Memoria RAM JS)
    # ==========================================
    print("   👉 Fase 4: Lancio il Caterpillar (Scansione HTML profonda e Memoria JS)...")
    indizi_shopify = ["cdn.shopify.com", "Shopify.theme", "window.Shopify", "myshopify.com", "shopify-checkout"]
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            page.goto(url, timeout=30000)
            
            # --- NOVITÀ: L'Interrogazione della memoria RAM (JavaScript) ---
            # Chiediamo al browser: "Esiste l'oggetto di sistema Shopify caricato in memoria?"
            is_shopify_in_memory = page.evaluate("typeof window.Shopify !== 'undefined'")
            if is_shopify_in_memory:
                print("   ✅ BINGO FASE 4! Beccato in flagrante nella memoria RAM (JavaScript).")
                return True
            
            # Scansione testuale di vecchia scuola
            codice_sito = page.content().lower()
            for indizio in indizi_shopify:
                if indizio.lower() in codice_sito:
                    print(f"   ✅ BINGO FASE 4! Trovato l'indizio HTML: '{indizio}'")
                    return True
            
            print("   ❌ Fase 4 Fallita: Il sito è pulito. NON USA SHOPIFY.")
            return False
            
        except Exception as e:
            print(f"   ⚠️ Errore nella Fase 4: {e}")
            return False
        finally:
            browser.close()

# --- ESECUZIONE ---
if __name__ == "__main__":
    # La nostra arena di test
    siti_da_testare = [
        "https://www.allbirds.com", # Usa Shopify (Vediamo a che fase viene beccato!)
        "https://www.zara.it"       # Non usa Shopify (Dovrà sopravvivere a tutte e 4 le fasi)
    ]
    
    for sito in siti_da_testare:
        verifica_shopify_supremo(sito)