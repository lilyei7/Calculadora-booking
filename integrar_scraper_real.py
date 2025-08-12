#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Integración del Scraper Humano Real en la aplicación principal
Reemplaza completamente el sistema de simulación por scraping real
"""

from scraper_humano_real import BookingScraperHumano
import threading
import queue
import time
from datetime import datetime, timedelta

class ScrapingManager:
    def __init__(self):
        self.scraper = None
        self.resultados_cache = {}
        self.ultimo_uso = datetime.now()
        
    def get_scraper(self):
        """Obtener instancia del scraper, creando una nueva si es necesario"""
        # Crear nuevo scraper si no existe o es muy viejo
        if (not self.scraper or 
            (datetime.now() - self.ultimo_uso).total_seconds() > 300):  # 5 minutos
            
            if self.scraper:
                try:
                    self.scraper.cerrar()
                except:
                    pass
            
            print("🤖 Creando nueva instancia de scraper...")
            self.scraper = BookingScraperHumano()
            
        self.ultimo_uso = datetime.now()
        return self.scraper
    
    def scrape_precio_real(self, url, fecha_checkin, fecha_checkout=None):
        """Hacer scraping real con manejo de errores"""
        try:
            print(f"\n🎯 SCRAPING REAL INICIADO")
            print(f"📅 Fecha: {fecha_checkin}")
            print(f"🌐 URL: {url[:80]}...")
            
            # Construir URL completa con fechas
            if not fecha_checkout:
                fecha_checkin_dt = datetime.strptime(fecha_checkin, '%Y-%m-%d')
                fecha_checkout = (fecha_checkin_dt + timedelta(days=1)).strftime('%Y-%m-%d')
            
            # Agregar fechas a la URL si no están
            if 'checkin=' not in url:
                separator = '&' if '?' in url else '?'
                url += f'{separator}checkin={fecha_checkin}&checkout={fecha_checkout}'
            else:
                import re
                url = re.sub(r'checkin=[\d-]+', f'checkin={fecha_checkin}', url)
                url = re.sub(r'checkout=[\d-]+', f'checkout={fecha_checkout}', url)
            
            # Verificar cache
            cache_key = f"{url}_{fecha_checkin}"
            if cache_key in self.resultados_cache:
                cache_time = self.resultados_cache[cache_key]['timestamp']
                if (datetime.now() - cache_time).total_seconds() < 1800:  # 30 minutos
                    print("📋 Resultado desde cache")
                    return self.resultados_cache[cache_key]['resultado']
            
            # Obtener scraper
            scraper = self.get_scraper()
            if not scraper or not scraper.driver:
                print("❌ No se pudo crear scraper")
                return self.resultado_fallback(fecha_checkin, "Sin navegador disponible")
            
            # Hacer scraping
            resultado = scraper.extraer_precio_booking(url, fecha_checkin)
            
            # Guardar en cache
            self.resultados_cache[cache_key] = {
                'resultado': resultado,
                'timestamp': datetime.now()
            }
            
            print(f"✅ SCRAPING COMPLETADO: {resultado.get('status', 'desconocido')}")
            return resultado
            
        except Exception as e:
            print(f"❌ Error en scraping real: {e}")
            return self.resultado_fallback(fecha_checkin, str(e))
    
    def resultado_fallback(self, fecha_checkin, razon):
        """Resultado de fallback cuando el scraping falla"""
        return {
            'status': 'error_scraping',
            'price': None,
            'fecha': fecha_checkin,
            'mensaje': f"Error scraping - {fecha_checkin}",
            'razon': razon,
            'extraido': False
        }
    
    def cerrar(self):
        """Cerrar recursos"""
        if self.scraper:
            try:
                self.scraper.cerrar()
            except:
                pass

# Instancia global del manager
scraping_manager = ScrapingManager()

def nueva_funcion_scraping_real(url, fecha_checkin, fecha_checkout=None):
    """
    Nueva función de scraping que usa el scraper real
    Mantiene la misma interfaz que la función original
    """
    print(f"\n🚀 FUNCIÓN SCRAPING REAL ACTIVADA")
    print(f"📅 Fecha: {fecha_checkin}")
    
    try:
        # Usar el scraping manager
        resultado = scraping_manager.scrape_precio_real(url, fecha_checkin, fecha_checkout)
        
        # Adaptar resultado al formato esperado por la aplicación
        if resultado['status'] == 'precio_disponible':
            return {
                'status': 'precio_disponible',
                'price': resultado['price'],
                'fecha': fecha_checkin,
                'mensaje': resultado['mensaje'],
                'extraido': True
            }
        elif resultado['status'] == 'no_disponible':
            return {
                'status': 'fecha_no_disponible',
                'price': None,
                'fecha': fecha_checkin,
                'mensaje': resultado['mensaje'],
                'reason': resultado.get('razon', 'Sin disponibilidad')
            }
        elif resultado['status'] == 'precio_no_extraible':
            return {
                'status': 'precio_no_extraible',
                'price': None,
                'fecha': fecha_checkin,
                'mensaje': resultado['mensaje'],
                'reason': resultado.get('razon', 'Precio no visible')
            }
        else:
            return {
                'status': 'error_scraping',
                'price': None,
                'fecha': fecha_checkin,
                'mensaje': resultado['mensaje'],
                'reason': resultado.get('razon', 'Error desconocido')
            }
            
    except Exception as e:
        print(f"❌ Error en función scraping real: {e}")
        return {
            'status': 'error_inesperado',
            'price': None,
            'fecha': fecha_checkin,
            'mensaje': f"Error sistema - {fecha_checkin}",
            'reason': str(e)
        }

def integrar_scraper_real():
    """Integrar el scraper real en la aplicación principal"""
    print("🚀 INTEGRANDO SCRAPER REAL CON COMPORTAMIENTO HUMANO")
    print("=" * 70)
    
    try:
        # Importar y reemplazar función en web_app_tailwind
        import web_app_tailwind
        
        # Guardar función original como backup
        web_app_tailwind.scrape_booking_price_original = web_app_tailwind.scrape_booking_price
        
        # Reemplazar con nueva función
        web_app_tailwind.scrape_booking_price = nueva_funcion_scraping_real
        
        print("✅ SCRAPER REAL INTEGRADO EXITOSAMENTE")
        print("🤖 Ahora usando Selenium con comportamiento humano")
        print("🚫 SIN simulaciones - solo datos reales de Booking.com")
        
        return True
        
    except Exception as e:
        print(f"❌ Error integrando scraper real: {e}")
        return False

def probar_integracion():
    """Probar la integración del scraper real"""
    print("🧪 PROBANDO INTEGRACIÓN DEL SCRAPER REAL")
    print("=" * 50)
    
    # Integrar
    exito = integrar_scraper_real()
    if not exito:
        print("❌ Integración falló")
        return
    
    # Probar función
    url_test = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html"
    fecha_test = "2025-08-15"
    
    import web_app_tailwind
    resultado = web_app_tailwind.scrape_booking_price(url_test, fecha_test)
    
    print(f"\n📊 RESULTADO DE INTEGRACIÓN:")
    print(f"Status: {resultado['status']}")
    print(f"Precio: {resultado.get('price', 'N/A')}")
    print(f"Mensaje: {resultado['mensaje']}")
    
    if resultado.get('price'):
        print("✅ INTEGRACIÓN EXITOSA - Precio extraído!")
    else:
        print("⚠️ Sin precio pero sistema funcionando")

if __name__ == "__main__":
    probar_integracion()
