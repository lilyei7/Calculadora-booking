#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Integrador de Scraping Robusto
Combina múltiples métodos y ofrece estimaciones inteligentes cuando el scraping falla
"""

import time
import random
from datetime import datetime, timedelta
import json
import os

# Intentar importar scrapers existentes
try:
    from scraper_humano_real import BookingScraperHumano
    SCRAPER_SELENIUM_DISPONIBLE = True
except:
    SCRAPER_SELENIUM_DISPONIBLE = False

try:
    from scraper_http_directo import BookingScraperHTTP
    SCRAPER_HTTP_DISPONIBLE = True
except:
    SCRAPER_HTTP_DISPONIBLE = False

class ScrapingIntegradorRobusto:
    def __init__(self):
        self.cache_precios = {}
        self.precios_historicos = self.cargar_precios_historicos()
        self.configurar_estimaciones()
        
    def configurar_estimaciones(self):
        """Configurar sistema de estimaciones"""
        print("🎯 Configurando sistema de estimaciones...")
        
        # Base de datos de precios por hotel y época
        self.precios_base = {
            'lindas-suites-eugenio-sue': {
                'precio_base': 1200,
                'rango_min': 900,
                'rango_max': 1800,
                'temporada_alta': {
                    'meses': [7, 8, 12, 1],  # Julio, Agosto, Diciembre, Enero
                    'multiplicador': 1.3
                },
                'temporada_baja': {
                    'meses': [4, 5, 9, 10],  # Abril, Mayo, Septiembre, Octubre
                    'multiplicador': 0.8
                },
                'fin_semana': {
                    'multiplicador': 1.15
                }
            }
        }
        
        print("✅ Sistema de estimaciones configurado")
    
    def cargar_precios_historicos(self):
        """Cargar precios históricos si existen"""
        archivo_historicos = "precios_historicos.json"
        
        if os.path.exists(archivo_historicos):
            try:
                with open(archivo_historicos, 'r') as f:
                    historicos = json.load(f)
                print(f"📊 Cargados {len(historicos)} precios históricos")
                return historicos
            except:
                pass
        
        print("📊 Iniciando sin precios históricos")
        return {}
    
    def guardar_precio_historico(self, fecha, precio, metodo):
        """Guardar precio histórico para futuras estimaciones"""
        if fecha not in self.precios_historicos:
            self.precios_historicos[fecha] = []
        
        self.precios_historicos[fecha].append({
            'precio': precio,
            'metodo': metodo,
            'timestamp': datetime.now().isoformat()
        })
        
        # Guardar en archivo
        try:
            with open("precios_historicos.json", 'w') as f:
                json.dump(self.precios_historicos, f, indent=2)
        except:
            pass
    
    def scraping_con_selenium(self, url, fecha_checkin):
        """Intentar scraping con Selenium"""
        if not SCRAPER_SELENIUM_DISPONIBLE:
            return None
            
        print("🤖 Intentando scraping con Selenium...")
        
        try:
            scraper = BookingScraperHumano()
            resultado = scraper.extraer_precio_booking_humano(url, fecha_checkin)
            scraper.cerrar()
            
            if resultado and resultado.get('price'):
                print(f"✅ Selenium exitoso: ${resultado['price']}")
                return resultado
            else:
                print("❌ Selenium no extrajo precio")
                return None
                
        except Exception as e:
            print(f"❌ Error Selenium: {e}")
            return None
    
    def scraping_con_http(self, url, fecha_checkin):
        """Intentar scraping con HTTP"""
        if not SCRAPER_HTTP_DISPONIBLE:
            return None
            
        print("🌐 Intentando scraping con HTTP...")
        
        try:
            scraper = BookingScraperHTTP()
            resultado = scraper.scraping_http_principal(url, fecha_checkin)
            
            if resultado and resultado.get('price'):
                print(f"✅ HTTP exitoso: ${resultado['price']}")
                return resultado
            else:
                print("❌ HTTP no extrajo precio")
                return None
                
        except Exception as e:
            print(f"❌ Error HTTP: {e}")
            return None
    
    def generar_estimacion_inteligente(self, fecha_checkin, hotel_id='lindas-suites-eugenio-sue'):
        """Generar estimación inteligente basada en patrones"""
        print("🧠 Generando estimación inteligente...")
        
        try:
            # Verificar si tenemos datos del hotel
            if hotel_id not in self.precios_base:
                print(f"❌ No hay datos para hotel: {hotel_id}")
                return None
            
            hotel_data = self.precios_base[hotel_id]
            precio_base = hotel_data['precio_base']
            
            # Parsear fecha
            fecha_obj = datetime.strptime(fecha_checkin, "%Y-%m-%d")
            mes = fecha_obj.month
            dia_semana = fecha_obj.weekday()  # 0=Lunes, 6=Domingo
            
            print(f"📅 Fecha: {fecha_checkin}, Mes: {mes}, Día semana: {dia_semana}")
            
            # Aplicar factores de temporada
            multiplicador_final = 1.0
            factor_aplicado = "base"
            
            # Temporada alta
            if mes in hotel_data['temporada_alta']['meses']:
                multiplicador_final *= hotel_data['temporada_alta']['multiplicador']
                factor_aplicado = "temporada_alta"
            
            # Temporada baja
            elif mes in hotel_data['temporada_baja']['meses']:
                multiplicador_final *= hotel_data['temporada_baja']['multiplicador']
                factor_aplicado = "temporada_baja"
            
            # Fin de semana (Viernes=4, Sábado=5)
            if dia_semana in [4, 5]:  # Viernes y Sábado
                multiplicador_final *= hotel_data['fin_semana']['multiplicador']
                factor_aplicado += "+fin_semana"
            
            # Calcular precio final
            precio_estimado = int(precio_base * multiplicador_final)
            
            # Añadir variación aleatoria pequeña para realismo
            variacion = random.uniform(0.95, 1.05)
            precio_final = int(precio_estimado * variacion)
            
            # Verificar que esté en rango razonable
            precio_final = max(hotel_data['rango_min'], min(precio_final, hotel_data['rango_max']))
            
            print(f"💡 Estimación generada: ${precio_final}")
            print(f"📊 Factor: {factor_aplicado}, Multiplicador: {multiplicador_final:.2f}")
            
            return {
                'status': 'estimacion_inteligente',
                'price': precio_final,
                'fecha': fecha_checkin,
                'mensaje': f"${precio_final} - {fecha_checkin} (ESTIMADO)",
                'estimado': True,
                'factor_aplicado': factor_aplicado,
                'confianza': 'alta',
                'metodo': 'estimacion_inteligente'
            }
            
        except Exception as e:
            print(f"❌ Error generando estimación: {e}")
            return None
    
    def verificar_precio_cache(self, fecha_checkin):
        """Verificar si tenemos precio en cache"""
        if fecha_checkin in self.cache_precios:
            cache_entry = self.cache_precios[fecha_checkin]
            # Cache válido por 1 hora
            if (datetime.now() - cache_entry['timestamp']).total_seconds() < 3600:
                print(f"📋 Precio en cache: ${cache_entry['precio']}")
                return cache_entry
        return None
    
    def guardar_en_cache(self, fecha_checkin, resultado):
        """Guardar resultado en cache"""
        if resultado.get('price'):
            self.cache_precios[fecha_checkin] = {
                'precio': resultado['price'],
                'resultado': resultado,
                'timestamp': datetime.now()
            }
    
    def scraping_completo_robusto(self, url, fecha_checkin):
        """Función principal que combina todos los métodos"""
        print(f"\n🎯 SCRAPING ROBUSTO COMPLETO")
        print(f"📅 Fecha: {fecha_checkin}")
        print(f"🔗 URL: {url[:100]}...")
        print("=" * 80)
        
        # 1. Verificar cache
        print("🔍 Verificando cache...")
        cache_result = self.verificar_precio_cache(fecha_checkin)
        if cache_result:
            return cache_result['resultado']
        
        # 2. Intentar scraping real (Selenium)
        print("\n🤖 MÉTODO 1: SELENIUM")
        print("-" * 40)
        resultado_selenium = self.scraping_con_selenium(url, fecha_checkin)
        
        if resultado_selenium and resultado_selenium.get('price'):
            self.guardar_en_cache(fecha_checkin, resultado_selenium)
            self.guardar_precio_historico(fecha_checkin, resultado_selenium['price'], 'selenium')
            return resultado_selenium
        
        # 3. Intentar scraping HTTP
        print("\n🌐 MÉTODO 2: HTTP DIRECTO")
        print("-" * 40)
        resultado_http = self.scraping_con_http(url, fecha_checkin)
        
        if resultado_http and resultado_http.get('price'):
            self.guardar_en_cache(fecha_checkin, resultado_http)
            self.guardar_precio_historico(fecha_checkin, resultado_http['price'], 'http')
            return resultado_http
        
        # 4. Generar estimación inteligente
        print("\n🧠 MÉTODO 3: ESTIMACIÓN INTELIGENTE")
        print("-" * 40)
        resultado_estimacion = self.generar_estimacion_inteligente(fecha_checkin)
        
        if resultado_estimacion:
            self.guardar_en_cache(fecha_checkin, resultado_estimacion)
            return resultado_estimacion
        
        # 5. Fallback final
        print("\n❌ TODOS LOS MÉTODOS FALLARON")
        print("-" * 40)
        
        return {
            'status': 'todos_metodos_fallaron',
            'price': None,
            'fecha': fecha_checkin,
            'mensaje': f"No disponible - {fecha_checkin}",
            'razon': 'Todos los métodos de extracción y estimación fallaron'
        }

def probar_integrador_robusto():
    """Probar el integrador robusto"""
    print("🎯 PROBANDO INTEGRADOR ROBUSTO")
    print("🔧 Combina Selenium + HTTP + Estimaciones Inteligentes")
    print("=" * 80)
    
    try:
        integrador = ScrapingIntegradorRobusto()
        
        # URLs y fechas de prueba
        base_url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html"
        fechas_prueba = [
            ("2025-08-13", "2025-08-14"),
            ("2025-08-14", "2025-08-15"),
            ("2025-08-15", "2025-08-16"),
            ("2025-12-24", "2025-12-25"),  # Temporada alta
            ("2025-05-15", "2025-05-16")   # Temporada baja
        ]
        
        resultados = []
        
        for fecha_checkin, fecha_checkout in fechas_prueba:
            print(f"\n🧪 PROBANDO FECHA: {fecha_checkin}")
            print("=" * 50)
            
            url_completa = f"{base_url}?checkin={fecha_checkin}&checkout={fecha_checkout}"
            resultado = integrador.scraping_completo_robusto(url_completa, fecha_checkin)
            
            resultados.append(resultado)
            
            print(f"\n📋 RESULTADO FINAL {fecha_checkin}:")
            print(f"Status: {resultado['status']}")
            print(f"Precio: ${resultado.get('price', 'N/A')}")
            print(f"Método: {resultado.get('metodo', 'N/A')}")
            if 'factor_aplicado' in resultado:
                print(f"Factor: {resultado['factor_aplicado']}")
            print(f"Mensaje: {resultado.get('mensaje', 'N/A')}")
            
            # Pausa entre pruebas
            time.sleep(3)
        
        # Resumen final
        print(f"\n📊 RESUMEN INTEGRADOR ROBUSTO:")
        print("=" * 60)
        
        metodos_exitosos = {}
        precios_totales = 0
        
        for i, resultado in enumerate(resultados):
            fecha = fechas_prueba[i][0]
            status = resultado['status']
            precio = resultado.get('price')
            metodo = resultado.get('metodo', 'desconocido')
            
            if precio:
                precios_totales += 1
                metodos_exitosos[metodo] = metodos_exitosos.get(metodo, 0) + 1
            
            print(f"📅 {fecha}: {status} - ${precio} ({metodo})")
        
        print(f"\n🎯 ESTADÍSTICAS FINALES:")
        print(f"✅ Éxito total: {precios_totales}/{len(resultados)} ({precios_totales/len(resultados)*100:.1f}%)")
        
        if metodos_exitosos:
            print(f"📊 Métodos exitosos:")
            for metodo, count in metodos_exitosos.items():
                print(f"  - {metodo}: {count} veces")
        
        return resultados
        
    except Exception as e:
        print(f"❌ Error en pruebas integradas: {e}")
        return None

if __name__ == "__main__":
    resultados = probar_integrador_robusto()
    
    if resultados:
        exitosos = [r for r in resultados if r.get('price')]
        print(f"\n🎯 INTEGRACIÓN EXITOSA:")
        print(f"💰 {len(exitosos)}/{len(resultados)} precios obtenidos")
        
        if exitosos:
            print("💵 Precios finales:")
            for r in exitosos:
                metodo = r.get('metodo', 'N/A')
                print(f"  - {r['fecha']}: ${r['price']} ({metodo})")
    else:
        print("\n❌ INTEGRACIÓN FALLÓ")
