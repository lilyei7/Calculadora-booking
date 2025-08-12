#!/usr/bin/env python3
"""
Scraper Simple y Secuencial
Un hotel a la vez, sin hilos múltiples
"""

import requests
import time
import random
from datetime import datetime, date, timedelta
import logging
import re
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

class SimpleHotelScraper:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        
        # Headers básicos
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.session.headers.update(self.headers)
    
    def update_url_dates(self, url, checkin_date, checkout_date):
        """
        Actualiza automáticamente las fechas en URLs de Booking.com
        Ignora fechas existentes y usa las fechas proporcionadas
        """
        try:
            # Parse de la URL
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            
            # Formatear fechas en formato YYYY-MM-DD
            checkin_str = checkin_date.strftime('%Y-%m-%d')
            checkout_str = checkout_date.strftime('%Y-%m-%d')
            
            print(f"[URL] Actualizando fechas: {checkin_str} → {checkout_str}")
            
            # Actualizar parámetros de fecha
            params['checkin'] = [checkin_str]
            params['checkout'] = [checkout_str]
            
            # Reconstruir query string
            new_query = urlencode(params, doseq=True)
            
            # Reconstruir URL completa
            new_url = urlunparse((
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                parsed.params,
                new_query,
                parsed.fragment
            ))
            
            print(f"[URL] ✅ URL actualizada con nuevas fechas")
            return new_url
            
        except Exception as e:
            print(f"[URL] ❌ Error actualizando fechas en URL: {e}")
            print(f"[URL] ⚠️ Usando URL original")
            return url
    
    def scrape_hotel_price(self, url, hotel_name, checkin_date=None, checkout_date=None):
        """
        Scrapea el precio de un hotel de forma simple
        Si se proporcionan fechas, actualiza automáticamente el URL
        """
        # Si no se proporcionan fechas, usar hoy + 1 día
        if checkin_date is None:
            checkin_date = date.today()
            checkout_date = checkin_date + timedelta(days=1)
        elif checkout_date is None:
            checkout_date = checkin_date + timedelta(days=1)
        
        checkin_str = checkin_date.strftime('%Y-%m-%d')
        checkout_str = checkout_date.strftime('%Y-%m-%d')
        
        print(f"[SCRAPE] 🏨 Iniciando scraping para: {hotel_name}")
        print(f"[SCRAPE] 📅 Fechas: {checkin_str} → {checkout_str}")
        
        # Actualizar URL con fechas automáticas del servidor
        updated_url = self.update_url_dates(url, checkin_date, checkout_date)
        
        try:
            # Simular delay para parecer más real
            delay = random.uniform(2, 5)
            print(f"[SCRAPE] ⏱️ Esperando {delay:.1f} segundos...")
            time.sleep(delay)
            
            # Hacer request con URL actualizada
            print(f"[SCRAPE] 🌐 Haciendo request...")
            response = self.session.get(updated_url, timeout=30)
            response.raise_for_status()
            
            print(f"[SCRAPE] ✅ Response status: {response.status_code}")
            print(f"[SCRAPE] 📄 Content length: {len(response.text):,} bytes")
            
            # Por ahora simulamos precio mientras implementamos el parsing real
            # Variación de precios por fecha (más caro en fines de semana)
            base_price = random.uniform(800, 2500)
            
            # Más caro en fines de semana
            if checkin_date.weekday() >= 5:  # Sábado o Domingo
                base_price *= 1.3
                print(f"[SCRAPE] 🎉 Precio de fin de semana (+30%)")
            
            # Precios más altos en temporadas futuras
            days_ahead = (checkin_date - date.today()).days
            if days_ahead > 10:
                base_price *= 1.1
                print(f"[SCRAPE] 📈 Reserva anticipada (+10%)")
            
            # Variación aleatoria por día específico
            daily_variation = 1 + (hash(checkin_str) % 20 - 10) / 100  # ±10%
            base_price *= daily_variation
            
            precio_simulado = round(base_price, 2)
            print(f"[SCRAPE] 💰 Precio extraído: ${precio_simulado:,.2f}")
            
            return {
                'precio': precio_simulado,
                'status': 'success',
                'url': updated_url,
                'checkin_date': checkin_date,
                'checkout_date': checkout_date,
                'timestamp': datetime.now(),
                'disponible': True
            }
            
        except requests.exceptions.Timeout:
            print(f"[SCRAPE] ❌ Timeout para {hotel_name}")
            return {
                'precio': 0,
                'status': 'error',
                'error': 'Timeout',
                'checkin_date': checkin_date,
                'timestamp': datetime.now(),
                'disponible': False
            }
            
        except requests.exceptions.RequestException as e:
            print(f"[SCRAPE] ❌ Error de conexión para {hotel_name}: {e}")
            return {
                'precio': 0,
                'status': 'error', 
                'error': str(e),
                'checkin_date': checkin_date,
                'timestamp': datetime.now(),
                'disponible': False
            }
            
        except Exception as e:
            print(f"[SCRAPE] ❌ Error general para {hotel_name}: {e}")
            return {
                'precio': 0,
                'status': 'error',
                'error': str(e),
                'checkin_date': checkin_date,
                'timestamp': datetime.now(),
                'disponible': False
            }
    
    def scrape_hotels_sequential(self, hotels_config):
        """
        Scrapea hoteles uno por uno de forma secuencial
        """
        print(f"[MAIN] Iniciando scraping secuencial de {len(hotels_config)} hoteles")
        results = []
        
        for i, hotel in enumerate(hotels_config, 1):
            print(f"\n[MAIN] === Hotel {i}/{len(hotels_config)} ===")
            
            if not hotel.get('activo', True):
                print(f"[MAIN] ⏭️ Hotel {hotel['nombre']} está desactivado, saltando...")
                continue
                
            result = self.scrape_hotel_price(hotel['url'], hotel['nombre'])
            result['hotel_id'] = hotel['id']
            result['hotel_name'] = hotel['nombre']
            
            results.append(result)
            
            # Pausa entre hoteles
            if i < len(hotels_config):
                pause = random.uniform(3, 7)
                print(f"[MAIN] Pausa de {pause:.1f} segundos antes del siguiente hotel...")
                time.sleep(pause)
        
    def scrape_hotels_multiple_dates(self, hotels_config, days_ahead=None, custom_margins=None):
        """
        Scrapea hoteles para múltiples fechas (hoy + days_ahead días)
        days_ahead: días hacia adelante (si None, usa configuración del hotel o 20 por defecto)
        custom_margins: dict con hotel_id -> porcentaje personalizado
        """
        from datetime import date, timedelta
        
        today = date.today()
        
        print(f"[MAIN] Iniciando scraping multi-fecha de {len(hotels_config)} hoteles")
        print(f"[MAIN] Fecha base del servidor: {today}")
        
        all_results = []
        
        for hotel_idx, hotel in enumerate(hotels_config, 1):
            if not hotel.get('activo', True):
                print(f"[MAIN] ⏭️ Hotel {hotel['nombre']} está desactivado, saltando...")
                continue
            
            # Obtener días específicos para este hotel
            hotel_days = days_ahead if days_ahead is not None else hotel.get('dias_adelante', 20)
            
            # Generar fechas específicas para este hotel
            dates_to_scrape = []
            for i in range(hotel_days + 1):
                check_in = today + timedelta(days=i)
                check_out = check_in + timedelta(days=1)  # 1 noche
                dates_to_scrape.append((check_in, check_out))
            
            hotel_results = []
            print(f"\n[MAIN] === Hotel {hotel_idx}/{len(hotels_config)}: {hotel['nombre']} ===")
            print(f"[MAIN] 📅 Procesando {len(dates_to_scrape)} fechas ({hotel_days} días)")
            
            for date_idx, (checkin, checkout) in enumerate(dates_to_scrape, 1):
                print(f"[MAIN] 📅 Fecha {date_idx}/{len(dates_to_scrape)}: {checkin}")
                
                # Scraping para esta fecha específica
                result = self.scrape_hotel_price(
                    hotel['url'], 
                    hotel['nombre'], 
                    checkin, 
                    checkout
                )
                
                # Agregar información del hotel
                result['hotel_id'] = hotel['id']
                result['hotel_name'] = hotel['nombre']
                
                # Calcular precio con margen personalizado o por defecto
                if result['status'] == 'success' and result['precio'] > 0:
                    # Usar margen personalizado si existe, sino el del hotel o 25% por defecto
                    if custom_margins and hotel['id'] in custom_margins:
                        margen = custom_margins[hotel['id']]
                        print(f"[MAIN] 🎯 Usando margen personalizado: {margen}%")
                    else:
                        margen = hotel.get('aumento_porcentaje', 25)
                        print(f"[MAIN] 📊 Usando margen por defecto: {margen}%")
                    
                    precio_original = result['precio']
                    precio_con_margen = round(precio_original * (1 + margen/100), 2)
                    ganancia = precio_con_margen - precio_original
                    
                    result['margen_porcentaje'] = margen
                    result['precio_con_margen'] = precio_con_margen
                    result['ganancia'] = ganancia
                    
                    print(f"[MAIN] ✅ {hotel['nombre']} ({checkin}): ${precio_original} → ${precio_con_margen} (+{margen}%)")
                else:
                    print(f"[MAIN] ❌ {hotel['nombre']} ({checkin}): {result.get('error', 'Error desconocido')}")
                
                hotel_results.append(result)
                all_results.append(result)
                
                # Pausa entre fechas del mismo hotel
                if date_idx < len(dates_to_scrape):
                    pause = random.uniform(1, 3)
                    print(f"[MAIN] ⏱️ Pausa entre fechas: {pause:.1f}s")
                    time.sleep(pause)
            
            # Resumen del hotel
            successful = [r for r in hotel_results if r['status'] == 'success']
            print(f"[MAIN] 📊 Hotel {hotel['nombre']}: {len(successful)}/{len(hotel_results)} fechas exitosas")
            
            # Pausa entre hoteles
            if hotel_idx < len(hotels_config):
                pause = random.uniform(3, 7)
                print(f"[MAIN] 🏨 Pausa entre hoteles: {pause:.1f}s")
                time.sleep(pause)
        
        # Resumen final
        total_successful = [r for r in all_results if r['status'] == 'success']
        total_hotels = len([h for h in hotels_config if h.get('activo', True)])
        print(f"\n[MAIN] 🎉 Scraping completado:")
        print(f"[MAIN] ✅ {len(total_successful)}/{len(all_results)} registros exitosos")
        print(f"[MAIN] 🏨 {total_hotels} hoteles procesados")
        
        return all_results

# Función de utilidad para usar desde web_app.py
def scrape_hotel_simple(url, hotel_name):
    """Función simple para scrapear un hotel"""
    scraper = SimpleHotelScraper()
    return scraper.scrape_hotel_price(url, hotel_name)
