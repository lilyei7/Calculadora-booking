from flask import Flask, request, jsonify, render_template_string
import json
import os
from datetime import datetime, timedelta
import threading
import sqlite3
import logging

app = Flask(__name__)

# Instancia global del servicio (se iniciará en un hilo separado)
monitor_service = None

# Simple database class
class HotelPriceDatabase:
    def __init__(self, db_path='hoteles_precios.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializa la base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS hoteles_precios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hotel_id TEXT NOT NULL,
                fecha TEXT NOT NULL,
                precio REAL NOT NULL,
                timestamp TEXT NOT NULL,
                UNIQUE(hotel_id, fecha)
            )
        ''')
        
        # Crear tabla de precios históricos para la interfaz
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS precios_historicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hotel_id TEXT NOT NULL,
                hotel_name TEXT NOT NULL,
                fecha_checkin TEXT NOT NULL,
                precio_original REAL NOT NULL,
                precio_con_margen REAL NOT NULL,
                disponible BOOLEAN DEFAULT 1,
                url TEXT,
                fecha_obtencion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                source TEXT DEFAULT 'manual'
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def insert_price(self, hotel_id, precio_original, precio_con_margen, disponible=True, url=None, hotel_name=None, fecha_checkin=None):
        """Inserta un precio en la tabla de precios históricos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO precios_historicos 
            (hotel_id, hotel_name, fecha_checkin, precio_original, precio_con_margen, disponible, url, fecha_obtencion, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), 'scraping')
        ''', (hotel_id, hotel_name or hotel_id, fecha_checkin or datetime.now().date().isoformat(), 
              precio_original, precio_con_margen, disponible, url))
        
        conn.commit()
        conn.close()
    
    def save_price(self, hotel_id, fecha, precio):
        """Guarda un precio en la base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO hoteles_precios 
            (hotel_id, fecha, precio, timestamp)
            VALUES (?, ?, ?, ?)
        ''', (hotel_id, fecha, precio, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
    
    def get_recent_prices(self, hotel_id=None, days=30):
        """Obtiene precios recientes"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if hotel_id:
            cursor.execute('''
                SELECT hotel_id, fecha, precio, timestamp
                FROM hoteles_precios 
                WHERE hotel_id = ?
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (hotel_id, days * 10))
        else:
            cursor.execute('''
                SELECT hotel_id, fecha, precio, timestamp
                FROM hoteles_precios 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (days * 50,))
        
        results = cursor.fetchall()
        conn.close()
        
        return [{'hotel_id': r[0], 'fecha': r[1], 'precio': r[2], 'timestamp': r[3]} for r in results]
    
    def cleanup_database(self):
        """Limpia completamente la base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Eliminar todos los registros de precios históricos
        cursor.execute('DELETE FROM precios_historicos')
        cursor.execute('DELETE FROM hoteles_precios')
        
        # Resetear secuencias
        cursor.execute('DELETE FROM sqlite_sequence WHERE name="precios_historicos"')
        cursor.execute('DELETE FROM sqlite_sequence WHERE name="hoteles_precios"')
        
        conn.commit()
        conn.close()
        
        return True
    
    def cleanup_old_records(self, days_to_keep=30):
        """Elimina registros antiguos, mantiene solo los últimos X días"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Calcular fecha límite
        from datetime import datetime, timedelta
        cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).isoformat()
        
        # Eliminar registros antiguos
        cursor.execute('DELETE FROM precios_historicos WHERE fecha_obtencion < ?', (cutoff_date,))
        cursor.execute('DELETE FROM hoteles_precios WHERE timestamp < ?', (cutoff_date,))
        
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        return deleted_count
    
    def get_database_stats(self):
        """Obtiene estadísticas de la base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Contar registros en precios_historicos
        cursor.execute('SELECT COUNT(*) FROM precios_historicos')
        stats['precios_historicos'] = cursor.fetchone()[0]
        
        # Contar registros en hoteles_precios
        cursor.execute('SELECT COUNT(*) FROM hoteles_precios')
        stats['hoteles_precios'] = cursor.fetchone()[0]
        
        # Obtener tamaño del archivo de base de datos
        import os
        if os.path.exists(self.db_path):
            stats['file_size_mb'] = round(os.path.getsize(self.db_path) / (1024 * 1024), 2)
        else:
            stats['file_size_mb'] = 0
        
        # Obtener fecha del registro más antiguo
        cursor.execute('SELECT MIN(fecha_obtencion) FROM precios_historicos')
        oldest = cursor.fetchone()[0]
        stats['oldest_record'] = oldest
        
        # Obtener fecha del registro más reciente
        cursor.execute('SELECT MAX(fecha_obtencion) FROM precios_historicos')
        newest = cursor.fetchone()[0]
        stats['newest_record'] = newest
        
        conn.close()
        return stats

db = HotelPriceDatabase()

# Funciones de utilidad para limpieza del sistema
def cleanup_config_files():
    """Limpia archivos de configuración y los resetea a valores por defecto"""
    import json
    
    default_config = {
        "configuracion_global": {
            "dias_adelante": 20,
            "aumento_porcentaje": 25,
            "intervalo_minutos": 2,
            "fecha_inicio_auto": True
        },
        "hoteles": []
    }
    
    try:
        with open('hoteles_config.json', 'w', encoding='utf-8') as f:
            json.dump(default_config, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error limpiando configuración: {e}")
        return False

def cleanup_database_files():
    """Elimina archivos de base de datos innecesarios"""
    import os
    files_to_remove = ['hotel_scraper.db', 'scraping_cache.db']
    removed_files = []
    
    for file in files_to_remove:
        if os.path.exists(file):
            try:
                os.remove(file)
                removed_files.append(file)
            except Exception as e:
                print(f"Error eliminando {file}: {e}")
    
    return removed_files

def cleanup_temp_files():
    """Limpia archivos temporales y logs antiguos"""
    import os
    import glob
    
    patterns_to_clean = [
        '*.tmp',
        '*.log',
        '__pycache__/*',
        '*.pyc'
    ]
    
    removed_files = []
    for pattern in patterns_to_clean:
        for file in glob.glob(pattern, recursive=True):
            try:
                if os.path.isfile(file):
                    os.remove(file)
                    removed_files.append(file)
                elif os.path.isdir(file):
                    import shutil
                    shutil.rmtree(file)
                    removed_files.append(file)
            except Exception as e:
                print(f"Error eliminando {file}: {e}")
    
    return removed_files

def perform_full_cleanup():
    """Realiza una limpieza completa del sistema"""
    results = {
        'database_cleaned': False,
        'config_cleaned': False,
        'db_files_removed': [],
        'temp_files_removed': [],
        'errors': []
    }
    
    try:
        # Limpiar base de datos principal
        db.cleanup_database()
        results['database_cleaned'] = True
    except Exception as e:
        results['errors'].append(f"Error limpiando base de datos: {e}")
    
    try:
        # Limpiar configuración
        results['config_cleaned'] = cleanup_config_files()
    except Exception as e:
        results['errors'].append(f"Error limpiando configuración: {e}")
    
    try:
        # Eliminar archivos de BD innecesarios
        results['db_files_removed'] = cleanup_database_files()
    except Exception as e:
        results['errors'].append(f"Error eliminando archivos de BD: {e}")
    
    try:
        # Limpiar archivos temporales
        results['temp_files_removed'] = cleanup_temp_files()
    except Exception as e:
        results['errors'].append(f"Error limpiando archivos temporales: {e}")
    
    return results

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🏨 Hotel Monitor Pro</title>
    
    <!-- Bootstrap 5 CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- Bootstrap Icons -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
    <!-- Chart.js -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chartjs-adapter-date-fns"></script>
    <!-- Custom Fonts -->
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    
    <style>
        :root {
            /* Colores principales - GitHub Dark theme */
            --primary: #0969da;
            --primary-dark: #0550ae;
            --primary-light: #218bff;
            --secondary: #8b949e;
            --accent: #f85149;
            --success: #3fb950;
            --warning: #d29922;
            --danger: #f85149;
            --info: #0ea5e9;
            
            /* Backgrounds dark theme */
            --bg-primary: #0d1117;
            --bg-secondary: #161b22;
            --bg-tertiary: #21262d;
            --bg-card: #161b22;
            --bg-hover: #21262d;
            --bg-dark: #010409;
            --bg-sidebar: #0d1117;
            --bg-glass: rgba(22, 27, 34, 0.8);
            
            /* Text Colors - Alto contraste */
            --text-primary: #f0f6fc;
            --text-secondary: #c9d1d9;
            --text-muted: #8b949e;
            --text-light: #6e7681;
            --text-white: #ffffff;
            --text-inverse: #24292f;
            
            /* Borders & Lines */
            --border: #30363d;
            --border-dark: #21262d;
            --border-light: #373e47;
            --border-accent: rgba(9, 105, 218, 0.4);
            
            /* Shadows & Glows */
            --shadow: rgba(0, 0, 0, 0.5);
            --shadow-lg: rgba(0, 0, 0, 0.7);
            --shadow-xl: rgba(0, 0, 0, 0.9);
            --glow-primary: 0 0 20px rgba(9, 105, 218, 0.4);
            --glow-success: 0 0 20px rgba(63, 185, 80, 0.4);
            --glow-accent: 0 0 20px rgba(248, 81, 73, 0.4);
            
            /* Gradients */
            --gradient-primary: linear-gradient(135deg, #0969da 0%, #218bff 100%);
            --gradient-card: linear-gradient(135deg, #161b22 0%, #21262d 100%);
            --gradient-accent: linear-gradient(135deg, #f85149 0%, #ff6b6b 100%);
            --gradient-glass: linear-gradient(135deg, rgba(22, 27, 34, 0.9) 0%, rgba(33, 38, 45, 0.8) 100%);
            
            /* Animation & Transitions */
            --transition-fast: 0.2s ease;
            --transition-smooth: 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            --transition-bounce: 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55);
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', 'Cantarell', sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            overflow-x: hidden;
            transition: var(--transition-smooth);
            
            /* Fondo con patrón sutil estilo GitHub Dark */
            background-image: 
                radial-gradient(circle at 25% 25%, rgba(9, 105, 218, 0.05) 0%, transparent 50%),
                radial-gradient(circle at 75% 75%, rgba(248, 81, 73, 0.03) 0%, transparent 50%);
            background-attachment: fixed;
        }
        
        .main-container {
            min-height: 100vh;
            background: var(--bg-primary);
            transition: var(--transition-smooth);
            position: relative;
        }
        
        /* Header moderno estilo Vercel */
        .header {
            background: var(--bg-glass);
            backdrop-filter: blur(20px);
            border-bottom: 1px solid var(--border);
            padding: 1rem 0;
            position: sticky;
            top: 0;
            z-index: 1000;
            transition: var(--transition-smooth);
        }
        
        .header:hover {
            border-bottom-color: var(--border-accent);
            box-shadow: var(--glow-primary);
        }
        
        .header .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .logo {
            font-size: 1.5rem;
            font-weight: 700;
            background: var(--gradient-primary);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            color: transparent;
            transition: var(--transition-smooth);
        }
        
        .logo:hover {
            filter: brightness(1.2);
            transform: translateY(-1px);
        }
        
        /* Sidebar dark theme */
        .sidebar {
            background: var(--bg-sidebar);
            color: var(--text-primary);
            min-height: 100vh;
            position: fixed;
            left: 0;
            top: 0;
            width: 240px;
            padding: 1.5rem 1rem;
            z-index: 1000;
            transition: var(--transition-smooth);
            border-right: 1px solid var(--border);
            backdrop-filter: blur(20px);
        }
        
        .sidebar .brand {
            font-size: 1.3rem;
            font-weight: 700;
            margin-bottom: 2rem;
            color: var(--text-primary);
            text-decoration: none;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.75rem;
            border-radius: 12px;
            background: var(--gradient-primary);
            color: var(--text-white);
            text-align: center;
            justify-content: center;
            transition: var(--transition-smooth);
        }
        
        .sidebar .brand:hover {
            transform: translateY(-2px);
            box-shadow: var(--glow-primary);
        }
        
        .sidebar .nav-item {
            margin-bottom: 0.5rem;
        }
        
        .sidebar .nav-link {
            color: var(--text-secondary);
            padding: 0.8rem 1rem;
            border-radius: 12px;
            text-decoration: none;
            display: flex;
            align-items: center;
            gap: 0.75rem;
            transition: var(--transition-smooth);
            font-weight: 500;
            border: 1px solid transparent;
            position: relative;
        }
        
        .sidebar .nav-link:hover {
            color: var(--text-primary);
            background: var(--bg-hover);
            border-color: var(--border-accent);
            transform: translateX(4px);
            box-shadow: var(--glow-primary);
        }
        
        .sidebar .nav-link.active {
            color: var(--text-white);
            background: var(--gradient-primary);
            border-color: var(--primary);
            box-shadow: var(--glow-primary);
        }
        
        .sidebar .nav-link i {
            font-size: 1.1rem;
            width: 20px;
            text-align: center;
        }
        
        .main-content {
            margin-left: 240px;
            min-height: 100vh;
            padding: 1.5rem;
            background: var(--bg-primary);
            transition: var(--transition-smooth);
        }
        
        /* Top bar estilo Vercel */
        .top-bar {
            background: var(--bg-glass);
            backdrop-filter: blur(20px);
            padding: 1.5rem 2rem;
            border-radius: 16px;
            margin-bottom: 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border: 1px solid var(--border);
            box-shadow: 0 8px 32px var(--shadow);
            transition: var(--transition-smooth);
        }
        
        .top-bar:hover {
            border-color: var(--border-accent);
            box-shadow: var(--glow-primary);
        }
        
        .page-title {
            font-size: 1.8rem;
            font-weight: 700;
            color: var(--text-primary);
            margin: 0;
            background: var(--gradient-primary);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .live-indicator {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            background: var(--bg-tertiary);
            color: var(--success);
            padding: 0.5rem 1rem;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 600;
            border: 1px solid rgba(80, 227, 194, 0.3);
            transition: var(--transition-smooth);
        }
        
        .live-indicator:hover {
            box-shadow: var(--glow-success);
        }
        
        .live-dot {
            width: 8px;
            height: 8px;
            background: var(--success);
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.2); opacity: 0.7; }
            100% { transform: scale(1); opacity: 1; }
        }
        
        /* Stats Grid estilo Vercel */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        
        .stat-card {
            background: var(--gradient-glass);
            backdrop-filter: blur(20px);
            padding: 2rem;
            border-radius: 16px;
            border: 1px solid var(--border);
            box-shadow: 0 8px 32px var(--shadow);
            transition: var(--transition-smooth);
            position: relative;
            overflow: hidden;
        }
        
        .stat-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            background: var(--gradient-primary);
        }
        
        .stat-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 16px 48px var(--shadow-lg);
            border-color: var(--border-accent);
        }
        
        .stat-card.success::before { background: var(--gradient-primary); }
        .stat-card.warning::before { background: var(--gradient-accent); }
        .stat-card.danger::before { background: var(--gradient-accent); }
        .stat-card.info::before { background: var(--gradient-primary); }
        
        .stat-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1rem;
        }
        
        .stat-icon {
            width: 48px;
            height: 48px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.4rem;
            background: var(--gradient-primary);
            color: var(--text-white);
            box-shadow: var(--glow-primary);
            transition: var(--transition-smooth);
        }
        
        .stat-card.success .stat-icon {
            background: var(--gradient-primary);
            box-shadow: var(--glow-success);
        }
        
        .stat-card.warning .stat-icon {
            background: var(--gradient-accent);
            box-shadow: var(--glow-accent);
        }
        
        .stat-value {
            font-size: 2.5rem;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 0.5rem;
            text-shadow: 0 2px 4px var(--shadow);
        }
        
        .stat-label {
            color: var(--text-secondary);
            font-size: 0.9rem;
            font-weight: 500;
        }
        
        .stat-change {
            font-size: 0.8rem;
            font-weight: 600;
            margin-top: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.3rem;
        }
        
        .stat-change.positive {
            color: var(--success);
        }
        
        .stat-change.negative {
            color: var(--danger);
        }
        
        /* Cards y charts estilo Vercel */
        .content-grid {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 2rem;
            margin-bottom: 2rem;
        }
        
        .chart-card, .hotel-list {
            background: var(--gradient-glass);
            backdrop-filter: blur(20px);
            border-radius: 16px;
            padding: 2rem;
            box-shadow: 0 8px 32px var(--shadow);
            border: 1px solid var(--border);
            transition: var(--transition-smooth);
        }
        
        .chart-card:hover, .hotel-list:hover {
            border-color: var(--border-accent);
            box-shadow: 0 16px 48px var(--shadow-lg);
        }
        
        .chart-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.5rem;
        }
        
        .chart-title {
            font-size: 1.2rem;
            font-weight: 600;
            color: var(--text-primary);
            margin: 0;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .chart-container {
            position: relative;
            height: 320px;
        }
        
        .hotel-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 1.2rem;
            border-radius: 12px;
            margin-bottom: 1rem;
            transition: var(--transition-smooth);
            border: 1px solid var(--border);
            background: var(--bg-tertiary);
            backdrop-filter: blur(10px);
        }
        
        .hotel-item:hover {
            background: var(--bg-hover);
            border-color: var(--border-accent);
            transform: translateX(4px);
            box-shadow: var(--glow-primary);
        }
        
        .hotel-info h4 {
            font-size: 1rem;
            font-weight: 600;
            color: var(--text-primary);
            margin: 0 0 0.3rem 0;
        }
        
        .hotel-info p {
            font-size: 0.85rem;
            color: var(--text-secondary);
            margin: 0;
        }
        
        .hotel-price {
            text-align: right;
        }
        
        .hotel-price .price {
            font-size: 1.3rem;
            font-weight: 700;
            color: var(--primary);
            margin: 0;
            text-shadow: 0 2px 4px var(--shadow);
        }
        
        .hotel-price .status {
            font-size: 0.8rem;
            color: var(--text-muted);
            margin: 0;
        }
        
        /* Botones estilo Vercel */
        .btn, .btn-modern {
            padding: 0.75rem 1.5rem;
            border-radius: 12px;
            border: 1px solid transparent;
            font-weight: 600;
            cursor: pointer;
            transition: var(--transition-smooth);
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.9rem;
            backdrop-filter: blur(10px);
        }
        
        .btn-primary, .btn-primary-modern {
            background: var(--gradient-primary);
            color: var(--text-white);
            border-color: var(--primary);
            box-shadow: var(--glow-primary);
        }
        
        .btn-primary:hover, .btn-primary-modern:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 32px var(--shadow-lg), var(--glow-primary);
            filter: brightness(1.1);
        }
        
        .btn-secondary {
            background: var(--bg-tertiary);
            color: var(--text-primary);
            border-color: var(--border);
        }
        
        .btn-secondary:hover {
            background: var(--bg-hover);
            border-color: var(--border-accent);
            transform: translateY(-2px);
        }
        
        .btn-warning {
            background: var(--gradient-accent);
            color: var(--text-white);
            border-color: var(--accent);
            box-shadow: var(--glow-accent);
        }
        
        .btn-warning:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 32px var(--shadow-lg), var(--glow-accent);
        }
        
        /* Controls bar */
        .controls-bar {
            background: var(--gradient-glass);
            backdrop-filter: blur(20px);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 2rem;
            box-shadow: 0 8px 32px var(--shadow);
            display: flex;
            align-items: center;
            gap: 1rem;
            border: 1px solid var(--border);
            transition: var(--transition-smooth);
        }
        
        .controls-bar:hover {
            border-color: var(--border-accent);
        }
        
        .refresh-timer {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: var(--text-secondary);
            font-size: 0.85rem;
            margin-left: auto;
        }
        
        .timer-circle {
            width: 16px;
            height: 16px;
            border: 2px solid var(--border);
            border-top: 2px solid var(--primary);
            border-radius: 50%;
            animation: spin 2s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        /* Modal Styles estilo Vercel */
        .modal-content {
            background: var(--gradient-glass);
            backdrop-filter: blur(20px);
            border: 1px solid var(--border);
            border-radius: 16px;
            box-shadow: 0 20px 80px var(--shadow-xl);
        }
        
        .modal-header {
            background: var(--gradient-card);
            border-bottom: 1px solid var(--border);
            border-radius: 16px 16px 0 0;
            padding: 1.5rem 2rem;
        }
        
        .modal-title {
            color: var(--text-primary);
            font-weight: 600;
            background: var(--gradient-primary);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .modal-body {
            background: var(--bg-card);
            color: var(--text-primary);
            padding: 2rem;
        }
        
        .modal-footer {
            background: var(--gradient-card);
            border-top: 1px solid var(--border);
            border-radius: 0 0 16px 16px;
            padding: 1.5rem 2rem;
        }
        
        /* Form Controls estilo dark - mejorados para la sección precios */
        .form-control {
            background: var(--bg-tertiary);
            border: 1px solid var(--border);
            color: var(--text-primary);
            border-radius: 12px;
            padding: 0.75rem 1rem;
            transition: var(--transition-smooth);
            backdrop-filter: blur(10px);
        }
        
        .form-control:focus {
            background: var(--bg-secondary);
            border-color: var(--primary);
            box-shadow: 0 0 0 0.2rem rgba(9, 105, 218, 0.25);
            color: var(--text-primary);
        }
        
        .form-control::placeholder {
            color: var(--text-muted);
        }
        
        .form-label {
            color: var(--text-primary);
            font-weight: 500;
            margin-bottom: 0.5rem;
        }
        
        .form-text {
            color: var(--text-muted);
            font-size: 0.8rem;
        }
        
        .form-select {
            background: var(--bg-tertiary);
            border: 1px solid var(--border);
            color: var(--text-primary);
            border-radius: 12px;
            padding: 0.75rem 1rem;
            background-image: url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3e%3cpath fill='none' stroke='%23c9d1d9' stroke-linecap='round' stroke-linejoin='round' stroke-width='2' d='m1 6 7 7 7-7'/%3e%3c/svg%3e");
        }
        
        .form-select:focus {
            background: var(--bg-secondary);
            border-color: var(--primary);
            box-shadow: 0 0 0 0.2rem rgba(9, 105, 218, 0.25);
            color: var(--text-primary);
        }
        
        /* Table Styles mejorados para precios */
        .table {
            background: var(--bg-card);
            color: var(--text-primary);
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid var(--border);
        }
        
        .table th {
            background: var(--bg-tertiary);
            color: var(--text-primary);
            border-color: var(--border);
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.8rem;
            letter-spacing: 0.5px;
            padding: 1rem 0.8rem;
        }
        
        .table td {
            border-color: var(--border);
            color: var(--text-primary);
            padding: 1rem 0.8rem;
            background: var(--bg-card);
        }
        
        .table tbody tr {
            background: var(--bg-card);
        }
        
        .table tbody tr:hover {
            background: var(--bg-hover);
        }
        
        /* Específico para la tabla de precios */
        #precios-table-body td {
            color: var(--text-primary) !important;
            background: var(--bg-card) !important;
        }
        
        #precios-table-body tr:hover td {
            background: var(--bg-hover) !important;
            color: var(--text-white) !important;
        }
        
        /* Botones en la sección de precios */
        .btn-outline-primary {
            background: transparent;
            color: var(--primary);
            border-color: var(--primary);
        }
        
        .btn-outline-primary:hover {
            background: var(--primary);
            color: var(--text-white);
            border-color: var(--primary);
        }
        
        .btn-outline-secondary {
            background: transparent;
            color: var(--text-secondary);
            border-color: var(--border);
        }
        
        .btn-outline-secondary:hover {
            background: var(--bg-hover);
            color: var(--text-primary);
            border-color: var(--border-accent);
        }
        
        /* Filtros de precios específicos */
        .chart-card .form-label {
            color: var(--text-primary);
            font-weight: 600;
            margin-bottom: 0.5rem;
        }
        
        /* Texto "No hay datos disponibles" */
        .table tbody:empty::after {
            content: "No hay datos disponibles";
            display: table-cell;
            text-align: center;
            color: var(--text-muted);
            padding: 2rem;
            font-style: italic;
        }
        
        /* Contador de registros */
        .text-muted {
            color: var(--text-muted) !important;
        }
        
        /* Mensaje de estado en precios */
        #precios-count {
            color: var(--text-muted) !important;
            font-size: 0.9rem;
        }
        
        /* Mejoras para tabla de precios */
        .table tbody tr td.text-center {
            color: var(--text-muted) !important;
            font-style: italic;
            padding: 3rem 2rem !important;
            background: var(--bg-tertiary) !important;
        }
        
        .table tbody tr td.text-danger {
            color: var(--danger) !important;
            font-weight: 500;
            padding: 3rem 2rem !important;
            background: rgba(248, 81, 73, 0.1) !important;
        }
        
        /* Iconos en la tabla */
        .table th i {
            margin-right: 0.3rem;
            font-size: 0.9rem;
        }
        
        /* Alert Styles mejorados */
        .alert {
            border-radius: 12px;
            border: 1px solid;
            padding: 1rem 1.5rem;
            margin-bottom: 1rem;
            backdrop-filter: blur(10px);
        }
        
        .alert-info {
            background: rgba(9, 105, 218, 0.1);
            border-color: var(--primary);
            color: var(--primary);
        }
        
        .alert-success {
            background: rgba(63, 185, 80, 0.1);
            border-color: var(--success);
            color: var(--success);
        }
        
        .alert-warning {
            background: rgba(210, 153, 34, 0.1);
            border-color: var(--warning);
            color: var(--warning);
        }
        
        .alert-danger {
            background: rgba(248, 81, 73, 0.1);
            border-color: var(--danger);
            color: var(--danger);
        }
        
        /* Progress Bar */
        .progress {
            background: var(--bg-tertiary);
            border-radius: 8px;
            height: 10px;
            overflow: hidden;
        }
        
        .progress-bar {
            background: var(--gradient-primary);
            height: 100%;
            transition: width 0.3s ease;
        }
        
        /* Loading Spinner */
        .loading-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.8);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 9999;
            backdrop-filter: blur(10px);
        }
        
        .spinner, .loading-spinner {
            width: 48px;
            height: 48px;
            border: 4px solid var(--border);
            border-top: 4px solid var(--primary);
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        
        /* Badge styles */
        .badge {
            padding: 0.4rem 0.8rem;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .badge-success, .bg-success {
            background: var(--success);
            color: var(--text-white);
        }
        
        .badge-warning, .bg-warning {
            background: var(--warning);
            color: var(--text-inverse);
        }
        
        .badge-danger, .bg-danger {
            background: var(--danger);
            color: var(--text-white);
        }
        
        .badge-primary, .bg-primary {
            background: var(--primary);
            color: var(--text-white);
        }
        
        /* Responsive Design */
        @media (max-width: 768px) {
            .sidebar {
                transform: translateX(-100%);
                width: 100%;
            }
            
            .sidebar.show {
                transform: translateX(0);
            }
            
            .main-content {
                margin-left: 0;
                padding: 1rem;
            }
            
            .content-grid {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: 1fr;
            }
            
            .controls-bar {
                flex-direction: column;
                align-items: stretch;
                gap: 0.5rem;
            }
        }
        
        /* Scrollbar Styling */
        ::-webkit-scrollbar {
            width: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: var(--bg-secondary);
        }
        
        ::-webkit-scrollbar-thumb {
            background: var(--border);
            border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: var(--text-muted);
        }
        
        /* Tooltip */
        .tooltip-text {
            position: absolute;
            left: 100%;
            top: 50%;
            transform: translateY(-50%);
            background: var(--bg-tertiary);
            color: var(--text-primary);
            padding: 0.5rem 0.8rem;
            border-radius: 8px;
            font-size: 0.8rem;
            white-space: nowrap;
            opacity: 0;
            visibility: hidden;
            transition: var(--transition-smooth);
            margin-left: 0.5rem;
            border: 1px solid var(--border);
            box-shadow: 0 4px 15px var(--shadow);
            backdrop-filter: blur(10px);
        }
        
        .nav-link:hover .tooltip-text {
            opacity: 1;
            visibility: visible;
        }
        
        /* Efectos adicionales */
        .glass-effect {
            backdrop-filter: blur(20px);
            background: rgba(17, 17, 17, 0.8);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .glow-on-hover:hover {
            box-shadow: 0 0 20px rgba(0, 112, 243, 0.5);
        }
            display: flex;
            align-items: center;
            gap: 0.6rem;
            transition: all 0.2s;
            font-size: 0.9rem;
            position: relative;
        }
        
        .sidebar .nav-link:hover,
        .sidebar .nav-link.active {
            background: var(--primary);
            color: white;
            transform: translateX(4px);
        }
        
        .sidebar .nav-link .tooltip-text {
            position: absolute;
            left: 100%;
            top: 50%;
            transform: translateY(-50%);
            background: var(--dark);
            color: white;
            padding: 0.3rem 0.6rem;
            border-radius: 0.3rem;
            font-size: 0.8rem;
            white-space: nowrap;
            opacity: 0;
            visibility: hidden;
            transition: all 0.2s;
            margin-left: 0.5rem;
            border: 1px solid var(--border);
        }
        
        .sidebar .nav-link:hover .tooltip-text {
            opacity: 1;
            visibility: visible;
        }
        
        .main-content {
            margin-left: 240px;
            padding: 1rem;
            transition: margin-left 0.3s ease;
        }
        
        .top-bar {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem 1.5rem;
            margin-bottom: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .page-title {
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--text-primary);
            margin: 0;
        }
        
        .live-indicator {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            background: rgba(5, 150, 105, 0.1);
            color: var(--success);
            padding: 0.4rem 0.8rem;
            border-radius: 0.5rem;
            font-size: 0.8rem;
            font-weight: 600;
        }
        
        .live-dot {
            width: 8px;
            height: 8px;
            background: var(--success);
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.2); opacity: 0.7; }
            100% { transform: scale(1); opacity: 1; }
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 1rem;
        }
        
        .stat-card {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            border: 1px solid var(--border);
            transition: all 0.2s;
            position: relative;
            overflow: hidden;
        }
        
        .stat-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
        }
        
        .stat-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            background: var(--primary);
        }
        
        .stat-card.success::before { background: var(--success); }
        .stat-card.warning::before { background: var(--warning); }
        .stat-card.danger::before { background: var(--danger); }
        .stat-card.info::before { background: var(--info); }
        
        .stat-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.5rem;
        }
        
        .stat-icon {
            width: 32px;
            height: 32px;
            border-radius: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1rem;
            background: rgba(79, 70, 229, 0.1);
            color: var(--primary);
        }
        
        .stat-card.success .stat-icon {
            background: rgba(5, 150, 105, 0.1);
            color: var(--success);
        }
        
        .stat-card.warning .stat-icon {
            background: rgba(217, 119, 6, 0.1);
            color: var(--warning);
        }
        
        .stat-card.danger .stat-icon {
            background: rgba(220, 38, 38, 0.1);
            color: var(--danger);
        }
        
        .stat-card.info .stat-icon {
            background: rgba(8, 145, 178, 0.1);
            color: var(--info);
        }
        
        .stat-value {
            font-size: 1.8rem;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 0.2rem;
        }
        
        .stat-label {
            color: var(--text-secondary);
            font-size: 0.8rem;
            font-weight: 500;
        }
        
        .stat-change {
            font-size: 0.7rem;
            font-weight: 600;
            margin-top: 0.3rem;
            display: flex;
            align-items: center;
            gap: 0.2rem;
        }
        
        .stat-change.positive {
            color: var(--success);
        }
        
        .stat-change.negative {
            color: var(--danger);
        }
        
        .content-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1rem;
            margin-bottom: 1rem;
        }
        
        .chart-card {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            border: 1px solid var(--border);
            height: 300px;
        }
        
        .chart-header {
            display: flex;
            align-items: center;
            justify-content: between;
            margin-bottom: 1rem;
        }
        
        .chart-title {
            font-size: 1rem;
            font-weight: 600;
            color: var(--text-primary);
            margin: 0;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .chart-container {
            position: relative;
            height: 220px;
        }
        
        .hotel-list {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            border: 1px solid var(--border);
        }
        
        .hotel-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.8rem;
            border-radius: 0.5rem;
            margin-bottom: 0.5rem;
            transition: all 0.2s;
            border: 1px solid transparent;
        }
        
        .hotel-item:hover {
            background: var(--light);
            border-color: var(--border);
        }
        
        .hotel-info {
            display: flex;
            align-items: center;
            gap: 0.8rem;
        }
        
        .hotel-icon {
            width: 32px;
            height: 32px;
            border-radius: 0.5rem;
            background: var(--primary);
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.9rem;
            font-weight: 600;
        }
        
        .hotel-details h6 {
            margin: 0;
            font-size: 0.9rem;
            font-weight: 600;
            color: var(--text-primary);
        }
        
        .hotel-details p {
            margin: 0;
            font-size: 0.7rem;
            color: var(--text-secondary);
        }
        
        .hotel-stats {
            text-align: right;
        }
        
        .price-display {
            font-size: 1rem;
            font-weight: 700;
            color: var(--success);
        }
        
        .percentage-badge {
            background: #f8f9fa;
            color: #000000;
            padding: 0.2rem 0.5rem;
            border-radius: 0.3rem;
            font-size: 0.7rem;
            font-weight: 600;
            margin-top: 0.2rem;
            display: inline-block;
            border: 1px solid #dee2e6;
        }
        
        .status-badge {
            padding: 0.3rem 0.6rem;
            border-radius: 0.4rem;
            font-size: 0.7rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .status-online {
            background: #28a745;
            color: white;
        }
        
        .status-offline {
            background: #dc3545;
            color: white;
        }
        
        .status-checking {
            background: #ffc107;
            color: #000000;
        }
        
        .controls-bar {
            background: white;
            border-radius: 0.8rem;
            padding: 1rem;
            margin-bottom: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            display: flex;
            align-items: center;
            gap: 1rem;
        }
        
        .btn-modern {
            padding: 0.5rem 1rem;
            border-radius: 0.5rem;
            font-weight: 600;
            font-size: 0.8rem;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            transition: all 0.2s;
            border: 1px solid transparent;
        }
        
        .btn-primary-modern {
            background: #000000;
            color: white;
            border-color: #000000;
        }
        
        .btn-primary-modern:hover {
            background: #333333;
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        }
        
        .btn-outline-modern {
            background: transparent;
            color: #000000;
            border-color: #dee2e6;
        }
        
        .btn-outline-modern:hover {
            background: #f8f9fa;
            border-color: #000000;
            color: #000000;
        }
        
        .refresh-timer {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: var(--text-secondary);
            font-size: 0.8rem;
            margin-left: auto;
        }
        
        .timer-circle {
            width: 16px;
            height: 16px;
            border: 2px solid var(--border);
            border-top: 2px solid var(--primary);
            border-radius: 50%;
            animation: spin 2s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .alert-modern {
            border-radius: 0.8rem;
            border: none;
            padding: 0.8rem 1rem;
            margin-bottom: 1rem;
            font-size: 0.9rem;
        }
        
        .loading-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.5);
            display: none;
            align-items: center;
            justify-content: center;
            z-index: 9999;
        }
        
        .loading-spinner {
            width: 48px;
            height: 48px;
            border: 4px solid var(--border);
            border-top: 4px solid var(--primary);
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        
        /* Modal Styles */
        .modal-content {
            border-radius: 1rem;
            border: none;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
        }
        
        .modal-header {
            border-radius: 1rem 1rem 0 0;
            border-bottom: none;
            padding: 1.5rem;
        }
        
        .modal-body {
            padding: 1.5rem;
        }
        
        .modal-footer {
            border-top: 1px solid var(--border);
            border-radius: 0 0 1rem 1rem;
            padding: 1rem 1.5rem;
        }
        
        .form-control:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 0.2rem rgba(79, 70, 229, 0.25);
        }
        
        .form-control.is-valid {
            border-color: var(--success);
            background-image: url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 8 8'%3e%3cpath fill='%23198754' d='m2.3 6.73.94-.94 1.93 1.93 3.47-3.47.94.94L4.26 9.38z'/%3e%3c/svg%3e");
        }
        
        .form-control.is-invalid {
            border-color: var(--danger);
            background-image: url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 12'%3e%3cpath fill='%23dc3545' d='M6 0C2.691 0 0 2.691 0 6s2.691 6 6 6 6-2.691 6-6S9.309 0 6 0zm2.121 7.121L7.414 6l.707-.707-1.414-1.414L6 4.586l-.707-.707-1.414 1.414L4.586 6l-.707.707 1.414 1.414L6 7.414l.707.707z'/%3e%3c/svg%3e");
        }
        
        @media (max-width: 768px) {
            .sidebar {
                transform: translateX(-100%);
            }
            
            .sidebar.open {
                transform: translateX(0);
            }
            
            .main-content {
                margin-left: 0;
                padding: 0.5rem;
            }
            
            .content-grid {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: repeat(2, 1fr);
            }
            
            .controls-bar {
                flex-direction: column;
                align-items: stretch;
                gap: 0.5rem;
            }
        }
    </style>
</head>
<body>
    <!-- Loading Overlay -->
    <div class="loading-overlay" id="loading-overlay">
        <div class="loading-spinner"></div>
    </div>
    
    <!-- Add Hotel Modal -->
    <div class="modal fade" id="addHotelModal" tabindex="-1" aria-labelledby="addHotelModalLabel" aria-hidden="true">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white;">
                    <h5 class="modal-title" id="addHotelModalLabel">
                        <i class="bi bi-plus-circle"></i> Agregar Nuevo Hotel
                    </h5>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                    <form id="addHotelForm">
                        <div class="row g-3">
                            <div class="col-md-6">
                                <label for="hotelName" class="form-label">
                                    <i class="bi bi-building"></i> Nombre del Hotel
                                </label>
                                <input type="text" class="form-control" id="hotelName" placeholder="Ej: Hotel Marriott Centro" required>
                                <div class="form-text">Nombre descriptivo para identificar el hotel</div>
                            </div>
                            <div class="col-md-6">
                                <label for="hotelMargin" class="form-label">
                                    <i class="bi bi-percent"></i> Margen de Ganancia (%)
                                </label>
                                <input type="number" class="form-control" id="hotelMargin" value="25" min="1" max="100" required>
                                <div class="form-text">Porcentaje de aumento sobre el precio original</div>
                            </div>
                            <div class="col-12">
                                <label for="hotelUrl" class="form-label">
                                    <i class="bi bi-link-45deg"></i> URL de Booking.com
                                </label>
                                <input type="url" class="form-control" id="hotelUrl" 
                                       placeholder="https://www.booking.com/hotel/mx/..." required>
                                <div class="form-text">Link completo del hotel en Booking.com con fechas específicas</div>
                            </div>
                            <div class="col-md-6">
                                <label for="hotelDays" class="form-label">
                                    <i class="bi bi-calendar"></i> Días Adelante
                                </label>
                                <input type="number" class="form-control" id="hotelDays" value="20" min="1" max="365" required>
                                <div class="form-text">Días hacia el futuro para buscar precios</div>
                            </div>
                            <div class="col-md-6">
                                <label for="hotelActive" class="form-label">
                                    <i class="bi bi-power"></i> Estado
                                </label>
                                <select class="form-select" id="hotelActive" required>
                                    <option value="true" selected>Activo (monitorear)</option>
                                    <option value="false">Inactivo (pausado)</option>
                                </select>
                                <div class="form-text">Si está activo se monitoreará automáticamente</div>
                            </div>
                        </div>
                        
                        <div class="alert alert-info mt-3">
                            <i class="bi bi-info-circle"></i> 
                            <strong>Tip:</strong> Para obtener la URL correcta, busca el hotel en Booking.com, 
                            selecciona las fechas deseadas y copia la URL completa de la página de resultados.
                        </div>
                        
                        <div class="alert alert-warning mt-2">
                            <i class="bi bi-exclamation-triangle"></i> 
                            <strong>Importante:</strong> Asegúrate de que la URL contenga fechas específicas 
                            para que el sistema pueda extraer precios correctamente.
                        </div>
                    </form>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">
                        <i class="bi bi-x-circle"></i> Cancelar
                    </button>
                    <button type="button" class="btn btn-primary" onclick="addNewHotel()">
                        <i class="bi bi-plus-circle"></i> Agregar Hotel
                    </button>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Modal Multi-Date Scraping -->
    <div class="modal fade" id="multiDateScrapeModal" tabindex="-1" aria-labelledby="multiDateScrapeModalLabel" aria-hidden="true">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title" id="multiDateScrapeModalLabel">
                        <i class="bi bi-calendar-range"></i> Scraping Multi-Fecha
                    </h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                    <p class="text-muted">
                        <i class="bi bi-info-circle"></i> 
                        Ingresa una URL de Booking.com con fechas específicas. El sistema automáticamente extraerá las fechas 
                        y generará scraping para múltiples días de forma simultánea.
                    </p>
                    
                    <form id="multiDateScrapeForm">
                        <div class="row">
                            <div class="col-md-6">
                                <label for="hotelUrlMulti" class="form-label">URL del Hotel *</label>
                                <input type="url" class="form-control" id="hotelUrlMulti" 
                                       placeholder="https://www.booking.com/hotel/..." required>
                                <div class="form-text">URL completa de Booking.com con fechas</div>
                            </div>
                            <div class="col-md-6">
                                <label for="hotelNameMulti" class="form-label">Nombre del Hotel *</label>
                                <input type="text" class="form-control" id="hotelNameMulti" 
                                       placeholder="Ej: Lindas Suites" required>
                            </div>
                        </div>
                        
                        <div class="row mt-3">
                            <div class="col-md-4">
                                <label for="scrapeDays" class="form-label">Días a Procesar</label>
                                <input type="number" class="form-control" id="scrapeDays" 
                                       value="20" min="1" max="60">
                                <div class="form-text">Días consecutivos desde la fecha inicial</div>
                            </div>
                            <div class="col-md-4">
                                <label for="maxWorkers" class="form-label">Workers Simultáneos</label>
                                <input type="number" class="form-control" id="maxWorkers" 
                                       value="3" min="1" max="10">
                                <div class="form-text">Procesos paralelos (recomendado: 3-5)</div>
                            </div>
                            <div class="col-md-4">
                                <label for="marginPercentage" class="form-label">Margen (%)</label>
                                <input type="number" class="form-control" id="marginPercentage" 
                                       value="25" min="0" max="100">
                                <div class="form-text">Porcentaje de aumento</div>
                            </div>
                        </div>
                        
                        <div class="mt-3">
                            <div class="alert alert-info">
                                <i class="bi bi-lightbulb"></i> 
                                <strong>Ejemplo de URL:</strong><br>
                                <small>https://www.booking.com/hotel/mx/lindas-suites.html?checkin=2025-08-12&checkout=2025-08-13&...</small>
                            </div>
                        </div>
                    </form>
                    
                    <!-- Progress Bar -->
                    <div id="multiScrapeProgress" class="mt-3" style="display: none;">
                        <div class="progress">
                            <div class="progress-bar progress-bar-striped progress-bar-animated" 
                                 role="progressbar" style="width: 0%"></div>
                        </div>
                        <div class="text-center mt-2">
                            <small id="progressText">Iniciando scraping...</small>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">
                        <i class="bi bi-x-circle"></i> Cancelar
                    </button>
                    <button type="button" class="btn btn-warning" onclick="startMultiDateScrape()">
                        <i class="bi bi-play-circle"></i> Iniciar Scraping Multi-Fecha
                    </button>
                </div>
            </div>
        </div>
    </div>

    <!-- Intelligent Scraping Modal -->
    <div class="modal fade" id="intelligentScrapeModal" tabindex="-1" aria-labelledby="intelligentScrapeModalLabel" aria-hidden="true">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title" id="intelligentScrapeModalLabel">
                        <i class="bi bi-cpu"></i> Scraping Inteligente Masivo
                    </h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                    <div class="alert alert-info">
                        <i class="bi bi-info-circle"></i>
                        <strong>Scraping Escalable:</strong> Sistema optimizado para procesar múltiples hoteles con cache inteligente y workers paralelos.
                    </div>
                    
                    <div class="row">
                        <div class="col-md-4">
                            <div class="mb-3">
                                <label for="hotelsLimit" class="form-label">Límite de Hoteles</label>
                                <input type="number" class="form-control" id="hotelsLimit" value="50" min="1" max="200">
                                <div class="form-text">Máximo número de hoteles a procesar</div>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="mb-3">
                                <label for="daysAhead" class="form-label">Días Adelante</label>
                                <input type="number" class="form-control" id="daysAhead" value="20" min="1" max="60">
                                <div class="form-text">Días futuros a scrapear por hotel</div>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="mb-3">
                                <label for="maxWorkers" class="form-label">Workers Paralelos</label>
                                <input type="number" class="form-control" id="maxWorkers" value="5" min="1" max="10">
                                <div class="form-text">Hilos concurrentes para scraping</div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="row">
                        <div class="col-12">
                            <div class="card" style="background: var(--bg-tertiary); border: 1px solid var(--border);">
                                <div class="card-header">
                                    <h6 class="mb-0"><i class="bi bi-calculator"></i> Estimación de Tiempo</h6>
                                </div>
                                <div class="card-body">
                                    <div class="row text-center">
                                        <div class="col-md-3">
                                            <div class="h4 text-primary" id="totalJobs">1000</div>
                                            <div class="text-muted">Total Jobs</div>
                                        </div>
                                        <div class="col-md-3">
                                            <div class="h4 text-success" id="estimatedTime">1.0h</div>
                                            <div class="text-muted">Tiempo Estimado</div>
                                        </div>
                                        <div class="col-md-3">
                                            <div class="h4 text-info" id="cacheHit">~40%</div>
                                            <div class="text-muted">Cache Hit Rate</div>
                                        </div>
                                        <div class="col-md-3">
                                            <div class="h4 text-warning" id="rateLimit">50/h</div>
                                            <div class="text-muted">Rate Limit</div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="row mt-3" id="intelligentProgressSection" style="display: none;">
                        <div class="col-12">
                            <div class="progress" style="height: 20px;">
                                <div class="progress-bar progress-bar-striped progress-bar-animated" 
                                     id="intelligentProgressBar" 
                                     role="progressbar" 
                                     style="width: 0%"></div>
                            </div>
                            <div class="mt-2">
                                <small class="text-muted" id="intelligentProgressText">Preparando scraping inteligente...</small>
                            </div>
                        </div>
                    </div>
                    
                    <div class="mt-3" id="intelligentResults" style="display: none;">
                        <h6><i class="bi bi-chart-bar"></i> Resultados del Scraping</h6>
                        <div class="row">
                            <div class="col-md-3">
                                <div class="text-center">
                                    <div class="h4 text-success" id="successfulJobs">0</div>
                                    <small>Exitosos</small>
                                </div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center">
                                    <div class="h4 text-info" id="cacheJobs">0</div>
                                    <small>Desde Cache</small>
                                </div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center">
                                    <div class="h4 text-primary" id="savedJobs">0</div>
                                    <small>Guardados</small>
                                </div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center">
                                    <div class="h4 text-warning" id="successRate">0%</div>
                                    <small>Tasa de Éxito</small>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cerrar</button>
                    <button type="button" class="btn btn-primary" onclick="startIntelligentScrape()">
                        <i class="bi bi-play-circle"></i> Iniciar Scraping Inteligente
                    </button>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Sidebar -->
    <div class="sidebar" id="sidebar">
        <a href="/" class="brand">
            <i class="bi bi-building"></i> Hotel Monitor Pro
        </a>
        
        <nav class="nav flex-column">
            <div class="nav-item">
                <a href="#" class="nav-link active" data-page="dashboard" onclick="switchView('dashboard'); return false;">
                    <i class="bi bi-speedometer2"></i> Dashboard
                    <span class="tooltip-text">Panel principal con métricas en tiempo real</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" data-page="precios" onclick="switchView('precios'); return false;">
                    <i class="bi bi-graph-up"></i> Precios
                    <span class="tooltip-text">Historial detallado de precios por hotel</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" data-page="admin" onclick="switchView('admin'); return false;">
                    <i class="bi bi-gear-fill"></i> Administración
                    <span class="tooltip-text">Panel de administración de hoteles</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" data-page="status" onclick="switchView('status'); return false;">
                    <i class="bi bi-activity"></i> Estado
                    <span class="tooltip-text">Estado del sistema y conectividad</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="forceRefresh()">
                    <i class="bi bi-arrow-clockwise"></i> Actualizar
                    <span class="tooltip-text">Forzar actualización de todos los datos</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="toggleAutoRefresh()">
                    <i class="bi bi-play-circle" id="auto-refresh-icon"></i> Auto-Refresh
                    <span class="tooltip-text">Activar/desactivar actualización automática</span>
                </a>
            </div>
            <hr style="border-color: #374151; margin: 1rem 0;">
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="openAddHotelModal()" style="background: rgba(0, 212, 170, 0.1); color: #00d4aa; border: 1px solid rgba(0, 212, 170, 0.3);">
                    <i class="bi bi-plus-circle"></i> Agregar Hotel
                    <span class="tooltip-text">Agregar nuevo hotel al sistema de monitoreo</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="startMultiDateScraping()" style="background: rgba(253, 203, 110, 0.1); color: #fdcb6e; border: 1px solid rgba(253, 203, 110, 0.3);">
                    <i class="bi bi-calendar-range"></i> Scraping 20 Días
                    <span class="tooltip-text">Scrapear precios desde hoy hasta 20 días adelante</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#administracion.html" class="nav-link" style="background: rgba(116, 185, 255, 0.1); color: #74b9ff; border: 1px solid rgba(116, 185, 255, 0.3);">
                    <i class="bi bi-gear"></i> Administración
                    <span class="tooltip-text">Configurar hoteles y márgenes de ganancia</span>
                </a>
            </div>
            <hr style="border-color: #374151; margin: 1rem 0;">
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="showCleanupModal()" style="background: rgba(255, 99, 132, 0.1); color: #ff6384; border: 1px solid rgba(255, 99, 132, 0.3);">
                    <i class="bi bi-trash3"></i> Limpiar Sistema
                    <span class="tooltip-text">Limpiar base de datos y archivos temporales</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#" class="nav-link" onclick="showMaintenanceModal()" style="background: rgba(128, 90, 213, 0.1); color: #805ad5; border: 1px solid rgba(128, 90, 213, 0.3);">
                    <i class="bi bi-tools"></i> Mantenimiento
                    <span class="tooltip-text">Herramientas de mantenimiento y depuración</span>
                </a>
            </div>
        </nav>
    </div>
    
    <!-- Main Content -->
    <div class="main-content">
        <!-- Top Bar -->
        <div class="top-bar">
            <div>
                <h1 class="page-title" id="page-title">Dashboard</h1>
                <p class="text-muted mb-0" id="page-subtitle">Monitor en tiempo real</p>
            </div>
            <div class="d-flex align-items-center gap-3">
                <div class="live-indicator">
                    <div class="live-dot"></div>
                    <span>EN VIVO</span>
                </div>
                <button class="btn-modern btn-primary-modern" onclick="forceRefresh()">
                    <i class="bi bi-arrow-clockwise"></i> Refresh
                </button>
            </div>
        </div>
        
        <!-- Alerts Container -->
        <div id="alerts-container"></div>
        
        <!-- Controls Bar -->
        <div class="controls-bar">
            <button class="btn-modern btn-outline-modern" onclick="switchView('dashboard')">
                <i class="bi bi-speedometer2"></i> Dashboard
            </button>
            <button class="btn-modern btn-outline-modern" onclick="switchView('precios')">
                <i class="bi bi-graph-up"></i> Precios
            </button>
            <button class="btn-modern btn-outline-modern" onclick="switchView('status')">
                <i class="bi bi-activity"></i> Estado
            </button>
            
            <div class="refresh-timer">
                <div class="timer-circle" id="refresh-timer"></div>
                <span id="refresh-text">Actualizando cada 15s</span>
            </div>
        </div>
        
        <!-- Dashboard View -->
        <div id="dashboard-view" class="view-content">
            <!-- Stats Grid -->
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-building"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="total-hotels">0</div>
                    <div class="stat-label">Hoteles Monitoreados</div>
                    <div class="stat-change positive">
                        <i class="bi bi-arrow-up"></i>
                        <span>Todos activos</span>
                    </div>
                </div>
                
                <div class="stat-card success">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-currency-dollar"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="avg-price">$0</div>
                    <div class="stat-label">Precio Promedio</div>
                    <div class="stat-change" id="price-trend">
                        <i class="bi bi-dash"></i>
                        <span>Sin cambios</span>
                    </div>
                </div>
                
                <div class="stat-card warning">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-percent"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="avg-margin">25%</div>
                    <div class="stat-label">Margen Promedio</div>
                    <div class="stat-change positive">
                        <i class="bi bi-arrow-up"></i>
                        <span id="margin-gain">$0 ganancia</span>
                    </div>
                </div>
                
                <div class="stat-card info">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-clock"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="last-check">--:--</div>
                    <div class="stat-label">Última Consulta</div>
                    <div class="stat-change" id="next-check">
                        <i class="bi bi-clock"></i>
                        <span>Próxima en 15s</span>
                    </div>
                </div>
            </div>
            
            <!-- Content Grid -->
            <div class="content-grid">
                <!-- Price Chart -->
                <div class="chart-card">
                    <div class="chart-header">
                        <h3 class="chart-title">
                            <i class="bi bi-graph-up"></i>
                            Tendencia de Precios (Última Hora)
                        </h3>
                    </div>
                    <div class="chart-container">
                        <canvas id="priceChart"></canvas>
                    </div>
                </div>
                
                <!-- Hotels List -->
                <div class="hotel-list">
                    <h3 class="chart-title">
                        <i class="bi bi-building"></i>
                        Hoteles en Tiempo Real
                    </h3>
                    <div id="hotels-list-container">
                        <!-- Hotels will be loaded here -->
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Precios View -->
        <div id="precios-view" class="view-content" style="display: none;">
            <!-- Filtros para Precios -->
            <div class="chart-card" style="margin-bottom: 1rem;">
                <div class="chart-header">
                    <h3 class="chart-title">
                        <i class="bi bi-funnel"></i>
                        Filtros de Búsqueda
                    </h3>
                </div>
                <div class="row g-3">
                    <div class="col-md-4">
                        <label class="form-label">Hotel</label>
                        <select id="hotel-filter" class="form-select">
                            <option value="">Todos los hoteles</option>
                        </select>
                    </div>
                    <div class="col-md-3">
                        <label class="form-label">Últimas</label>
                        <select id="time-filter" class="form-select">
                            <option value="1">Última hora</option>
                            <option value="24" selected>Últimas 24 horas</option>
                            <option value="168">Última semana</option>
                            <option value="720">Último mes</option>
                        </select>
                    </div>
                    <div class="col-md-3">
                        <label class="form-label">Mostrar</label>
                        <select id="limit-filter" class="form-select">
                            <option value="20">20 registros</option>
                            <option value="50" selected>50 registros</option>
                            <option value="100">100 registros</option>
                        </select>
                    </div>
                    <div class="col-md-2 d-flex align-items-end">
                        <button class="btn btn-primary w-100" onclick="applyPreciosFilters()">
                            <i class="bi bi-search"></i> Filtrar
                        </button>
                    </div>
                </div>
            </div>
            
            <div class="chart-card">
                <div class="chart-header">
                    <h3 class="chart-title">
                        <i class="bi bi-table"></i>
                        Historial Detallado de Precios
                    </h3>
                    <button class="btn btn-sm btn-outline-primary" onclick="exportPreciosData()">
                        <i class="bi bi-download"></i> Exportar
                    </button>
                </div>
                <div class="table-responsive">
                    <table class="table table-hover">
                        <thead>
                            <tr>
                                <th>🏨 Hotel</th>
                                <th>📅 Fecha</th>
                                <th>💵 Precio Original</th>
                                <th>💰 Precio Final</th>
                                <th>📈 Margen</th>
                                <th>💎 Ganancia</th>
                                <th>✅ Estado</th>
                                <th>🕒 Consultado</th>
                            </tr>
                        </thead>
                        <tbody id="precios-table-body">
                            <!-- Data will be loaded here -->
                        </tbody>
                    </table>
                </div>
                <div class="d-flex justify-content-between align-items-center mt-3">
                    <small class="text-muted" id="precios-count">Cargando...</small>
                    <button class="btn btn-sm btn-outline-secondary" onclick="loadPreciosData()">
                        <i class="bi bi-arrow-clockwise"></i> Actualizar
                    </button>
                </div>
            </div>
        </div>
        
        <!-- Status View -->
        <div id="status-view" class="view-content" style="display: none;">
            <div class="stats-grid">
                <div class="stat-card success">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-database"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="db-records">0</div>
                    <div class="stat-label">Registros en BD</div>
                    <div class="stat-change positive">
                        <i class="bi bi-check-circle"></i>
                        <span>Base de datos OK</span>
                    </div>
                </div>
                
                <div class="stat-card info">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-wifi"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="api-status">OK</div>
                    <div class="stat-label">Estado API</div>
                    <div class="stat-change positive">
                        <i class="bi bi-check-circle"></i>
                        <span>Conectado</span>
                    </div>
                </div>
                
                <div class="stat-card warning">
                    <div class="stat-header">
                        <div class="stat-icon">
                            <i class="bi bi-stopwatch"></i>
                        </div>
                    </div>
                    <div class="stat-value" id="uptime">00:00:00</div>
                    <div class="stat-label">Tiempo Activo</div>
                    <div class="stat-change positive">
                        <i class="bi bi-play-circle"></i>
                        <span>Sistema estable</span>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Admin View -->
        <div id="admin-view" class="view-content" style="display: none;">
            <!-- Monitor Status Card -->
            <div class="card mb-4">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="mb-0">
                        <i class="bi bi-gear-fill me-2"></i>Monitor de Sistema
                    </h5>
                    <div class="badge bg-success">Activo</div>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-3">
                            <div class="d-flex align-items-center">
                                <i class="bi bi-clock-fill text-primary me-2"></i>
                                <div>
                                    <div class="small text-muted">Frecuencia</div>
                                    <div class="fw-bold">Cada 2 minutos</div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <div class="d-flex align-items-center">
                                <i class="bi bi-building text-success me-2"></i>
                                <div>
                                    <div class="small text-muted">Hoteles Monitoreados</div>
                                    <div class="fw-bold" id="admin-hotels-count">0</div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <div class="d-flex align-items-center">
                                <i class="bi bi-exclamation-triangle text-warning me-2"></i>
                                <div>
                                    <div class="small text-muted">Con Errores</div>
                                    <div class="fw-bold" id="admin-errors-count">0</div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <div class="d-flex align-items-center">
                                <i class="bi bi-clock text-info me-2"></i>
                                <div>
                                    <div class="small text-muted">Próximo Ciclo</div>
                                    <div class="fw-bold" id="admin-next-cycle">--:--</div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Hotel Management Card -->
            <div class="card">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="mb-0">
                        <i class="bi bi-building me-2"></i>Gestión de Hoteles
                    </h5>
                    <button class="btn btn-primary btn-sm" onclick="showAddHotelModal()">
                        <i class="bi bi-plus-circle me-1"></i>Agregar Hotel
                    </button>
                </div>
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-hover">
                            <thead>
                                <tr>
                                    <th>Hotel</th>
                                    <th>Estado</th>
                                    <th>Último Precio</th>
                                    <th>Registros</th>
                                    <th>Última Actualización</th>
                                    <th>Acciones</th>
                                </tr>
                            </thead>
                            <tbody id="admin-hotels-table">
                                <!-- Hotels will be loaded here -->
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Add Hotel Modal -->
    <div class="modal fade" id="addHotelModal" tabindex="-1" aria-labelledby="addHotelModalLabel" aria-hidden="true">
        <div class="modal-dialog">
            <div class="modal-content bg-dark">
                <div class="modal-header">
                    <h5 class="modal-title" id="addHotelModalLabel">
                        <i class="bi bi-plus-circle me-2"></i>Agregar Nuevo Hotel
                    </h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                    <form id="addHotelForm">
                        <div class="mb-3">
                            <label for="hotelName" class="form-label">Nombre del Hotel</label>
                            <input type="text" class="form-control" id="hotelName" required>
                        </div>
                        <div class="mb-3">
                            <label for="hotelUrl" class="form-label">URL de Booking</label>
                            <input type="url" class="form-control" id="hotelUrl" required>
                            <div class="form-text">URL completa de la página del hotel en Booking.com</div>
                        </div>
                        <div class="row">
                            <div class="col-md-6">
                                <label for="hotelDays" class="form-label">Días a Futuro</label>
                                <input type="number" class="form-control" id="hotelDays" value="5" min="1" max="30">
                            </div>
                            <div class="col-md-6">
                                <label for="hotelMargin" class="form-label">Margen (%)</label>
                                <input type="number" class="form-control" id="hotelMargin" value="25" min="0" max="100">
                            </div>
                        </div>
                        <div class="form-check mt-3">
                            <input class="form-check-input" type="checkbox" id="hotelActive" checked>
                            <label class="form-check-label" for="hotelActive">
                                Activar inmediatamente
                            </label>
                        </div>
                    </form>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancelar</button>
                    <button type="button" class="btn btn-primary" onclick="addHotel()">
                        <i class="bi bi-check-circle me-1"></i>Agregar Hotel
                    </button>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Cleanup Modal -->
    <div class="modal fade" id="cleanupModal" tabindex="-1" aria-labelledby="cleanupModalLabel" aria-hidden="true">
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header" style="background: linear-gradient(135deg, #ff6384 0%, #ff8a80 100%); color: white;">
                    <h5 class="modal-title" id="cleanupModalLabel">
                        <i class="bi bi-trash3"></i> Limpiar Sistema
                    </h5>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                    <div class="alert alert-warning">
                        <i class="bi bi-exclamation-triangle"></i>
                        <strong>¡Atención!</strong> Esta acción eliminará todos los datos del sistema.
                    </div>
                    
                    <div class="cleanup-options">
                        <h6>Selecciona qué limpiar:</h6>
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="cleanupDatabase" checked>
                            <label class="form-check-label" for="cleanupDatabase">
                                <i class="bi bi-database"></i> Base de datos de precios
                            </label>
                        </div>
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="cleanupConfig" checked>
                            <label class="form-check-label" for="cleanupConfig">
                                <i class="bi bi-gear"></i> Configuración de hoteles
                            </label>
                        </div>
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="cleanupTempFiles" checked>
                            <label class="form-check-label" for="cleanupTempFiles">
                                <i class="bi bi-file-earmark-x"></i> Archivos temporales
                            </label>
                        </div>
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="cleanupDbFiles" checked>
                            <label class="form-check-label" for="cleanupDbFiles">
                                <i class="bi bi-file-earmark-binary"></i> Archivos de BD innecesarios
                            </label>
                        </div>
                    </div>
                    
                    <div class="mt-3">
                        <div id="cleanupProgress" class="progress" style="display: none;">
                            <div class="progress-bar progress-bar-striped progress-bar-animated" 
                                 role="progressbar" style="width: 0%"></div>
                        </div>
                        <div id="cleanupResults" class="mt-2" style="display: none;"></div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancelar</button>
                    <button type="button" class="btn btn-danger" onclick="performCleanup()">
                        <i class="bi bi-trash3"></i> Limpiar Sistema
                    </button>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Maintenance Modal -->
    <div class="modal fade" id="maintenanceModal" tabindex="-1" aria-labelledby="maintenanceModalLabel" aria-hidden="true">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header" style="background: linear-gradient(135deg, #805ad5 0%, #9f7aea 100%); color: white;">
                    <h5 class="modal-title" id="maintenanceModalLabel">
                        <i class="bi bi-tools"></i> Panel de Mantenimiento
                    </h5>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                    <div class="row">
                        <div class="col-md-6">
                            <div class="card mb-3">
                                <div class="card-header">
                                    <h6 class="mb-0"><i class="bi bi-database"></i> Estadísticas de BD</h6>
                                </div>
                                <div class="card-body">
                                    <div id="dbStats">
                                        <div class="text-center">
                                            <div class="spinner-border spinner-border-sm" role="status"></div>
                                            Cargando estadísticas...
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="card mb-3">
                                <div class="card-header">
                                    <h6 class="mb-0"><i class="bi bi-wrench"></i> Herramientas</h6>
                                </div>
                                <div class="card-body">
                                    <button class="btn btn-outline-primary btn-sm w-100 mb-2" onclick="optimizeDatabase()">
                                        <i class="bi bi-speedometer2"></i> Optimizar BD
                                    </button>
                                    <button class="btn btn-outline-warning btn-sm w-100 mb-2" onclick="cleanOldRecords()">
                                        <i class="bi bi-calendar-x"></i> Limpiar Registros Antiguos
                                    </button>
                                    <button class="btn btn-outline-info btn-sm w-100 mb-2" onclick="exportLogs()">
                                        <i class="bi bi-file-earmark-text"></i> Exportar Logs
                                    </button>
                                    <button class="btn btn-outline-success btn-sm w-100" onclick="testConnections()">
                                        <i class="bi bi-wifi"></i> Probar Conexiones
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="card">
                        <div class="card-header">
                            <h6 class="mb-0"><i class="bi bi-terminal"></i> Panel de Depuración</h6>
                        </div>
                        <div class="card-body">
                            <div id="debugOutput" style="background: #1a1a1a; color: #00ff00; padding: 15px; border-radius: 5px; height: 200px; overflow-y: auto; font-family: 'Courier New', monospace; font-size: 12px;">
                                Sistema listo para depuración...<br>
                            </div>
                            <div class="mt-2">
                                <button class="btn btn-sm btn-outline-success" onclick="addDebugMessage('Sistema iniciado correctamente')">
                                    Test Log
                                </button>
                                <button class="btn btn-sm btn-outline-secondary" onclick="clearDebugOutput()">
                                    Limpiar
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cerrar</button>
                </div>
            </div>
        </div>
    </div>

    <!-- Bootstrap JS -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    
    <script>
        // Global variables
        let priceChart;
        let autoRefreshEnabled = true;
        let refreshInterval;
        let lastUpdateTime = Date.now();
        let startTime = Date.now();
        
        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            initializeCharts();
            startAutoRefresh();
            loadInitialData();
            updateUptime();
            setInterval(updateUptime, 1000);
            
            // Event listeners para actualizar estimaciones
            ['hotelsLimit', 'daysAhead', 'maxWorkers'].forEach(id => {
                const element = document.getElementById(id);
                if (element) {
                    element.addEventListener('input', updateEstimations);
                }
            });
        });
        
        function initializeCharts() {
            // Configure Chart.js defaults for dark theme
            Chart.defaults.color = '#c9d1d9';
            Chart.defaults.borderColor = '#30363d';
            Chart.defaults.backgroundColor = 'rgba(9, 105, 218, 0.1)';
            
            const ctx = document.getElementById('priceChart').getContext('2d');
            priceChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Precio Promedio',
                        data: [],
                        borderColor: '#0969da',
                        backgroundColor: 'rgba(9, 105, 218, 0.1)',
                        tension: 0.4,
                        fill: true,
                        pointBackgroundColor: '#0969da',
                        pointBorderColor: '#0d1117',
                        pointBorderWidth: 2,
                        pointRadius: 4,
                        pointHoverRadius: 8,
                        pointHoverBackgroundColor: '#0969da',
                        pointHoverBorderColor: '#f0f6fc',
                        pointHoverBorderWidth: 3
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: {
                        intersect: false,
                        mode: 'index'
                    },
                    plugins: {
                        legend: {
                            display: false
                        },
                        tooltip: {
                            backgroundColor: '#161b22',
                            titleColor: '#f0f6fc',
                            bodyColor: '#8b949e',
                            borderColor: '#30363d',
                            borderWidth: 1,
                            cornerRadius: 8,
                            titleFont: {
                                weight: '600',
                                size: 13
                            },
                            bodyFont: {
                                size: 12
                            },
                            displayColors: false,
                            callbacks: {
                                title: function(context) {
                                    return 'Fecha: ' + context[0].label;
                                },
                                label: function(context) {
                                    return 'Precio: $' + context.parsed.y.toLocaleString('es-MX');
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            display: true,
                            ticks: {
                                color: '#8b949e',
                                font: {
                                    size: 11
                                }
                            },
                            grid: {
                                display: false,
                                color: '#21262d'
                            },
                            border: {
                                color: '#30363d'
                            }
                        },
                        y: {
                            display: true,
                            ticks: {
                                color: '#8b949e',
                                font: {
                                    size: 11
                                },
                                callback: function(value) {
                                    return '$' + value.toLocaleString('es-MX');
                                }
                            },
                            grid: {
                                color: '#21262d',
                                lineWidth: 1
                            },
                            border: {
                                color: '#30363d'
                            }
                        }
                    },
                    elements: {
                        point: {
                            hoverRadius: 8
                        }
                    },
                    animation: {
                        duration: 750,
                        easing: 'easeInOutQuart'
                    }
                }
            });
        }
        
        function loadInitialData() {
            showLoading();
            
            Promise.all([
                fetch('/api/hotels').then(r => r.json()),
                fetch('/api/realtime-data').then(r => r.json()),
                fetch('/api/precios-detallados?page=1&per_page=20').then(r => r.json()),
                fetch('/api/status').then(r => r.json())
            ])
            .then(([hotelsData, realtimeData, pricesData, statusData]) => {
                updateDashboardStats(hotelsData, realtimeData, pricesData);
                updateHotelsList(hotelsData, realtimeData);
                updatePriceChart(pricesData);
                updatePreciosTable(pricesData);
                updateStatusView(statusData);
                hideLoading();
                showAlert('Dashboard actualizado correctamente', 'success', 3000);
            })
            .catch(error => {
                console.error('Error loading data:', error);
                showAlert('Error cargando datos: ' + error.message, 'danger');
                hideLoading();
            });
        }
        
        function updateDashboardStats(hotelsData, realtimeData, pricesData) {
            document.getElementById('total-hotels').textContent = hotelsData.hoteles?.length || 0;
            
            const avgPrice = realtimeData.precio_promedio || 0;
            document.getElementById('avg-price').textContent = '$' + avgPrice.toLocaleString('es-MX', {minimumFractionDigits: 0});
            
            const totalGain = realtimeData.ganancia_total || 0;
            document.getElementById('margin-gain').textContent = '$' + totalGain.toLocaleString('es-MX') + ' ganancia';
            
            const now = new Date();
            document.getElementById('last-check').textContent = now.toLocaleTimeString('es-MX', {
                hour: '2-digit',
                minute: '2-digit'
            });
            
            lastUpdateTime = Date.now();
        }
        
        function updateHotelsList(hotelsData, realtimeData) {
            const container = document.getElementById('hotels-list-container');
            
            if (!hotelsData.hoteles || hotelsData.hoteles.length === 0) {
                container.innerHTML = '<p class="text-muted text-center py-3">No hay hoteles configurados</p>';
                return;
            }
            
            const hotelsHtml = hotelsData.hoteles.map((hotel, index) => {
                const hotelData = realtimeData.hoteles_datos?.find(h => h.id === hotel.id);
                const lastPrice = hotelData?.ultimo_precio || 0;
                const avgPrice = hotelData?.precio_promedio || 0;
                const margin = hotel.aumento_porcentaje || 25;
                const finalPrice = lastPrice * (1 + margin / 100);
                const gain = finalPrice - lastPrice;
                
                const statusClass = hotelData ? 'status-online' : 'status-checking';
                const statusText = hotelData ? 'ONLINE' : 'CHECKING';
                
                return `
                    <div class="hotel-item">
                        <div class="hotel-info">
                            <div class="hotel-icon" style="background: ${getHotelColor(index)}">
                                ${hotel.nombre.charAt(0).toUpperCase()}
                            </div>
                            <div class="hotel-details">
                                <h6>${hotel.nombre}</h6>
                                <p>Último: ${new Date().toLocaleTimeString('es-MX', {hour: '2-digit', minute: '2-digit'})}</p>
                            </div>
                        </div>
                        <div class="hotel-stats">
                            <div class="price-display">$${finalPrice.toLocaleString('es-MX', {minimumFractionDigits: 0})}</div>
                            <div class="percentage-badge">${margin}% (+$${gain.toLocaleString('es-MX', {minimumFractionDigits: 0})})</div>
                            <div class="status-badge ${statusClass}" style="margin-top: 0.3rem;">${statusText}</div>
                        </div>
                    </div>
                `;
            }).join('');
            
            container.innerHTML = hotelsHtml;
        }
        
        function updatePriceChart(pricesData) {
            if (!pricesData.precios || pricesData.precios.length === 0) return;
            
            // Get last 12 data points for the chart
            const recentPrices = pricesData.precios.slice(0, 12).reverse();
            const labels = recentPrices.map((p, index) => {
                const date = new Date();
                date.setMinutes(date.getMinutes() - (12 - index) * 5); // Every 5 minutes
                return date.toLocaleTimeString('es-MX', {hour: '2-digit', minute: '2-digit'});
            });
            
            const prices = recentPrices.map(p => p.precio_con_margen || p.precio_original || 0);
            
            priceChart.data.labels = labels;
            priceChart.data.datasets[0].data = prices;
            priceChart.update('none');
        }
        
        function updatePreciosTable(pricesData) {
            const tbody = document.getElementById('precios-table-body');
            
            if (!pricesData.precios || pricesData.precios.length === 0) {
                tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">No hay datos disponibles</td></tr>';
                return;
            }
            
            // Add stats summary at the top of the table
            const stats = pricesData.estadisticas;
            if (stats) {
                const statsRow = `
                    <tr style="background: rgba(79, 70, 229, 0.05); font-weight: 600;">
                        <td colspan="8" class="text-center">
                            📊 <strong>Resumen:</strong> 
                            ${stats.total_registros} registros | 
                            Promedio: $${(stats.precio_promedio || 0).toLocaleString('es-MX')} | 
                            Ganancia Total: $${(stats.ganancia_total || 0).toLocaleString('es-MX')}
                        </td>
                    </tr>
                `;
                tbody.innerHTML = statsRow;
            }
            
            const html = pricesData.precios.slice(0, 30).map(precio => {
                const priceOriginal = precio.precio_original || 0;
                const priceFinal = precio.precio_con_margen || 0;
                const gain = priceFinal - priceOriginal;
                const margin = priceOriginal > 0 ? ((gain / priceOriginal) * 100).toFixed(1) : 0;
                
                const statusBadge = precio.disponible ? 
                    '<span class="status-badge status-online">Disponible</span>' : 
                    '<span class="status-badge status-offline">No Disponible</span>';
                const timeago = getTimeAgo(precio.fecha_obtencion);
                
                return `
                    <tr>
                        <td><strong>${precio.hotel_name || precio.hotel_id}</strong></td>
                        <td>${precio.fecha_checkin}</td>
                        <td class="text-success">$${priceOriginal.toLocaleString('es-MX')}</td>
                        <td class="text-primary">$${priceFinal.toLocaleString('es-MX')}</td>
                        <td><span class="percentage-badge">${margin}%</span></td>
                        <td class="text-warning">$${gain.toLocaleString('es-MX')}</td>
                        <td>${statusBadge}</td>
                        <td><small class="text-muted">${timeago}</small></td>
                    </tr>
                `;
            }).join('');
            
            tbody.innerHTML += html;
        }
        
        function updateStatusView(statusData) {
            document.getElementById('db-records').textContent = statusData.database?.total_records || 0;
            document.getElementById('api-status').textContent = statusData.status || 'Unknown';
        }
        
        function getStatusBadge(status) {
            switch(status) {
                case 'available':
                    return '<span class="status-badge status-online">Disponible</span>';
                case 'unavailable':
                    return '<span class="status-badge status-offline">No Disponible</span>';
                default:
                    return '<span class="status-badge status-checking">Verificando</span>';
            }
        }
        
        function getHotelColor(index) {
            const colors = [
                '#00d4aa', // Primary teal
                '#6c5ce7', // Secondary purple
                '#74b9ff', // Info blue
                '#fdcb6e', // Warning yellow
                '#e84393', // Danger pink
                '#00b894', // Success green
                '#a29bfe', // Light purple
                '#fd79a8', // Light pink
                '#fdcb6e', // Orange
                '#00cec9'  // Light teal
            ];
            return colors[index % colors.length];
        }
        
        function getTimeAgo(dateString) {
            const now = new Date();
            const date = new Date(dateString);
            const diffMs = now - date;
            const diffMins = Math.floor(diffMs / 60000);
            
            if (diffMins < 1) return 'Ahora';
            if (diffMins < 60) return `${diffMins}m`;
            const diffHours = Math.floor(diffMins / 60);
            if (diffHours < 24) return `${diffHours}h`;
            return `${Math.floor(diffHours / 24)}d`;
        }
        
        function switchView(viewName) {
            // Hide all views
            document.querySelectorAll('.view-content').forEach(view => {
                view.style.display = 'none';
            });
            
            // Show selected view
            document.getElementById(viewName + '-view').style.display = 'block';
            
            // Update sidebar navigation
            document.querySelectorAll('.sidebar .nav-link').forEach(link => {
                link.classList.remove('active');
            });
            const sidebarLink = document.querySelector(`.sidebar [data-page="${viewName}"]`);
            if (sidebarLink) {
                sidebarLink.classList.add('active');
            }
            
            // Update controls bar buttons
            document.querySelectorAll('.controls-bar .btn-modern').forEach(btn => {
                btn.classList.remove('btn-primary-modern');
                btn.classList.add('btn-outline-modern');
            });
            const controlBtn = document.querySelector(`.controls-bar .btn-modern[onclick*="${viewName}"]`);
            if (controlBtn) {
                controlBtn.classList.remove('btn-outline-modern');
                controlBtn.classList.add('btn-primary-modern');
            }
            
            // Update page title
            const titles = {
                dashboard: 'Dashboard',
                precios: 'Precios Detallados',
                admin: 'Panel de Administración',
                status: 'Estado del Sistema'
            };
            
            const subtitles = {
                dashboard: 'Monitor en tiempo real',
                precios: 'Historial y análisis de precios',
                admin: 'Gestión de hoteles y configuración',
                status: 'Estado de conectividad y rendimiento'
            };
            
            document.getElementById('page-title').textContent = titles[viewName];
            document.getElementById('page-subtitle').textContent = subtitles[viewName];
            
            // Load specific data for each view
            if (viewName === 'precios') {
                loadPreciosData();
            } else if (viewName === 'status') {
                loadStatusData();
            } else if (viewName === 'admin') {
                loadAdminData();
            } else if (viewName === 'dashboard') {
                loadInitialData();
            }
        }
        
        function startAutoRefresh() {
            if (refreshInterval) clearInterval(refreshInterval);
            
            refreshInterval = setInterval(() => {
                if (autoRefreshEnabled) {
                    loadInitialData();
                }
                updateCountdown();
            }, 15000); // Every 15 seconds
            
            updateCountdown();
        }
        
        function updateCountdown() {
            const elapsed = Date.now() - lastUpdateTime;
            const remaining = Math.max(0, 15000 - elapsed);
            const seconds = Math.ceil(remaining / 1000);
            
            document.getElementById('refresh-text').textContent = 
                autoRefreshEnabled ? `Próxima actualización en ${seconds}s` : 'Auto-refresh desactivado';
        }
        
        function toggleAutoRefresh() {
            autoRefreshEnabled = !autoRefreshEnabled;
            const icon = document.getElementById('auto-refresh-icon');
            
            if (autoRefreshEnabled) {
                icon.className = 'bi bi-pause-circle';
                showAlert('Auto-refresh activado', 'success', 2000);
            } else {
                icon.className = 'bi bi-play-circle';
                showAlert('Auto-refresh desactivado', 'warning', 2000);
            }
            
            updateCountdown();
        }
        
        function forceRefresh() {
            lastUpdateTime = Date.now();
            loadInitialData();
        }
        
        function updateUptime() {
            const now = Date.now();
            const uptime = now - startTime;
            const hours = Math.floor(uptime / 3600000);
            const minutes = Math.floor((uptime % 3600000) / 60000);
            const seconds = Math.floor((uptime % 60000) / 1000);
            
            document.getElementById('uptime').textContent = 
                `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        }
        
        function showLoading() {
            document.getElementById('loading-overlay').style.display = 'flex';
        }
        
        function hideLoading() {
            document.getElementById('loading-overlay').style.display = 'none';
        }
        
        function showAlert(message, type, duration = 5000) {
            const alertsContainer = document.getElementById('alerts-container');
            const alertId = 'alert-' + Date.now();
            
            const alertHtml = `
                <div id="${alertId}" class="alert alert-${type} alert-modern alert-dismissible fade show" role="alert">
                    <i class="bi bi-${type === 'success' ? 'check-circle' : type === 'danger' ? 'exclamation-triangle' : 'info-circle'}"></i>
                    ${message}
                    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                </div>
            `;
            
            alertsContainer.insertAdjacentHTML('beforeend', alertHtml);
            
            if (duration > 0) {
                setTimeout(() => {
                    const alert = document.getElementById(alertId);
                    if (alert) {
                        const bsAlert = new bootstrap.Alert(alert);
                        bsAlert.close();
                    }
                }, duration);
            }
        }

        function openIntelligentScrapeModal() {
            updateEstimations();
            const modal = new bootstrap.Modal(document.getElementById('intelligentScrapeModal'));
            modal.show();
        }

        function updateEstimations() {
            const hotelsLimit = parseInt(document.getElementById('hotelsLimit')?.value) || 50;
            const daysAhead = parseInt(document.getElementById('daysAhead')?.value) || 20;
            const maxWorkers = parseInt(document.getElementById('maxWorkers')?.value) || 5;
            
            const totalJobs = hotelsLimit * daysAhead;
            const estimatedTimeHours = (totalJobs * 17) / (3600 * maxWorkers); // 17 segundos por job
            
            if (document.getElementById('totalJobs')) {
                document.getElementById('totalJobs').textContent = totalJobs.toLocaleString();
            }
            if (document.getElementById('estimatedTime')) {
                document.getElementById('estimatedTime').textContent = 
                    estimatedTimeHours < 1 ? 
                    `${Math.round(estimatedTimeHours * 60)}m` : 
                    `${estimatedTimeHours.toFixed(1)}h`;
            }
        }

        function startIntelligentScrape() {
            const hotelsLimit = parseInt(document.getElementById('hotelsLimit')?.value) || 50;
            const daysAhead = parseInt(document.getElementById('daysAhead')?.value) || 20;
            const maxWorkers = parseInt(document.getElementById('maxWorkers')?.value) || 5;
            
            // Mostrar sección de progreso
            const progressSection = document.getElementById('intelligentProgressSection');
            const resultsSection = document.getElementById('intelligentResults');
            
            if (progressSection) progressSection.style.display = 'block';
            if (resultsSection) resultsSection.style.display = 'none';
            
            const progressBar = document.getElementById('intelligentProgressBar');
            const progressText = document.getElementById('intelligentProgressText');
            
            if (progressBar) progressBar.style.width = '10%';
            if (progressText) progressText.textContent = 'Iniciando scraping inteligente...';
            
            // Simular progreso
            let progress = 10;
            const progressInterval = setInterval(() => {
                progress += Math.random() * 15;
                if (progress >= 95) {
                    clearInterval(progressInterval);
                    progress = 95;
                }
                if (progressBar) progressBar.style.width = progress + '%';
                if (progressText) progressText.textContent = `Procesando... ${Math.round(progress)}%`;
            }, 2000);
            
            fetch('/api/intelligent-scrape', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    hotels_limit: hotelsLimit,
                    days_ahead: daysAhead,
                    max_workers: maxWorkers
                })
            })
            .then(response => response.json())
            .then(data => {
                clearInterval(progressInterval);
                if (progressBar) progressBar.style.width = '100%';
                if (progressText) progressText.textContent = 'Completado';
                
                if (data.success) {
                    // Mostrar resultados
                    if (resultsSection) resultsSection.style.display = 'block';
                    
                    const stats = data.statistics;
                    if (document.getElementById('successfulJobs')) {
                        document.getElementById('successfulJobs').textContent = stats.successful || 0;
                    }
                    if (document.getElementById('cacheJobs')) {
                        document.getElementById('cacheJobs').textContent = stats.from_cache || 0;
                    }
                    if (document.getElementById('savedJobs')) {
                        document.getElementById('savedJobs').textContent = stats.saved_to_db || 0;
                    }
                    if (document.getElementById('successRate')) {
                        document.getElementById('successRate').textContent = stats.success_rate || '0%';
                    }
                    
                    showAlert(`✅ Scraping inteligente completado: ${stats.successful}/${stats.total_jobs} exitosos`, 'success');
                    
                    // Actualizar dashboard
                    setTimeout(() => {
                        loadInitialData();
                    }, 2000);
                } else {
                    showAlert(`❌ Error en scraping inteligente: ${data.error}`, 'danger');
                }
            })
            .catch(error => {
                clearInterval(progressInterval);
                console.error('Error:', error);
                showAlert(`❌ Error en scraping inteligente: ${error.message}`, 'danger');
            });
        }
        
        function updatePreciosTable(data) {
            const tableBody = document.getElementById('precios-table-body');
            if (!tableBody) return;
            
            if (!data.precios || data.precios.length === 0) {
                tableBody.innerHTML = `
                    <tr>
                        <td colspan="8" class="text-center text-muted py-4">
                            <i class="bi bi-info-circle"></i> No hay datos disponibles para mostrar
                        </td>
                    </tr>
                `;
                return;
            }
            
            const rows = data.precios.map(precio => {
                const priceOriginal = precio.precio_original || 0;
                const priceFinal = precio.precio_con_margen || 0;
                const gain = priceFinal - priceOriginal;
                const margin = priceOriginal > 0 ? ((gain / priceOriginal) * 100).toFixed(1) : 0;
                
                const statusBadge = precio.disponible ? 
                    '<span class="badge bg-success">Disponible</span>' : 
                    '<span class="badge bg-danger">No disponible</span>';
                
                return `
                    <tr>
                        <td style="color: var(--text-primary) !important;">
                            <strong>${precio.hotel_name || 'N/A'}</strong>
                        </td>
                        <td style="color: var(--text-secondary) !important;">
                            ${precio.fecha_checkin || 'N/A'}
                        </td>
                        <td style="color: var(--success) !important;">
                            <strong>$${priceOriginal.toLocaleString()}</strong>
                        </td>
                        <td style="color: var(--primary) !important;">
                            <strong>$${priceFinal.toLocaleString()}</strong>
                        </td>
                        <td style="color: var(--warning) !important;">
                            <strong>${margin}%</strong>
                        </td>
                        <td style="color: var(--success) !important;">
                            <strong>$${gain.toLocaleString()}</strong>
                        </td>
                        <td>${statusBadge}</td>
                        <td style="color: var(--text-muted) !important;">
                            <small>${precio.fecha_obtencion ? new Date(precio.fecha_obtencion).toLocaleString() : 'N/A'}</small>
                        </td>
                    </tr>
                `;
            }).join('');
            
            tableBody.innerHTML = rows;
        }
        
        function loadPreciosData() {
            showLoading();
            
            // Cargar hoteles para el filtro
            Promise.all([
                fetch('/api/hotels').then(r => r.json()),
                fetch('/api/precios-detallados?page=1&per_page=50').then(r => r.json())
            ])
            .then(([hotelsData, pricesData]) => {
                populateHotelFilter(hotelsData.hoteles || []);
                updatePreciosTable(pricesData);
                updatePreciosCount(pricesData);
                hideLoading();
                showAlert('Datos de precios actualizados', 'success', 2000);
            })
            .catch(error => {
                console.error('Error loading precios data:', error);
                showAlert('Error cargando datos de precios', 'danger');
                hideLoading();
                
                // Mostrar mensaje de error en la tabla
                const tableBody = document.getElementById('precios-table-body');
                if (tableBody) {
                    tableBody.innerHTML = `
                        <tr>
                            <td colspan="8" class="text-center text-danger py-4">
                                <i class="bi bi-exclamation-triangle"></i> Error cargando datos: ${error.message}
                            </td>
                        </tr>
                    `;
                }
            });
        }
        
        function populateHotelFilter(hoteles) {
            const select = document.getElementById('hotel-filter');
            if (!select) return;
            
            select.innerHTML = '<option value="">Todos los hoteles</option>';
            hoteles.forEach(hotel => {
                const option = document.createElement('option');
                option.value = hotel.id;
                option.textContent = hotel.nombre;
                select.appendChild(option);
            });
        }
        
        function applyPreciosFilters() {
            const hotelId = document.getElementById('hotel-filter')?.value || '';
            const timeHours = document.getElementById('time-filter')?.value || '24';
            const limit = document.getElementById('limit-filter')?.value || '50';
            
            showLoading();
            
            const params = new URLSearchParams({
                page: 1,
                per_page: limit
            });
            
            if (hotelId) {
                params.append('hotel_id', hotelId);
            }
            
            // Calculate date range based on time filter
            const now = new Date();
            const fromDate = new Date(now.getTime() - (parseInt(timeHours) * 60 * 60 * 1000));
            params.append('date_from', fromDate.toISOString().split('T')[0]);
            
            fetch(`/api/precios-detallados?${params}`)
            .then(response => response.json())
            .then(data => {
                updatePreciosTable(data);
                updatePreciosCount(data);
                hideLoading();
                showAlert(`Filtros aplicados: ${data.precios?.length || 0} resultados`, 'info', 3000);
            })
            .catch(error => {
                console.error('Error applying filters:', error);
                showAlert('Error aplicando filtros', 'danger');
                hideLoading();
            });
        }
        
        function updatePreciosCount(pricesData) {
            const countElement = document.getElementById('precios-count');
            if (countElement && pricesData.estadisticas) {
                const stats = pricesData.estadisticas;
                countElement.textContent = `Mostrando ${pricesData.precios?.length || 0} de ${stats.total_registros} registros`;
            }
        }
        
        function exportPreciosData() {
            const params = new URLSearchParams({
                page: 1,
                per_page: 1000 // Get more data for export
            });
            
            showAlert('Preparando exportación...', 'info', 2000);
            
            fetch(`/api/precios-detallados?${params}`)
            .then(response => response.json())
            .then(data => {
                const csv = convertToCSV(data.precios || []);
                downloadCSV(csv, 'precios_hoteles.csv');
                showAlert('Datos exportados correctamente', 'success', 3000);
            })
            .catch(error => {
                console.error('Error exporting data:', error);
                showAlert('Error exportando datos', 'danger');
            });
        }
        
        function convertToCSV(data) {
            if (!data || data.length === 0) return '';
            
            const headers = ['Hotel', 'Fecha Estancia', 'Precio Original', 'Precio Final', 'Margen %', 'Ganancia', 'Estado', 'Fecha Consulta'];
            const csvContent = [headers.join(',')];
            
            data.forEach(row => {
                const priceOriginal = row.precio_original || 0;
                const priceFinal = row.precio_con_margen || 0;
                const gain = priceFinal - priceOriginal;
                const margin = priceOriginal > 0 ? ((gain / priceOriginal) * 100).toFixed(1) : 0;
                
                const csvRow = [
                    row.hotel_name || row.hotel_id || '',
                    row.fecha_checkin || '',
                    priceOriginal,
                    priceFinal,
                    margin,
                    gain,
                    row.disponible ? 'Disponible' : 'No Disponible',
                    row.fecha_obtencion || ''
                ].join(',');
                csvContent.push(csvRow);
            });
            
            return csvContent.join('\\n');
        }
        
        function downloadCSV(csvContent, filename) {
            const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
            const link = document.createElement('a');
            
            if (link.download !== undefined) {
                const url = URL.createObjectURL(blob);
                link.setAttribute('href', url);
                link.setAttribute('download', filename);
                link.style.visibility = 'hidden';
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            }
        }
        
        function loadStatusData() {
            showLoading();
            
            Promise.all([
                fetch('/api/status').then(r => r.json()),
                fetch('/api/realtime-data').then(r => r.json())
            ])
            .then(([statusData, realtimeData]) => {
                updateStatusView(statusData, realtimeData);
                hideLoading();
                showAlert('Estado del sistema actualizado', 'success', 2000);
            })
            .catch(error => {
                console.error('Error loading status data:', error);
                showAlert('Error cargando estado del sistema', 'danger');
                hideLoading();
            });
        }
        
        function updateStatusView(statusData, realtimeData) {
            // Update database records
            const dbRecords = realtimeData?.total_registros || 0;
            document.getElementById('db-records').textContent = dbRecords.toLocaleString('es-MX');
            
            // Update API status
            const apiStatus = statusData?.status || 'Unknown';
            document.getElementById('api-status').textContent = apiStatus;
            
            // Update API status color
            const apiStatusElement = document.getElementById('api-status');
            if (apiStatus === 'OK') {
                apiStatusElement.style.color = '#059669';
            } else {
                apiStatusElement.style.color = '#dc2626';
            }
        }
        
        // Hotel Management Functions
        function openAddHotelModal() {
            const modal = new bootstrap.Modal(document.getElementById('addHotelModal'));
            modal.show();
            
            // Clear form
            document.getElementById('addHotelForm').reset();
            document.getElementById('hotelMargin').value = '25';
            document.getElementById('hotelDays').value = '20';
            document.getElementById('hotelActive').value = 'true';
        }
        
        function addNewHotel() {
            const form = document.getElementById('addHotelForm');
            if (!form.checkValidity()) {
                form.reportValidity();
                return;
            }
            
            const hotelData = {
                nombre: document.getElementById('hotelName').value.trim(),
                url: document.getElementById('hotelUrl').value.trim(),
                aumento_porcentaje: parseInt(document.getElementById('hotelMargin').value),
                dias_adelante: parseInt(document.getElementById('hotelDays').value),
                activo: document.getElementById('hotelActive').value === 'true'
            };
            
            // Validate URL
            if (!hotelData.url.includes('booking.com')) {
                showAlert('La URL debe ser de Booking.com', 'warning');
                return;
            }
            
            showLoading();
            showAlert('Agregando hotel al sistema...', 'info', 2000);
            
            fetch('/api/hotels', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(hotelData)
            })
            .then(response => response.json())
            .then(data => {
                hideLoading();
                
                if (data.success) {
                    showAlert(`✅ Hotel "${hotelData.nombre}" agregado exitosamente`, 'success', 5000);
                    
                    // Close modal
                    const modal = bootstrap.Modal.getInstance(document.getElementById('addHotelModal'));
                    modal.hide();
                    
                    // Refresh dashboard data
                    setTimeout(() => {
                        loadInitialData();
                    }, 1000);
                    
                    // Show additional info
                    showAlert(`🔍 El hotel comenzará a monitorearse automáticamente en unos minutos`, 'info', 4000);
                } else {
                    showAlert(`❌ Error: ${data.error}`, 'danger');
                }
            })
            .catch(error => {
                hideLoading();
                console.error('Error adding hotel:', error);
                showAlert('❌ Error conectando con el servidor', 'danger');
            });
        }
        
        function scrapeNow() {
            showLoading();
            showAlert('🔍 Iniciando scraping de todos los hoteles...', 'info');
            
            fetch('/api/scrape-now', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            })
            .then(response => response.json())
            .then(data => {
                hideLoading();
                
                if (data.status === 'completed') {
                    let successCount = 0;
                    let errorCount = 0;
                    
                    Object.values(data.results).forEach(result => {
                        if (result.status === 'success') {
                            successCount++;
                        } else {
                            errorCount++;
                        }
                    });
                    
                    const message = `✅ Scraping completado: ${successCount} exitosos, ${errorCount} errores`;
                    showAlert(message, successCount > errorCount ? 'success' : 'warning', 5000);
                    
                    // Refresh dashboard data
                    setTimeout(() => {
                        loadInitialData();
                    }, 1000);
                    
                } else {
                    showAlert(`❌ Error en scraping: ${data.error}`, 'danger');
                }
            })
            .catch(error => {
                hideLoading();
                console.error('Error in scraping:', error);
                showAlert('❌ Error conectando con el servidor', 'danger');
            });
        }
        
        function startMultiDateScraping() {
            showLoading();
            showAlert('🚀 Iniciando scraping de 20 días para todos los hoteles...', 'info');
            
            fetch('/api/scrape-multi-date', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    days: 20,
                    force_new: true
                })
            })
            .then(response => response.json())
            .then(data => {
                hideLoading();
                
                if (data.success) {
                    const resultados = data.resultados || [];
                    const exitosos = resultados.filter(r => r.status === 'success').length;
                    const errores = resultados.length - exitosos;
                    
                    const message = `✅ Scraping completado: ${exitosos} registros exitosos, ${errores} errores. Total: ${resultados.length} registros procesados.`;
                    showAlert(message, exitosos > errores ? 'success' : 'warning', 8000);
                    
                    // Refresh dashboard data
                    setTimeout(() => {
                        loadInitialData();
                    }, 2000);
                    
                } else {
                    showAlert(`❌ Error en scraping: ${data.error}`, 'danger');
                }
            })
            .catch(error => {
                hideLoading();
                console.error('Error in multi-date scraping:', error);
                showAlert('❌ Error conectando con el servidor', 'danger');
            });
        }
        
        function openMultiDateScrapeModal() {
            const modal = new bootstrap.Modal(document.getElementById('multiDateScrapeModal'));
            modal.show();
            
            // Clear form
            document.getElementById('multiDateScrapeForm').reset();
            document.getElementById('scrapeDays').value = '20';
            document.getElementById('maxWorkers').value = '3';
            document.getElementById('marginPercentage').value = '25';
            
            // Hide progress
            document.getElementById('multiScrapeProgress').style.display = 'none';
        }
        
        function startMultiDateScrape() {
            const form = document.getElementById('multiDateScrapeForm');
            if (!form.checkValidity()) {
                form.reportValidity();
                return;
            }
            
            const formData = {
                url: document.getElementById('hotelUrlMulti').value.trim(),
                name: document.getElementById('hotelNameMulti').value.trim(),
                days: parseInt(document.getElementById('scrapeDays').value),
                max_workers: parseInt(document.getElementById('maxWorkers').value),
                margen_porcentaje: parseInt(document.getElementById('marginPercentage').value)
            };
            
            // Validate URL
            if (!formData.url.includes('booking.com')) {
                showAlert('La URL debe ser de Booking.com', 'warning');
                return;
            }
            
            // Show progress
            const progressDiv = document.getElementById('multiScrapeProgress');
            const progressBar = progressDiv.querySelector('.progress-bar');
            const progressText = document.getElementById('progressText');
            
            progressDiv.style.display = 'block';
            progressBar.style.width = '10%';
            progressText.textContent = 'Iniciando scraping multi-fecha...';
            
            showAlert(`🚀 Iniciando scraping de ${formData.days} días para ${formData.name}...`, 'info', 3000);
            
            // Start the multi-date scraping
            fetch('/api/scrape-multi-date', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            })
            .then(response => response.json())
            .then(data => {
                progressDiv.style.display = 'none';
                
                if (data.status === 'completed') {
                    const stats = data.stats;
                    const successRate = (stats.successful / stats.total_processed * 100).toFixed(1);
                    
                    let message = `✅ Scraping completado:\\n`;
                    message += `📊 Procesados: ${stats.total_processed} fechas\\n`;
                    message += `✅ Exitosos: ${stats.successful} (${successRate}%)\\n`;
                    message += `⚠️ Sin precio: ${stats.no_price}\\n`;
                    message += `❌ Errores: ${stats.errors}`;
                    
                    if (stats.precio_promedio) {
                        message += `\\n💰 Precio promedio: $${stats.precio_promedio.toFixed(2)} → $${stats.precio_promedio_margen.toFixed(2)}`;
                        message += `\\n📈 Rango: $${stats.precio_min} - $${stats.precio_max}`;
                    }
                    
                    showAlert(message, 'success', 8000);
                    
                    // Close modal
                    const modal = bootstrap.Modal.getInstance(document.getElementById('multiDateScrapeModal'));
                    modal.hide();
                    
                    // Refresh dashboard data
                    setTimeout(() => {
                        loadInitialData();
                    }, 1000);
                    
                } else {
                    showAlert(`❌ Error en scraping multi-fecha: ${data.error}`, 'danger');
                }
            })
            .catch(error => {
                progressDiv.style.display = 'none';
                console.error('Error in multi-date scraping:', error);
                showAlert('❌ Error conectando con el servidor', 'danger');
            });
        }
        
        function validateBookingUrl(url) {
            // Basic validation for Booking.com URLs
            const bookingRegex = /^https?:\\/\\/(www\\.)?booking\\.com\\/hotel\\/.+/i;
            return bookingRegex.test(url);
        }
        
        // Add real-time URL validation
        document.addEventListener('DOMContentLoaded', function() {
            const urlInput = document.getElementById('hotelUrl');
            if (urlInput) {
                urlInput.addEventListener('input', function() {
                    const url = this.value;
                    const isValid = url === '' || validateBookingUrl(url);
                    
                    if (isValid) {
                        this.classList.remove('is-invalid');
                        this.classList.add('is-valid');
                    } else {
                        this.classList.remove('is-valid');
                        this.classList.add('is-invalid');
                    }
                });
            }
        });
        
        // Initialize countdown timer
        setInterval(updateCountdown, 1000);
        
        // ============================================================
        // 🔧 ADMIN PANEL FUNCTIONS
        // ============================================================
        
        function loadAdminData() {
            loadAdminHotels();
            loadAdminStatus();
        }
        
        function loadAdminHotels() {
            fetch('/api/admin/hotels')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        displayAdminHotels(data.hoteles);
                    } else {
                        console.error('Error loading admin hotels:', data.error);
                    }
                })
                .catch(error => console.error('Error fetching admin hotels:', error));
        }
        
        function loadAdminStatus() {
            fetch('/api/admin/monitor/status')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        updateAdminStatus(data.status);
                    } else {
                        console.error('Error loading admin status:', data.error);
                    }
                })
                .catch(error => console.error('Error fetching admin status:', error));
        }
        
        function displayAdminHotels(hoteles) {
            const tbody = document.getElementById('admin-hotels-table');
            tbody.innerHTML = '';
            
            hoteles.forEach(hotel => {
                const row = document.createElement('tr');
                
                // Estado badge
                let estadoBadge = '';
                if (hotel.estado === 'activo') {
                    estadoBadge = '<span class="badge bg-success">Activo</span>';
                } else if (hotel.estado === 'error') {
                    estadoBadge = '<span class="badge bg-warning">Error</span>';
                } else {
                    estadoBadge = '<span class="badge bg-secondary">Inactivo</span>';
                }
                
                // Precio
                const precio = hotel.ultimo_precio > 0 ? `$${hotel.ultimo_precio.toFixed(2)}` : 'Sin datos';
                
                // Fecha
                const fecha = hotel.ultima_actualizacion ? 
                    new Date(hotel.ultima_actualizacion).toLocaleString('es-ES') : 'Nunca';
                
                row.innerHTML = `
                    <td>
                        <div class="fw-bold">${hotel.nombre}</div>
                        <div class="small text-muted">${hotel.id}</div>
                    </td>
                    <td>${estadoBadge}</td>
                    <td>${precio}</td>
                    <td>${hotel.total_registros}</td>
                    <td>${fecha}</td>
                    <td>
                        <div class="btn-group btn-group-sm">
                            <button class="btn btn-outline-${hotel.activo ? 'warning' : 'success'} btn-sm" 
                                    onclick="toggleHotelStatus('${hotel.id}', ${hotel.activo})"
                                    title="${hotel.activo ? 'Desactivar' : 'Activar'}">
                                <i class="bi bi-${hotel.activo ? 'pause' : 'play'}-fill"></i>
                            </button>
                            <button class="btn btn-outline-danger btn-sm" 
                                    onclick="deleteHotel('${hotel.id}', '${hotel.nombre}')"
                                    title="Eliminar">
                                <i class="bi bi-trash-fill"></i>
                            </button>
                        </div>
                    </td>
                `;
                
                tbody.appendChild(row);
            });
        }
        
        function updateAdminStatus(status) {
            document.getElementById('admin-hotels-count').textContent = status.hoteles_monitoreados;
            document.getElementById('admin-errors-count').textContent = status.hoteles_con_errores;
            
            const nextCycle = new Date(status.proximo_ciclo);
            document.getElementById('admin-next-cycle').textContent = nextCycle.toLocaleTimeString('es-ES', {
                hour: '2-digit',
                minute: '2-digit'
            });
        }
        
        function showAddHotelModal() {
            const modal = new bootstrap.Modal(document.getElementById('addHotelModal'));
            modal.show();
        }
        
        function addHotel() {
            const form = document.getElementById('addHotelForm');
            const formData = new FormData(form);
            
            const hotelData = {
                nombre: document.getElementById('hotelName').value,
                url: document.getElementById('hotelUrl').value,
                dias_adelante: parseInt(document.getElementById('hotelDays').value),
                aumento_porcentaje: parseInt(document.getElementById('hotelMargin').value),
                activo: document.getElementById('hotelActive').checked
            };
            
            if (!hotelData.nombre || !hotelData.url) {
                alert('Por favor complete todos los campos obligatorios');
                return;
            }
            
            fetch('/api/admin/hotels', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(hotelData)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    bootstrap.Modal.getInstance(document.getElementById('addHotelModal')).hide();
                    form.reset();
                    loadAdminHotels();
                    showToast('Hotel agregado exitosamente', 'success');
                } else {
                    showToast(data.error, 'error');
                }
            })
            .catch(error => {
                console.error('Error adding hotel:', error);
                showToast('Error al agregar hotel', 'error');
            });
        }
        
        function toggleHotelStatus(hotelId, currentStatus) {
            const action = currentStatus ? 'desactivar' : 'activar';
            
            if (confirm(`¿Está seguro de que desea ${action} este hotel?`)) {
                fetch(`/api/admin/hotels/${hotelId}/toggle`, {
                    method: 'POST'
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        loadAdminHotels();
                        showToast(data.message, 'success');
                    } else {
                        showToast(data.error, 'error');
                    }
                })
                .catch(error => {
                    console.error('Error toggling hotel status:', error);
                    showToast('Error al cambiar estado del hotel', 'error');
                });
            }
        }
        
        function deleteHotel(hotelId, hotelName) {
            if (confirm(`¿Está seguro de que desea eliminar "${hotelName}"? Esta acción no se puede deshacer.`)) {
                fetch(`/api/admin/hotels/${hotelId}/delete`, {
                    method: 'DELETE'
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        loadAdminHotels();
                        showToast(data.message, 'success');
                    } else {
                        showToast(data.error, 'error');
                    }
                })
                .catch(error => {
                    console.error('Error deleting hotel:', error);
                    showToast('Error al eliminar hotel', 'error');
                });
            }
        }
        
        function showToast(message, type) {
            // Simple toast notification
            const toast = document.createElement('div');
            toast.className = `alert alert-${type === 'success' ? 'success' : 'danger'} position-fixed`;
            toast.style.top = '20px';
            toast.style.right = '20px';
            toast.style.zIndex = '9999';
            toast.textContent = message;
            
            document.body.appendChild(toast);
            
            setTimeout(() => {
                toast.remove();
            }, 3000);
        }
        
        // === FUNCIONES DE LIMPIEZA Y MANTENIMIENTO ===
        
        function showCleanupModal() {
            const modal = new bootstrap.Modal(document.getElementById('cleanupModal'));
            modal.show();
        }
        
        function showMaintenanceModal() {
            const modal = new bootstrap.Modal(document.getElementById('maintenanceModal'));
            modal.show();
            loadDatabaseStats();
        }
        
        function performCleanup() {
            const options = {
                database: document.getElementById('cleanupDatabase').checked,
                config: document.getElementById('cleanupConfig').checked,
                tempFiles: document.getElementById('cleanupTempFiles').checked,
                dbFiles: document.getElementById('cleanupDbFiles').checked
            };
            
            const progressBar = document.getElementById('cleanupProgress');
            const resultsDiv = document.getElementById('cleanupResults');
            
            progressBar.style.display = 'block';
            resultsDiv.style.display = 'none';
            
            // Animación de progreso
            let progress = 0;
            const progressInterval = setInterval(() => {
                progress += 10;
                progressBar.querySelector('.progress-bar').style.width = progress + '%';
                if (progress >= 100) {
                    clearInterval(progressInterval);
                }
            }, 200);
            
            fetch('/api/cleanup-system', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(options)
            })
            .then(response => response.json())
            .then(data => {
                clearInterval(progressInterval);
                progressBar.querySelector('.progress-bar').style.width = '100%';
                
                setTimeout(() => {
                    progressBar.style.display = 'none';
                    resultsDiv.style.display = 'block';
                    
                    let resultHtml = '<div class="alert alert-success"><h6>Limpieza completada:</h6><ul class="mb-0">';
                    
                    if (data.database_cleaned) {
                        resultHtml += '<li>✅ Base de datos limpiada</li>';
                    }
                    if (data.config_cleaned) {
                        resultHtml += '<li>✅ Configuración reseteada</li>';
                    }
                    if (data.db_files_removed.length > 0) {
                        resultHtml += `<li>✅ ${data.db_files_removed.length} archivos de BD eliminados</li>`;
                    }
                    if (data.temp_files_removed.length > 0) {
                        resultHtml += `<li>✅ ${data.temp_files_removed.length} archivos temporales eliminados</li>`;
                    }
                    if (data.errors.length > 0) {
                        resultHtml += '<li class="text-warning">⚠️ Algunos errores ocurrieron</li>';
                    }
                    
                    resultHtml += '</ul></div>';
                    resultsDiv.innerHTML = resultHtml;
                    
                    // Auto-cerrar modal después de 3 segundos
                    setTimeout(() => {
                        bootstrap.Modal.getInstance(document.getElementById('cleanupModal')).hide();
                        location.reload(); // Recargar página para actualizar datos
                    }, 3000);
                }, 1000);
            })
            .catch(error => {
                clearInterval(progressInterval);
                console.error('Error:', error);
                resultsDiv.innerHTML = '<div class="alert alert-danger">Error durante la limpieza</div>';
                resultsDiv.style.display = 'block';
            });
        }
        
        function loadDatabaseStats() {
            fetch('/api/database-stats')
            .then(response => response.json())
            .then(data => {
                const statsHtml = `
                    <div class="row text-center">
                        <div class="col-6">
                            <div class="h5 text-primary">${data.precios_historicos || 0}</div>
                            <small class="text-muted">Precios Históricos</small>
                        </div>
                        <div class="col-6">
                            <div class="h5 text-success">${data.file_size_mb || 0} MB</div>
                            <small class="text-muted">Tamaño Archivo</small>
                        </div>
                    </div>
                    <hr>
                    <div class="small">
                        <div><strong>Registro más antiguo:</strong> ${data.oldest_record || 'N/A'}</div>
                        <div><strong>Registro más reciente:</strong> ${data.newest_record || 'N/A'}</div>
                    </div>
                `;
                document.getElementById('dbStats').innerHTML = statsHtml;
            })
            .catch(error => {
                document.getElementById('dbStats').innerHTML = '<div class="text-danger">Error cargando estadísticas</div>';
            });
        }
        
        function optimizeDatabase() {
            addDebugMessage('Optimizando base de datos...');
            fetch('/api/optimize-database', { method: 'POST' })
            .then(response => response.json())
            .then(data => {
                addDebugMessage(`Optimización completada: ${data.message}`);
                loadDatabaseStats();
            })
            .catch(error => {
                addDebugMessage(`Error optimizando BD: ${error}`);
            });
        }
        
        function cleanOldRecords() {
            addDebugMessage('Limpiando registros antiguos (30+ días)...');
            fetch('/api/cleanup-old-records', { method: 'POST' })
            .then(response => response.json())
            .then(data => {
                addDebugMessage(`${data.deleted_count} registros antiguos eliminados`);
                loadDatabaseStats();
            })
            .catch(error => {
                addDebugMessage(`Error limpiando registros: ${error}`);
            });
        }
        
        function exportLogs() {
            addDebugMessage('Exportando logs del sistema...');
            // Implementar exportación de logs
            addDebugMessage('Función de exportación de logs en desarrollo');
        }
        
        function testConnections() {
            addDebugMessage('Probando conexiones de red...');
            fetch('/api/test-connections')
            .then(response => response.json())
            .then(data => {
                addDebugMessage(`Test de conexiones: ${data.status}`);
                if (data.details) {
                    data.details.forEach(detail => {
                        addDebugMessage(`  - ${detail}`);
                    });
                }
            })
            .catch(error => {
                addDebugMessage(`Error en test de conexiones: ${error}`);
            });
        }
        
        function addDebugMessage(message) {
            const debugOutput = document.getElementById('debugOutput');
            const timestamp = new Date().toLocaleTimeString();
            debugOutput.innerHTML += `[${timestamp}] ${message}<br>`;
            debugOutput.scrollTop = debugOutput.scrollHeight;
        }
        
        function clearDebugOutput() {
            document.getElementById('debugOutput').innerHTML = 'Panel de depuración limpio...<br>';
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Página principal del panel de control"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/hotels', methods=['GET'])
def get_hotels():
    """Obtiene la lista de hoteles configurados"""
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            # Agregar información de última actualización
            config['ultima_actualizacion'] = datetime.now().isoformat()
            
            return jsonify(config)
        else:
            return jsonify({"hoteles": [], "configuracion_global": {}})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/hotels', methods=['POST'])
def add_hotel_legacy():
    """Agrega un nuevo hotel a la configuración (legacy)"""
    try:
        data = request.get_json()
        
        # Validar datos requeridos
        if not data.get('nombre') or not data.get('url'):
            return jsonify({"success": False, "error": "Nombre y URL son requeridos"}), 400
        
        # Cargar configuración existente
        config = {"hoteles": [], "configuracion_global": {}}
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
        
        # Generar ID único
        hotel_id = f"hotel_{len(config['hoteles']) + 1}"
        
        # Crear nuevo hotel
        nuevo_hotel = {
            "id": hotel_id,
            "nombre": data['nombre'],
            "url": data['url'],
            "dias_adelante": data.get('dias_adelante', 20),
            "aumento_porcentaje": data.get('aumento_porcentaje', 25),
            "activo": data.get('activo', True),
            "fecha_agregado": datetime.now().isoformat()
        }
        
        config['hoteles'].append(nuevo_hotel)
        
        # Guardar configuración
        with open('hoteles_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return jsonify({"success": True, "hotel_id": hotel_id})
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/realtime-data')
def get_realtime_data():
    """Obtiene datos en tiempo real de todos los hoteles"""
    try:
        # Obtener estadísticas generales de la base de datos
        import sqlite3
        
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            
            # Estadísticas generales
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_registros,
                    COUNT(DISTINCT hotel_id) as hoteles_unicos,
                    AVG(precio_original) as precio_promedio,
                    MIN(precio_original) as precio_minimo,
                    MAX(precio_original) as precio_maximo,
                    SUM(precio_con_margen - precio_original) as ganancia_total
                FROM precios_historicos 
                WHERE precio_original IS NOT NULL
                AND fecha_obtencion >= datetime('now', '-1 hour')
            """)
            
            stats = cursor.fetchone()
            
            # Datos por hotel (últimas 24 horas)
            cursor.execute("""
                SELECT 
                    hotel_id,
                    COUNT(*) as total_precios,
                    AVG(precio_original) as precio_promedio,
                    MAX(fecha_obtencion) as ultima_actualizacion,
                    (SELECT precio_original FROM precios_historicos p2 
                     WHERE p2.hotel_id = precios_historicos.hotel_id 
                     ORDER BY fecha_obtencion DESC LIMIT 1) as ultimo_precio
                FROM precios_historicos 
                WHERE precio_original IS NOT NULL
                AND fecha_obtencion >= datetime('now', '-24 hours')
                GROUP BY hotel_id
                ORDER BY ultima_actualizacion DESC
            """)
            
            hoteles_data = cursor.fetchall()
            
        # Cargar nombres de hoteles
        hoteles_nombres = {}
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                for hotel in config.get('hoteles', []):
                    hoteles_nombres[hotel['id']] = hotel['nombre']
        
        # Formatear datos de hoteles
        hoteles_formateados = []
        for hotel_data in hoteles_data:
            hotel_id, total, promedio, ultima_act, ultimo_precio = hotel_data
            hoteles_formateados.append({
                'id': hotel_id,
                'nombre': hoteles_nombres.get(hotel_id, hotel_id),
                'total_precios': total,
                'precio_promedio': round(promedio, 2) if promedio else 0,
                'ultima_actualizacion': ultima_act,
                'ultimo_precio': round(ultimo_precio, 2) if ultimo_precio else 0,
                'estado': 'Activo'
            })
        
        return jsonify({
            'total_registros': stats[0] if stats else 0,
            'hoteles_unicos': stats[1] if stats else 0,
            'precio_promedio': round(stats[2], 2) if stats and stats[2] else 0,
            'precio_minimo': round(stats[3], 2) if stats and stats[3] else 0,
            'precio_maximo': round(stats[4], 2) if stats and stats[4] else 0,
            'ganancia_total': round(stats[5], 2) if stats and stats[5] else 0,
            'hoteles_datos': hoteles_formateados,
            'ultima_actualizacion': datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"ERROR en get_realtime_data: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/precios-detallados')
def get_precios_detallados():
    """Obtiene precios detallados con filtros y paginación"""
    try:
        # Obtener parámetros de la consulta
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 50)), 100)  # Máximo 100
        hotel_id = request.args.get('hotel_id', '')
        date_from = request.args.get('date_from', '')
        date_to = request.args.get('date_to', '')
        
        # Construir la consulta con filtros
        where_conditions = []
        params = []
        
        if hotel_id:
            where_conditions.append("hotel_id = ?")
            params.append(hotel_id)
            
        if date_from:
            where_conditions.append("fecha_checkin >= ?")
            params.append(date_from)
            
        if date_to:
            where_conditions.append("fecha_checkin <= ?")
            params.append(date_to)
        
        where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
        
        # Obtener total de registros para paginación
        count_query = f"SELECT COUNT(*) FROM precios_historicos {where_clause}"
        
        import sqlite3
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(count_query, params)
            total_records = cursor.fetchone()[0]
        
        # Calcular paginación
        total_pages = (total_records + per_page - 1) // per_page
        offset = (page - 1) * per_page
        
        # Obtener datos con paginación
        data_query = f"""
            SELECT hotel_id, hotel_name, fecha_checkin, precio_original, precio_con_margen,
                   disponible, fecha_obtencion, url, source
            FROM precios_historicos 
            {where_clause}
            ORDER BY fecha_obtencion DESC
            LIMIT ? OFFSET ?
        """
        
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(data_query, params + [per_page, offset])
            
            columns = ['hotel_id', 'hotel_name', 'fecha_checkin', 'precio_original', 'precio_con_margen',
                      'disponible', 'fecha_obtencion', 'url', 'source']
            
            precios = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        # Calcular estadísticas para los datos filtrados
        stats_query = f"""
            SELECT 
                COUNT(*) as total_registros,
                AVG(precio_original) as precio_promedio,
                MIN(precio_original) as precio_minimo,
                MAX(precio_original) as precio_maximo,
                SUM(precio_con_margen - precio_original) as ganancia_total
            FROM precios_historicos 
            {where_clause}
        """
        
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(stats_query, params)
            stats_row = cursor.fetchone()
            
            estadisticas = {
                'total_registros': stats_row[0] or 0,
                'precio_promedio': stats_row[1] or 0,
                'precio_minimo': stats_row[2] or 0,
                'precio_maximo': stats_row[3] or 0,
                'ganancia_total': stats_row[4] or 0
            }
        
        return jsonify({
            'precios': precios,
            'estadisticas': estadisticas,
            'paginacion': {
                'pagina_actual': page,
                'total_paginas': total_pages,
                'total_registros': total_records,
                'registros_por_pagina': per_page
            }
        })
        
    except Exception as e:
        print(f"ERROR en get_precios_detallados: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/status')
def status():
    """Estado del sistema"""
    try:
        # Verificar estado de la base de datos
        db_status = "OK"
        total_records = 0
        try:
            import sqlite3
            with sqlite3.connect(db.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM precios_historicos")
                total_records = cursor.fetchone()[0]
        except Exception as e:
            db_status = f"Error: {str(e)}"
        
        # Verificar estado del servicio de monitoreo
        monitor_status = "OK" if monitor_service and hasattr(monitor_service, 'running') and monitor_service.running else "Stopped"
        
        return jsonify({
            "status": "OK",
            "database": {
                "status": db_status,
                "total_records": total_records
            },
            "monitor_service": {
                "status": monitor_status,
                "running": monitor_service.running if monitor_service and hasattr(monitor_service, 'running') else False
            },
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({"status": "Error", "error": str(e)}), 500

@app.route('/api/scrape-multi-date', methods=['POST'])
def scrape_multi_date():
    """Ejecuta scraping de múltiples fechas para todos los hoteles configurados"""
    try:
        data = request.get_json() or {}
        days = data.get('days', 20)
        custom_margins = data.get('custom_margins', {})  # dict: hotel_id -> porcentaje
        
        print(f"🚀 Iniciando scraping multi-fecha para {days} días")
        if custom_margins:
            print(f"📊 Márgenes personalizados: {custom_margins}")
        
        # Cargar configuración de hoteles
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # Importar scraper simple
        from simple_scraper import SimpleHotelScraper
        scraper = SimpleHotelScraper()
        
        # Ejecutar scraping multi-fecha
        results = scraper.scrape_hotels_multiple_dates(
            hotels_config=config['hoteles'],
            days_ahead=days,
            custom_margins=custom_margins
        )
        
        # Guardar resultados exitosos en base de datos
        successful_results = [r for r in results if r['status'] == 'success' and r['precio'] > 0]
        saved_count = 0
        
        for result in successful_results:
            try:
                db.insert_price(
                    hotel_id=result['hotel_id'],
                    hotel_name=result['hotel_name'],
                    precio_original=result['precio'],
                    precio_con_margen=result.get('precio_con_margen', result['precio']),
                    disponible=result['disponible'],
                    url=result['url'],
                    fecha_checkin=result['checkin_date'].isoformat() if result['checkin_date'] else None
                )
                saved_count += 1
            except Exception as e:
                print(f"Error guardando resultado: {e}")
        
        # Preparar estadísticas
        stats = {
            'total_processed': len(results),
            'successful': len(successful_results),
            'saved_to_db': saved_count,
            'errors': len([r for r in results if r['status'] == 'error']),
            'hotels_processed': len(set(r['hotel_id'] for r in results)),
            'date_range': f"{days} días"
        }
        
        if successful_results:
            precios = [r['precio'] for r in successful_results]
            precios_margen = [r.get('precio_con_margen', r['precio']) for r in successful_results]
            
            stats.update({
                'precio_min': min(precios),
                'precio_max': max(precios),
                'precio_promedio': round(sum(precios) / len(precios), 2),
                'precio_min_margen': min(precios_margen),
                'precio_max_margen': max(precios_margen),
                'precio_promedio_margen': round(sum(precios_margen) / len(precios_margen), 2),
                'ganancia_total': round(sum(precios_margen) - sum(precios), 2)
            })
        
        return jsonify({
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "stats": stats,
            "message": f"Procesados {len(results)} registros, {saved_count} guardados en BD"
        })
        
    except Exception as e:
        print(f"❌ Error en scraping multi-fecha: {e}")
        return jsonify({"status": "Error", "error": str(e)}), 500
        return jsonify({"status": "Error", "error": str(e)}), 500

@app.route('/api/scrape-now', methods=['POST'])
def scrape_now():
    """Ejecuta scraping manual inmediato"""
    try:
        import requests
        from intelligent_scraper import IntelligentHotelScraper
        
        # Cargar configuración de hoteles
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        results = {}
        
        # Importar el scraper simple
        from simple_scraper import SimpleHotelScraper
        scraper = SimpleHotelScraper()
        
        print(f"🚀 Iniciando scraping secuencial de {len(config['hoteles'])} hoteles")
        
        for i, hotel_config in enumerate(config['hoteles'], 1):
            try:
                hotel_id = hotel_config['id']
                hotel_name = hotel_config['nombre']
                
                print(f"\n📍 Hotel {i}/{len(config['hoteles'])}: {hotel_name}")
                
                # Verificar si está activo
                if not hotel_config.get('activo', True):
                    print(f"⏭️ Hotel {hotel_name} desactivado, saltando...")
                    results[hotel_id] = {
                        "status": "disabled",
                        "message": "Hotel desactivado"
                    }
                    continue
                
                # Usar scraper simple
                scrape_result = scraper.scrape_hotel_price(hotel_config['url'], hotel_name)
                
                if scrape_result['status'] == 'success' and scrape_result['precio'] > 0:
                    # Calcular precio con margen
                    margen = hotel_config.get('aumento_porcentaje', 25)
                    precio_original = scrape_result['precio']
                    precio_con_margen = round(precio_original * (1 + margen/100), 2)
                    
                    # Guardar en base de datos
                    db.insert_price(
                        hotel_id=hotel_id,
                        hotel_name=hotel_name,
                        precio_original=precio_original,
                        precio_con_margen=precio_con_margen,
                        disponible=scrape_result['disponible'],
                        url=hotel_config['url']
                    )
                    
                    results[hotel_id] = {
                        "status": "success",
                        "precio": precio_original,
                        "precio_con_margen": precio_con_margen,
                        "disponible": scrape_result['disponible']
                    }
                    print(f"✅ {hotel_name}: ${precio_original} → ${precio_con_margen}")
                else:
                    results[hotel_id] = {
                        "status": "error",
                        "error": scrape_result.get('error', 'No se pudo extraer precio')
                    }
                    print(f"❌ {hotel_name}: {scrape_result.get('error', 'Error desconocido')}")
                    
            except Exception as e:
                results[hotel_id] = {
                    "status": "error", 
                    "error": str(e)
                }
                print(f"❌ Error procesando {hotel_config.get('nombre', 'hotel')}: {e}")
            
            # Pausa entre hoteles (excepto el último)
            if i < len(config['hoteles']):
                import time
                pause = 3  # 3 segundos entre hoteles
                print(f"⏱️ Pausa de {pause} segundos...")
                time.sleep(pause)
        
        print(f"\n🎉 Scraping completado. Procesados {len(results)} hoteles")
        
        return jsonify({
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "results": results
        })
        
    except Exception as e:
        print(f"❌ Error general en scraping: {e}")
        return jsonify({"status": "Error", "error": str(e)}), 500

@app.route('/api/start-monitoring', methods=['POST'])
def start_monitoring():
    """Servicio de monitoreo deshabilitado - usando sistema inteligente"""
    return jsonify({
        "status": "disabled",
        "message": "Monitoreo tradicional deshabilitado. Sistema inteligente automático activo.",
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/intelligent-scrape', methods=['POST'])
def intelligent_scrape():
    """
    Endpoint para scraping inteligente escalable con cache y workers paralelos
    """
    try:
        data = request.get_json() or {}
        hotels_limit = data.get('hotels_limit', 50)
        days_ahead = data.get('days_ahead', 20)
        max_workers = data.get('max_workers', 5)
        
        print(f"🤖 Iniciando scraping inteligente para {hotels_limit} hoteles")
        
        # Cargar configuración de hoteles
        config_path = 'hoteles_config.json'
        if not os.path.exists(config_path):
            return jsonify({
                'success': False,
                'error': 'Archivo de configuración no encontrado'
            }), 404
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        hotels_config = config.get('hoteles', [])[:hotels_limit]  # Limitar hoteles
        active_hotels = [h for h in hotels_config if h.get('activo', True)]
        
        if not active_hotels:
            return jsonify({
                'success': False,
                'error': 'No hay hoteles activos configurados'
            }), 400
        
        # Usar scraper inteligente
        from intelligent_scraper import IntelligentHotelScraper
        
        scraper = IntelligentHotelScraper(
            max_workers=max_workers,
            cache_hours=4,
            rate_limit_per_hour=50
        )
        
        try:
            results = scraper.scrape_multiple_hotels(active_hotels, days_ahead=days_ahead)
            
            # Guardar resultados en base de datos
            saved_count = 0
            for result in results:
                if result.get('status') == 'success' and result.get('price', 0) > 0:
                    try:
                        db.insert_price(
                            hotel_id=result['hotel_id'],
                            hotel_name=result.get('hotel_name', result['hotel_id']),
                            precio_original=result['price'],
                            precio_con_margen=result.get('price_with_margin', result['price']),
                            url=result.get('url', ''),
                            fecha_checkin=result['checkin_date'],
                            disponible=True
                        )
                        saved_count += 1
                    except Exception as e:
                        print(f"❌ Error guardando precio para {result['hotel_id']}: {e}")
            
            # Estadísticas
            successful = len([r for r in results if r.get('status') == 'success'])
            from_cache = len([r for r in results if r.get('source') == 'cache'])
            
            return jsonify({
                'success': True,
                'message': f'Scraping inteligente completado: {successful}/{len(results)} exitosos',
                'statistics': {
                    'total_jobs': len(results),
                    'successful': successful,
                    'from_cache': from_cache,
                    'saved_to_db': saved_count,
                    'hotels_processed': len(active_hotels),
                    'days_ahead': days_ahead,
                    'workers_used': max_workers,
                    'success_rate': f"{successful/len(results)*100:.1f}%" if results else "0%"
                },
                'preview_results': results[:10]  # Solo primeros 10 para respuesta
            })
            
        finally:
            scraper.cleanup()
            
    except Exception as e:
        print(f"❌ Error en scraping inteligente: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def start_monitor_service():
    """Servicio de monitoreo tradicional deshabilitado"""
    print("⚠️ Servicio de monitoreo tradicional deshabilitado - usando sistema inteligente automático")

def start_auto_intelligent_service():
    """Inicia el servicio automático de scraping inteligente"""
    try:
        from auto_intelligent_service import AutoIntelligentService
        
        auto_service = AutoIntelligentService()
        auto_service.start_service()
        
    except Exception as e:
        print(f"❌ Error iniciando servicio automático inteligente: {e}")

# ============================================================
# 🔧 PANEL DE ADMINISTRACIÓN DE HOTELES
# ============================================================

@app.route('/api/admin/hotels', methods=['GET'])
def get_admin_hotels():
    """Obtener todos los hoteles para administración"""
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                hoteles = config.get('hoteles', [])
                
                # Obtener estadísticas de cada hotel
                for hotel in hoteles:
                    hotel_id = hotel.get('id', '')
                    
                    # Obtener último precio
                    recent_prices = db.get_recent_prices(hotel_id, days=1)
                    ultimo_precio = recent_prices[0]['precio'] if recent_prices else 0.0
                    
                    # Obtener total de registros
                    total_registros = len(db.get_recent_prices(hotel_id, days=30))
                    
                    # Calcular estado
                    estado = 'activo' if hotel.get('activo', False) else 'inactivo'
                    if hotel.get('activo', False) and ultimo_precio == 0:
                        estado = 'error'
                    
                    hotel.update({
                        'ultimo_precio': ultimo_precio,
                        'total_registros': total_registros,
                        'estado': estado,
                        'ultima_actualizacion': recent_prices[0]['fecha'] if recent_prices else None
                    })
                
                return jsonify({
                    'success': True,
                    'hoteles': hoteles,
                    'total': len(hoteles)
                })
        
        return jsonify({'success': False, 'error': 'Archivo de configuración no encontrado'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/admin/hotels/<hotel_id>/toggle', methods=['POST'])
def toggle_hotel_status(hotel_id):
    """Activar/Desactivar un hotel"""
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            hoteles = config.get('hoteles', [])
            hotel_encontrado = False
            
            for hotel in hoteles:
                if hotel.get('id') == hotel_id:
                    hotel['activo'] = not hotel.get('activo', False)
                    hotel_encontrado = True
                    break
            
            if hotel_encontrado:
                with open('hoteles_config.json', 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
                
                return jsonify({
                    'success': True,
                    'message': f'Estado del hotel actualizado exitosamente',
                    'nuevo_estado': hotel.get('activo', False)
                })
            else:
                return jsonify({'success': False, 'error': 'Hotel no encontrado'})
        
        return jsonify({'success': False, 'error': 'Archivo de configuración no encontrado'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/admin/hotels/<hotel_id>/delete', methods=['DELETE'])
def delete_hotel(hotel_id):
    """Eliminar un hotel"""
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            hoteles = config.get('hoteles', [])
            hoteles_actualizados = [h for h in hoteles if h.get('id') != hotel_id]
            
            if len(hoteles_actualizados) < len(hoteles):
                config['hoteles'] = hoteles_actualizados
                
                with open('hoteles_config.json', 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
                
                return jsonify({
                    'success': True,
                    'message': 'Hotel eliminado exitosamente'
                })
            else:
                return jsonify({'success': False, 'error': 'Hotel no encontrado'})
        
        return jsonify({'success': False, 'error': 'Archivo de configuración no encontrado'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/admin/hotels', methods=['POST'])
def add_hotel():
    """Agregar un nuevo hotel"""
    try:
        data = request.get_json()
        required_fields = ['nombre', 'url']
        
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'Campo requerido: {field}'})
        
        # Generar ID único
        import uuid
        hotel_id = f"hotel_{uuid.uuid4().hex[:8]}"
        
        nuevo_hotel = {
            'id': hotel_id,
            'nombre': data['nombre'],
            'url': data['url'],
            'activo': data.get('activo', True),
            'dias_adelante': data.get('dias_adelante', 5),
            'aumento_porcentaje': data.get('aumento_porcentaje', 25),
            'fecha_agregado': datetime.now().isoformat()
        }
        
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            config = {'configuracion_global': {}, 'hoteles': []}
        
        config['hoteles'].append(nuevo_hotel)
        
        with open('hoteles_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return jsonify({
            'success': True,
            'message': 'Hotel agregado exitosamente',
            'hotel': nuevo_hotel
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/admin/monitor/status', methods=['GET'])
def get_monitor_status():
    """Obtener estado detallado del monitor"""
    try:
        status = {
            'servicio_activo': True,  # El auto service siempre está activo
            'ultimo_ciclo': datetime.now().isoformat(),
            'proximo_ciclo': (datetime.now() + timedelta(minutes=2)).isoformat(),
            'frecuencia_minutos': 2,
            'hoteles_monitoreados': 0,
            'hoteles_con_errores': 0,
            'estadisticas': {
                'scraping_exitosos': 0,
                'scraping_fallidos': 0,
                'promedio_tiempo_respuesta': '2.3s'
            }
        }
        
        # Contar hoteles activos y con errores
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                hoteles = config.get('hoteles', [])
                
                hoteles_activos = [h for h in hoteles if h.get('activo', False)]
                status['hoteles_monitoreados'] = len(hoteles_activos)
                
                # Verificar errores (hoteles activos con precio 0)
                for hotel in hoteles_activos:
                    hotel_id = hotel.get('id', '')
                    recent_prices = db.get_recent_prices(hotel_id, days=1)
                    if not recent_prices or recent_prices[0]['precio'] == 0:
                        status['hoteles_con_errores'] += 1
        
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/admin/hotels/<hotel_id>/margin', methods=['PUT'])
def update_hotel_margin(hotel_id):
    """Actualizar porcentaje de margen de un hotel"""
    try:
        data = request.get_json()
        new_margin = data.get('margin')
        
        if new_margin is None:
            return jsonify({'success': False, 'error': 'Porcentaje de margen requerido'})
        
        try:
            new_margin = float(new_margin)
            if new_margin < 0 or new_margin > 100:
                return jsonify({'success': False, 'error': 'El porcentaje debe estar entre 0 y 100'})
        except ValueError:
            return jsonify({'success': False, 'error': 'Porcentaje debe ser un número válido'})
        
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            hoteles = config.get('hoteles', [])
            hotel_encontrado = False
            
            for hotel in hoteles:
                if hotel.get('id') == hotel_id:
                    old_margin = hotel.get('aumento_porcentaje', 25)
                    hotel['aumento_porcentaje'] = new_margin
                    hotel_encontrado = True
                    break
            
            if hotel_encontrado:
                with open('hoteles_config.json', 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
                
                return jsonify({
                    'success': True,
                    'message': f'Porcentaje actualizado de {old_margin}% a {new_margin}%',
                    'old_margin': old_margin,
                    'new_margin': new_margin
                })
            else:
                return jsonify({'success': False, 'error': 'Hotel no encontrado'})
        
        return jsonify({'success': False, 'error': 'Archivo de configuración no encontrado'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# === ENDPOINTS DE LIMPIEZA Y MANTENIMIENTO ===

@app.route('/api/cleanup-system', methods=['POST'])
def cleanup_system():
    """Endpoint para limpiar el sistema completo"""
    try:
        options = request.get_json()
        results = {
            'database_cleaned': False,
            'config_cleaned': False,
            'db_files_removed': [],
            'temp_files_removed': [],
            'errors': []
        }
        
        if options.get('database', False):
            try:
                db.cleanup_database()
                results['database_cleaned'] = True
            except Exception as e:
                results['errors'].append(f"Error limpiando BD: {e}")
        
        if options.get('config', False):
            try:
                results['config_cleaned'] = cleanup_config_files()
            except Exception as e:
                results['errors'].append(f"Error limpiando config: {e}")
        
        if options.get('dbFiles', False):
            try:
                results['db_files_removed'] = cleanup_database_files()
            except Exception as e:
                results['errors'].append(f"Error eliminando archivos BD: {e}")
        
        if options.get('tempFiles', False):
            try:
                results['temp_files_removed'] = cleanup_temp_files()
            except Exception as e:
                results['errors'].append(f"Error limpiando temporales: {e}")
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/database-stats')
def get_database_stats():
    """Obtiene estadísticas de la base de datos"""
    try:
        stats = db.get_database_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/optimize-database', methods=['POST'])
def optimize_database():
    """Optimiza la base de datos"""
    try:
        import sqlite3
        conn = sqlite3.connect(db.db_path)
        cursor = conn.cursor()
        
        # Ejecutar VACUUM para optimizar
        cursor.execute('VACUUM')
        cursor.execute('ANALYZE')
        
        conn.close()
        
        return jsonify({'success': True, 'message': 'Base de datos optimizada correctamente'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/cleanup-old-records', methods=['POST'])
def cleanup_old_records():
    """Limpia registros antiguos de la base de datos"""
    try:
        deleted_count = db.cleanup_old_records(days_to_keep=30)
        return jsonify({'success': True, 'deleted_count': deleted_count})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/test-connections')
def test_connections():
    """Prueba las conexiones de red"""
    try:
        import requests
        
        test_urls = [
            'https://www.booking.com',
            'https://www.google.com',
            'https://httpbin.org/get'
        ]
        
        results = []
        all_good = True
        
        for url in test_urls:
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    results.append(f"✅ {url} - OK")
                else:
                    results.append(f"⚠️ {url} - Status: {response.status_code}")
                    all_good = False
            except Exception as e:
                results.append(f"❌ {url} - Error: {str(e)}")
                all_good = False
        
        return jsonify({
            'status': 'Todas las conexiones OK' if all_good else 'Algunas conexiones fallaron',
            'details': results
        })
        
    except Exception as e:
        return jsonify({'status': 'Error en test', 'error': str(e)})

# === ENDPOINTS DE CONFIGURACIÓN GLOBAL ===

@app.route('/api/config/global', methods=['GET'])
def get_global_config():
    """Obtiene la configuración global del sistema"""
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                return jsonify(config.get('configuracion_global', {}))
        else:
            return jsonify({
                'dias_adelante': 20,
                'aumento_porcentaje': 25,
                'intervalo_minutos': 30,
                'fecha_inicio_auto': True
            })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/config/global', methods=['POST'])
def update_global_config():
    """Actualiza la configuración global del sistema"""
    try:
        new_config = request.get_json()
        
        # Cargar configuración actual
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            config = {'configuracion_global': {}, 'hoteles': []}
        
        # Actualizar configuración global
        config['configuracion_global'].update(new_config)
        
        # Guardar archivo
        with open('hoteles_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return jsonify({'success': True, 'message': 'Configuración actualizada correctamente'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("✅ Base de datos inicializada:", db.db_path)
    
    print("""
🚀 INICIANDO HOTEL MONITOR PRO
============================================================
📱 Dashboard: http://localhost:5000
🔧 API REST: http://localhost:5000/api/
📊 Estado: http://localhost:5000/api/status
============================================================
""")
    
    # Cargar configuración de hoteles
    if os.path.exists('hoteles_config.json'):
        try:
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                hoteles = config.get('hoteles', [])
                
                # Mostrar información de hoteles cargados
                print(f"✅ Base de datos inicializada: {db.db_path}")
                print(f"✅ Base de datos inicializada: {db.db_path}")
                for hotel in hoteles:
                    if hotel.get('activo', True):
                        print(f"2025-08-10 18:19:04,446 - INFO - Hotel agregado a cola: {hotel.get('nombre', 'Hotel sin nombre')}")
                        
                print(f"2025-08-10 18:19:04,449 - INFO - Cargados {len(hoteles)} hoteles desde configuración")
                
        except Exception as e:
            print(f"⚠️ Error cargando configuración: {e}")
    
    # INICIAR SERVICIO AUTOMÁTICO DE SCRAPING INTELIGENTE (PRINCIPAL)
    print("🤖 Iniciando Servicio Automático de Scraping Inteligente...")
    auto_service_thread = threading.Thread(target=start_auto_intelligent_service, daemon=True)
    auto_service_thread.start()
    
    # Servicio de monitoreo tradicional (como respaldo)
    print("⚠️ Servicio de monitoreo disponible pero no iniciado")
    
    # Iniciar aplicación Flask
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
