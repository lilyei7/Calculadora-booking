import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime, timedelta
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
import time
import csv
import json

class HotelPriceScraper:
    def __init__(self, base_url):
        """
        Inicializa el scraper con la URL base del hotel
        """
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        
    def parse_url(self, url):
        """
        Parsea la URL para extraer los parámetros
        """
        parsed_url = urlparse(url)
        params = parse_qs(parsed_url.query)
        
        # Convertir listas de un elemento a valores únicos
        for key, value in params.items():
            if isinstance(value, list) and len(value) == 1:
                params[key] = value[0]
                
        return parsed_url, params
    
    def build_url_for_date(self, checkin_date, checkout_date):
        """
        Construye una nueva URL con las fechas especificadas
        """
        parsed_url, params = self.parse_url(self.base_url)
        
        # Actualizar las fechas
        params['checkin'] = checkin_date.strftime('%Y-%m-%d')
        params['checkout'] = checkout_date.strftime('%Y-%m-%d')
        
        # Reconstruir la query string
        query_string = urlencode(params, doseq=True)
        
        # Reconstruir la URL completa
        new_url = urlunparse((
            parsed_url.scheme,
            parsed_url.netloc,
            parsed_url.path,
            parsed_url.params,
            query_string,
            parsed_url.fragment
        ))
        
        return new_url
    
    def extract_price_from_page(self, html_content):
        """
        Extrae el precio de la página HTML con selectores mejorados para Booking.com
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Selectores específicos para Booking.com (actualizados para 2025)
        booking_selectors = [
            # Selector que funcionó para "Lindas Suites" - PRIORIDAD MÁXIMA
            '[data-testid="price-and-discounted-price"]',
            # Otros selectores modernos de Booking.com
            '.bui-price-display__value',
            '[data-testid="price"]',
            '[data-testid="price-span"]',
            '.hprt-price-price',
            '.sr-room__price',
            '.priceblock_price',
            '.bui-u-sr-only + .bui-price-display__value',
            '.property-view__price-display .bui-price-display__value',
            '.hprt-table .bui-price-display__value',
            # Selectores de tabla de habitaciones
            '.hprt-table-cell-price .bui-price-display__value',
            '.js-hprt-table-cell-price .bui-price-display__value',
            '.sr-card__price .bui-price-display__value',
            # Selectores de precios generales
            '.price',
            '.sr_price_wrap',
            '.bui-price-display',
            '.priceblock_dealprice',
            '.prco-valign-middle-helper',
            '.bui-price-display__original'
        ]
        
        price = None
        
        print(f"🔍 Buscando precios en página de {len(html_content)} caracteres...")
        
        # Primero buscar con selectores específicos
        for selector in booking_selectors:
            price_elements = soup.select(selector)
            print(f"   Selector '{selector}' → {len(price_elements)} elementos")
            
            if price_elements:
                for i, element in enumerate(price_elements[:5]):  # Solo revisar primeros 5
                    text = element.get_text(strip=True)
                    print(f"      Elemento {i+1}: '{text}'")
                    
                    # Extraer números del texto usando regex más agresivo
                    numbers = re.findall(r'[\d,]+', text)
                    
                    for number_str in numbers:
                        try:
                            # Convertir a número
                            clean_number = number_str.replace(',', '')
                            price_candidate = int(clean_number)
                            
                            # Validar que sea un precio razonable (entre 100 y 50000)
                            if 100 <= price_candidate <= 50000:
                                print(f"✅ PRECIO VÁLIDO encontrado: ${price_candidate}")
                                return float(price_candidate)
                        except ValueError:
                            continue
        
        # Búsqueda más amplia por patrones de precio si selectores fallan
        print("🔍 Búsqueda amplia por patrones de precio...")
        
        # Buscar patrones como "MXN 792", "$792", "792 MXN", etc.
        price_patterns = [
            r'MXN\s*(\d{1,3}(?:,\d{3})*)',
            r'\$\s*(\d{1,3}(?:,\d{3})*)',
            r'(\d{1,3}(?:,\d{3})*)\s*MXN',
            r'(\d{1,3}(?:,\d{3})*)\s*pesos',
            r'Precio[\s:]*(\d{1,3}(?:,\d{3})*)',
            r'(\d{1,3}(?:,\d{3})*)\s*por\s*noche'
        ]
        
        page_text = soup.get_text()
        
        for pattern in price_patterns:
            matches = re.findall(pattern, page_text, re.IGNORECASE)
            print(f"   Patrón '{pattern}' → {len(matches)} coincidencias")
            
            for match in matches:
                try:
                    clean_price = match.replace(',', '')
                    price_candidate = int(clean_price)
                    
                    if 100 <= price_candidate <= 50000:
                        print(f"✅ PRECIO encontrado por patrón: ${price_candidate}")
                        return float(price_candidate)
                except ValueError:
                    continue
        
        print("❌ No se pudo extraer precio de la página")
        return None

    def check_availability(self, soup_or_html):
        """
        Verifica la disponibilidad del hotel en la página con mejor precisión
        """
        try:
            # Convertir a BeautifulSoup si es necesario
            if isinstance(soup_or_html, str):
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(soup_or_html, 'html.parser')
            else:
                soup = soup_or_html
            
            # Obtener texto completo de la página
            page_text = soup.get_text().lower()
            
            # Primero verificar si hay elementos que indican disponibilidad POSITIVA
            availability_indicators = [
                # Selectores que indican habitaciones disponibles
                '.hprt-table tbody tr',           # Filas de tabla de habitaciones
                '.room-type',                     # Tipos de habitación
                '.bui-price-display',            # Elementos de precio
                '[data-testid="price"]',         # Precios con data-testid
                '.property-card-prices',         # Precios de tarjetas
                '.hprt-cheapest-block',          # Bloque de precio más barato
                '.reservar',                     # Botones de reservar
                '.book-now',                     # Botones book now
                '.available',                    # Elementos marcados como disponibles
            ]
            
            # Contar elementos de disponibilidad
            availability_count = 0
            for selector in availability_indicators:
                elements = soup.select(selector)
                if elements:
                    availability_count += len(elements)
                    print(f"🔍 Encontrados {len(elements)} elementos con selector: {selector}")
            
            # Si hay varios elementos de disponibilidad, probablemente está disponible
            if availability_count >= 1:
                # Verificar que no sean falsos positivos
                false_positive_patterns = [
                    'no rooms available',
                    'no hay habitaciones',
                    'sold out',
                    'agotado',
                    'completamente reservado',
                    'no disponible',
                    'fully booked'
                ]
                
                for pattern in false_positive_patterns:
                    if pattern in page_text:
                        return {
                            'disponible': False,
                            'status': 'unavailable',
                            'mensaje': f'No disponible: {pattern} detectado'
                        }
                
                return {
                    'disponible': True,
                    'status': 'available',
                    'mensaje': f'Hotel disponible ({availability_count} elementos de disponibilidad encontrados)'
                }
            
            # Patrones específicos que indican NO disponibilidad
            unavailable_patterns = [
                'no hay habitaciones disponibles',
                'no rooms available',
                'sin habitaciones',
                'sold out',
                'agotado',
                'fully booked',
                'completamente reservado',
                'no availability',
                'no disponible',
                'no se encontraron resultados',
                'no results found',
                'sin resultados',
                'booking closed',
                'reservas cerradas',
                'no hay disponibilidad'
            ]
            
            # Verificar patrones de no disponibilidad
            for pattern in unavailable_patterns:
                if pattern in page_text:
                    return {
                        'disponible': False,
                        'status': 'unavailable',
                        'mensaje': f'No disponible: {pattern}'
                    }
            
            # Verificar selectores específicos de error/no disponibilidad
            error_selectors = [
                '.bui-banner--error',
                '.sr-usp-overlay--sold-out',
                '.sr-usp-overlay--unavailable',
                '[data-testid="no-availability"]',
                '.no-availability-message',
                '.hp-no-availability'
            ]
            
            for selector in error_selectors:
                if soup.select(selector):
                    return {
                        'disponible': False,
                        'status': 'unavailable',
                        'mensaje': f'No disponible (elemento de error encontrado: {selector})'
                    }
            
            # Si llegamos aquí, verificar si hay contenido de hotel válido
            hotel_content_indicators = [
                '.property',
                '.hotel',
                '.accommodation',
                '.sr-hotel',
                '.property-card',
                '.hprt-table',              # Tabla de habitaciones
                '.room',                    # Habitaciones
                '.price',                   # Precios
                'body'                      # Si hay body, asumimos que hay contenido
            ]
            
            has_hotel_content = False
            for selector in hotel_content_indicators:
                if soup.select(selector):
                    has_hotel_content = True
                    break
            
            if not has_hotel_content:
                return {
                    'disponible': False,
                    'status': 'unavailable',
                    'mensaje': 'No se encontró contenido de hotel válido'
                }
            
            # Si hay contenido de hotel pero no elementos de disponibilidad claros
            # Y no hay patrones de no disponibilidad, asumir disponible
            return {
                'disponible': True,
                'status': 'available',
                'mensaje': 'Hotel probablemente disponible (no se encontraron indicadores de no disponibilidad)'
            }
            
        except Exception as e:
            return {
                'disponible': None,
                'status': 'error',
                'mensaje': f'Error verificando disponibilidad: {str(e)}'
            }
    
    def scrape_price_for_date(self, checkin_date, checkout_date):
        """
        Obtiene el precio para una fecha específica
        """
        url = self.build_url_for_date(checkin_date, checkout_date)
        
        try:
            print(f"Obteniendo precio para {checkin_date.strftime('%d/%m/%Y')}...")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Verificar disponibilidad primero
            availability_info = self.check_availability(soup)
            
            # Extraer precio
            price = self.extract_price_from_page(response.text) if availability_info['disponible'] else None
            
            if not availability_info['disponible']:
                print(f"❌ {availability_info['mensaje']} para {checkin_date.strftime('%d/%m/%Y')}")
                return {
                    'fecha': checkin_date.strftime('%d/%m/%Y'),
                    'precio_original': None,
                    'url': url,
                    'status': 'no_availability',
                    'availability_status': availability_info['status'],
                    'status_mensaje': availability_info['mensaje']
                }
            
            # Si hay disponibilidad, verificar si se encontró precio
            if price and price > 0:
                print(f"✅ Precio encontrado: ${price:.2f}")
                return {
                    'fecha': checkin_date.strftime('%d/%m/%Y'),
                    'precio_original': price,
                    'url': url,
                    'status': 'success',
                    'availability_status': availability_info['status'],
                    'status_mensaje': availability_info['mensaje']
                }
            else:
                print(f"⚠️ Disponible pero no se pudo extraer el precio")
                return {
                    'fecha': checkin_date.strftime('%d/%m/%Y'),
                    'precio_original': None,
                    'url': url,
                    'status': 'no_price_found',
                    'availability_status': availability_info['status'],
                    'status_mensaje': 'Disponible pero precio no encontrado'
                }
            
        except requests.RequestException as e:
            print(f"❌ Error al obtener datos para {checkin_date.strftime('%d/%m/%Y')}: {e}")
            return {
                'fecha': checkin_date.strftime('%d/%m/%Y'),
                'precio_original': None,
                'url': url,
                'status': 'error',
                'availability_status': 'unknown',
                'status_mensaje': f"Error de conexión: {str(e)}"
            }
    
    def get_status_message(self, status):
        """
        Obtiene un mensaje descriptivo para cada estado
        """
        messages = {
            'success': 'Precio obtenido exitosamente',
            'no_availability': 'No hay disponibilidad para esta fecha',
            'no_rooms_found': 'No se encontraron habitaciones',
            'no_price_found': 'No se pudo extraer el precio',
            'error': 'Error al consultar la página'
        }
        return messages.get(status, f'Estado: {status}')
    
    def scrape_prices_range(self, start_date, days=20, percentage_increase=25):
        """
        Obtiene precios para un rango de días
        """
        results = []
        
        for i in range(days):
            checkin_date = start_date + timedelta(days=i)
            checkout_date = checkin_date + timedelta(days=1)  # Una noche
            
            result = self.scrape_price_for_date(checkin_date, checkout_date)
            
            # Calcular precio con aumento
            if result['precio_original']:
                result['precio_con_aumento'] = round(result['precio_original'] * (1 + percentage_increase/100), 2)
                result['aumento_porcentaje'] = percentage_increase
            else:
                result['precio_con_aumento'] = None
                result['aumento_porcentaje'] = percentage_increase
            
            results.append(result)
            
            # Pausa entre requests para no sobrecargar el servidor
            time.sleep(2)
        
        return results
    
    def save_results(self, results, filename=None):
        """
        Guarda los resultados en archivos CSV y JSON
        """
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'precios_hotel_{timestamp}'
        
        # Guardar como CSV
        csv_file = f'{filename}.csv'
        if results:
            with open(csv_file, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = results[0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(results)
            print(f"Resultados guardados en: {csv_file}")
        
        # Guardar como JSON
        json_file = f'{filename}.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"Resultados guardados en: {json_file}")
        
        return csv_file, json_file
    
    def print_summary(self, results):
        """
        Imprime un resumen de los resultados
        """
        print("\n" + "="*80)
        print("RESUMEN DE PRECIOS DEL HOTEL")
        print("="*80)
        
        successful_results = [r for r in results if r['precio_original']]
        
        if successful_results:
            print(f"Fechas procesadas exitosamente: {len(successful_results)}")
            print(f"Fechas sin precio: {len(results) - len(successful_results)}")
            
            prices = [r['precio_original'] for r in successful_results]
            prices_with_increase = [r['precio_con_aumento'] for r in successful_results]
            
            print(f"\nPrecio mínimo original: ${min(prices):,.2f}")
            print(f"Precio máximo original: ${max(prices):,.2f}")
            print(f"Precio promedio original: ${sum(prices)/len(prices):,.2f}")
            
            print(f"\nPrecio mínimo con aumento: ${min(prices_with_increase):,.2f}")
            print(f"Precio máximo con aumento: ${max(prices_with_increase):,.2f}")
            print(f"Precio promedio con aumento: ${sum(prices_with_increase)/len(prices_with_increase):,.2f}")
            
            print(f"\nPorcentaje de aumento aplicado: {results[0]['aumento_porcentaje']}%")
        else:
            print("No se pudieron obtener precios para ninguna fecha.")
        
        print("\nDetalle por fecha:")
        print("-" * 80)
        print(f"{'Fecha':<12} {'Precio Original':<15} {'Precio +25%':<15} {'Estado'}")
        print("-" * 80)
        
        for result in results:
            fecha = result['fecha']
            precio_orig = f"${result['precio_original']:,.2f}" if result['precio_original'] else "N/A"
            precio_aumento = f"${result['precio_con_aumento']:,.2f}" if result['precio_con_aumento'] else "N/A"
            status = result['status']
            
            print(f"{fecha:<12} {precio_orig:<15} {precio_aumento:<15} {status}")


def main():
    """
    Función principal
    """
    # URL del hotel Park Inn by Radisson Mazatlán
    hotel_url = "https://www.booking.com/hotel/mx/park-inn-by-radisson-mazatlan.html?ssne=Mazatlán&ssne_untouched=Mazatlán&highlighted_hotels=2692747&ss=Mazatlán&dest_id=-1682941&dest_type=city&hp_avform=1&origin=hp&do_availability_check=1&label=Low_CPA_Spanish_ES_MX_21457804465-3gySAybjCF5lsQI4zf7YzASM637942155005%3Apl%3Ata%3Ap1%3Ap2%3Aac%3Aap%3Aneg%3Afi%3Atidsa-64415475625%3Alp9131956%3Ali%3Adem%3Adm%3Aag21457804465%3Acmp339890305-qNaEQ4%401754106696&aid=318615&lang=es&sb=1&src=hotel&checkin=2025-08-01&checkout=2025-08-02&group_adults=2&no_rooms=1&group_children=0#availability_target"
    
    # Crear el scraper
    scraper = HotelPriceScraper(hotel_url)
    
    # Fecha de inicio (hoy)
    start_date = datetime(2025, 8, 1)  # 01/08/2025
    
    print("Iniciando scraping de precios del hotel...")
    print(f"Fecha de inicio: {start_date.strftime('%d/%m/%Y')}")
    print("Días a procesar: 20")
    print("Aumento porcentual: 25%")
    print("-" * 50)
    
    # Obtener precios para 20 días
    results = scraper.scrape_prices_range(
        start_date=start_date,
        days=20,
        percentage_increase=25
    )
    
    # Mostrar resumen
    scraper.print_summary(results)
    
    # Guardar resultados
    csv_file, json_file = scraper.save_results(results)
    
    print(f"\n¡Proceso completado!")
    print(f"Archivos generados:")
    print(f"- {csv_file}")
    print(f"- {json_file}")


if __name__ == "__main__":
    main()
