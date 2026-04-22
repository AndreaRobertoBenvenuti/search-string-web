import requests
import dns.resolver
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

def verifica_shopify_supremo_debug(url):
    print(f"\n" + "="*50)
    print(f"🚀 Inizio indagine TOTALE su: {url}")
    print("="*50)
    
    # Pulizia dell'URL
    if not url.startswith("http"):
        url = "https://" + url
        
    dominio = urlparse(url).netloc.replace("www.", "")
    headers_richiesta = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

    # ==========================================
    # FASE 1: I RECORD DNS
    # ==========================================
    print("\n👉 Fase 1: Interrogo l'Anagrafe di Internet (DNS)...")
    try:
        risposte = dns.resolver.resolve(dominio, 'CNAME')
        print(f"   [DEBUG] -> Trovati {len(risposte)} record CNAME per questo dominio.")
        
        for rdata in risposte:
            # Qui stampiamo esattamente cosa contiene il record DNS
            print(f"   [DEBUG] -> Il dominio punta fisicamente a: {rdata.target}")
            
            if 'myshopify.com' in str(rdata.target).lower():
                print(f"✅ BINGO FASE 1! È collegato ai server Shopify.")
                return True
                
    except dns.resolver.NoAnswer:
        print("   [DEBUG] -> Nessun record CNAME trovato. Il sito usa un IP diretto (Record A) o è schermato da Cloudflare.")
        print("❌ Fase 1 Fallita.")
    except Exception as e:
        print(f"   [DEBUG] -> Errore tecnico DNS: {type(e).__name__}")
        print("❌ Fase 1 Fallita.")

    # ==========================================
    # FASE 2: HTTP HEADERS
    # ==========================================
    print("\n👉 Fase 2: Controllo gli HTTP Headers (La bussata al server)...")
    try:
        risposta = requests.get(url, headers=headers_richiesta, timeout=10)
        
        print(f"   [DEBUG] -> Il server ha risposto con codice: {risposta.status_code}")
        print(f"   [DEBUG] -> Il server ci ha inviato {len(risposta.headers)} etichette (headers).")
        
        # Stampiamo i primi 3 header per farti vedere la loro struttura (es. Date, Content-Type)
        primi_3_headers = dict(list(risposta.headers.items())[:3])
        print(f"   [DEBUG] -> Esempio dei primi 3 header: {primi_3_headers}")

        for nome_header, valore_header in risposta.headers.items():
            if 'shopify' in nome_header.lower() or 'shopify' in valore_header.lower():
                print(f"   [DEBUG] -> 🚨 TROVATA LA FIRMA! Guarda qui: '{nome_header}: {valore_header}'")
                print(f"✅ BINGO FASE 2! Trovato Shopify negli Header.")
                return True
                
        print("❌ Fase 2 Fallita: Nessuna firma negli Header.")
    except Exception as e:
        print(f"⚠️ Errore Fase 2: {e}")

    # ==========================================
    # FASE 3: IL "CHEAT CODE" (/products.json)
    # ==========================================
    print("\n👉 Fase 3: Tento il Cheat Code (/products.json)...")
    try:
        url_json = url.rstrip("/") + "/products.json"
        print(f"   [DEBUG] -> Provo a forzare la URL: {url_json}")
        
        risposta_json = requests.get(url_json, headers=headers_richiesta, timeout=10)
        print(f"   [DEBUG] -> Codice di risposta di questa pagina: {risposta_json.status_code}")
        
        if risposta_json.status_code == 200:
            try:
                # Trasformiamo la risposta in un dizionario Python
                dati = risposta_json.json()
                print(f"   [DEBUG] -> Convertito con successo in formato JSON!")
                
                # Stampiamo quali sono le chiavi principali di questo file
                chiavi = list(dati.keys())
                print(f"   [DEBUG] -> Le sezioni principali del file sono: {chiavi}")
                
                if 'products' in dati:
                    # Se ci sono prodotti, andiamo a spiare il titolo del primissimo prodotto!
                    if len(dati['products']) > 0:
                        primo_titolo = dati['products'][0].get('title', 'Sconosciuto')
                        print(f"   [DEBUG] -> 🕵️‍♂️ SPIATA: Il primo prodotto in catalogo si chiama '{primo_titolo}'!")
                    
                    print("✅ BINGO FASE 3! Ho forzato la cassaforte e rubato il catalogo Shopify.")
                    return True
            except ValueError:
                print("   [DEBUG] -> Il file NON è un JSON valido. Probabilmente è una pagina '404 Errore' camuffata.")
                
        print("❌ Fase 3 Fallita: Porta di servizio chiusa o non esistente.")
    except Exception as e:
        print(f"⚠️ Errore Fase 3: {e}")

    # ==========================================
    # FASE 4: IL "CATERPILLAR" (HTML + RAM JS)
    # ==========================================
    print("\n👉 Fase 4: Lancio il Caterpillar (Scansione HTML profonda e Memoria JS)...")
    indizi_shopify = ["cdn.shopify.com", "Shopify.theme", "window.Shopify", "myshopify.com", "shopify-checkout"]
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            page.goto(url, timeout=30000)
            
            # --- Controllo RAM ---
            is_shopify_in_memory = page.evaluate("typeof window.Shopify !== 'undefined'")
            print(f"   [DEBUG] -> Interrogazione RAM browser per 'window.Shopify': {is_shopify_in_memory}")
            
            if is_shopify_in_memory:
                print("✅ BINGO FASE 4! Beccato in flagrante nella memoria RAM (JavaScript).")
                return True
            
            # --- Controllo HTML ---
            codice_sito = page.content().lower()
            print(f"   [DEBUG] -> Ho scaricato {len(codice_sito)} caratteri di codice HTML. Inizio la ricerca...")
            
            for indizio in indizi_shopify:
                if indizio.lower() in codice_sito:
                    print(f"   [DEBUG] -> Trovata la stringa esatta: '{indizio}'")
                    print(f"✅ BINGO FASE 4! Trovato l'indizio nell'HTML.")
                    return True
            
            print("❌ Fase 4 Fallita: Il sito è pulito. NON USA SHOPIFY.")
            return False
            
        except Exception as e:
            print(f"⚠️ Errore nella Fase 4: {e}")
            return False
        finally:
            browser.close()

# --- ESECUZIONE ---
if __name__ == "__main__":
    # Testa prima un sito Shopify, poi uno che non lo è
    siti_da_testare = [
        "https://www.allbirds.com",
        "https://www.zara.it"
    ]
    
    for sito in siti_da_testare:
        verifica_shopify_supremo_debug(sito)