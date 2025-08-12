#!/usr/bin/env python3
"""
Script de diagnóstico para el hotel "lindas"
"""

from hotel_price_scraper import HotelPriceScraper
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta

def test_lindas_scraping():
    url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html?aid=2311236&label=es-mx-booking-desktop-0fsZRFl8FBmL0WPvvclzKwS652829001763%3Apl%3Ata%3Ap1%3Ap2%3Aac%3Aap%3Aneg%3Afi%3Atikwd-65526620%3Alp9129474%3Ali%3Adec%3Adm&sid=ddf6808730ba8dea49db2b916b4949ed&all_sr_blocks=1094337804_382345096_2_0_0_785724&checkin=2025-08-12&checkout=2025-08-13&dest_id=-1658079&dest_type=city&dist=0&group_adults=2&group_children=0&hapos=1&highlighted_blocks=1094337804_382345096_2_0_0_785724&hpos=1&matching_block_id=1094337804_382345096_2_0_0_785724&no_rooms=1&req_adults=2&req_children=0&room1=A%2CA&sb_price_type=total&sr_order=popularity&sr_pri_blocks=1094337804_382345096_2_0_0_785724_79200&srepoch=1754867655&srpvid=637f455a1ae69863b1c84f9099d2d065&type=total&ucfs=1&"
    
    print("🔍 DIAGNÓSTICO DEL HOTEL LINDAS")
    print("=" * 50)
    print(f"URL: {url[:100]}...")
    
    # 1. Probar con nuestro scraper para fecha específica
    print("\n1️⃣ Probando con HotelPriceScraper para fecha específica...")
    try:
        scraper = HotelPriceScraper(url)
        checkin_date = datetime(2025, 8, 12)
        checkout_date = datetime(2025, 8, 13)
        
        result = scraper.scrape_price_for_date(checkin_date, checkout_date)
        print(f"Resultado scrape_price_for_date: {result}")
        
        # También probemos el método directo de extraer precio
        response = scraper.session.get(url, timeout=15)
        if response.status_code == 200:
            price = scraper.extract_price_from_page(response.content)
            print(f"Precio extraído directamente: ${price} MXN" if price else "No se pudo extraer precio")
        else:
            print(f"❌ Error HTTP: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error con scraper: {e}")
    
    # 2. Hacer request directo para ver la respuesta
    print("\n2️⃣ Haciendo request directo...")
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar precios con múltiples selectores
            selectors = [
                '[data-testid="price-and-discounted-price"]',
                '.bui-price-display__value',
                '.prco-valign-middle-helper',
                '.bui-price-display__original',
                '[data-testid="price-with-discounts"]',
                '.prco-inline-block-maker-helper',
                '.sr_pri_block .bui-price-display__value',
                '.hprt-price-cost',
                '.e2e-price-total'
            ]
            
            print("\n3️⃣ Buscando precios con diferentes selectores...")
            found_prices = []
            
            for i, selector in enumerate(selectors, 1):
                elements = soup.select(selector)
                if elements:
                    print(f"   {i}. {selector}: {len(elements)} elementos encontrados")
                    for j, elem in enumerate(elements[:3]):  # Solo mostrar primeros 3
                        text = elem.get_text(strip=True)
                        if text:
                            print(f"      [{j+1}] {text}")
                            found_prices.append(text)
                else:
                    print(f"   {i}. {selector}: 0 elementos")
            
            print(f"\n📊 Total de precios encontrados: {len(found_prices)}")
            
            # Verificar si la página requiere JavaScript
            if not found_prices:
                print("\n⚠️  POSIBLES PROBLEMAS:")
                print("   • La página puede requerir JavaScript")
                print("   • Los selectores pueden haber cambiado")
                print("   • Booking.com puede estar bloqueando el scraping")
                print("   • La URL puede haber expirado o ser inválida")
                
                # Buscar cualquier elemento que contenga números y $
                price_texts = soup.find_all(text=lambda text: text and '$' in text and any(c.isdigit() for c in text))
                if price_texts:
                    print(f"\n💰 Textos con $ encontrados ({len(price_texts)}):")
                    for price_text in price_texts[:5]:  # Solo primeros 5
                        print(f"   • {price_text.strip()}")
        
    except Exception as e:
        print(f"❌ Error en request directo: {e}")

if __name__ == "__main__":
    test_lindas_scraping()
