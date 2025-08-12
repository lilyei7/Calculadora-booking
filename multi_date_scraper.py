#!/usr/bin/env python3
"""
Sistema de scraping automático de múltiples fechas para hoteles
Desglose automático de fechas y scraping simultáneo
"""

import requests
import json
import re
from datetime import datetime, timedelta
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from hotel_price_scraper import HotelPriceScraper

class MultiDateHotelScraper:
    def __init__(self):
        self.results = []
        self.lock = threading.Lock()
        
    def extract_dates_from_url(self, url):
        """
        Extrae las fechas checkin y checkout de una URL de Booking.com
        """
        try:
            parsed_url = urlparse(url)
            params = parse_qs(parsed_url.query)
            
            checkin_str = params.get('checkin', [None])[0]
            checkout_str = params.get('checkout', [None])[0]
            
            if checkin_str and checkout_str:
                checkin = datetime.strptime(checkin_str, '%Y-%m-%d')
                checkout = datetime.strptime(checkout_str, '%Y-%m-%d')
                
                print(f"📅 Fechas detectadas en URL:")
                print(f"   Check-in: {checkin.strftime('%d/%m/%Y')}")
                print(f"   Check-out: {checkout.strftime('%d/%m/%Y')}")
                
                return checkin, checkout
            else:
                print("❌ No se encontraron fechas en la URL")
                return None, None
                
        except Exception as e:
            print(f"❌ Error extrayendo fechas: {e}")
            return None, None
    
    def generate_date_range_urls(self, base_url, start_date, days=20):
        """
        Genera URLs para un rango de días a partir de la fecha inicial
        """
        urls = []
        
        print(f"🔗 Generando URLs para {days} días a partir del {start_date.strftime('%d/%m/%Y')}...")
        
        # Parsear la URL base
        parsed_url = urlparse(base_url)
        base_params = parse_qs(parsed_url.query)
        
        for i in range(days):
            checkin_date = start_date + timedelta(days=i)
            checkout_date = checkin_date + timedelta(days=1)  # Una noche
            
            # Crear nuevos parámetros con las fechas actualizadas
            new_params = base_params.copy()
            new_params['checkin'] = [checkin_date.strftime('%Y-%m-%d')]
            new_params['checkout'] = [checkout_date.strftime('%Y-%m-%d')]
            
            # Convertir parámetros a formato correcto
            clean_params = {}
            for key, value in new_params.items():
                if isinstance(value, list) and len(value) > 0:
                    clean_params[key] = value[0]
                else:
                    clean_params[key] = value
            
            # Reconstruir la URL
            new_query = urlencode(clean_params, doseq=True)
            new_url = urlunparse((
                parsed_url.scheme,
                parsed_url.netloc,
                parsed_url.path,
                parsed_url.params,
                new_query,
                parsed_url.fragment
            ))
            
            urls.append({
                'fecha': checkin_date.strftime('%d/%m/%Y'),
                'fecha_checkout': checkout_date.strftime('%d/%m/%Y'),
                'url': new_url
            })
        
        print(f"✅ {len(urls)} URLs generadas exitosamente")
        return urls
    
    def scrape_single_date(self, url_info, hotel_name, margen_porcentaje=25):
        """
        Hace scraping de una fecha específica
        """
        fecha = url_info['fecha']
        url = url_info['url']
        
        try:
            print(f"🔍 Scrapeando {hotel_name} para {fecha}...")
            
            # Crear scraper para esta URL
            scraper = HotelPriceScraper(url)
            
            # Hacer request
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            # Extraer precio
            precio_original = scraper.extract_price_from_page(response.text)
            
            # Verificar disponibilidad
            availability_info = scraper.check_availability(response.text)
            disponible = availability_info.get('disponible', True)
            
            if precio_original and precio_original > 0:
                precio_con_margen = round(precio_original * (1 + margen_porcentaje/100), 2)
                
                result = {
                    'fecha': fecha,
                    'precio_original': precio_original,
                    'precio_con_margen': precio_con_margen,
                    'disponible': disponible,
                    'margen_porcentaje': margen_porcentaje,
                    'url': url,
                    'status': 'success',
                    'hotel': hotel_name
                }
                
                print(f"✅ {fecha}: ${precio_original} → ${precio_con_margen} ({'Disponible' if disponible else 'No disponible'})")
                
            else:
                result = {
                    'fecha': fecha,
                    'precio_original': None,
                    'precio_con_margen': None,
                    'disponible': disponible,
                    'margen_porcentaje': margen_porcentaje,
                    'url': url,
                    'status': 'no_price',
                    'hotel': hotel_name,
                    'error': 'No se pudo extraer precio'
                }
                
                print(f"❌ {fecha}: No se pudo extraer precio ({'Disponible' if disponible else 'No disponible'})")
            
            # Agregar resultado de forma thread-safe
            with self.lock:
                self.results.append(result)
                
            return result
            
        except Exception as e:
            error_result = {
                'fecha': fecha,
                'precio_original': None,
                'precio_con_margen': None,
                'disponible': None,
                'margen_porcentaje': margen_porcentaje,
                'url': url,
                'status': 'error',
                'hotel': hotel_name,
                'error': str(e)
            }
            
            print(f"❌ {fecha}: Error - {e}")
            
            with self.lock:
                self.results.append(error_result)
                
            return error_result
    
    def scrape_multiple_dates_parallel(self, base_url, hotel_name="Hotel", days=20, max_workers=5, margen_porcentaje=25):
        """
        Hace scraping de múltiples fechas de forma simultánea
        """
        print("🚀 INICIANDO SCRAPING MULTI-FECHA")
        print("=" * 60)
        print(f"🏨 Hotel: {hotel_name}")
        print(f"📅 Días a procesar: {days}")
        print(f"🔄 Workers simultáneos: {max_workers}")
        print(f"📈 Margen: {margen_porcentaje}%")
        print("=" * 60)
        
        # Extraer fechas de la URL base
        start_date, _ = self.extract_dates_from_url(base_url)
        
        if not start_date:
            print("❌ No se pudieron extraer fechas de la URL")
            return []
        
        # Generar URLs para múltiples fechas
        date_urls = self.generate_date_range_urls(base_url, start_date, days)
        
        # Resetear resultados
        self.results = []
        
        # Procesar en paralelo
        print(f"\n🔄 Iniciando scraping simultáneo con {max_workers} workers...")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Enviar tareas
            future_to_date = {
                executor.submit(self.scrape_single_date, url_info, hotel_name, margen_porcentaje): url_info['fecha']
                for url_info in date_urls
            }
            
            # Procesar resultados conforme van llegando
            completed = 0
            for future in as_completed(future_to_date):
                completed += 1
                fecha = future_to_date[future]
                
                try:
                    result = future.result()
                    progress = (completed / len(date_urls)) * 100
                    print(f"📊 Progreso: {completed}/{len(date_urls)} ({progress:.1f}%) - {fecha} completado")
                    
                except Exception as e:
                    print(f"❌ Error procesando {fecha}: {e}")
        
        print(f"\n✅ Scraping completado: {len(self.results)} resultados obtenidos")
        return self.results
    
    def save_results_to_database(self, hotel_id, results):
        """
        Guarda los resultados en la base de datos
        """
        try:
            from database_manager import HotelPriceDatabase
            db = HotelPriceDatabase()
            
            saved_count = 0
            
            for result in results:
                if result['status'] == 'success' and result['precio_original']:
                    db.insert_price(
                        hotel_id=hotel_id,
                        precio_original=result['precio_original'],
                        precio_con_margen=result['precio_con_margen'],
                        disponible=result['disponible'],
                        url=result['url']
                    )
                    saved_count += 1
            
            print(f"💾 {saved_count} registros guardados en la base de datos")
            return saved_count
            
        except Exception as e:
            print(f"❌ Error guardando en base de datos: {e}")
            return 0
    
    def print_summary(self, results):
        """
        Imprime un resumen de los resultados
        """
        print("\n" + "="*80)
        print("📊 RESUMEN DE RESULTADOS")
        print("="*80)
        
        successful = [r for r in results if r['status'] == 'success']
        no_price = [r for r in results if r['status'] == 'no_price']
        errors = [r for r in results if r['status'] == 'error']
        
        print(f"✅ Exitosos: {len(successful)}")
        print(f"⚠️ Sin precio: {len(no_price)}")
        print(f"❌ Errores: {len(errors)}")
        print(f"📅 Total procesado: {len(results)} fechas")
        
        if successful:
            precios_originales = [r['precio_original'] for r in successful]
            precios_con_margen = [r['precio_con_margen'] for r in successful]
            
            print(f"\n💰 ESTADÍSTICAS DE PRECIOS:")
            print(f"   Precio mínimo: ${min(precios_originales)} → ${min(precios_con_margen)}")
            print(f"   Precio máximo: ${max(precios_originales)} → ${max(precios_con_margen)}")
            print(f"   Precio promedio: ${sum(precios_originales)/len(precios_originales):.2f} → ${sum(precios_con_margen)/len(precios_con_margen):.2f}")
        
        print(f"\n📋 DETALLE POR FECHA:")
        print("-" * 80)
        print(f"{'Fecha':<12} {'Precio Orig.':<12} {'Precio +25%':<12} {'Estado':<15} {'Disponible'}")
        print("-" * 80)
        
        for result in results:
            fecha = result['fecha']
            precio_orig = f"${result['precio_original']:.2f}" if result['precio_original'] else "N/A"
            precio_margen = f"${result['precio_con_margen']:.2f}" if result['precio_con_margen'] else "N/A"
            status = result['status']
            disponible = "Sí" if result['disponible'] else "No" if result['disponible'] is not None else "?"
            
            print(f"{fecha:<12} {precio_orig:<12} {precio_margen:<12} {status:<15} {disponible}")


def test_multi_date_scraper():
    """
    Función de prueba para el scraper multi-fecha
    """
    # URL de ejemplo con fechas específicas
    test_url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html?aid=2311236&label=es-mx-booking-desktop-0fsZRFl8FBmL0WPvvclzKwS652829001763%3Apl%3Ata%3Ap1%3Ap2%3Aac%3Aap%3Aneg%3Afi%3Atikwd-65526620%3Alp9129474%3Ali%3Adec%3Adm&sid=ddf6808730ba8dea49db2b916b4949ed&all_sr_blocks=1094337804_382345096_2_0_0_785724&checkin=2025-08-12&checkout=2025-08-13&dest_id=-1658079&dest_type=city&dist=0&group_adults=2&group_children=0&hapos=1&highlighted_blocks=1094337804_382345096_2_0_0_785724&hpos=1&matching_block_id=1094337804_382345096_2_0_0_785724&no_rooms=1&req_adults=2&req_children=0&room1=A%2CA&sb_price_type=total&sr_order=popularity&sr_pri_blocks=1094337804_382345096_2_0_0_785724_79200&srepoch=1754867655&srpvid=637f455a1ae69863b1c84f9099d2d065&type=total&ucfs=1&"
    
    # Crear scraper
    scraper = MultiDateHotelScraper()
    
    # Ejecutar scraping multi-fecha
    results = scraper.scrape_multiple_dates_parallel(
        base_url=test_url,
        hotel_name="Lindas Suites Eugenio Sué",
        days=10,  # Procesar 10 días
        max_workers=3,  # 3 workers simultáneos
        margen_porcentaje=25
    )
    
    # Mostrar resumen
    scraper.print_summary(results)
    
    # Guardar en base de datos (opcional)
    # scraper.save_results_to_database("hotel_lindas", results)
    
    return results


if __name__ == "__main__":
    test_multi_date_scraper()
