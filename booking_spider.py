#!/usr/bin/env python3
"""
Spider de Scrapy para extraer precios de Booking.com de forma eficiente
Mucho más rápido y robusto que el sistema actual
"""
import scrapy
import re
import json
from datetime import datetime, timedelta
from urllib.parse import urlencode
import sqlite3
import os

class BookingSpider(scrapy.Spider):
    name = 'booking_prices'
    allowed_domains = ['booking.com']
    
    # Configuración anti-bloqueo
    custom_settings = {
        'DOWNLOAD_DELAY': 1,  # Pausa entre requests
        'RANDOMIZE_DOWNLOAD_DELAY': True,  # Randomizar delay
        'CONCURRENT_REQUESTS': 3,  # Requests simultáneos 
        'CONCURRENT_REQUESTS_PER_DOMAIN': 2,  # Por dominio
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'ROBOTSTXT_OBEY': False,  # No seguir robots.txt
        'COOKIES_ENABLED': True,
        'AUTOTHROTTLE_ENABLED': True,  # Auto-ajustar velocidad
        'AUTOTHROTTLE_START_DELAY': 1,
        'AUTOTHROTTLE_MAX_DELAY': 5,
        'AUTOTHROTTLE_TARGET_CONCURRENCY': 2.0,
        'HTTPCACHE_ENABLED': False,  # No usar cache para datos actuales
    }
    
    def __init__(self, hotel_data=None, days=20, *args, **kwargs):
        super(BookingSpider, self).__init__(*args, **kwargs)
        self.hotel_data = json.loads(hotel_data) if hotel_data else []
        self.days = int(days) if days else 20
        self.results = []
        self.db_path = 'hoteles_precios.db'
        
        # Headers adicionales anti-detección
        self.headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    def start_requests(self):
        """Genera todas las URLs a scrapear"""
        for hotel in self.hotel_data:
            hotel_url = hotel.get('url', '')
            hotel_id = hotel.get('id', '')
            hotel_name = hotel.get('nombre', 'Hotel Desconocido')
            
            for day in range(1, self.days + 1):
                checkin_date = (datetime.now() + timedelta(days=day)).strftime('%Y-%m-%d')
                checkout_date = (datetime.now() + timedelta(days=day+1)).strftime('%Y-%m-%d')
                
                # Construir URL con parámetros
                params = {
                    'checkin': checkin_date,
                    'checkout': checkout_date,
                    'group_adults': '2',
                    'no_rooms': '1',
                    'group_children': '0'
                }
                
                if '?' in hotel_url:
                    full_url = f"{hotel_url}&{urlencode(params)}"
                else:
                    full_url = f"{hotel_url}?{urlencode(params)}"
                
                yield scrapy.Request(
                    url=full_url,
                    headers=self.headers,
                    callback=self.parse_price,
                    meta={
                        'hotel_id': hotel_id,
                        'hotel_name': hotel_name,
                        'hotel_url': hotel_url,
                        'checkin_date': checkin_date,
                        'day_number': day,
                        'total_days': self.days
                    },
                    dont_filter=True  # Permitir URLs duplicadas
                )
    
    def parse_price(self, response):
        """Extrae el precio de la página de Booking.com"""
        hotel_id = response.meta['hotel_id']
        hotel_name = response.meta['hotel_name']
        checkin_date = response.meta['checkin_date']
        day_number = response.meta['day_number']
        total_days = response.meta['total_days']
        
        print(f"🔍 Scrapeando {hotel_name} - Día {day_number}/{total_days} ({checkin_date})")
        
        # Múltiples selectores para diferentes formatos de precio
        price_selectors = [
            '.prco-valign-middle-helper::text',
            '.bui-price-display__value::text',
            '.bui-f-font-headline::text',
            '.fcab3ed991.bd73d13072::text',
            '.bui-price-display__value::text',
            '[data-testid="price-and-discounted-price"] .sr_simple_card_real_price::text',
            '.sr_simple_card_real_price::text',
            '.bui-price-display__original::text',
            '.prco-price-value::text'
        ]
        
        price = None
        price_text = ""
        
        # Intentar diferentes selectores
        for selector in price_selectors:
            price_elements = response.css(selector).getall()
            if price_elements:
                for element in price_elements:
                    if element and any(char.isdigit() for char in element):
                        price_text = element.strip()
                        break
                if price_text:
                    break
        
        # Extraer número del precio
        if price_text:
            # Buscar números en el texto
            numbers = re.findall(r'[\d,]+\.?\d*', price_text.replace(',', ''))
            if numbers:
                try:
                    price = float(numbers[-1])  # Tomar el último número (suele ser el precio final)
                except ValueError:
                    price = None
        
        # Si no encontró precio, intentar con texto alternativo
        if not price:
            # Buscar en todo el HTML precios típicos mexicanos
            body_text = response.text
            mxn_patterns = [
                r'MXN\s*[\$]?[\s]*([0-9,]+\.?[0-9]*)',
                r'[\$]\s*([0-9,]+\.?[0-9]*)\s*MXN',
                r'price["\s]*:[\s]*([0-9,]+\.?[0-9]*)',
                r'amount["\s]*:[\s]*([0-9,]+\.?[0-9]*)'
            ]
            
            for pattern in mxn_patterns:
                matches = re.findall(pattern, body_text, re.IGNORECASE)
                if matches:
                    try:
                        price = float(matches[0].replace(',', ''))
                        break
                    except ValueError:
                        continue
        
        # Determinar estado
        if price and price > 0:
            status = 'precio_disponible'
            disponible = True
            mensaje = f"${price} MXN - {checkin_date} (Scrapy)"
        else:
            # Verificar si el hotel no está disponible
            no_availability_indicators = [
                'no availability', 'no rooms available', 'sold out',
                'no disponible', 'sin disponibilidad', 'agotado'
            ]
            
            body_lower = response.text.lower()
            if any(indicator in body_lower for indicator in no_availability_indicators):
                status = 'fecha_no_disponible'
                disponible = False
                precio = 0
                mensaje = f"Sin disponibilidad - {checkin_date}"
            else:
                status = 'precio_no_extraible'
                disponible = False
                price = 0
                mensaje = f"Precio no detectado - {checkin_date}"
        
        # Guardar resultado
        result = {
            'hotel_id': hotel_id,
            'hotel_name': hotel_name,
            'precio_original': price or 0,
            'fecha_checkin': checkin_date,
            'disponible': disponible,
            'status': status,
            'mensaje': mensaje,
            'day_number': day_number,
            'total_days': total_days
        }
        
        self.results.append(result)
        
        # Log del resultado
        if price:
            print(f"✅ {hotel_name} - {checkin_date}: ${price} MXN")
        else:
            print(f"❌ {hotel_name} - {checkin_date}: {mensaje}")
        
        yield result
    
    def closed(self, reason):
        """Se ejecuta cuando termina el spider"""
        print(f"\n🎉 Scrapy Spider completado!")
        print(f"📊 Total extraídos: {len(self.results)} precios")
        print(f"📈 Reason: {reason}")
        
        # Guardar resultados en base de datos
        self.save_to_database()
    
    def save_to_database(self):
        """Guarda los resultados en la base de datos"""
        if not self.results:
            print("⚠️ No hay resultados para guardar")
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Cargar configuración para margen
            margen = 25  # Por defecto
            try:
                with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    margen = config.get('configuracion_global', {}).get('margen_ganancia', 25)
            except:
                pass
            
            guardados = 0
            for result in self.results:
                if result['precio_original'] > 0:
                    precio_con_margen = result['precio_original'] * (1 + margen / 100)
                    
                    cursor.execute('''
                    INSERT INTO precios_historicos 
                    (hotel_id, hotel_name, precio_original, precio_con_margen, 
                     url, fecha_checkin, disponible, fecha_obtencion)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        result['hotel_id'],
                        result['hotel_name'],
                        result['precio_original'],
                        precio_con_margen,
                        '',  # URL se puede agregar después
                        result['fecha_checkin'],
                        result['disponible'],
                        datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    ))
                    guardados += 1
            
            conn.commit()
            conn.close()
            
            print(f"✅ Guardados {guardados} precios en base de datos")
            
        except Exception as e:
            print(f"❌ Error guardando en BD: {e}")


def run_scrapy_spider(hotel_data, days=20):
    """Función para ejecutar el spider desde Flask"""
    from scrapy.crawler import CrawlerProcess
    from twisted.internet import defer
    import threading
    
    def run_spider():
        process = CrawlerProcess()
        process.crawl(BookingSpider, hotel_data=json.dumps(hotel_data), days=days)
        process.start()
    
    # Ejecutar en hilo separado para no bloquear Flask
    spider_thread = threading.Thread(target=run_spider, daemon=True)
    spider_thread.start()
    
    return {
        'success': True,
        'message': f'Scrapy spider iniciado para {len(hotel_data)} hoteles x {days} días',
        'total_operations': len(hotel_data) * days
    }

if __name__ == "__main__":
    # Prueba independiente
    hotel_test = [{
        'id': 'hotel_1',
        'nombre': 'Lindas Suites Eugenio Sue',
        'url': 'https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html'
    }]
    
    result = run_scrapy_spider(hotel_test, days=3)
    print(result)
