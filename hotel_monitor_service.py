import threading
import time
import json
import os
import csv
from datetime import datetime, timedelta
from hotel_price_scraper import HotelPriceScraper
from database_manager import HotelPriceDatabase
import queue
import logging

class HotelMonitorService:
    def __init__(self, config_file="hoteles_config.json", results_dir="resultados"):
        """
        Servicio de monitoreo continuo de hoteles con base de datos SQLite
        """
        self.config_file = config_file
        self.results_dir = results_dir
        self.hotels_queue = queue.Queue()
        self.active_hotels = {}
        self.running = True
        
        # Inicializar base de datos
        self.db = HotelPriceDatabase()
        
        # Crear directorio de resultados si no existe
        os.makedirs(results_dir, exist_ok=True)
        
        # Configurar logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('hotel_monitor.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Cargar configuración inicial
        self.load_hotels_config()
        
    def load_hotels_config(self):
        """
        Carga la configuración de hoteles desde archivo JSON
        """
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    
                for hotel_config in config.get('hoteles', []):
                    self.add_hotel_to_queue(hotel_config)
                    
                self.logger.info(f"Cargados {len(config.get('hoteles', []))} hoteles desde configuración")
            except Exception as e:
                self.logger.error(f"Error cargando configuración: {e}")
        else:
            # Crear archivo de configuración inicial
            self.create_initial_config()
    
    def create_initial_config(self):
        """
        Crea archivo de configuración inicial
        """
        initial_config = {
            "configuracion_global": {
                "dias_adelante": 20,
                "aumento_porcentaje": 25,
                "intervalo_minutos": 1,
                "fecha_inicio_auto": True
            },
            "hoteles": [
                {
                    "id": "hotel_mazatlan_1",
                    "nombre": "Park Inn by Radisson Mazatlán",
                    "url": "https://www.booking.com/hotel/mx/park-inn-by-radisson-mazatlan.html?ssne=Mazatlán&ssne_untouched=Mazatlán&highlighted_hotels=2692747&ss=Mazatlán&dest_id=-1682941&dest_type=city&hp_avform=1&origin=hp&do_availability_check=1&label=Low_CPA_Spanish_ES_MX_21457804465-3gySAybjCF5lsQI4zf7YzASM637942155005%3Apl%3Ata%3Ap1%3Ap2%3Aac%3Aap%3Aneg%3Afi%3Atidsa-64415475625%3Alp9131956%3Ali%3Adem%3Adm%3Aag21457804465%3Acmp339890305-qNaEQ4%401754106696&aid=318615&lang=es&sb=1&src=hotel&checkin=2025-08-01&checkout=2025-08-02&group_adults=2&no_rooms=1&group_children=0#availability_target",
                    "activo": True,
                    "dias_adelante": 20,
                    "aumento_porcentaje": 25
                }
            ]
        }
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(initial_config, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Creado archivo de configuración inicial: {self.config_file}")
    
    def add_hotel_to_queue(self, hotel_config):
        """
        Agrega un hotel a la cola de procesamiento
        """
        if hotel_config.get('activo', True):
            self.hotels_queue.put(hotel_config)
            self.logger.info(f"Hotel agregado a cola: {hotel_config['nombre']}")
    
    def add_new_hotel(self, hotel_data):
        """
        Agrega un nuevo hotel dinámicamente
        """
        # Cargar configuración actual
        config = self.get_current_config()
        
        # Generar ID único
        hotel_id = f"hotel_{len(config['hoteles']) + 1}_{int(time.time())}"
        
        new_hotel = {
            "id": hotel_id,
            "nombre": hotel_data.get('nombre', f'Hotel {hotel_id}'),
            "url": hotel_data['url'],
            "activo": True,
            "dias_adelante": hotel_data.get('dias_adelante', 20),
            "aumento_porcentaje": hotel_data.get('aumento_porcentaje', 25)
        }
        
        # Agregar a configuración JSON
        config['hoteles'].append(new_hotel)
        
        # Guardar configuración actualizada
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        # Agregar a base de datos
        self.db.agregar_hotel(new_hotel)
        
        # Agregar a cola inmediatamente
        self.add_hotel_to_queue(new_hotel)
        
        self.logger.info(f"Nuevo hotel agregado dinámicamente: {new_hotel['nombre']}")
        return hotel_id
    
    def get_current_config(self):
        """
        Obtiene la configuración actual
        """
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"hoteles": [], "configuracion_global": {}}
    
    def process_hotel(self, hotel_config):
        """
        Procesa un hotel específico con integración de base de datos
        """
        try:
            hotel_id = hotel_config['id']
            hotel_name = hotel_config['nombre']
            
            self.logger.info(f"Procesando hotel: {hotel_name}")
            
            # Crear scraper
            scraper = HotelPriceScraper(hotel_config['url'])
            
            # Configurar parámetros
            start_date = datetime.now().date()
            days = hotel_config.get('dias_adelante', 20)
            percentage_increase = hotel_config.get('aumento_porcentaje', 25)
            
            # Obtener precios con verificación de disponibilidad
            results = scraper.scrape_prices_range(
                start_date=datetime.combine(start_date, datetime.min.time()),
                days=days,
                percentage_increase=percentage_increase
            )
            
            # Procesar cada resultado y guardarlo en la base de datos
            precios_guardados = 0
            for result in results:
                availability_status = result.get('availability_status', 'available')
                status_mensaje = result.get('status_mensaje', '')
                
                if result.get('precio_original'):
                    # Guardar en base de datos con disponibilidad
                    self.db.guardar_precio(
                        hotel_id=hotel_id,
                        fecha_estancia=result['fecha'],
                        precio_original=result['precio_original'],
                        precio_con_aumento=result['precio_con_aumento'],
                        aumento_porcentaje=percentage_increase,
                        url_consulta=hotel_config['url'],
                        status='success',
                        availability_status=availability_status,
                        status_mensaje=status_mensaje
                    )
                    precios_guardados += 1
                    
                    if availability_status == 'available':
                        self.logger.debug(f"Precio guardado: {result['fecha']} - ${result['precio_original']:.2f}")
                    else:
                        self.logger.info(f"Sin disponibilidad: {result['fecha']} - {status_mensaje}")
                else:
                    # Guardar cuando no hay precio pero sí información de disponibilidad
                    self.db.guardar_precio(
                        hotel_id=hotel_id,
                        fecha_estancia=result['fecha'],
                        precio_original=None,
                        precio_con_aumento=None,
                        aumento_porcentaje=percentage_increase,
                        url_consulta=hotel_config['url'],
                        status='no_price',
                        error_mensaje=result.get('error'),
                        availability_status=availability_status,
                        status_mensaje=status_mensaje
                    )
                    
                    self.logger.warning(f"No hay precio para {result['fecha']}: {status_mensaje or result.get('error', 'Sin información')}")
            
            # Actualizar estadísticas del hotel
            if precios_guardados > 0:
                self.update_hotel_statistics_batch(hotel_id, results)
            
            # También mantener el formato de archivos por compatibilidad
            self.save_results_to_files(hotel_config, results)
            
            self.logger.info(f"Hotel {hotel_name} procesado: {precios_guardados} precios guardados en base de datos")
            
        except Exception as e:
            error_msg = f"Error procesando hotel {hotel_config.get('nombre', 'Desconocido')}: {str(e)}"
            self.logger.error(error_msg)
            
            # Guardar error en base de datos
            self.db.log_error(hotel_config.get('id', 'unknown'), error_msg)
    
    def update_hotel_statistics_batch(self, hotel_id, results):
        """
        Actualiza estadísticas del hotel basado en los resultados del batch
        """
        try:
            # Extraer precios válidos
            precios_validos = [r['precio_original'] for r in results if r.get('precio_original')]
            
            if not precios_validos:
                return
            
            # Calcular estadísticas del batch actual
            precio_min = min(precios_validos)
            precio_max = max(precios_validos)
            precio_promedio = sum(precios_validos) / len(precios_validos)
            
            # Obtener estadísticas previas de la base de datos
            historicos = self.db.obtener_precios_hotel(hotel_id, limite=100)
            
            if len(historicos) > len(precios_validos):
                # Calcular cambio comparado con el último batch anterior
                precios_anteriores = [p['precio_actual'] for p in historicos[len(precios_validos):]]
                if precios_anteriores:
                    precio_anterior_promedio = sum(precios_anteriores[:10]) / min(10, len(precios_anteriores))
                    cambio_absoluto = precio_promedio - precio_anterior_promedio
                    cambio_porcentual = (cambio_absoluto / precio_anterior_promedio) * 100 if precio_anterior_promedio > 0 else 0
                else:
                    cambio_absoluto = 0
                    cambio_porcentual = 0
            else:
                cambio_absoluto = 0
                cambio_porcentual = 0
            
            # Guardar estadísticas actualizadas
            stats_data = {
                'hotel_id': hotel_id,
                'precio_min': precio_min,
                'precio_max': precio_max,
                'precio_promedio': precio_promedio,
                'cambio_absoluto': cambio_absoluto,
                'cambio_porcentual': cambio_porcentual,
                'total_consultas': len(historicos)
            }
            
            self.db.actualizar_estadisticas(stats_data)
            
        except Exception as e:
            self.logger.error(f"Error actualizando estadísticas para hotel {hotel_id}: {str(e)}")
    
    def save_results_to_files(self, hotel_config, results):
        """
        Guarda resultados en archivos para compatibilidad
        """
        try:
            # Agregar información del hotel a los resultados
            for result in results:
                result['hotel_id'] = hotel_config['id']
                result['hotel_nombre'] = hotel_config['nombre']
                result['timestamp_procesado'] = datetime.now().isoformat()
            
            # Guardar resultados específicos del hotel
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{self.results_dir}/{hotel_config['id']}_{timestamp}"
            
            # Guardar como JSON
            json_file = f"{filename}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            # Guardar resumen consolidado
            self.save_consolidated_summary(hotel_config, results)
            
        except Exception as e:
            self.logger.error(f"Error guardando archivos para hotel {hotel_config['nombre']}: {str(e)}")
    
    def save_consolidated_summary(self, hotel_config, results):
        """
        Guarda un resumen consolidado de todos los hoteles
        """
        summary_file = f"{self.results_dir}/resumen_consolidado.json"
        
        # Cargar resumen existente o crear nuevo
        if os.path.exists(summary_file):
            with open(summary_file, 'r', encoding='utf-8') as f:
                consolidated = json.load(f)
        else:
            consolidated = {"hoteles": {}, "ultima_actualizacion": None}
        
        # Actualizar información del hotel
        hotel_id = hotel_config['id']
        successful_results = [r for r in results if r.get('precio_original')]
        
        if successful_results:
            prices = [r['precio_original'] for r in successful_results]
            prices_with_increase = [r['precio_con_aumento'] for r in successful_results]
            
            hotel_summary = {
                "nombre": hotel_config['nombre'],
                "url": hotel_config['url'],
                "ultima_actualizacion": datetime.now().isoformat(),
                "dias_procesados": len(results),
                "dias_exitosos": len(successful_results),
                "precio_minimo": min(prices),
                "precio_maximo": max(prices),
                "precio_promedio": sum(prices) / len(prices),
                "precio_minimo_con_aumento": min(prices_with_increase),
                "precio_maximo_con_aumento": max(prices_with_increase),
                "precio_promedio_con_aumento": sum(prices_with_increase) / len(prices_with_increase),
                "ganancia_total": sum(prices_with_increase) - sum(prices),
                "aumento_porcentaje": hotel_config.get('aumento_porcentaje', 25)
            }
        else:
            hotel_summary = {
                "nombre": hotel_config['nombre'],
                "url": hotel_config['url'],
                "ultima_actualizacion": datetime.now().isoformat(),
                "error": "No se pudieron obtener precios"
            }
        
        consolidated["hoteles"][hotel_id] = hotel_summary
        consolidated["ultima_actualizacion"] = datetime.now().isoformat()
        
        # Guardar resumen consolidado
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(consolidated, f, indent=2, ensure_ascii=False)
    
    def worker_thread(self):
        """
        Hilo trabajador que procesa hoteles continuamente
        """
        self.logger.info("Iniciando hilo trabajador...")
        
        while self.running:
            try:
                # Recargar configuración cada ciclo para detectar cambios
                self.reload_config_if_changed()
                
                # Procesar hoteles en cola
                if not self.hotels_queue.empty():
                    hotel_config = self.hotels_queue.get(timeout=1)
                    self.process_hotel(hotel_config)
                    
                    # Re-agregar a la cola para el próximo ciclo
                    if hotel_config.get('activo', True):
                        self.hotels_queue.put(hotel_config)
                else:
                    # Si no hay hoteles, esperar
                    time.sleep(5)
                    
                # Esperar el intervalo configurado
                config = self.get_current_config()
                interval_minutes = config.get('configuracion_global', {}).get('intervalo_minutos', 1)
                time.sleep(interval_minutes * 60)  # Convertir a segundos
                
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Error en hilo trabajador: {e}")
                time.sleep(10)  # Esperar antes de reintentar
    
    def reload_config_if_changed(self):
        """
        Recarga la configuración si ha cambiado
        """
        try:
            if os.path.exists(self.config_file):
                current_mtime = os.path.getmtime(self.config_file)
                if not hasattr(self, '_last_config_mtime') or current_mtime > self._last_config_mtime:
                    self._last_config_mtime = current_mtime
                    
                    # Limpiar cola actual
                    while not self.hotels_queue.empty():
                        try:
                            self.hotels_queue.get_nowait()
                        except queue.Empty:
                            break
                    
                    # Recargar hoteles
                    self.load_hotels_config()
                    self.logger.info("Configuración recargada automáticamente")
        except Exception as e:
            self.logger.error(f"Error recargando configuración: {e}")
    
    def start_service(self):
        """
        Inicia el servicio de monitoreo
        """
        self.logger.info("=== INICIANDO SERVICIO DE MONITOREO DE HOTELES ===")
        self.logger.info(f"Archivo de configuración: {self.config_file}")
        self.logger.info(f"Directorio de resultados: {self.results_dir}")
        
        # Iniciar hilo trabajador
        worker = threading.Thread(target=self.worker_thread, daemon=True)
        worker.start()
        
        try:
            while True:
                self.show_status()
                time.sleep(30)  # Mostrar estado cada 30 segundos
        except KeyboardInterrupt:
            self.logger.info("Deteniendo servicio...")
            self.running = False
    
    def show_status(self):
        """
        Muestra el estado actual del servicio
        """
        config = self.get_current_config()
        active_hotels = [h for h in config.get('hoteles', []) if h.get('activo', True)]
        
        print(f"\n{'='*60}")
        print(f"ESTADO DEL SERVICIO - {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        print(f"{'='*60}")
        print(f"Hoteles activos: {len(active_hotels)}")
        print(f"Hoteles en cola: {self.hotels_queue.qsize()}")
        print(f"Archivo de configuración: {self.config_file}")
        print(f"Directorio de resultados: {self.results_dir}")
        
        if active_hotels:
            print(f"\nHoteles monitoreados:")
            for hotel in active_hotels:
                print(f"  - {hotel['nombre']} (ID: {hotel['id']})")
        
        print(f"{'='*60}")


def main():
    """
    Función principal del servicio
    """
    print("🏨 SERVICIO DE MONITOREO DE HOTELES 🏨")
    print("=====================================")
    print()
    print("Este servicio:")
    print("✅ Monitorea hoteles cada minuto")
    print("✅ Permite agregar hoteles dinámicamente")
    print("✅ Genera reportes automáticamente")
    print("✅ Funciona 24/7 sin interrupciones")
    print()
    print("Para agregar hoteles, edita el archivo 'hoteles_config.json'")
    print("El servicio detectará los cambios automáticamente.")
    print()
    print("Presiona Ctrl+C para detener el servicio.")
    print("=====================================")
    
    # Crear e iniciar servicio
    service = HotelMonitorService()
    service.start_service()


if __name__ == "__main__":
    main()
