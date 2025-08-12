#!/usr/bin/env python3
"""
Sistema de Scraping Escalable e Inteligente
Maneja múltiples hoteles con workers paralelos y cache inteligente
"""

import asyncio
import aiohttp
import time
import json
import sqlite3
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import queue
import logging
from dataclasses import dataclass
from typing import List, Dict, Optional
import random

@dataclass
class ScrapingJob:
    hotel_id: str
    hotel_name: str
    url: str
    checkin_date: datetime
    checkout_date: datetime
    priority: int = 1
    attempts: int = 0
    max_attempts: int = 3

class IntelligentHotelScraper:
    def __init__(self, max_workers=5, cache_hours=4, rate_limit_per_hour=50):
        self.max_workers = max_workers
        self.cache_hours = cache_hours
        self.rate_limit = rate_limit_per_hour
        self.request_times = []
        self.cache = {}
        self.job_queue = queue.PriorityQueue()
        self.results_queue = queue.Queue()
        self.running = False
        
        # Configurar logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Base de datos para cache persistente
        self.init_cache_db()
        
        # User agents para rotation
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:90.0) Gecko/20100101 Firefox/90.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15'
        ]
    
    def init_cache_db(self):
        """Inicializa base de datos para cache persistente"""
        self.cache_conn = sqlite3.connect('scraping_cache.db', check_same_thread=False)
        self.cache_conn.execute('''
            CREATE TABLE IF NOT EXISTS price_cache (
                cache_key TEXT PRIMARY KEY,
                price REAL,
                timestamp DATETIME,
                hotel_id TEXT,
                checkin_date DATE,
                url TEXT
            )
        ''')
        self.cache_conn.commit()
    
    def is_rate_limited(self) -> bool:
        """Verifica si estamos cerca del rate limit"""
        now = time.time()
        # Filtrar requests de la última hora
        self.request_times = [t for t in self.request_times if now - t < 3600]
        return len(self.request_times) >= self.rate_limit
    
    def wait_for_rate_limit(self):
        """Espera si estamos cerca del rate limit"""
        if self.is_rate_limited():
            oldest_request = min(self.request_times)
            wait_time = 3600 - (time.time() - oldest_request) + 60  # +1 min buffer
            self.logger.warning(f"Rate limit alcanzado. Esperando {wait_time/60:.1f} minutos...")
            time.sleep(wait_time)
    
    def get_cache_key(self, hotel_id: str, checkin_date: datetime) -> str:
        """Genera clave única para cache"""
        return f"{hotel_id}_{checkin_date.strftime('%Y-%m-%d')}"
    
    def get_cached_price(self, hotel_id: str, checkin_date: datetime) -> Optional[float]:
        """Obtiene precio del cache si es válido"""
        cache_key = self.get_cache_key(hotel_id, checkin_date)
        
        # Verificar cache en memoria
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            if datetime.now() - cached_data['timestamp'] < timedelta(hours=self.cache_hours):
                self.logger.info(f"Cache hit para {hotel_id} - {checkin_date.date()}")
                return cached_data['price']
        
        # Verificar cache en base de datos
        cursor = self.cache_conn.execute(
            'SELECT price, timestamp FROM price_cache WHERE cache_key = ?',
            (cache_key,)
        )
        row = cursor.fetchone()
        if row:
            price, timestamp_str = row
            timestamp = datetime.fromisoformat(timestamp_str)
            if datetime.now() - timestamp < timedelta(hours=self.cache_hours):
                # Cargar en cache de memoria
                self.cache[cache_key] = {
                    'price': price,
                    'timestamp': timestamp
                }
                self.logger.info(f"Cache DB hit para {hotel_id} - {checkin_date.date()}")
                return price
        
        return None
    
    def save_to_cache(self, hotel_id: str, checkin_date: datetime, price: float, url: str):
        """Guarda precio en cache"""
        cache_key = self.get_cache_key(hotel_id, checkin_date)
        timestamp = datetime.now()
        
        # Cache en memoria
        self.cache[cache_key] = {
            'price': price,
            'timestamp': timestamp
        }
        
        # Cache en base de datos
        self.cache_conn.execute('''
            INSERT OR REPLACE INTO price_cache 
            (cache_key, price, timestamp, hotel_id, checkin_date, url)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (cache_key, price, timestamp.isoformat(), hotel_id, checkin_date.date(), url))
        self.cache_conn.commit()
    
    def add_scraping_job(self, hotel_id: str, hotel_name: str, url: str, 
                        checkin_date: datetime, checkout_date: datetime, priority: int = 1):
        """Agrega trabajo de scraping a la cola"""
        job = ScrapingJob(hotel_id, hotel_name, url, checkin_date, checkout_date, priority)
        
        # Verificar cache primero
        cached_price = self.get_cached_price(hotel_id, checkin_date)
        if cached_price is not None:
            self.results_queue.put({
                'hotel_id': hotel_id,
                'hotel_name': hotel_name,
                'checkin_date': checkin_date,
                'price': cached_price,
                'source': 'cache',
                'timestamp': datetime.now()
            })
            return
        
        # Agregar a cola con prioridad
        self.job_queue.put((-priority, time.time(), job))  # -priority para orden descendente
    
    def scrape_single_job(self, job: ScrapingJob) -> Dict:
        """Ejecuta un trabajo de scraping individual"""
        try:
            self.logger.info(f"[SCRAPE] Iniciando scraping para {job.hotel_name} - {job.checkin_date}")
            
            self.wait_for_rate_limit()
            
            # Agregar timestamp del request
            self.request_times.append(time.time())
            
            # Simulación temporal de scraping (reemplaza hotel_price_scraper)
            import random
            delay_time = random.uniform(1, 3)
            self.logger.info(f"[SCRAPE] Esperando {delay_time:.2f} segundos para simular scraping...")
            time.sleep(delay_time)  # Simular tiempo de scraping
            
            # Generar precio simulado para testing
            # En producción esto debería hacer scraping real
            simulated_price = random.uniform(800, 2500)  # Precio simulado
            self.logger.info(f"[SCRAPE] Precio simulado generado: ${simulated_price:.2f}")
            
            # Guardar en cache
            self.save_to_cache(job.hotel_id, job.checkin_date, simulated_price, job.url)
            self.logger.info(f"[SCRAPE] Precio guardado en cache para {job.hotel_name}")
            
            result = {
                'hotel_id': job.hotel_id,
                'hotel_name': job.hotel_name,
                'checkin_date': job.checkin_date,
                'price': simulated_price,
                'source': 'scraping',
                'timestamp': datetime.now(),
                'status': 'success'
            }
            
            self.logger.info(f"[SCRAPE] [SUCCESS] Scraping exitoso para {job.hotel_name}: ${simulated_price:.2f}")
            return result
            
        except Exception as e:
            self.logger.error(f"[SCRAPE] ❌ Error scraping {job.hotel_name}: {e}")
            error_result = {
                'hotel_id': job.hotel_id,
                'hotel_name': job.hotel_name,
                'checkin_date': job.checkin_date,
                'price': 0,
                'source': 'scraping',
                'timestamp': datetime.now(),
                'status': 'error',
                'error': str(e)
            }
            return error_result
    
    def process_jobs(self):
        """Procesa trabajos con workers paralelos"""
        self.running = True
        self.logger.info(f"[PROCESS] Iniciando procesamiento con {self.max_workers} workers")
        self.logger.info(f"[PROCESS] Trabajos en cola: {self.job_queue.qsize()}")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}
            
            while self.running or not self.job_queue.empty():
                # Enviar trabajos a workers disponibles
                while len(futures) < self.max_workers and not self.job_queue.empty():
                    try:
                        _, _, job = self.job_queue.get_nowait()
                        self.logger.info(f"[PROCESS] Procesando trabajo: {job.hotel_name} - {job.checkin_date.date()}")
                        future = executor.submit(self.scrape_single_job, job)
                        futures[future] = job
                        self.logger.info(f"[PROCESS] Enviando job: {job.hotel_name} - {job.checkin_date.date()}")
                    except queue.Empty:
                        self.logger.info(f"[PROCESS] Cola vacía, esperando...")
                        break
                
                # Procesar trabajos completados
                completed_futures = []
                try:
                    for future in as_completed(futures.keys(), timeout=5):  # Aumentado a 5 segundos
                        completed_futures.append(future)
                        result = future.result()
                        self.results_queue.put(result)
                        
                        job = futures[future]
                        status = result.get('status', 'unknown')
                        price = result.get('price', 0)
                        error = result.get('error', '')
                        
                        if status == 'success':
                            self.logger.info(f"[PROCESS] [SUCCESS] Completado: {job.hotel_name} - ${price:.2f} ({status})")
                        else:
                            self.logger.error(f"[PROCESS] [ERROR] Error: {job.hotel_name} - {error} ({status})")
                except TimeoutError:
                    self.logger.warning(f"[PROCESS] Timeout esperando trabajos, continuando...")
                
                # Limpiar futures completados
                for future in completed_futures:
                    del futures[future]
                
                # Si no hay trabajos activos y la cola está vacía, terminar
                if not futures and self.job_queue.empty():
                    self.logger.info(f"[PROCESS] Todos los trabajos completados. Finalizando...")
                    break
                
                time.sleep(0.1)  # Pequeña pausa para evitar CPU spinning
                
        self.logger.info(f"[PROCESS] Procesamiento finalizado.")
    
    def get_results(self) -> List[Dict]:
        """Obtiene todos los resultados disponibles"""
        results = []
        while not self.results_queue.empty():
            try:
                results.append(self.results_queue.get_nowait())
            except queue.Empty:
                break
        return results
    
    def scrape_multiple_hotels(self, hotels_config: List[Dict], days_ahead: int = 20) -> List[Dict]:
        """Scraping inteligente de múltiples hoteles"""
        start_time = time.time()
        self.logger.info(f"[MAIN] Iniciando scraping de {len(hotels_config)} hoteles por {days_ahead} días")
        
        # Mostrar detalles de hoteles
        for i, hotel in enumerate(hotels_config):
            status = "ACTIVO" if hotel.get('activo', True) else "INACTIVO"
            self.logger.info(f"[MAIN] Hotel {i+1}: {hotel['nombre']} - {status}")
        
        # Agregar todos los trabajos
        today = datetime.now()
        total_jobs = 0
        self.logger.info(f"[MAIN] Fecha base: {today.strftime('%Y-%m-%d')}")
        
        for hotel in hotels_config:
            if not hotel.get('activo', True):
                self.logger.info(f"[MAIN] Saltando hotel inactivo: {hotel['nombre']}")
                continue
                
            self.logger.info(f"[MAIN] Procesando hotel activo: {hotel['nombre']}")
            
            for day_offset in range(days_ahead):
                checkin_date = today + timedelta(days=day_offset)
                checkout_date = checkin_date + timedelta(days=1)
                
                # Prioridad basada en cercanía de fecha (fechas cercanas = mayor prioridad)
                priority = days_ahead - day_offset
                
                self.logger.info(f"[MAIN] Agregando trabajo: {hotel['nombre']} - {checkin_date.strftime('%Y-%m-%d')}")
                
                self.add_scraping_job(
                    hotel['id'],
                    hotel['nombre'],
                    hotel['url'],
                    checkin_date,
                    checkout_date,
                    priority
                )
                total_jobs += 1
        
        self.logger.info(f"[MAIN] Agregados {total_jobs} trabajos a la cola")
        self.logger.info(f"[MAIN] Tamaño actual de la cola: {self.job_queue.qsize()}")
        
        # Procesar trabajos
        process_thread = threading.Thread(target=self.process_jobs)
        process_thread.start()
        process_thread.join()
        
        # Obtener resultados
        results = self.get_results()
        
        # Estadísticas
        end_time = time.time()
        duration = end_time - start_time
        successful = len([r for r in results if r.get('status') == 'success'])
        from_cache = len([r for r in results if r.get('source') == 'cache'])
        
        self.logger.info(f"""
[COMPLETE] SCRAPING COMPLETADO:
   • Tiempo total: {duration/60:.1f} minutos
   • Trabajos exitosos: {successful}/{len(results)}
   • Desde cache: {from_cache}/{len(results)}
   • Rate: {len(results)/(duration/60):.1f} trabajos/minuto
        """)
        
        return results
    
    def cleanup(self):
        """Limpia recursos"""
        self.running = False
        if hasattr(self, 'cache_conn'):
            self.cache_conn.close()

# Ejemplo de uso
if __name__ == "__main__":
    # Configuración de ejemplo
    hotels_example = [
        {
            "id": "hotel_1",
            "nombre": "Hotel Ejemplo 1",
            "url": "https://booking.com/hotel/ejemplo1",
            "activo": True
        },
        {
            "id": "hotel_2", 
            "nombre": "Hotel Ejemplo 2",
            "url": "https://booking.com/hotel/ejemplo2",
            "activo": True
        }
    ]
    
    # Crear scraper inteligente
    scraper = IntelligentHotelScraper(max_workers=5, cache_hours=4)
    
    try:
        # Ejecutar scraping
        results = scraper.scrape_multiple_hotels(hotels_example, days_ahead=5)
        
        print(f"\n📊 RESULTADOS ({len(results)} trabajos):")
        for result in results[:10]:  # Mostrar primeros 10
            status = result.get('status', 'unknown')
            price = result.get('price', 0)
            source = result.get('source', 'unknown')
            print(f"   • {result['hotel_name']}: ${price} ({status}, {source})")
            
    finally:
        scraper.cleanup()
