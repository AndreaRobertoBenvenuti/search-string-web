from playwright.sync_api import sync_playwright

def verifica_shopify_robusta(url):
    print(f"🌍 Analizzo in profondità: {url}...")
    
    # Il nostro "Identikit" di indizi
    indizi_shopify = [
        "cdn.shopify.com",
        "Shopify.theme",
        "window.Shopify",
        "myshopify.com",
        "shopify-checkout",
        "shopify-payment-button"
    ]
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            page.goto(url, timeout=30000)
            codice_sito = page.content().lower() # Tutto in minuscolo per sicurezza
            
            # Controlliamo ogni indizio della nostra lista
            trovato = False
            for indizio in indizi_shopify:
                if indizio.lower() in codice_sito:
                    print(f"✅ BINGO! Trovato l'indizio: '{indizio}'")
                    trovato = True
                    break # Se ne trovo uno mi fermo, non serve cercare gli altri
            
            if not trovato:
                print("❌ Niente da fare. Sembra proprio non usare Shopify (o è un sito Headless blindato).")
                
        except Exception as e:
            print(f"⚠️ Errore con {url}: {e}")
        finally:
            browser.close()

# --- ESECUZIONE ---
if __name__ == "__main__":
    verifica_shopify_robusta("https://flatiron-home.com")