#!/usr/bin/env python3
"""
Prueba del endpoint de scraping manual
"""

import requests
import json

def test_scrape_api():
    """Prueba el endpoint /api/scrape-now"""
    
    url = "http://localhost:5000/api/scrape-now"
    
    try:
        print("🧪 Probando endpoint de scraping manual...")
        print(f"🔗 URL: {url}")
        print("-" * 50)
        
        # Hacer la petición POST
        response = requests.post(url, 
                               headers={'Content-Type': 'application/json'},
                               timeout=60)
        
        print(f"📡 Código de respuesta: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Respuesta exitosa:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            
            if data.get('status') == 'completed':
                results = data.get('results', {})
                success_count = 0
                error_count = 0
                
                for hotel_id, result in results.items():
                    if result.get('status') == 'success':
                        success_count += 1
                        precio = result.get('precio')
                        precio_margen = result.get('precio_con_margen')
                        print(f"✅ {hotel_id}: ${precio} → ${precio_margen}")
                    else:
                        error_count += 1
                        print(f"❌ {hotel_id}: {result.get('error', 'Error desconocido')}")
                
                print(f"\n📊 Resumen: {success_count} exitosos, {error_count} errores")
        else:
            print(f"❌ Error en respuesta: {response.status_code}")
            print(f"Contenido: {response.text}")
            
    except requests.RequestException as e:
        print(f"❌ Error de conexión: {e}")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")

if __name__ == "__main__":
    test_scrape_api()
