import sqlite3
import os
import shutil
from datetime import datetime, timedelta
import json
from pathlib import Path

class HotelPriceDatabase:
    def __init__(self, db_path="hoteles_precios.db", max_size_mb=100):
        """
        Inicializa la base de datos de precios de hoteles
        
        Args:
            db_path: Ruta del archivo de base de datos
            max_size_mb: Tamaño máximo en MB antes de crear nueva DB
        """
        self.db_path = db_path
        self.max_size_mb = max_size_mb
        self.backup_dir = "db_backups"
        
        # Crear directorio de backups
        os.makedirs(self.backup_dir, exist_ok=True)
        
        # Verificar si necesitamos crear nueva DB por tamaño
        self._check_and_rotate_database()
        
        # Inicializar base de datos
        self._init_database()
    
    def _check_and_rotate_database(self):
        """
        Verifica el tamaño de la DB y crea una nueva si es necesario
        """
        if os.path.exists(self.db_path):
            size_mb = os.path.getsize(self.db_path) / (1024 * 1024)
            
            if size_mb > self.max_size_mb:
                # Crear backup con timestamp
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_path = os.path.join(self.backup_dir, f"hoteles_precios_backup_{timestamp}.db")
                
                print(f"📦 Base de datos grande ({size_mb:.1f}MB). Creando backup: {backup_path}")
                shutil.copy2(self.db_path, backup_path)
                
                # Eliminar DB actual para crear una nueva
                os.remove(self.db_path)
                print(f"✅ Nueva base de datos creada. Backup guardado en: {backup_path}")
    
    def _init_database(self):
        """
        Inicializa las tablas de la base de datos
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabla de hoteles
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS hoteles (
                    id TEXT PRIMARY KEY,
                    nombre TEXT NOT NULL,
                    url TEXT NOT NULL,
                    activo BOOLEAN DEFAULT TRUE,
                    dias_adelante INTEGER DEFAULT 20,
                    aumento_porcentaje INTEGER DEFAULT 25,
                    fecha_agregado TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ultima_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Tabla de precios históricos
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS precios_historicos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    hotel_id TEXT NOT NULL,
                    fecha_estancia DATE NOT NULL,
                    precio_original REAL,
                    precio_con_aumento REAL,
                    aumento_porcentaje INTEGER,
                    ganancia REAL,
                    fecha_obtencion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    hora_obtencion TIME DEFAULT (TIME('now', 'localtime')),
                    status TEXT DEFAULT 'success',
                    url_consulta TEXT,
                    error_mensaje TEXT,
                    availability_status TEXT DEFAULT 'available',
                    status_mensaje TEXT,
                    FOREIGN KEY (hotel_id) REFERENCES hoteles (id)
                )
            ''')
            
            # Agregar nuevas columnas si no existen (para actualizaciones)
            try:
                cursor.execute('ALTER TABLE precios_historicos ADD COLUMN availability_status TEXT DEFAULT "available"')
            except:
                pass  # La columna ya existe
            
            try:
                cursor.execute('ALTER TABLE precios_historicos ADD COLUMN status_mensaje TEXT')
            except:
                pass  # La columna ya existe
            
            # Tabla de estadísticas diarias
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS estadisticas_diarias (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha DATE NOT NULL,
                    hotel_id TEXT NOT NULL,
                    precio_minimo REAL,
                    precio_maximo REAL,
                    precio_promedio REAL,
                    total_consultas INTEGER,
                    consultas_exitosas INTEGER,
                    ganancia_total REAL,
                    fecha_calculo TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (hotel_id) REFERENCES hoteles (id),
                    UNIQUE(fecha, hotel_id)
                )
            ''')
            
            # Tabla de logs del sistema
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS logs_sistema (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    nivel TEXT NOT NULL,
                    mensaje TEXT NOT NULL,
                    hotel_id TEXT,
                    detalles TEXT
                )
            ''')
            
            # Índices para mejorar performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_precios_hotel_fecha ON precios_historicos(hotel_id, fecha_estancia)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_precios_obtencion ON precios_historicos(fecha_obtencion)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_estadisticas_fecha ON estadisticas_diarias(fecha, hotel_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs_sistema(timestamp)')
            
            conn.commit()
            print(f"✅ Base de datos inicializada: {self.db_path}")
    
    def agregar_hotel(self, hotel_data):
        """
        Agrega un nuevo hotel a la base de datos
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO hoteles 
                (id, nombre, url, activo, dias_adelante, aumento_porcentaje, fecha_agregado)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                hotel_data['id'],
                hotel_data['nombre'],
                hotel_data['url'],
                hotel_data.get('activo', True),
                hotel_data.get('dias_adelante', 20),
                hotel_data.get('aumento_porcentaje', 25),
                datetime.now()
            ))
            
            conn.commit()
            self._log_sistema('INFO', f"Hotel agregado: {hotel_data['nombre']}", hotel_data['id'])
    
    def obtener_hoteles(self, solo_activos=False):
        """
        Obtiene la lista de hoteles
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = "SELECT * FROM hoteles"
            if solo_activos:
                query += " WHERE activo = TRUE"
            query += " ORDER BY fecha_agregado DESC"
            
            cursor.execute(query)
            return [dict(row) for row in cursor.fetchall()]
    
    def guardar_precio(self, hotel_id, fecha_estancia, precio_original, precio_con_aumento, 
                      aumento_porcentaje, url_consulta, status='success', error_mensaje=None,
                      availability_status='available', status_mensaje=None):
        """
        Guarda un precio obtenido en la base de datos
        """
        ganancia = precio_con_aumento - precio_original if precio_original and precio_con_aumento else None
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO precios_historicos 
                (hotel_id, fecha_estancia, precio_original, precio_con_aumento, 
                 aumento_porcentaje, ganancia, url_consulta, status, error_mensaje,
                 availability_status, status_mensaje)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                hotel_id, fecha_estancia, precio_original, precio_con_aumento,
                aumento_porcentaje, ganancia, url_consulta, status, error_mensaje,
                availability_status, status_mensaje
            ))
            
            conn.commit()
            
            # Actualizar estadísticas diarias
            self._actualizar_estadisticas_diarias(hotel_id)
    
    def _actualizar_estadisticas_diarias(self, hotel_id):
        """
        Actualiza las estadísticas diarias para un hotel
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Obtener datos del día actual
            hoy = datetime.now().date()
            
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_consultas,
                    COUNT(CASE WHEN status = 'success' THEN 1 END) as consultas_exitosas,
                    MIN(precio_original) as precio_minimo,
                    MAX(precio_original) as precio_maximo,
                    AVG(precio_original) as precio_promedio,
                    SUM(ganancia) as ganancia_total
                FROM precios_historicos 
                WHERE hotel_id = ? AND DATE(fecha_obtencion) = ?
            ''', (hotel_id, hoy))
            
            stats = cursor.fetchone()
            
            if stats[0] > 0:  # Si hay datos
                cursor.execute('''
                    INSERT OR REPLACE INTO estadisticas_diarias
                    (fecha, hotel_id, precio_minimo, precio_maximo, precio_promedio,
                     total_consultas, consultas_exitosas, ganancia_total)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (hoy, hotel_id, stats[2], stats[3], stats[4], stats[0], stats[1], stats[5]))
                
                conn.commit()
    
    def obtener_precios_recientes(self, hotel_id=None, limite=100):
        """
        Obtiene los precios más recientes
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = '''
                SELECT p.*, h.nombre as hotel_nombre
                FROM precios_historicos p
                JOIN hoteles h ON p.hotel_id = h.id
            '''
            params = []
            
            if hotel_id:
                query += " WHERE p.hotel_id = ?"
                params.append(hotel_id)
            
            query += " ORDER BY p.fecha_obtencion DESC LIMIT ?"
            params.append(limite)
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def obtener_estadisticas_tiempo_real(self):
        """
        Obtiene estadísticas en tiempo real para el dashboard
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Estadísticas generales
            cursor.execute('''
                SELECT 
                    COUNT(DISTINCT h.id) as total_hoteles,
                    COUNT(CASE WHEN h.activo THEN 1 END) as hoteles_activos,
                    COUNT(p.id) as total_consultas_hoy,
                    COUNT(CASE WHEN p.status = 'success' THEN 1 END) as consultas_exitosas_hoy,
                    SUM(p.ganancia) as ganancia_total_hoy,
                    AVG(p.precio_original) as precio_promedio_hoy
                FROM hoteles h
                LEFT JOIN precios_historicos p ON h.id = p.hotel_id 
                    AND DATE(p.fecha_obtencion) = DATE('now', 'localtime')
            ''')
            
            stats_generales = dict(cursor.fetchone())
            
            # Últimas actualizaciones por hotel
            cursor.execute('''
                SELECT 
                    h.id,
                    h.nombre,
                    h.aumento_porcentaje,
                    MAX(p.fecha_obtencion) as ultima_actualizacion,
                    COUNT(CASE WHEN DATE(p.fecha_obtencion) = DATE('now', 'localtime') THEN 1 END) as consultas_hoy,
                    SUM(CASE WHEN DATE(p.fecha_obtencion) = DATE('now', 'localtime') THEN p.ganancia END) as ganancia_hoy
                FROM hoteles h
                LEFT JOIN precios_historicos p ON h.id = p.hotel_id
                WHERE h.activo = TRUE
                GROUP BY h.id, h.nombre, h.aumento_porcentaje
                ORDER BY ultima_actualizacion DESC
            ''')
            
            hoteles_stats = [dict(row) for row in cursor.fetchall()]
            
            return {
                'estadisticas_generales': stats_generales,
                'hoteles_estadisticas': hoteles_stats,
                'timestamp': datetime.now().isoformat()
            }
    
    def obtener_historial_hotel(self, hotel_id, dias=30):
        """
        Obtiene el historial de precios de un hotel
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            fecha_limite = datetime.now() - timedelta(days=dias)
            
            cursor.execute('''
                SELECT *
                FROM precios_historicos
                WHERE hotel_id = ? AND fecha_obtencion >= ?
                ORDER BY fecha_obtencion DESC
            ''', (hotel_id, fecha_limite))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def _log_sistema(self, nivel, mensaje, hotel_id=None, detalles=None):
        """
        Registra eventos del sistema en la base de datos
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO logs_sistema (nivel, mensaje, hotel_id, detalles)
                VALUES (?, ?, ?, ?)
            ''', (nivel, mensaje, hotel_id, json.dumps(detalles) if detalles else None))
            
            conn.commit()
    
    def obtener_logs_recientes(self, limite=50):
        """
        Obtiene los logs más recientes del sistema
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT l.*, h.nombre as hotel_nombre
                FROM logs_sistema l
                LEFT JOIN hoteles h ON l.hotel_id = h.id
                ORDER BY l.timestamp DESC
                LIMIT ?
            ''', (limite,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def limpiar_datos_antiguos(self, dias_retener=90):
        """
        Limpia datos antiguos para mantener la DB optimizada
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            fecha_limite = datetime.now() - timedelta(days=dias_retener)
            
            # Limpiar precios históricos antiguos
            cursor.execute('''
                DELETE FROM precios_historicos 
                WHERE fecha_obtencion < ?
            ''', (fecha_limite,))
            
            precios_eliminados = cursor.rowcount
            
            # Limpiar logs antiguos
            cursor.execute('''
                DELETE FROM logs_sistema 
                WHERE timestamp < ?
            ''', (fecha_limite,))
            
            logs_eliminados = cursor.rowcount
            
            conn.commit()
            
            print(f"🧹 Limpieza completada: {precios_eliminados} precios y {logs_eliminados} logs eliminados")
            return precios_eliminados, logs_eliminados
    
    def obtener_info_database(self):
        """
        Obtiene información sobre la base de datos
        """
        info = {
            'archivo': self.db_path,
            'tamaño_mb': 0,
            'total_hoteles': 0,
            'total_precios': 0,
            'total_logs': 0,
            'backups_disponibles': []
        }
        
        if os.path.exists(self.db_path):
            info['tamaño_mb'] = round(os.path.getsize(self.db_path) / (1024 * 1024), 2)
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("SELECT COUNT(*) FROM hoteles")
                info['total_hoteles'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM precios_historicos")
                info['total_precios'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM logs_sistema")
                info['total_logs'] = cursor.fetchone()[0]
        
        # Listar backups disponibles
        if os.path.exists(self.backup_dir):
            backups = [f for f in os.listdir(self.backup_dir) if f.endswith('.db')]
            info['backups_disponibles'] = sorted(backups, reverse=True)
        
        return info

    def obtener_total_precios(self):
        """
        Obtiene el total de precios almacenados en la base de datos
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM precios_historicos")
                result = cursor.fetchone()
                return result[0] if result else 0
        except Exception as e:
            self._log_sistema('ERROR', f"Error obteniendo total de precios: {str(e)}", 'system')
            return 0
    
    def obtener_estadisticas_hotel(self, hotel_id):
        """
        Obtiene las estadísticas más recientes de un hotel
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT precio_min, precio_max, precio_promedio, total_consultas,
                           fecha_actualizacion
                    FROM estadisticas_diarias 
                    WHERE hotel_id = ? 
                    ORDER BY fecha_actualizacion DESC 
                    LIMIT 1
                """, (hotel_id,))
                
                result = cursor.fetchone()
                if result:
                    return {
                        'precio_min': result[0],
                        'precio_max': result[1], 
                        'precio_promedio': result[2],
                        'total_consultas': result[3],
                        'cambio_porcentual': 0,  # Calculado dinámicamente
                        'fecha_actualizacion': result[4]
                    }
                return None
                
        except Exception as e:
            self._log_sistema('ERROR', f"Error obteniendo estadísticas del hotel {hotel_id}: {str(e)}", hotel_id)
            return None

    def obtener_precios_hotel(self, hotel_id, limite=10):
        """
        Obtiene los precios más recientes de un hotel específico
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT hotel_id, fecha_estancia, precio_original, precio_con_aumento,
                           aumento_porcentaje, ganancia, fecha_obtencion, url_consulta,
                           availability_status, status_mensaje
                    FROM precios_historicos 
                    WHERE hotel_id = ?
                    ORDER BY fecha_obtencion DESC 
                    LIMIT ?
                """, (hotel_id, limite))
                
                columns = ['hotel_id', 'fecha_estancia', 'precio_actual', 'precio_aumentado',
                          'aumento_porcentaje', 'ganancia', 'fecha_consulta', 'url_consulta',
                          'availability_status', 'status_mensaje']
                
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
                
        except Exception as e:
            self._log_sistema('ERROR', f"Error obteniendo precios del hotel {hotel_id}: {str(e)}", hotel_id)
            return []
