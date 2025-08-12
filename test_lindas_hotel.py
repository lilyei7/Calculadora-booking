#!/usr/bin/env python3
"""
Script de prueba para el hotel "Lindas Suites"
"""

import requests
from bs4 import BeautifulSoup
import time
import re

def test_hotel_lindas():
    """Prueba específica para el hotel Lindas Suites"""
    
    url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html?aid=2311236&checkin=2025-08-12&checkout=2025-08-13&dest_id=-1658079&dest_type=city&group_adults=2&group_children=0&no_rooms=1"
    
    print("🏨 PROBANDO HOTEL: Lindas Suites Eugenio Sué")
    print(f"🔗 URL: {url[:80]}...")
    print("=" * 60)
    
    try:
        # Configurar headers como navegador real
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        print("📡 Enviando petición a Booking.com...")
        response = requests.get(url, headers=headers, timeout=30)
        
        print(f"✅ Respuesta recibida: {response.status_code}")
        print(f"📄 Tamaño de página: {len(response.content)} bytes")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar precios con diferentes selectores
            price_selectors = [
                '[data-testid="price-and-discounted-price"]',
                '.bui-price-display__value',
                '.prco-valign-middle-helper',
                '.bui-price-display__original',
                '[data-testid="price-span"]',
                '.sr-card__price .bui-price-display__value'
            ]
            
            precio_encontrado = None
            
            print("\n🔍 Buscando precios...")
            for selector in price_selectors:
                elementos = soup.select(selector)
                print(f"   Selector: {selector} → {len(elementos)} elementos")
                
                for elemento in elementos[:3]:  # Solo primeros 3
                    texto = elemento.get_text(strip=True)
                    print(f"      Texto: '{texto}'")
                    
                    # Extraer números del precio
                    numeros = re.findall(r'[\d,]+', texto)
                    if numeros:
                        try:
                            precio = int(numeros[0].replace(',', ''))
                            if precio > 100:  # Precio razonable
                                precio_encontrado = precio
                                print(f"      ✅ PRECIO VÁLIDO: ${precio}")
                                break
                        except:
                            pass
                
                if precio_encontrado:
                    break
            
            # Buscar disponibilidad
            print(f"\n🏨 Verificando disponibilidad...")
            availability_indicators = [
                'Disponible',
                'Available',
                'Ver disponibilidad',
                'Show prices',
                'Reservar ahora'
            ]
            
            disponible = False
            page_text = soup.get_text().lower()
            
            for indicator in availability_indicators:
                if indicator.lower() in page_text:
                    disponible = True
                    print(f"   ✅ Encontrado: '{indicator}'")
                    break
            
            # Resultado final
            print("\n" + "=" * 60)
            print("📊 RESULTADO FINAL:")
            
            if precio_encontrado:
                precio_con_margen = int(precio_encontrado * 1.25)
                ganancia = precio_con_margen - precio_encontrado
                
                print(f"   💰 Precio Original: ${precio_encontrado:,} MXN")
                print(f"   📈 Precio con 25%: ${precio_con_margen:,} MXN")
                print(f"   💎 Ganancia: ${ganancia:,} MXN")
                print(f"   ✅ Disponibilidad: {'SÍ' if disponible else 'VERIFICANDO'}")
                
                return {
                    'success': True,
                    'precio_original': precio_encontrado,
                    'precio_con_aumento': precio_con_margen,
                    'ganancia': ganancia,
                    'disponible': disponible
                }
            else:
                print("   ❌ No se pudo extraer el precio")
                print("   ℹ️  Esto puede deberse a:")
                print("      - Booking.com bloqueó la petición")
                print("      - Fechas no válidas")
                print("      - Hotel sin disponibilidad")
                print("      - Cambios en la estructura de la página")
                
                return {
                    'success': False,
                    'error': 'No se pudo extraer precio'
                }
        
        else:
            print(f"❌ Error HTTP: {response.status_code}")
            return {
                'success': False,
                'error': f'HTTP {response.status_code}'
            }
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }

if __name__ == "__main__":
    result = test_hotel_lindas()
    
    print("\n🚀 SIGUIENTE PASO:")
    if result['success']:
        print("✅ ¡Tu hotel funciona perfectamente!")
        print("   El sistema lo monitoreará automáticamente cada 15 minutos")
        print("   Ve al dashboard para ver los datos en tiempo real")
    else:
        print("⚠️  Se necesita ajustar el scraper para este hotel específico")
        print("   Esto es normal - cada hotel puede tener estructura diferente")
