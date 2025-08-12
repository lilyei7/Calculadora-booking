#!/usr/bin/env python3
"""
Scraper Asíncrono Mejorado usando requests-html y threading
Más eficiente que el actual y sin conflictos con Flask
"""
import asyncio
import aiohttp
import json
import re
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from urllib.parse import urlencode
import random

class BookingScraperPro:
    def __init__(self):
        self.db_path = 'hoteles_precios.db'
        self.results = []
        self.progreso = {
            'ejecutando': False,
            'total_operaciones': 0,
            'operaciones_completadas': 0,
            'hotel_actual': '',
            'porcentaje': 0,
            'mensaje': 'En espera...',
            'inicio_proceso': None,
            'errores': 0,
            'exitosos': 0
        }
        
        # Headers anti-detección
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    async def extract_price_from_html(self, html_content, hotel_name, checkin_date):
        """Extrae precio del HTML de manera más eficiente"""
        
        # Patrones de precio más específicos para Booking.com
        price_patterns = [
            r'MXN\s*\$?\s*([0-9,]+\.?\d*)',
            r'\$\s*([0-9,]+\.?\d*)\s*MXN',
            r'"price":\s*([0-9,]+\.?\d*)',
            r'"amount":\s*([0-9,]+\.?\d*)',
            r'data-price[^>]*>.*?\$?\s*([0-9,]+\.?\d*)',
            r'prco-price[^>]*>.*?\$?\s*([0-9,]+\.?\d*)',
        ]
        
        # Buscar precio en el HTML
        for pattern in price_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            if matches:
                try:
                    # Limpiar y convertir precio
                    price_str = matches[0].replace(',', '')
                    price = float(price_str)
                    if price > 100:  # Filtro de precios razonables
                        return {
                            'price': price,
                            'status': 'precio_disponible',
                            'message': f"${price} MXN - {checkin_date} (Pro Scraper)"
                        }
                except ValueError:
                    continue
        
        # Verificar disponibilidad
        no_availability_keywords = [
            'no availability', 'no rooms', 'sold out', 'not available',
            'no disponible', 'sin habitaciones', 'agotado'
        ]
        
        html_lower = html_content.lower()
        if any(keyword in html_lower for keyword in no_availability_keywords):
            return {
                'price': 0,
                'status': 'fecha_no_disponible',
                'message': f"Sin disponibilidad - {checkin_date}"
            }
        
        # No se pudo extraer precio
        return {
            'price': 0,
            'status': 'precio_no_extraible',
            'message': f"Precio no detectado - {checkin_date}"
        }
    
    async def scrape_single_url(self, session, hotel_data, checkin_date, day_number, total_days):
        """Scrapea una URL específica de forma asíncrona"""
        hotel_id = hotel_data['id']
        hotel_name = hotel_data['nombre']
        hotel_url = hotel_data['url']
        
        try:
            # Actualizar progreso
            self.progreso['hotel_actual'] = f"{hotel_name} - Día {day_number} ({checkin_date})"
            self.progreso['mensaje'] = f"Scrapeando día {day_number}/{total_days}: {hotel_name}"
            
            # Construir URL con parámetros
            checkout_date = (datetime.strptime(checkin_date, '%Y-%m-%d') + timedelta(days=1)).strftime('%Y-%m-%d')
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
            
            print(f"🔍 Scrapeando: {hotel_name} - {checkin_date}")
            
            # Hacer request asíncrono
            async with session.get(full_url, headers=self.headers) as response:
                if response.status == 200:
                    html_content = await response.text()
                    
                    # Extraer precio
                    price_data = await self.extract_price_from_html(html_content, hotel_name, checkin_date)
                    
                    result = {
                        'hotel_id': hotel_id,
                        'hotel_name': hotel_name,
                        'precio_original': price_data['price'],
                        'fecha_checkin': checkin_date,
                        'disponible': price_data['price'] > 0,
                        'status': price_data['status'],
                        'mensaje': price_data['message'],
                        'url': hotel_url
                    }
                    
                    self.results.append(result)
                    
                    if price_data['price'] > 0:
                        print(f"✅ {hotel_name} - {checkin_date}: ${price_data['price']} MXN")
                        self.progreso['exitosos'] += 1
                    else:
                        print(f"❌ {hotel_name} - {checkin_date}: {price_data['message']}")
                        self.progreso['errores'] += 1
                    
                    # Actualizar progreso
                    self.progreso['operaciones_completadas'] += 1
                    self.progreso['porcentaje'] = int((self.progreso['operaciones_completadas'] / self.progreso['total_operaciones']) * 100)
                    
                    return result
                    
                else:
                    print(f"❌ Error HTTP {response.status} para {hotel_name} - {checkin_date}")
                    self.progreso['errores'] += 1
                    return None
                    
        except Exception as e:
            print(f"❌ Error scrapeando {hotel_name} - {checkin_date}: {e}")
            self.progreso['errores'] += 1
            return None
        
        # Delay aleatorio para evitar bloqueos
        await asyncio.sleep(random.uniform(0.5, 1.5))
    
    async def scrape_hotels_async(self, hotel_list, days=20):
        """Ejecuta scraping asíncrono para múltiples hoteles y días"""
        self.progreso['ejecutando'] = True
        self.progreso['inicio_proceso'] = datetime.now()
        self.progreso['total_operaciones'] = len(hotel_list) * days
        self.progreso['operaciones_completadas'] = 0
        self.progreso['exitosos'] = 0
        self.progreso['errores'] = 0
        
        print(f"🚀 Iniciando Pro Scraper - {len(hotel_list)} hoteles × {days} días = {self.progreso['total_operaciones']} operaciones")
        
        # Configurar sesión asíncrona
        timeout = aiohttp.ClientTimeout(total=30)
        connector = aiohttp.TCPConnector(limit=5, limit_per_host=2)  # Limitar conexiones concurrentes
        
        async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
            tasks = []
            
            # Crear tareas para cada combinación hotel-día
            for hotel in hotel_list:
                for day in range(1, days + 1):
                    checkin_date = (datetime.now() + timedelta(days=day)).strftime('%Y-%m-%d')
                    
                    task = self.scrape_single_url(
                        session, hotel, checkin_date, day, days
                    )
                    tasks.append(task)
            
            # Ejecutar todas las tareas con concurrencia limitada
            semaphore = asyncio.Semaphore(3)  # Máximo 3 requests simultáneos
            
            async def limited_task(task):
                async with semaphore:
                    return await task
            
            limited_tasks = [limited_task(task) for task in tasks]
            await asyncio.gather(*limited_tasks, return_exceptions=True)
        
        # Finalizar progreso
        self.progreso['ejecutando'] = False
        self.progreso['porcentaje'] = 100
        self.progreso['mensaje'] = f"Completado: {self.progreso['exitosos']} exitosos, {self.progreso['errores']} errores"
        
        print(f"🎉 Pro Scraper completado!")
        print(f"📊 Total: {len(self.results)} resultados")
        print(f"✅ Exitosos: {self.progreso['exitosos']}")
        print(f"❌ Errores: {self.progreso['errores']}")
        
        # Guardar en base de datos
        await self.save_to_database()
    
    async def save_to_database(self):
        """Guarda resultados en base de datos"""
        if not self.results:
            print("⚠️ No hay resultados para guardar")
            return
        
        try:
            # Cargar configuración
            margen = 25
            try:
                with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    margen = config.get('configuracion_global', {}).get('margen_ganancia', 25)
            except:
                pass
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            guardados = 0
            for result in self.results:
                if result and result.get('precio_original', 0) > 0:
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
                        result['url'],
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
    
    def get_progress(self):
        """Obtiene el progreso actual"""
        return self.progreso.copy()

# Instancia global para acceder desde Flask
scraper_pro = BookingScraperPro()

def run_pro_scraper(hotel_list, days=20):
    """Función para ejecutar desde Flask"""
    def run_async():
        try:
            asyncio.run(scraper_pro.scrape_hotels_async(hotel_list, days))
        except Exception as e:
            print(f"❌ Error en Pro Scraper: {e}")
            scraper_pro.progreso['ejecutando'] = False
            scraper_pro.progreso['mensaje'] = f"Error: {e}"
    
    # Ejecutar en hilo separado
    thread = threading.Thread(target=run_async, daemon=True)
    thread.start()
    
    return {
        'success': True,
        'message': f'Pro Scraper iniciado para {len(hotel_list)} hoteles × {days} días',
        'total_operations': len(hotel_list) * days,
        'scraper_type': 'Pro Scraper (Async)'
    }

if __name__ == "__main__":
    # Prueba independiente
    hotel_test = [{
        'id': 'hotel_1',
        'nombre': 'Lindas Suites Eugenio Sue',
        'url': 'https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html'
    }]
    
    result = run_pro_scraper(hotel_test, days=3)
    print(result)
    
    # Esperar para ver progreso
    time.sleep(10)
    print("Progreso:", scraper_pro.get_progress())
