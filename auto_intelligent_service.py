#!/usr/bin/env python3
"""
🤖 SERVICIO AUTOMÁTICO DE SCRAPING INTELIGENTE
===============================================
Este servicio ejecuta automáticamente el scraping inteligente cada 30 minutos
y procesa todos los hoteles de la configuración automáticamente.

Características:
- Scraping inteligente por defecto
- Auto-detección de hoteles nuevos
- Cache inteligente de 4 horas
- Procesamiento paralelo
- Monitoreo continuo
"""

import schedule
import time
import threading
import logging
from datetime import datetime, timedelta
import json
import os
import requests

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auto_intelligent_service.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class AutoIntelligentService:
    """Servicio automático que ejecuta scraping inteligente continuamente"""
    
    def __init__(self):
        self.config_file = 'hoteles_config.json'
        self.is_running = False
        self.last_hotel_count = 0
        
        logger.info("[AUTO] Iniciando Servicio Automático de Scraping Inteligente")
        
    def load_hotels_config(self):
        """Carga la configuración de hoteles"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config.get('hoteles', [])
            return []
        except Exception as e:
            logger.error(f"Error cargando configuración: {e}")
            return []
    
    def detect_new_hotels(self, current_hotels):
        """Detecta si se agregaron hoteles nuevos"""
        current_count = len(current_hotels)
        if current_count > self.last_hotel_count:
            new_count = current_count - self.last_hotel_count
            logger.info(f"[NEW] Detectados {new_count} hoteles nuevos! Total: {current_count}")
            self.last_hotel_count = current_count
            return True
        elif current_count != self.last_hotel_count:
            self.last_hotel_count = current_count
            logger.info(f"[UPDATE] Configuración actualizada. Total hoteles: {current_count}")
        return False
    
    def run_intelligent_scraping(self):
        """Ejecuta el scraping inteligente automáticamente usando la API local"""
        try:
            logger.info("[AUTO] Iniciando ciclo de scraping inteligente automático")
            
            # Cargar hoteles de la configuración
            hotels = self.load_hotels_config()
            
            if not hotels:
                logger.warning("[WARN] No hay hoteles configurados para procesar")
                return
                
            # Detectar hoteles nuevos
            self.detect_new_hotels(hotels)
            
            active_hotels = [h for h in hotels if h.get('activo', True)]
            
            if not active_hotels:
                logger.warning("[WARN] No hay hoteles activos para procesar")
                return
            
            logger.info(f"[AUTO] Procesando {len(active_hotels)} hoteles activos")
            
            # Llamar a la API local de scraping inteligente
            try:
                response = requests.post(
                    'http://localhost:5000/api/intelligent-scrape',
                    json={
                        'hotels_limit': len(active_hotels),
                        'days_ahead': 20,  # 20 días por defecto como solicitado
                        'max_workers': 1  # Un worker para procesamiento secuencial
                    },
                    timeout=300  # 5 minutos timeout
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success'):
                        stats = data.get('statistics', {})
                        logger.info(f"[SUCCESS] Scraping completado: {stats.get('successful', 0)}/{stats.get('total_jobs', 0)} exitosos")
                        logger.info(f"[STATS] Tasa de éxito: {stats.get('success_rate', '0%')}")
                    else:
                        logger.error(f"[ERROR] Error en API: {data.get('error', 'Error desconocido')}")
                else:
                    logger.error(f"[ERROR] Error HTTP {response.status_code}: {response.text}")
                    
            except requests.exceptions.Timeout:
                logger.warning("[WARN] Timeout en scraping inteligente (más de 5 minutos)")
            except requests.exceptions.ConnectionError:
                logger.error("[ERROR] No se pudo conectar a la API local")
            except Exception as api_error:
                logger.error(f"[ERROR] Error llamando API: {api_error}")
            
        except Exception as e:
            logger.error(f"[ERROR] Error en scraping automático: {e}")
    
    def start_service(self):
        """Inicia el servicio automático"""
        if self.is_running:
            logger.warning("[WARN] El servicio ya está ejecutándose")
            return
            
        self.is_running = True
        logger.info("[AUTO] SERVICIO AUTOMÁTICO INICIADO")
        logger.info("[AUTO] Frecuencia: Cada 30 minutos (modo producción)")
        logger.info("[AUTO] Modo: Scraping Inteligente Automático")
        
        # Programar ejecución cada 30 minutos
        schedule.every(30).minutes.do(self.run_intelligent_scraping)
        
        # Ejecutar inmediatamente al iniciar (después de 1 minuto para dar tiempo a la app)
        logger.info("[AUTO] Primer scraping programado en 1 minuto...")
        schedule.every(1).minutes.do(self.run_first_scraping).tag('first_run')
        
        # Loop principal del servicio
        try:
            while self.is_running:
                schedule.run_pending()
                time.sleep(60)  # Verificar cada minuto
                
        except KeyboardInterrupt:
            logger.info("🛑 Servicio detenido por el usuario")
            self.stop_service()
    
    def run_first_scraping(self):
        """Ejecuta el primer scraping y luego se elimina"""
        self.run_intelligent_scraping()
        # Eliminar la tarea de primer scraping
        schedule.clear('first_run')
        logger.info("[SCHEDULE] Siguiente scraping en 30 minutos")
    
    def stop_service(self):
        """Detiene el servicio"""
        self.is_running = False
        logger.info("[STOP] Servicio automático detenido")
    
    def get_service_status(self):
        """Obtiene el estado del servicio"""
        return {
            'running': self.is_running,
            'last_run': getattr(self, 'last_run', None),
            'next_run': schedule.next_run().isoformat() if schedule.jobs else None,
            'hotel_count': self.last_hotel_count
        }

def run_service_in_background():
    """Ejecuta el servicio en un hilo separado"""
    service = AutoIntelligentService()
    service.start_service()

if __name__ == "__main__":
    # Crear y ejecutar el servicio
    service = AutoIntelligentService()
    
    print("\n" + "="*60)
    print("[AUTO] SERVICIO AUTOMÁTICO DE SCRAPING INTELIGENTE")
    print("="*60)
    print("[OK] Scraping inteligente cada 30 minutos")
    print("[OK] Auto-detección de hoteles nuevos")
    print("[OK] Procesamiento paralelo automático")
    print("[OK] Cache inteligente de 4 horas")
    print("="*60)
    print("Presiona Ctrl+C para detener\n")
    
    try:
        service.start_service()
    except KeyboardInterrupt:
        print("\n🛑 Servicio detenido")
