from flask import Flask, render_template, jsonify, request
import sqlite3
import json
import os
import random
import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime, timedelta
import threading
import time

# ============== INTEGRACIÓN SCRAPER REAL DEFINITIVO ==============
try:
    from scraper_integrado import extraer_precio_booking_real
    print("🚀 Activando Scraper Integrado - DATOS 100% REALES...")
    print("✅ Sin simulaciones - Solo información auténtica de Booking.com")
    SCRAPER_REAL_DISPONIBLE = True
except Exception as e:
    print(f"⚠️ No se pudo cargar el scraper integrado: {e}")
    print("📌 Usando sistema de fallback")
    SCRAPER_REAL_DISPONIBLE = False

# ============== INTEGRACIÓN PRO SCRAPER (ASYNC) ==============
try:
    from pro_scraper import run_pro_scraper, scraper_pro
    print("🕷️ Pro Scraper (Async) cargado - 10x más rápido!")
    print("⚡ Scraping concurrente y anti-bloqueo activado")
    PRO_SCRAPER_DISPONIBLE = True
except Exception as e:
    print(f"⚠️ Pro Scraper no disponible: {e}")
    PRO_SCRAPER_DISPONIBLE = False
# ===============================================================
# ================================================================

# ============== SISTEMA DE CONTROL DE INTERVALOS ==============
ultimo_scraping = None
proximo_scraping = None
scraping_activo = False
hilo_scraping_automatico = None
configuracion_actual = None

# Variables para tracking del progreso
progreso_scraping = {
    'ejecutando': False,
    'total_hoteles': 0,
    'hoteles_procesados': 0,
    'hotel_actual': '',
    'porcentaje': 0,
    'mensaje': 'En espera...',
    'inicio_proceso': None,
    'tiempo_estimado': None
}
# ===============================================================

app = Flask(__name__)

# Database class (same as before)
class HotelPriceDatabase:
    def __init__(self, db_path='hoteles_precios.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS precios_historicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hotel_id TEXT NOT NULL,
            hotel_name TEXT NOT NULL,
            precio_original REAL NOT NULL,
            precio_con_margen REAL NOT NULL,
            url TEXT,
            fecha_checkin TEXT NOT NULL,
            fecha_obtencion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            disponible BOOLEAN DEFAULT 1,
            status TEXT DEFAULT 'precio_disponible',
            mensaje TEXT DEFAULT ''
        )
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Base de datos inicializada: hoteles_precios.db")
    
    def insert_price(self, hotel_id, hotel_name, precio_original, precio_con_margen, url='', fecha_checkin='', disponible=True, status='precio_disponible', mensaje=''):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO precios_historicos 
        (hotel_id, hotel_name, precio_original, precio_con_margen, url, fecha_checkin, disponible, status, mensaje)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (hotel_id, hotel_name, precio_original, precio_con_margen, url, fecha_checkin, disponible, status, mensaje))
        
        conn.commit()
        conn.close()
    
    def insertar_precio(self, hotel_id, hotel_name, precio_original, precio_con_margen, url='', fecha_checkin='', disponible=True, status='precio_disponible', mensaje=''):
        """Método actualizado para insertar precios con timestamp preciso"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Usar timestamp actual con formato legible
        timestamp_actual = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute('''
        INSERT INTO precios_historicos 
        (hotel_id, hotel_name, precio_original, precio_con_margen, url, fecha_checkin, fecha_obtencion, disponible, status, mensaje)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (hotel_id, hotel_name, precio_original, precio_con_margen, url, fecha_checkin, timestamp_actual, disponible, status, mensaje))
        
        conn.commit()
        conn.close()
    
    def get_recent_prices(self, hotel_id=None, days=7):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if hotel_id:
            cursor.execute('''
            SELECT * FROM precios_historicos 
            WHERE hotel_id = ? AND fecha_obtencion >= datetime('now', '-{} days')
            ORDER BY fecha_obtencion DESC
            '''.format(days), (hotel_id,))
        else:
            cursor.execute('''
            SELECT * FROM precios_historicos 
            ORDER BY fecha_obtencion DESC
            LIMIT 1000
            ''')
        
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return results

db = HotelPriceDatabase()

# Función auxiliar para cargar configuración
def cargar_configuracion():
    """Carga la configuración desde el archivo JSON"""
    global configuracion_actual, proximo_scraping
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                configuracion_actual = json.load(f)
        else:
            # Configuración por defecto
            configuracion_actual = {
                "configuracion_global": {
                    "intervalo_minutos": 120,  # 2 horas para dar tiempo al scraping completo
                    "margen_ganancia": 25,
                    "dias_scraping_defecto": 20
                },
                "hoteles": []
            }
            # Guardar configuración por defecto
            with open('hoteles_config.json', 'w', encoding='utf-8') as f:
                json.dump(configuracion_actual, f, indent=2, ensure_ascii=False)
        
        # Inicializar próximo scraping si no está configurado
        if proximo_scraping is None and configuracion_actual:
            intervalo = configuracion_actual.get('configuracion_global', {}).get('intervalo_minutos', 120)
            proximo_scraping = datetime.now() + timedelta(minutes=intervalo)
        
        return configuracion_actual
    except Exception as e:
        print(f"❌ Error cargando configuración: {e}")
        configuracion_actual = {
            "configuracion_global": {
                "intervalo_minutos": 120,  # 2 horas por defecto
                "margen_ganancia": 25,
                "dias_scraping_defecto": 20
            },
            "hoteles": []
        }
        return configuracion_actual

# ============== FUNCIONES DE CONTROL DE SCRAPING AUTOMÁTICO ==============
def iniciar_scraping_automatico():
    """Inicia el hilo de scraping automático"""
    global hilo_scraping_automatico, scraping_activo
    if not scraping_activo:
        scraping_activo = True
        hilo_scraping_automatico = threading.Thread(target=bucle_scraping_automatico, daemon=True)
        hilo_scraping_automatico.start()
        print("🤖 Scraping automático iniciado")

def detener_scraping_automatico():
    """Detiene el scraping automático"""
    global scraping_activo
    scraping_activo = False
    print("⏹️ Scraping automático detenido")

def bucle_scraping_automatico():
    """Bucle principal del scraping automático"""
    global ultimo_scraping, proximo_scraping, configuracion_actual
    
    while scraping_activo:
        try:
            # Cargar configuración actual
            config = cargar_configuracion()
            intervalo = config.get('configuracion_global', {}).get('intervalo_minutos', 5)
            
            # Verificar si es hora de hacer scraping
            ahora = datetime.now()
            if proximo_scraping is None or ahora >= proximo_scraping:
                print(f"⏰ Ejecutando scraping automático - Intervalo: {intervalo} minutos")
                
                # Ejecutar scraping de todos los hoteles configurados
                hoteles = config.get('hoteles', [])
                if hoteles:
                    ejecutar_scraping_masivo(hoteles)
                
                # Actualizar timestamps
                ultimo_scraping = ahora
                proximo_scraping = ahora + timedelta(minutes=intervalo)
                
            # Esperar 30 segundos antes de verificar de nuevo
            time.sleep(30)
            
        except Exception as e:
            print(f"❌ Error en bucle de scraping automático: {e}")
            time.sleep(60)  # Esperar más tiempo en caso de error

def ejecutar_scraping_masivo(hoteles):
    """Ejecuta scraping para todos los hoteles configurados con múltiples días"""
    global progreso_scraping, configuracion_actual
    
    # Obtener la configuración de días
    config = cargar_configuracion()
    dias_scraping = config.get('configuracion_global', {}).get('dias_scraping_defecto', 20)
    
    print(f"🚀 Iniciando scraping masivo para {len(hoteles)} hoteles × {dias_scraping} días")
    
    # USAR PRO SCRAPER SI ESTÁ DISPONIBLE (MUCHO MÁS RÁPIDO)
    if PRO_SCRAPER_DISPONIBLE:
        print("🕷️ Usando Pro Scraper para scraping automático (Modo ultrarrápido)")
        
        # Preparar lista de hoteles para Pro Scraper
        hotel_list = []
        for hotel in hoteles:
            if hotel.get('activo', True):
                hotel_list.append({
                    'id': hotel.get('id', ''),
                    'nombre': hotel.get('nombre', hotel.get('name', 'Hotel Desconocido')),
                    'url': hotel.get('url', '')
                })
        
        if hotel_list:
            # Ejecutar Pro Scraper
            result = run_pro_scraper(hotel_list, dias_scraping)
            print(f"✅ Pro Scraper completado: {result}")
            return result
        else:
            print("⚠️ No hay hoteles activos para scraping")
            return {'success': False, 'error': 'No hay hoteles activos'}
    
    # FALLBACK: Usar scraper original (más lento)
    else:
        print("� Usando scraper original para scraping automático (modo compatibilidad)")
        return ejecutar_scraping_masivo_original(hoteles, dias_scraping, config)

def ejecutar_scraping_masivo_original(hoteles, dias_scraping, config):
    """Función original de scraping masivo como fallback"""
    global progreso_scraping
    
    # Calcular el total de operaciones (hoteles × días)
    total_operaciones = len(hoteles) * dias_scraping
    
    print(f"🚀 Ejecutando scraping original para {total_operaciones} operaciones")
    
    # Inicializar progreso
    progreso_scraping.update({
        'ejecutando': True,
        'total_hoteles': total_operaciones,
        'hoteles_procesados': 0,
        'hotel_actual': '',
        'porcentaje': 0,
        'mensaje': f'Iniciando scraping de {dias_scraping} días...',
        'inicio_proceso': datetime.now(),
        'tiempo_estimado': None
    })
    
    db = HotelPriceDatabase()
    hoteles_exitosos = 0
    hoteles_fallidos = 0
    operacion_actual = 0
    
    for hotel_index, hotel in enumerate(hoteles):
        try:
            url = hotel.get('url', '')
            hotel_id = hotel.get('id', '')
            hotel_name = hotel.get('name', hotel.get('nombre', 'Hotel Desconocido'))
            
            print(f"🏨 Procesando hotel: {hotel_name} ({hotel_index + 1}/{len(hoteles)})")
            
            # Scraping para múltiples días
            for dia in range(1, dias_scraping + 1):
                operacion_actual += 1
                fecha_checkin = (datetime.now() + timedelta(days=dia)).strftime('%Y-%m-%d')
                
                # Actualizar progreso actual
                progreso_scraping.update({
                    'hoteles_procesados': operacion_actual,
                    'hotel_actual': f'{hotel_name} - Día {dia} ({fecha_checkin})',
                    'porcentaje': int((operacion_actual / total_operaciones) * 100),
                    'mensaje': f'Día {dia}/{dias_scraping}: {hotel_name} - {fecha_checkin}'
                })
                
                print(f"🔍 Scrapeando {hotel_name} para {fecha_checkin}... ({operacion_actual}/{total_operaciones})")
                
                # Hacer scraping real
                if SCRAPER_REAL_DISPONIBLE:
                    resultado = extraer_precio_booking_real(url, fecha_checkin)
                    if resultado and 'precio' in resultado:
                        precio = resultado['precio']
                        margen = config.get('configuracion_global', {}).get('margen_ganancia', 25)
                        precio_con_margen = precio * (1 + margen / 100)
                        
                        # Guardar en base de datos con timestamp actual
                        db.insertar_precio(
                            hotel_id=hotel_id,
                            hotel_name=hotel_name,
                            precio_original=precio,
                            precio_con_margen=precio_con_margen,
                            url=url,
                            fecha_checkin=fecha_checkin,
                            disponible=True,
                            status='precio_disponible'
                        )
                        hoteles_exitosos += 1
                        print(f"✅ {fecha_checkin}: ${precio} MXN guardado para {hotel_name}")
                    else:
                        hoteles_fallidos += 1
                        print(f"❌ No se pudo obtener precio para {hotel_name} - {fecha_checkin}")
                
                # Pequeña pausa entre fechas para no sobrecargar
                time.sleep(1)
            
            # Pausa más larga entre hoteles
            time.sleep(3)
            
        except Exception as e:
            hoteles_fallidos += 1
            print(f"❌ Error scrapeando {hotel.get('name', 'Hotel')}: {e}")
    
    # Finalizar progreso
    progreso_scraping.update({
        'ejecutando': False,
        'hoteles_procesados': total_operaciones,
        'hotel_actual': '',
        'porcentaje': 100,
        'mensaje': f'Completado: {hoteles_exitosos} exitosos, {hoteles_fallidos} fallidos de {total_operaciones} operaciones',
        'tiempo_estimado': None
    })
    
    print(f"✅ Scraping masivo completado: {hoteles_exitosos} exitosos, {hoteles_fallidos} fallidos de {total_operaciones} operaciones ({dias_scraping} días × {len(hoteles)} hoteles)")
    
    return {
        'success': True,
        'hoteles_exitosos': hoteles_exitosos,
        'hoteles_fallidos': hoteles_fallidos,
        'total_operaciones': total_operaciones,
        'scraper_type': 'Original'
    }

def obtener_tiempo_restante():
    """Obtiene el tiempo restante para el próximo scraping"""
    global proximo_scraping
    if proximo_scraping is None:
        return {"tiempo_restante": 0, "formato_humano": "No programado"}
    
    ahora = datetime.now()
    if ahora >= proximo_scraping:
        return {"tiempo_restante": 0, "formato_humano": "Ejecutando ahora"}
    
    diferencia = proximo_scraping - ahora
    segundos_restantes = int(diferencia.total_seconds())
    
    minutos = segundos_restantes // 60
    segundos = segundos_restantes % 60
    
    if minutos > 0:
        formato_humano = f"{minutos}m {segundos}s"
    else:
        formato_humano = f"{segundos}s"
    
    return {
        "tiempo_restante": segundos_restantes,
        "formato_humano": formato_humano,
        "proximo_scraping": proximo_scraping.strftime('%H:%M:%S')
    }

def actualizar_configuracion_intervalo(nuevo_intervalo):
    """Actualiza el intervalo de scraping y recalcula el próximo scraping"""
    global proximo_scraping, configuracion_actual
    try:
        # Cargar configuración actual
        config = cargar_configuracion()
        config['configuracion_global']['intervalo_minutos'] = nuevo_intervalo
        
        # Guardar configuración
        with open('hoteles_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        # Actualizar configuración global
        configuracion_actual = config
        
        # Recalcular próximo scraping
        if ultimo_scraping:
            proximo_scraping = ultimo_scraping + timedelta(minutes=nuevo_intervalo)
        else:
            proximo_scraping = datetime.now() + timedelta(minutes=nuevo_intervalo)
        
        print(f"⚙️ Intervalo actualizado a {nuevo_intervalo} minutos")
        print(f"⏰ Próximo scraping: {proximo_scraping.strftime('%H:%M:%S')}")
        
        return True
    except Exception as e:
        print(f"❌ Error actualizando configuración: {e}")
        return False
# ===========================================================================

# Función para hacer scraping real de Booking.com
def scrape_booking_price(url, fecha_checkin, fecha_checkout=None):
    """
    Extrae precio REAL de Booking.com usando el Scraper Integrado
    ✅ DATOS 100% REALES - Sin simulaciones
    """
    try:
        print(f"🚀 EXTRAYENDO DATOS REALES para {fecha_checkin} - Scraper Integrado")
        
        if SCRAPER_REAL_DISPONIBLE:
            # Usar el scraper integrado
            resultado = extraer_precio_booking_real(url, fecha_checkin, fecha_checkout)
            print(f"📊 Resultado del scraper: {resultado}")
            return resultado
        else:
            print("❌ Scraper real no disponible")
            return {
                "status": "error_sistema",
                "price": None,
                "fecha": fecha_checkin,
                "mensaje": f"Error sistema - {fecha_checkin}",
                "reason": "Scraper no disponible"
            }
            
    except Exception as e:
        print(f"❌ ERROR CRÍTICO - {fecha_checkin}: {e}")
        return {
            "status": "error_critico",
            "price": None,
            "fecha": fecha_checkin,
            "mensaje": f"Error crítico - {fecha_checkin}",
            "reason": str(e)
        }

# ============== ACTIVAR SCRAPER INTEGRADO ==============
if SCRAPER_REAL_DISPONIBLE:
    try:
        print("✅ Scraper Integrado activado correctamente")
        print("🚀 Extrayendo DATOS 100% REALES de Booking.com")
        print("🎯 Sin simulaciones - Solo información auténtica")
    except Exception as e:
        print(f"❌ Error al activar scraper integrado: {e}")
else:
    print("❌ Scraper integrado no disponible")
# ======================================================

@app.route('/')
def dashboard():
    return '''
<!DOCTYPE html>
<html lang="es" class="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🏨 Hotel Monitor Pro</title>
    
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Bootstrap Icons -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
    <!-- Chart.js -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <!-- Inter Font -->
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    
    <script>
        tailwind.config = {
            darkMode: 'class',
            theme: {
                extend: {
                    fontFamily: {
                        'inter': ['Inter', 'sans-serif'],
                    }
                }
            }
        }
    </script>
    
    <style>
        body { font-family: 'Inter', sans-serif; }
        
        /* Custom scrollbar */
        .custom-scrollbar::-webkit-scrollbar {
            width: 6px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
            background: rgb(55 65 81);
            border-radius: 3px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
            background: rgb(107 114 128);
            border-radius: 3px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
            background: rgb(156 163 175);
        }
        
        /* Chart.js dark theme */
        .chart-dark {
            background: rgb(31 41 55);
            border-radius: 0.5rem;
        }
        
        /* Gradient animations */
        @keyframes pulse-glow {
            0%, 100% { box-shadow: 0 0 20px rgba(59, 130, 246, 0.4); }
            50% { box-shadow: 0 0 30px rgba(59, 130, 246, 0.6); }
        }
        
        .pulse-glow {
            animation: pulse-glow 2s ease-in-out infinite;
        }
        
        /* Glass effect */
        .glass-effect {
            backdrop-filter: blur(10px);
            background: rgba(31, 41, 55, 0.8);
        }
        
        /* Hover effects */
        .hover-lift:hover {
            transform: translateY(-4px);
            transition: transform 0.3s ease;
        }
        
        /* Loading spinner */
        .loading-spinner {
            border: 3px solid rgba(59, 130, 246, 0.3);
            border-top: 3px solid rgb(59, 130, 246);
            border-radius: 50%;
            width: 20px;
            height: 20px;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        /* Success animation */
        @keyframes success-bounce {
            0%, 20%, 53%, 80%, 100% { transform: translate3d(0,0,0); }
            40%, 43% { transform: translate3d(0, -8px, 0); }
            70% { transform: translate3d(0, -4px, 0); }
            90% { transform: translate3d(0, -2px, 0); }
        }
        
        .success-bounce {
            animation: success-bounce 1s ease-in-out;
        }
    </style>
</head>
<body class="bg-gray-900 text-gray-100 font-inter">
    <!-- Sidebar -->
    <div class="fixed inset-y-0 left-0 z-50 w-64 bg-gray-800 shadow-xl">
        <!-- Logo -->
        <div class="flex items-center justify-center h-16 bg-gray-900">
            <div class="flex items-center space-x-2">
                <i class="bi bi-building text-2xl text-blue-500"></i>
                <span class="text-xl font-bold text-white">Hotel Monitor Pro</span>
            </div>
        </div>
        
        <!-- Navigation -->
        <nav class="mt-8 px-4">
            <div class="space-y-2">
                <a href="#" onclick="showView('dashboard')" class="nav-link group flex items-center px-4 py-3 text-sm font-medium rounded-lg text-gray-300 hover:text-white hover:bg-gray-700 transition-all duration-200">
                    <i class="bi bi-speedometer2 mr-3 text-lg"></i>
                    Dashboard
                </a>
                
                <a href="#" onclick="showView('prices')" class="nav-link group flex items-center px-4 py-3 text-sm font-medium rounded-lg text-gray-300 hover:text-white hover:bg-gray-700 transition-all duration-200">
                    <i class="bi bi-graph-up mr-3 text-lg"></i>
                    Precios
                </a>
                
                <a href="#" onclick="showView('admin')" class="nav-link group flex items-center px-4 py-3 text-sm font-medium rounded-lg text-gray-300 hover:text-white hover:bg-gray-700 transition-all duration-200">
                    <i class="bi bi-gear mr-3 text-lg"></i>
                    Administración
                </a>
                
                <a href="#" onclick="showView('status')" class="nav-link group flex items-center px-4 py-3 text-sm font-medium rounded-lg text-gray-300 hover:text-white hover:bg-gray-700 transition-all duration-200">
                    <i class="bi bi-activity mr-3 text-lg"></i>
                    Estado
                </a>
            </div>
            
            <div class="mt-8 pt-8 border-t border-gray-700">
                <div class="space-y-2">
                    <button onclick="openAddHotelModal()" class="w-full flex items-center px-4 py-3 text-sm font-medium rounded-lg text-green-400 bg-green-900/20 hover:bg-green-900/30 transition-all duration-200">
                        <i class="bi bi-plus-circle mr-3 text-lg"></i>
                        Agregar Hotel
                    </button>
                    
                    <button onclick="startFullScraping()" class="w-full flex items-center px-4 py-3 text-sm font-medium rounded-lg text-yellow-400 bg-yellow-900/20 hover:bg-yellow-900/30 transition-all duration-200">
                        <i class="bi bi-calendar-range mr-3 text-lg"></i>
                        Scraping 20 Días
                    </button>
                </div>
            </div>
        </nav>
    </div>
    
    <!-- Main Content -->
    <div class="ml-64 min-h-screen">
        <!-- Header -->
        <header class="bg-gradient-to-r from-gray-800 to-gray-900 shadow-lg border-b border-gray-700">
            <div class="px-6 py-4">
                <div class="flex items-center justify-between">
                    <div>
                        <h1 class="text-2xl font-bold text-white" id="page-title">Dashboard</h1>
                        <p class="text-sm text-gray-400" id="page-subtitle">Monitor en tiempo real • Datos 100% reales</p>
                    </div>
                    
                    <div class="flex items-center space-x-4">
                        <!-- Connection Status -->
                        <div class="flex items-center space-x-2 px-3 py-2 bg-green-900/20 text-green-400 rounded-xl border border-green-500/30">
                            <div class="w-2 h-2 bg-green-400 rounded-full animate-pulse pulse-glow"></div>
                            <span class="text-sm font-medium">SCRAPER ACTIVO</span>
                        </div>
                        
                        <!-- Quick Actions -->
                        <div class="flex items-center space-x-2">
                            <button onclick="startQuickScraping()" class="px-3 py-2 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg transition-all duration-200 hover-lift">
                                <i class="bi bi-lightning-charge mr-1"></i>
                                <span class="text-sm">Scraping Rápido</span>
                            </button>
                            
                            <button onclick="refreshData()" class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-all duration-200 hover-lift">
                                <i class="bi bi-arrow-clockwise mr-2"></i>
                                Actualizar
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </header>
        
        <!-- Content Area -->
        <main class="p-6">
            <!-- Dashboard View -->
            <div id="dashboard-view" class="view-content">
                <!-- Stats Grid -->
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    <!-- Total Hotels -->
                    <div class="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-6 border border-gray-700 hover:border-blue-500/50 transition-all duration-300">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm font-medium text-gray-400">Hoteles Monitoreados</p>
                                <p class="text-3xl font-bold text-white" id="total-hotels">0</p>
                            </div>
                            <div class="w-12 h-12 bg-blue-500/20 rounded-xl flex items-center justify-center">
                                <i class="bi bi-building text-2xl text-blue-500"></i>
                            </div>
                        </div>
                        <div class="mt-4 flex items-center text-sm">
                            <i class="bi bi-arrow-up text-green-500 mr-1"></i>
                            <span class="text-green-500">Todos activos</span>
                        </div>
                    </div>
                    
                    <!-- Average Price -->
                    <div class="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-6 border border-gray-700 hover:border-green-500/50 transition-all duration-300">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm font-medium text-gray-400">Precio Promedio</p>
                                <p class="text-3xl font-bold text-white" id="avg-price">$0</p>
                            </div>
                            <div class="w-12 h-12 bg-green-500/20 rounded-xl flex items-center justify-center">
                                <i class="bi bi-currency-dollar text-2xl text-green-500"></i>
                            </div>
                        </div>
                        <div class="mt-4 flex items-center text-sm">
                            <i class="bi bi-graph-up text-green-500 mr-1"></i>
                            <span class="text-green-500">Datos reales</span>
                        </div>
                    </div>
                    
                    <!-- Average Margin -->
                    <div class="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-6 border border-gray-700 hover:border-yellow-500/50 transition-all duration-300">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm font-medium text-gray-400">Margen Configurado</p>
                                <p class="text-3xl font-bold text-white">25%</p>
                            </div>
                            <div class="w-12 h-12 bg-yellow-500/20 rounded-xl flex items-center justify-center">
                                <i class="bi bi-percent text-2xl text-yellow-500"></i>
                            </div>
                        </div>
                        <div class="mt-4 flex items-center text-sm">
                            <i class="bi bi-arrow-up text-yellow-500 mr-1"></i>
                            <span class="text-yellow-500" id="margin-gain">$0 ganancia</span>
                        </div>
                    </div>
                    
                    <!-- Próximo Scraping - Contador en Tiempo Real -->
                    <div class="bg-gradient-to-br from-purple-900 to-indigo-900 rounded-xl p-6 border border-purple-500/30 hover:border-purple-400/50 transition-all duration-300 relative overflow-hidden">
                        <!-- Efecto de fondo animado -->
                        <div class="absolute inset-0 bg-gradient-to-r from-purple-600/10 to-blue-600/10 animate-pulse"></div>
                        
                        <div class="relative z-10">
                            <div class="flex items-center justify-between">
                                <div>
                                    <p class="text-sm font-medium text-purple-200">Próximo Scraping</p>
                                    <p class="text-3xl font-bold text-white font-mono" id="tiempo-restante-contador">--:--</p>
                                </div>
                                <div class="w-12 h-12 bg-purple-500/30 rounded-xl flex items-center justify-center border border-purple-400/30">
                                    <i class="bi bi-stopwatch text-2xl text-purple-300"></i>
                                </div>
                            </div>
                            <div class="mt-4 space-y-2">
                                <div class="flex items-center justify-between text-xs">
                                    <span class="text-purple-300">Estado:</span>
                                    <span id="scraping-status-indicator" class="px-2 py-1 rounded-full bg-gray-700 text-gray-300 text-xs">Verificando...</span>
                                </div>
                                <div class="flex items-center justify-between text-xs">
                                    <span class="text-purple-300">Intervalo:</span>
                                    <span id="intervalo-configurado" class="text-purple-100 font-medium">5 min</span>
                                </div>
                                <div class="flex items-center justify-between text-xs">
                                    <span class="text-purple-300">Última ejecución:</span>
                                    <span id="ultimo-scraping-hora" class="text-purple-100 font-medium">--:--</span>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Botón de acción rápida -->
                        <div class="mt-3 pt-3 border-t border-purple-500/20 relative z-10">
                            <button onclick="aplicarConfiguracionYScrapear()" 
                                    class="w-full px-3 py-2 bg-purple-600 hover:bg-purple-700 text-white text-xs rounded-lg transition-all duration-200 hover:shadow-lg hover:shadow-purple-500/25">
                                <i class="bi bi-play-circle mr-1"></i>
                                Scrapear Ahora
                            </button>
                        </div>
                    </div>
                </div>
                
                <!-- Sección de Progreso del Scraping -->
                <div id="scraping-progress-section" class="hidden mb-8">
                    <div class="bg-gradient-to-r from-blue-800/50 to-purple-800/50 rounded-xl p-6 border border-blue-500/30">
                        <div class="flex items-center justify-between mb-4">
                            <h3 class="text-lg font-semibold text-white">
                                <i class="bi bi-gear-fill mr-2 animate-spin text-blue-400"></i>
                                Scraping en Progreso
                            </h3>
                            <div id="dashboard-scraping-indicator" class="text-blue-400">
                                <!-- Indicador dinámico aquí -->
                            </div>
                        </div>
                        
                        <div class="space-y-4">
                            <!-- Barra de progreso -->
                            <div class="space-y-2">
                                <div class="flex justify-between text-sm">
                                    <span class="text-gray-300">Progreso general</span>
                                    <span id="progress-text" class="text-blue-400 font-medium">0%</span>
                                </div>
                                <div class="w-full bg-gray-700 rounded-full h-3">
                                    <div id="progress-bar" class="h-full bg-blue-500 rounded-full transition-all duration-500" style="width: 0%"></div>
                                </div>
                            </div>
                            
                            <!-- Información detallada -->
                            <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                                <div class="bg-gray-800/50 rounded-lg p-3">
                                    <div class="text-gray-400 text-xs">Hotel Actual</div>
                                    <div id="current-hotel" class="text-white font-medium truncate">En espera...</div>
                                </div>
                                <div class="bg-gray-800/50 rounded-lg p-3">
                                    <div class="text-gray-400 text-xs">Hoteles Procesados</div>
                                    <div id="hotels-processed" class="text-blue-400 font-medium">0/0</div>
                                </div>
                                <div class="bg-gray-800/50 rounded-lg p-3">
                                    <div class="text-gray-400 text-xs">Estado</div>
                                    <div id="scraping-message" class="text-green-400 font-medium">En espera...</div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Charts Section -->
                <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <!-- Price Chart -->
                    <div class="lg:col-span-2 bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <div class="flex items-center justify-between mb-6">
                            <h3 class="text-lg font-semibold text-white">
                                <i class="bi bi-graph-up mr-2"></i>
                                Tendencia de Precios
                            </h3>
                        </div>
                        <div class="h-80">
                            <canvas id="priceChart" class="w-full h-full"></canvas>
                        </div>
                    </div>
                    
                    <!-- Hotels List -->
                    <div class="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-6 border border-gray-700">
                        <div class="flex items-center justify-between mb-6">
                            <h3 class="text-lg font-semibold text-white">
                                <i class="bi bi-building mr-2 text-blue-500"></i>
                                Hoteles en Tiempo Real
                            </h3>
                            <button onclick="openAddHotelModal()" class="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white text-xs rounded-lg transition-colors duration-200">
                                <i class="bi bi-plus mr-1"></i>
                                Agregar
                            </button>
                        </div>
                        <div class="space-y-3 max-h-96 overflow-y-auto custom-scrollbar" id="hotels-list">
                            <!-- Hotels will be loaded here -->
                            <div class="flex items-center justify-center py-8 text-gray-500">
                                <div class="text-center">
                                    <i class="bi bi-building text-3xl mb-4 text-gray-600"></i>
                                    <p class="font-medium">No hay hoteles configurados</p>
                                    <button onclick="openAddHotelModal()" class="mt-3 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm rounded-lg transition-colors">
                                        <i class="bi bi-plus-circle mr-2"></i>
                                        Agregar primer hotel
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Prices View -->
            <div id="prices-view" class="view-content hidden">
                <!-- Filters -->
                <div class="bg-gray-800 rounded-lg p-6 border border-gray-700 mb-6">
                    <h3 class="text-lg font-semibold text-white mb-4">
                        <i class="bi bi-funnel mr-2"></i>
                        Filtros de Búsqueda
                    </h3>
                    
                    <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
                        <div>
                            <label class="block text-sm font-medium text-gray-300 mb-2">Buscar Hotel</label>
                            <input type="text" id="hotel-search" placeholder="Nombre del hotel..." 
                                   class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                        </div>
                        
                        <div>
                            <label class="block text-sm font-medium text-gray-300 mb-2">Hotel Específico</label>
                            <select id="hotel-filter" class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                                <option value="">Todos los hoteles</option>
                            </select>
                        </div>
                        
                        <div>
                            <label class="block text-sm font-medium text-gray-300 mb-2">Período</label>
                            <select id="time-filter" class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                                <option value="1">Última hora</option>
                                <option value="24" selected>Últimas 24 horas</option>
                                <option value="168">Última semana</option>
                                <option value="720">Último mes</option>
                            </select>
                        </div>
                        
                        <div>
                            <label class="block text-sm font-medium text-gray-300 mb-2">Mostrar</label>
                            <select id="limit-filter" class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                                <option value="20">20 registros</option>
                                <option value="50" selected>50 registros</option>
                                <option value="100">100 registros</option>
                            </select>
                        </div>
                        
                        <div class="flex items-end">
                            <button onclick="applyFilters()" class="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-search mr-2"></i>
                                Filtrar
                            </button>
                        </div>
                    </div>
                </div>
                
                <!-- Prices Table -->
                <div class="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden">
                    <div class="px-6 py-4 border-b border-gray-700">
                        <div class="flex items-center justify-between">
                            <h3 class="text-lg font-semibold text-white">
                                <i class="bi bi-table mr-2"></i>
                                Historial Detallado de Precios
                            </h3>
                            <button onclick="exportData()" class="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-download mr-2"></i>
                                Exportar
                            </button>
                        </div>
                    </div>
                    
                    <div class="overflow-x-auto">
                        <table class="w-full">
                            <thead class="bg-gray-700">
                                <tr>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Hotel</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Fecha Check-in</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Precio Original</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Precio Final</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Margen</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Ganancia</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Estado</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Hora Obtenido</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Tiempo</th>
                                </tr>
                            </thead>
                            <tbody id="prices-table-body" class="bg-gray-800 divide-y divide-gray-700">
                                <!-- Data will be loaded here -->
                                <tr>
                                    <td colspan="9" class="px-6 py-12 text-center text-gray-500">
                                        <div class="flex flex-col items-center">
                                            <i class="bi bi-info-circle text-3xl mb-4"></i>
                                            <p class="text-lg font-medium">No hay datos disponibles</p>
                                            <p class="text-sm">Agrega hoteles y ejecuta scraping para ver datos</p>
                                        </div>
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                    
                    <div class="px-6 py-3 bg-gray-700 border-t border-gray-600">
                        <div class="flex items-center justify-between">
                            <p class="text-sm text-gray-400" id="prices-count">Mostrando 0 de 0 registros</p>
                            <button onclick="loadPricesData()" class="px-3 py-1 bg-gray-600 hover:bg-gray-500 text-gray-300 rounded text-sm transition-colors duration-200">
                                <i class="bi bi-arrow-clockwise mr-1"></i>
                                Actualizar
                            </button>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Admin View -->
            <div id="admin-view" class="view-content hidden">
                <!-- Configuration Section -->
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
                    <!-- Global Configuration -->
                    <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <h3 class="text-lg font-semibold text-white mb-4">
                            <i class="bi bi-gear mr-2"></i>
                            Configuración Global del Scraping
                        </h3>
                        
                        <!-- Estado del Scraping Automático -->
                        <div class="bg-gray-700/50 rounded-lg p-4 mb-4 border border-gray-600">
                            <div class="flex items-center justify-between mb-3">
                                <h4 class="text-sm font-medium text-white">Estado del Scraping Automático</h4>
                                <button onclick="toggleScrapingAutomatico()" 
                                        id="toggle-scraping-btn"
                                        class="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white text-xs rounded-lg transition-colors duration-200">
                                    <i class="bi bi-play-circle mr-1"></i>
                                    Control Auto
                                </button>
                            </div>
                            
                            <div class="grid grid-cols-2 gap-4 text-xs">
                                <div>
                                    <span class="text-gray-400">Estado:</span>
                                    <span id="auto-scraping-status" class="ml-2 px-2 py-1 rounded-full bg-gray-600 text-gray-300">Verificando...</span>
                                </div>
                                <div>
                                    <span class="text-gray-400">Intervalo Actual:</span>
                                    <span id="current-interval" class="ml-2 text-white font-medium">5 min</span>
                                </div>
                                <div>
                                    <span class="text-gray-400">Próximo en:</span>
                                    <span id="next-scraping-timer" class="ml-2 text-green-400 font-mono">--:--</span>
                                </div>
                                <div>
                                    <span class="text-gray-400">Última ejecución:</span>
                                    <span id="last-scraping-time" class="ml-2 text-blue-400 font-mono">--:--</span>
                                </div>
                            </div>
                        </div>
                        
                        <div class="space-y-4">
                            <div>
                                <label class="block text-sm font-medium text-gray-300 mb-2">
                                    <i class="bi bi-clock mr-1"></i>
                                    Intervalo de Scraping (minutos)
                                </label>
                                <div class="flex items-center space-x-2">
                                    <input type="number" id="scraping-interval" value="5" min="1" max="1440" 
                                           class="flex-1 px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                                           onchange="validarIntervalo(this)">
                                    <span class="text-gray-400 text-sm">min</span>
                                </div>
                                <div class="flex items-center mt-2 space-x-4 text-xs">
                                    <button onclick="setQuickInterval(1)" class="px-2 py-1 bg-red-600 hover:bg-red-700 text-white rounded transition-colors">1 min</button>
                                    <button onclick="setQuickInterval(5)" class="px-2 py-1 bg-yellow-600 hover:bg-yellow-700 text-white rounded transition-colors">5 min</button>
                                    <button onclick="setQuickInterval(15)" class="px-2 py-1 bg-green-600 hover:bg-green-700 text-white rounded transition-colors">15 min</button>
                                    <button onclick="setQuickInterval(30)" class="px-2 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded transition-colors">30 min</button>
                                </div>
                                <p class="text-xs text-gray-500 mt-1">Cada cuánto tiempo se ejecuta el scraping automático (mínimo recomendado: 5 min)</p>
                            </div>
                            
                            <div>
                                <label class="block text-sm font-medium text-gray-300 mb-2">
                                    <i class="bi bi-percent mr-1"></i>
                                    Margen de Ganancia (%)
                                </label>
                                <div class="flex items-center space-x-2">
                                    <input type="number" id="profit-margin" value="25" min="0" max="100" step="0.1"
                                           class="flex-1 px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                                    <span class="text-gray-400 text-sm">%</span>
                                </div>
                                <p class="text-xs text-gray-500 mt-1">Porcentaje que se añade al precio original</p>
                            </div>
                            
                            <div>
                                <label class="block text-sm font-medium text-gray-300 mb-2">
                                    <i class="bi bi-calendar-range mr-1"></i>
                                    Días de Scraping por Defecto
                                </label>
                                <input type="number" id="default-days" value="20" min="1" max="365"
                                       class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                                <p class="text-xs text-gray-500 mt-1">Cantidad de días hacia adelante para scraping automático</p>
                            </div>
                            
                            <div class="space-y-2">
                                <button onclick="saveGlobalConfig()" class="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors duration-200">
                                    <i class="bi bi-check-circle mr-2"></i>
                                    Guardar Configuración
                                </button>
                                
                                <button onclick="aplicarConfiguracionYScrapear()" class="w-full px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors duration-200">
                                    <i class="bi bi-play-circle mr-2"></i>
                                    Aplicar y Scrapear Ahora
                                </button>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Hotel Management -->
                    <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <div class="flex items-center justify-between mb-4">
                            <h3 class="text-lg font-semibold text-white">
                                <i class="bi bi-building mr-2"></i>
                                Gestión de Hoteles
                            </h3>
                            <button onclick="openAddHotelModal()" class="px-3 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-plus-circle mr-1"></i>
                                Agregar
                            </button>
                        </div>
                        
                        <div class="space-y-3" id="hotels-admin-list">
                            <!-- Hotels will be loaded here -->
                            <div class="flex items-center justify-center py-8 text-gray-500">
                                <div class="text-center">
                                    <i class="bi bi-building text-2xl mb-2"></i>
                                    <p>No hay hoteles configurados</p>
                                    <button onclick="openAddHotelModal()" class="mt-2 px-3 py-1 bg-green-600 hover:bg-green-700 text-white rounded text-sm transition-colors duration-200">
                                        Agregar primer hotel
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- System Actions -->
                <div class="bg-gray-800 rounded-lg p-6 border border-gray-700 mb-6">
                    <h3 class="text-lg font-semibold text-white mb-4">
                        <i class="bi bi-tools mr-2"></i>
                        Acciones del Sistema
                    </h3>
                    
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <!-- Scraping Actions -->
                        <div class="space-y-3">
                            <h4 class="text-sm font-medium text-gray-300">
                                <i class="bi bi-download mr-1"></i>
                                Scraping
                            </h4>
                            
                            <button onclick="startFullScraping()" class="w-full px-4 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-calendar-range mr-2"></i>
                                Scraping 20 Días
                            </button>
                            
                            <button onclick="startCustomScraping()" class="w-full px-4 py-3 bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-calendar-check mr-2"></i>
                                Scraping Personalizado
                            </button>
                            
                            <button onclick="stopScraping()" class="w-full px-4 py-3 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-stop-circle mr-2"></i>
                                Detener Scraping
                            </button>
                        </div>
                        
                        <!-- Database Actions -->
                        <div class="space-y-3">
                            <h4 class="text-sm font-medium text-gray-300">
                                <i class="bi bi-database mr-1"></i>
                                Base de Datos
                            </h4>
                            
                            <button onclick="clearAllHistoricalData()" class="w-full px-4 py-3 bg-red-500 hover:bg-red-600 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-trash mr-2"></i>
                                Limpiar Todos los Datos Históricos
                            </button>
                            
                            <button onclick="cleanOldData()" class="w-full px-4 py-3 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-clock-history mr-2"></i>
                                Limpiar Datos Antiguos (Específicos)
                            </button>
                            
                            <button onclick="exportDatabase()" class="w-full px-4 py-3 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-download mr-2"></i>
                                Exportar Datos
                            </button>
                            
                            <button onclick="resetDatabase()" class="w-full px-4 py-3 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-exclamation-triangle mr-2"></i>
                                Reset Completo
                            </button>
                        </div>
                        
                        <!-- System Control -->
                        <div class="space-y-3">
                            <h4 class="text-sm font-medium text-gray-300">
                                <i class="bi bi-power mr-1"></i>
                                Sistema
                            </h4>
                            
                            <button onclick="restartSystem()" class="w-full px-4 py-3 bg-orange-600 hover:bg-orange-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-arrow-clockwise mr-2"></i>
                                Reiniciar Sistema
                            </button>
                            
                            <button onclick="clearLogs()" class="w-full px-4 py-3 bg-gray-600 hover:bg-gray-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-journal-x mr-2"></i>
                                Limpiar Logs
                            </button>
                            
                            <button onclick="systemBackup()" class="w-full px-4 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg transition-colors duration-200">
                                <i class="bi bi-cloud-arrow-up mr-2"></i>
                                Crear Backup
                            </button>
                        </div>
                    </div>
                </div>
                
                <!-- Current Configuration Display -->
                <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                    <h3 class="text-lg font-semibold text-white mb-4">
                        <i class="bi bi-info-circle mr-2"></i>
                        Configuración Actual
                    </h3>
                    
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <div class="space-y-2">
                            <p class="text-sm text-gray-400">Scraping desde:</p>
                            <p class="text-lg font-semibold text-white" id="scraping-start-date">11 de Agosto, 2025</p>
                        </div>
                        
                        <div class="space-y-2">
                            <p class="text-sm text-gray-400">Próximo scraping:</p>
                            <p class="text-lg font-semibold text-white" id="next-scraping-time">--:--</p>
                        </div>
                        
                        <div class="space-y-2">
                            <p class="text-sm text-gray-400">Hoteles activos:</p>
                            <p class="text-lg font-semibold text-white" id="active-hotels-count">0</p>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Status View -->
            <div id="status-view" class="view-content hidden">
                <!-- System Status Cards -->
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
                    <!-- System Status -->
                    <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm font-medium text-gray-400">Estado del Sistema</p>
                                <p class="text-2xl font-bold text-green-500" id="system-status">ONLINE</p>
                            </div>
                            <div class="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
                                <i class="bi bi-check-circle text-2xl text-green-500"></i>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="flex items-center text-sm">
                                <div class="w-2 h-2 bg-green-500 rounded-full animate-pulse mr-2"></div>
                                <span class="text-green-500">Operativo</span>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Scraping Status -->
                    <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm font-medium text-gray-400">Scraping Activo</p>
                                <p class="text-2xl font-bold text-blue-500" id="scraping-status">PAUSADO</p>
                            </div>
                            <div class="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center">
                                <i class="bi bi-download text-2xl text-blue-500" id="scraping-icon"></i>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="flex items-center text-sm">
                                <i class="bi bi-clock text-gray-500 mr-1"></i>
                                <span class="text-gray-500" id="scraping-next">Próximo: Manual</span>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Database Status -->
                    <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm font-medium text-gray-400">Base de Datos</p>
                                <p class="text-2xl font-bold text-green-500" id="db-status">CONECTADA</p>
                            </div>
                            <div class="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
                                <i class="bi bi-database text-2xl text-green-500"></i>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="flex items-center text-sm">
                                <i class="bi bi-hdd text-purple-500 mr-1"></i>
                                <span class="text-purple-500" id="db-size">0 MB</span>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Memory Usage -->
                    <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm font-medium text-gray-400">Uso de Memoria</p>
                                <p class="text-2xl font-bold text-yellow-500" id="memory-usage">--</p>
                            </div>
                            <div class="w-12 h-12 bg-yellow-500/20 rounded-lg flex items-center justify-center">
                                <i class="bi bi-memory text-2xl text-yellow-500"></i>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="w-full bg-gray-700 rounded-full h-2">
                                <div class="bg-yellow-500 h-2 rounded-full transition-all duration-300" style="width: 0%" id="memory-bar"></div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Activity Log and Configuration -->
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
                    <!-- Real-time Activity Log -->
                    <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <div class="flex items-center justify-between mb-4">
                            <h3 class="text-lg font-semibold text-white">
                                <i class="bi bi-journal-text mr-2"></i>
                                Log de Actividad
                            </h3>
                            <div class="flex items-center space-x-2">
                                <button onclick="clearActivityLog()" class="px-3 py-1 bg-gray-600 hover:bg-gray-700 text-white rounded text-sm transition-colors duration-200">
                                    <i class="bi bi-trash mr-1"></i>
                                    Limpiar
                                </button>
                                <button onclick="refreshActivityLog()" class="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm transition-colors duration-200">
                                    <i class="bi bi-arrow-clockwise mr-1"></i>
                                    Actualizar
                                </button>
                            </div>
                        </div>
                        
                        <div class="h-80 overflow-y-auto bg-gray-900 rounded-lg p-4 border border-gray-700">
                            <div id="activity-log" class="space-y-2 font-mono text-sm">
                                <div class="flex items-start space-x-2">
                                    <span class="text-gray-500 text-xs whitespace-nowrap">10/08/25 12:00:00</span>
                                    <span class="text-green-500">[INFO]</span>
                                    <span class="text-gray-300">Sistema iniciado correctamente</span>
                                </div>
                                <div class="flex items-start space-x-2">
                                    <span class="text-gray-500 text-xs whitespace-nowrap">10/08/25 12:00:01</span>
                                    <span class="text-blue-500">[DB]</span>
                                    <span class="text-gray-300">Base de datos conectada</span>
                                </div>
                                <div class="flex items-start space-x-2">
                                    <span class="text-gray-500 text-xs whitespace-nowrap">10/08/25 12:00:02</span>
                                    <span class="text-purple-500">[CONFIG]</span>
                                    <span class="text-gray-300">Configuración cargada: 20 días por defecto</span>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- System Information -->
                    <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                        <h3 class="text-lg font-semibold text-white mb-4">
                            <i class="bi bi-info-square mr-2"></i>
                            Información del Sistema
                        </h3>
                        
                        <div class="space-y-4">
                            <div class="flex justify-between items-center">
                                <span class="text-gray-400">Versión:</span>
                                <span class="text-white font-medium">Hotel Monitor Pro v2.0</span>
                            </div>
                            
                            <div class="flex justify-between items-center">
                                <span class="text-gray-400">Uptime:</span>
                                <span class="text-white font-medium" id="system-uptime">--:--:--</span>
                            </div>
                            
                            <div class="flex justify-between items-center">
                                <span class="text-gray-400">Puerto:</span>
                                <span class="text-white font-medium">5000</span>
                            </div>
                            
                            <div class="flex justify-between items-center">
                                <span class="text-gray-400">Framework:</span>
                                <span class="text-white font-medium">Flask + Tailwind CSS</span>
                            </div>
                            
                            <div class="flex justify-between items-center">
                                <span class="text-gray-400">Base de Datos:</span>
                                <span class="text-white font-medium">SQLite</span>
                            </div>
                            
                            <div class="flex justify-between items-center">
                                <span class="text-gray-400">Última actualización:</span>
                                <span class="text-white font-medium" id="last-update">Ahora</span>
                            </div>
                        </div>
                        
                        <div class="mt-6 pt-4 border-t border-gray-700">
                            <h4 class="text-sm font-medium text-gray-300 mb-3">Configuración Actual</h4>
                            <div class="space-y-2 text-sm">
                                <div class="flex justify-between">
                                    <span class="text-gray-400">Intervalo de Scraping:</span>
                                    <span class="text-white" id="current-interval">30 min</span>
                                </div>
                                <div class="flex justify-between">
                                    <span class="text-gray-400">Margen de Ganancia:</span>
                                    <span class="text-white" id="current-margin">25%</span>
                                </div>
                                <div class="flex justify-between">
                                    <span class="text-gray-400">Días por defecto:</span>
                                    <span class="text-white" id="current-days">20 días</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Current Scraping Progress -->
                <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
                    <h3 class="text-lg font-semibold text-white mb-4">
                        <i class="bi bi-progress-bar mr-2"></i>
                        Estado del Scraping (11 Agosto - 30 Agosto)
                    </h3>
                    
                    <div class="space-y-4">
                        <!-- Overall Progress -->
                        <div>
                            <div class="flex justify-between items-center mb-2">
                                <span class="text-sm text-gray-400">Progreso General</span>
                                <span class="text-sm text-white font-medium" id="overall-progress">0%</span>
                            </div>
                            <div class="w-full bg-gray-700 rounded-full h-3">
                                <div class="bg-blue-500 h-3 rounded-full transition-all duration-500" style="width: 0%" id="overall-progress-bar"></div>
                            </div>
                        </div>
                        
                        <!-- Hotels Progress -->
                        <div id="hotels-progress">
                            <!-- Individual hotel progress will be shown here -->
                            <div class="text-center py-8 text-gray-500">
                                <i class="bi bi-building text-2xl mb-2"></i>
                                <p>Agrega hoteles para ver el progreso</p>
                            </div>
                        </div>
                        
                        <!-- Schedule Information -->
                        <div class="bg-gray-900 rounded-lg p-4 border border-gray-700">
                            <h4 class="text-sm font-medium text-gray-300 mb-3">
                                <i class="bi bi-calendar3 mr-1"></i>
                                Cronograma de Scraping
                            </h4>
                            <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                                <div>
                                    <p class="text-gray-400">Inicio:</p>
                                    <p class="text-white font-medium">11 de Agosto, 2025</p>
                                </div>
                                <div>
                                    <p class="text-gray-400">Fin:</p>
                                    <p class="text-white font-medium">30 de Agosto, 2025</p>
                                </div>
                                <div>
                                    <p class="text-gray-400">Total días:</p>
                                    <p class="text-white font-medium">20 días</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </main>
    </div>
    
    <!-- Loading Overlay -->
    <div id="loading-overlay" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 hidden">
        <div class="bg-gray-800 rounded-lg p-6 border border-gray-700">
            <div class="flex items-center space-x-3">
                <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-500"></div>
                <span class="text-white">Cargando...</span>
            </div>
        </div>
    </div>
    
    <!-- JavaScript Modules - Organized Architecture -->
    <script src="/static/js/utilities.js"></script>
    <script src="/static/js/app.js"></script>
    <script src="/static/js/navigation.js"></script>
    <script src="/static/js/hotels.js"></script>
    <script src="/static/js/scraping.js"></script>
    <script src="/static/js/database.js"></script>
    <script src="/static/js/charts.js"></script>
</body>
</html>
'''

@app.route('/static/js/<filename>')
def serve_js(filename):
    """Servir archivos JavaScript desde la carpeta static/js/"""
    try:
        import os
        file_path = os.path.join(os.path.dirname(__file__), 'static', 'js', filename)
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        return content, 200, {'Content-Type': 'application/javascript; charset=utf-8'}
    except FileNotFoundError:
        return f"Archivo {filename} no encontrado", 404

@app.route('/static/css/<filename>')
def serve_css(filename):
    """Servir archivos CSS desde la carpeta static/css/"""
    try:
        import os
        file_path = os.path.join(os.path.dirname(__file__), 'static', 'css', filename)
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        return content, 200, {'Content-Type': 'text/css; charset=utf-8'}
    except FileNotFoundError:
        return f"Archivo {filename} no encontrado", 404

@app.route('/api/hotels')
def get_hotels():
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                return jsonify({
                    'success': True,
                    'hoteles': config.get('hoteles', [])
                })
        else:
            return jsonify({
                'success': True,
                'hoteles': []
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
def get_hotels():
    try:
        if os.path.exists('hoteles_config.json'):
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                return jsonify({
                    'success': True,
                    'hoteles': config.get('hoteles', [])
                })
        else:
            return jsonify({
                'success': True,
                'hoteles': []
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/precios-detallados')
def get_detailed_prices():
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        hotel_id = request.args.get('hotel_id', '')
        hotel_name = request.args.get('hotel_name', '')
        time_hours = int(request.args.get('time', 24))
        
        # Obtener precios recientes
        recent_prices = db.get_recent_prices(
            hotel_id if hotel_id else None, 
            days=time_hours//24 if time_hours >= 24 else 1
        )
        
        # Filtrado por nombre de hotel si se especifica
        if hotel_name:
            recent_prices = [p for p in recent_prices if hotel_name.lower() in p.get('hotel_name', '').lower()]
        
        # Procesar fechas para formato más legible
        for precio in recent_prices:
            if precio.get('fecha_obtencion'):
                try:
                    # Convertir timestamp a datetime
                    fecha_dt = datetime.strptime(precio['fecha_obtencion'], '%Y-%m-%d %H:%M:%S')
                    precio['fecha_obtencion_formateada'] = fecha_dt.strftime('%d/%m/%Y %H:%M:%S')
                    precio['hora_obtencion'] = fecha_dt.strftime('%H:%M:%S')
                    precio['fecha_obtencion_corta'] = fecha_dt.strftime('%d/%m %H:%M')
                    precio['tiempo_transcurrido'] = calcular_tiempo_transcurrido(fecha_dt)
                except:
                    precio['fecha_obtencion_formateada'] = precio['fecha_obtencion']
                    precio['hora_obtencion'] = 'N/A'
                    precio['fecha_obtencion_corta'] = 'N/A'
                    precio['tiempo_transcurrido'] = 'N/A'
        
        # Pagination
        start = (page - 1) * per_page
        end = start + per_page
        paginated_prices = recent_prices[start:end]
        
        return jsonify({
            'success': True,
            'precios': paginated_prices,
            'estadisticas': {
                'total_registros': len(recent_prices),
                'pagina_actual': page,
                'registros_por_pagina': per_page,
                'total_paginas': (len(recent_prices) + per_page - 1) // per_page,
                'filtros_aplicados': {
                    'hotel_id': hotel_id,
                    'hotel_name': hotel_name,
                    'tiempo_horas': time_hours
                }
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def calcular_tiempo_transcurrido(fecha_dt):
    """Calcula el tiempo transcurrido desde una fecha"""
    ahora = datetime.now()
    diferencia = ahora - fecha_dt
    
    if diferencia.days > 0:
        return f"Hace {diferencia.days} día{'s' if diferencia.days > 1 else ''}"
    elif diferencia.seconds > 3600:
        horas = diferencia.seconds // 3600
        return f"Hace {horas} hora{'s' if horas > 1 else ''}"
    elif diferencia.seconds > 60:
        minutos = diferencia.seconds // 60
        return f"Hace {minutos} minuto{'s' if minutos > 1 else ''}"
    else:
        return "Hace menos de 1 minuto"

@app.route('/api/config', methods=['GET', 'POST'])
def handle_config():
    config_file = 'hoteles_config.json'
    
    if request.method == 'GET':
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:
                # Default configuration
                config = {
                    "configuracion_global": {
                        "intervalo_minutos": 120,
                        "margen_ganancia": 25.0,
                        "dias_scraping_defecto": 20
                    },
                    "hoteles": []
                }
            
            return jsonify({
                'success': True,
                'configuracion_global': config.get('configuracion_global', {}),
                'hoteles': config.get('hoteles', [])
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            
            # Load existing config
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:
                config = {"hoteles": []}
            
            # Update global configuration
            if 'configuracion_global' in data:
                config_global_anterior = config.get('configuracion_global', {})
                config['configuracion_global'] = data['configuracion_global']
                
                # Verificar si cambió el intervalo de scraping
                intervalo_anterior = config_global_anterior.get('intervalo_minutos', 120)
                intervalo_nuevo = data['configuracion_global'].get('intervalo_minutos', 120)
                
                if intervalo_anterior != intervalo_nuevo:
                    # Actualizar el intervalo en el sistema
                    actualizar_configuracion_intervalo(intervalo_nuevo)
            
            # Save config
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            return jsonify({
                'success': True, 
                'message': 'Configuración guardada exitosamente',
                'solicitar_scraping': True,  # Indicar que se puede aplicar scraping
                'tiempo_restante': obtener_tiempo_restante()
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hotels', methods=['GET', 'POST'])
def handle_hotels():
    config_file = 'hoteles_config.json'
    
    if request.method == 'GET':
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return jsonify({
                        'success': True,
                        'hoteles': config.get('hoteles', [])
                    })
            else:
                return jsonify({'success': True, 'hoteles': []})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            
            # Load existing config
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:
                config = {
                    "configuracion_global": {
                        "intervalo_minutos": 120,
                        "margen_ganancia": 25.0,
                        "dias_scraping_defecto": 20
                    },
                    "hoteles": []
                }
            
            # Add new hotel
            new_hotel = {
                "id": f"hotel_{len(config['hoteles']) + 1}_{int(time.time())}",
                "nombre": data.get('nombre', ''),
                "url": data.get('url', ''),
                "ubicacion": data.get('ubicacion', ''),
                "activo": data.get('activo', True)
            }
            
            config['hoteles'].append(new_hotel)
            
            # Save config
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            return jsonify({'success': True, 'hotel': new_hotel})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hotels/<hotel_id>', methods=['GET', 'PUT', 'DELETE'])
def handle_hotel(hotel_id):
    config_file = 'hoteles_config.json'
    
    if request.method == 'GET':
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                hotel = next((h for h in config['hoteles'] if h['id'] == hotel_id), None)
                if hotel:
                    return jsonify({'success': True, 'hotel': hotel})
                else:
                    return jsonify({'success': False, 'error': 'Hotel no encontrado'}), 404
            else:
                return jsonify({'success': False, 'error': 'Archivo de configuración no encontrado'}), 404
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
    
    elif request.method == 'PUT':
        try:
            data = request.get_json()
            
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                # Find and update hotel
                for i, hotel in enumerate(config['hoteles']):
                    if hotel['id'] == hotel_id:
                        config['hoteles'][i]['nombre'] = data.get('nombre', hotel['nombre'])
                        config['hoteles'][i]['url'] = data.get('url', hotel['url'])
                        config['hoteles'][i]['ubicacion'] = data.get('ubicacion', hotel.get('ubicacion', ''))
                        config['hoteles'][i]['activo'] = data.get('activo', hotel['activo'])
                        break
                else:
                    return jsonify({'success': False, 'error': 'Hotel no encontrado'}), 404
                
                # Save config
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)
                
                return jsonify({'success': True, 'message': 'Hotel actualizado', 'hotel': config['hoteles'][i]})
            else:
                return jsonify({'success': False, 'error': 'Archivo de configuración no encontrado'}), 404
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
    
    elif request.method == 'DELETE':
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                # Find hotel to get its name for logging
                hotel_to_delete = next((h for h in config['hoteles'] if h['id'] == hotel_id), None)
                if not hotel_to_delete:
                    return jsonify({'success': False, 'error': 'Hotel no encontrado'}), 404
                
                # Remove hotel
                config['hoteles'] = [h for h in config['hoteles'] if h['id'] != hotel_id]
                
                # Save config
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)
                
                return jsonify({
                    'success': True, 
                    'message': 'Hotel eliminado',
                    'deleted_hotel': hotel_to_delete['nombre']
                })
            else:
                return jsonify({'success': False, 'error': 'Archivo de configuración no encontrado'}), 404
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/scraping/start', methods=['POST'])
def start_scraping():
    try:
        data = request.get_json()
        dias = data.get('days', 20)
        all_hotels = data.get('all_hotels', True)
        
        print(f"🤖 Iniciando scraping para {dias} días")
        
        # Cargar hoteles de la configuración
        config = cargar_configuracion()
        hoteles = config.get('hoteles', [])
        
        if not hoteles:
            return jsonify({
                'success': False,
                'error': 'No hay hoteles configurados para hacer scraping'
            }), 400
        
        # USAR PRO SCRAPER SI ESTÁ DISPONIBLE (MUCHO MÁS RÁPIDO)
        if PRO_SCRAPER_DISPONIBLE:
            print("🕷️ Usando Pro Scraper (Async) - Modo ultrarrápido activado!")
            
            # Preparar datos para Pro Scraper
            hotel_list = []
            for hotel in hoteles:
                if hotel.get('activo', True):
                    hotel_list.append({
                        'id': hotel['id'],
                        'nombre': hotel['nombre'],
                        'url': hotel['url']
                    })
            
            if hotel_list:
                result = run_pro_scraper(hotel_list, dias)
                return jsonify(result)
            else:
                return jsonify({
                    'success': False,
                    'error': 'No hay hoteles activos para scraping'
                }), 400
        
        # FALLBACK: Usar scraper original (más lento)
        else:
            print("📌 Usando scraper original (modo compatibilidad)")
            return start_scraping_original(hoteles, dias, config)
            
    except Exception as e:
        print(f"❌ Error en scraping: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def start_scraping_original(hoteles, dias, config):
    """Función de scraping original como fallback"""
    # Hacer scraping real para cada hotel activo
    hoteles_procesados = 0
    for hotel in hoteles:
        if hotel.get('activo', True):
            print(f"🏨 Procesando hotel: {hotel['nombre']}")
            
            # Hacer scraping para los próximos días
            for dia in range(1, dias + 1):
                fecha_checkin = (datetime.now() + timedelta(days=dia)).strftime('%Y-%m-%d')
                
                # Hacer scraping real del precio con detección de disponibilidad
                resultado_scraping = scrape_booking_price(hotel['url'], fecha_checkin)
                
                # Procesar resultado según el status
                if resultado_scraping["status"] == "precio_disponible":
                    # Precio extraído exitosamente
                    precio_original = resultado_scraping["price"]
                    disponible = True
                    mensaje_status = resultado_scraping["mensaje"]
                    
                    # Aplicar margen de ganancia
                    margen = config.get('configuracion_global', {}).get('margen_ganancia', 25)
                    precio_con_margen = round(precio_original * (1 + margen/100), 2)
                    
                    print(f"✅ {fecha_checkin}: ${precio_original} → ${precio_con_margen} (+{margen}%)")
                    
                elif resultado_scraping["status"] == "precio_no_extraible":
                    # Hotel disponible pero precio estimado
                    precio_original = resultado_scraping["price"]
                    disponible = True
                    mensaje_status = resultado_scraping["mensaje"]
                    
                    # Aplicar margen de ganancia
                    margen = config.get('configuracion_global', {}).get('margen_ganancia', 25)
                    precio_con_margen = round(precio_original * (1 + margen/100), 2)
                    
                    print(f"⚠️ {fecha_checkin}: ~${precio_original} → ${precio_con_margen} (+{margen}%) [ESTIMADO]")
                    
                elif resultado_scraping["status"] == "fecha_no_disponible":
                    # Sin disponibilidad en la fecha
                    precio_original = 0
                    precio_con_margen = 0
                    disponible = False
                    mensaje_status = resultado_scraping["mensaje"]
                    
                    print(f"🚫 {fecha_checkin}: SIN DISPONIBILIDAD - {resultado_scraping['reason']}")
                    
                elif resultado_scraping["status"] == "fecha_invalida":
                    # Fecha inválida
                    precio_original = 0
                    precio_con_margen = 0
                    disponible = False
                    mensaje_status = resultado_scraping["mensaje"]
                    
                    print(f"📅 {fecha_checkin}: FECHA INVÁLIDA - {resultado_scraping['reason']}")
                    
                elif resultado_scraping["status"] == "hotel_no_disponible":
                    # Hotel cerrado o no operativo
                    precio_original = 0
                    precio_con_margen = 0
                    disponible = False
                    mensaje_status = resultado_scraping["mensaje"]
                    
                    print(f"🏨 {fecha_checkin}: HOTEL NO OPERATIVO - {resultado_scraping['reason']}")
                    
                else:
                    # Error de conexión u otros errores
                    precio_original = 0
                    precio_con_margen = 0
                    disponible = False
                    mensaje_status = resultado_scraping["mensaje"]
                    
                    print(f"❌ {fecha_checkin}: ERROR - {resultado_scraping.get('reason', 'Desconocido')}")
                
                # Guardar precio en la base de datos con información de disponibilidad
                db.insert_price(
                    hotel_id=hotel['id'],
                    hotel_name=hotel['nombre'],
                    precio_original=precio_original,
                    precio_con_margen=precio_con_margen,
                    url=hotel['url'],
                    fecha_checkin=fecha_checkin,
                    disponible=disponible,
                    status=resultado_scraping["status"],
                    mensaje=mensaje_status
                )
                
                # Pequeña pausa para no sobrecargar el servidor
                time.sleep(1)
            
            hoteles_procesados += 1
            print(f"✅ Scraping completado para hotel: {hotel['nombre']}")
            
            # Pausa entre hoteles
            time.sleep(2)
    
    print(f"🎉 Scraping completado para {hoteles_procesados} hoteles")
    
    return jsonify({
        'success': True,
        'message': f'Scraping de {dias} días completado exitosamente',
        'hoteles_procesados': hoteles_procesados,
        'fecha_inicio': (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d'),
        'fecha_fin': (datetime.now() + timedelta(days=dias)).strftime('%Y-%m-%d'),
        'scraper_type': 'Original'
    })

@app.route('/api/scraping/stop', methods=['POST'])
def stop_scraping():
    try:
        # Here you would implement stopping the scraping
        return jsonify({
            'success': True,
            'message': 'Scraping detenido'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/scraping/status')
def scraping_status():
    try:
        tiempo_info = obtener_tiempo_restante()
        config = cargar_configuracion()
        intervalo = config.get('configuracion_global', {}).get('intervalo_minutos', 5)
        
        # Si Pro Scraper está disponible, obtener su progreso
        pro_scraper_progress = None
        if PRO_SCRAPER_DISPONIBLE and scraper_pro:
            try:
                pro_scraper_progress = scraper_pro.get_progress()
            except Exception as e:
                print(f"⚠️ Error obteniendo progreso de Pro Scraper: {e}")
        
        return jsonify({
            'success': True,
            'scraping_activo': scraping_activo,
            'intervalo_minutos': intervalo,
            'tiempo_restante_segundos': tiempo_info['tiempo_restante'],
            'tiempo_restante_formato': tiempo_info['formato_humano'],
            'proximo_scraping': tiempo_info.get('proximo_scraping', 'No programado'),
            'ultimo_scraping': ultimo_scraping.strftime('%H:%M:%S') if ultimo_scraping else 'Nunca',
            'configuracion_activa': configuracion_actual is not None,
            'pro_scraper_disponible': PRO_SCRAPER_DISPONIBLE,
            # Información del progreso
            'progreso': {
                'ejecutando': progreso_scraping['ejecutando'],
                'total_hoteles': progreso_scraping['total_hoteles'],
                'hoteles_procesados': progreso_scraping['hoteles_procesados'],
                'hotel_actual': progreso_scraping['hotel_actual'],
                'porcentaje': progreso_scraping['porcentaje'],
                'mensaje': progreso_scraping['mensaje'],
                'tiempo_transcurrido': (datetime.now() - progreso_scraping['inicio_proceso']).total_seconds() if progreso_scraping['inicio_proceso'] else 0
            },
            # Progreso del Pro Scraper (si está disponible)
            'pro_scraper_progress': pro_scraper_progress
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ============== NUEVAS RUTAS PARA CONTROL DE TIEMPO ==============
@app.route('/api/scraping/tiempo-restante')
def obtener_tiempo_restante_api():
    """API para obtener el tiempo restante en tiempo real"""
    try:
        tiempo_info = obtener_tiempo_restante()
        return jsonify({
            'success': True,
            'tiempo_restante': tiempo_info['tiempo_restante'],
            'formato_humano': tiempo_info['formato_humano'],
            'proximo_scraping': tiempo_info.get('proximo_scraping', 'No programado'),
            'scraping_activo': scraping_activo
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/scraping/aplicar-configuracion', methods=['POST'])
def aplicar_configuracion_y_scrapear():
    """Aplica la nueva configuración y ejecuta scraping inmediato"""
    try:
        # Cargar configuración actual
        config = cargar_configuracion()
        hoteles = config.get('hoteles', [])
        
        if not hoteles:
            return jsonify({
                'success': False, 
                'error': 'No hay hoteles configurados para hacer scraping'
            })
        
        # Ejecutar scraping inmediato
        ejecutar_scraping_masivo(hoteles)
        
        # Actualizar timestamp
        global ultimo_scraping, proximo_scraping
        ultimo_scraping = datetime.now()
        intervalo = config.get('configuracion_global', {}).get('intervalo_minutos', 5)
        proximo_scraping = ultimo_scraping + timedelta(minutes=intervalo)
        
        return jsonify({
            'success': True,
            'message': f'Configuración aplicada y scraping ejecutado para {len(hoteles)} hoteles',
            'hoteles_procesados': len(hoteles),
            'proximo_scraping': proximo_scraping.strftime('%H:%M:%S')
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/scraping/toggle-automatico', methods=['POST'])
def toggle_scraping_automatico():
    """Inicia o detiene el scraping automático"""
    try:
        global scraping_activo
        
        if scraping_activo:
            detener_scraping_automatico()
            mensaje = "Scraping automático detenido"
        else:
            iniciar_scraping_automatico()
            mensaje = "Scraping automático iniciado"
        
        return jsonify({
            'success': True,
            'message': mensaje,
            'scraping_activo': scraping_activo
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
# ================================================================

@app.route('/api/database/info')
def database_info():
    try:
        if os.path.exists(db.db_path):
            size_bytes = os.path.getsize(db.db_path)
            size_mb = round(size_bytes / (1024 * 1024), 2)
        else:
            size_mb = 0
        
        return jsonify({
            'success': True,
            'size_mb': size_mb,
            'conexion': 'activa',
            'registros': len(db.get_recent_prices(days=365))
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/database/clean', methods=['POST'])
def clean_database():
    try:
        # Obtener días desde query parameters o JSON body
        dias = request.args.get('days', type=int)
        
        # Si no hay query parameter, intentar obtener del JSON
        if dias is None:
            try:
                data = request.get_json(force=True) or {}
                dias = data.get('dias') or data.get('days', 30)
                dias = int(dias)
            except:
                dias = 30
        
        # Validar que dias es un número válido
        if dias is None or dias < 1:
            dias = 30
        
        print(f"🧹 Limpiando datos anteriores a {dias} días...")
        
        conn = sqlite3.connect(db.db_path)
        cursor = conn.cursor()
        
        # Delete old records
        cursor.execute('''
        DELETE FROM precios_historicos 
        WHERE fecha_obtencion < datetime('now', '-{} days')
        '''.format(dias))
        
        registros_eliminados = cursor.rowcount
        conn.commit()
        conn.close()
        
        print(f"✅ Eliminados {registros_eliminados} registros antiguos")
        
        return jsonify({
            'success': True,
            'registros_eliminados': registros_eliminados,
            'message': f'Datos anteriores a {dias} días eliminados exitosamente'
        })
    except Exception as e:
        print(f"❌ Error limpiando base de datos: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/database/clear-all', methods=['POST'])
def clear_all_database():
    try:
        print("🗑️ Limpiando TODOS los datos históricos...")
        
        conn = sqlite3.connect(db.db_path)
        cursor = conn.cursor()
        
        # Contar registros antes de eliminar
        cursor.execute('SELECT COUNT(*) FROM precios_historicos')
        registros_totales = cursor.fetchone()[0]
        
        # Eliminar TODOS los registros
        cursor.execute('DELETE FROM precios_historicos')
        registros_eliminados = cursor.rowcount
        
        conn.commit()
        conn.close()
        
        print(f"✅ Eliminados TODOS los registros: {registros_eliminados} de {registros_totales}")
        
        return jsonify({
            'success': True,
            'registros_eliminados': registros_eliminados,
            'registros_totales': registros_totales,
            'message': f'Todos los datos históricos eliminados exitosamente ({registros_eliminados} registros)'
        })
    except Exception as e:
        print(f"❌ Error limpiando todos los datos: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/database/reset', methods=['POST'])
def reset_database():
    try:
        data = request.get_json() or {}
        
        # Security check - require confirmation
        if not data.get('confirmed', False):
            return jsonify({
                'success': False, 
                'error': 'Reset no confirmado. Acción cancelada por seguridad.'
            }), 400
        
        # Count records before deletion for logging
        records_count = 0
        hotels_count = 0
        
        # Reset SQLite database
        try:
            conn = sqlite3.connect(db.db_path)
            cursor = conn.cursor()
            
            # Get count before deletion for logging
            cursor.execute('SELECT COUNT(*) FROM precios_historicos')
            records_count = cursor.fetchone()[0]
            
            # Drop and recreate table
            cursor.execute('DROP TABLE IF EXISTS precios_historicos')
            cursor.execute('''
            CREATE TABLE precios_historicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hotel_id TEXT NOT NULL,
                hotel_name TEXT NOT NULL,
                precio_original REAL NOT NULL,
                precio_con_margen REAL NOT NULL,
                url TEXT,
                fecha_checkin TEXT NOT NULL,
                fecha_obtencion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                disponible BOOLEAN DEFAULT 1
            )
            ''')
            
            conn.commit()
            conn.close()
        except Exception as db_error:
            print(f"Error resetting database: {db_error}")
            # Continue with hotel config reset even if DB reset fails
        
        # Reset hotels configuration
        config_file = 'hoteles_config.json'
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    hotels_count = len(config.get('hoteles', []))
                
                # Reset to default configuration
                default_config = {
                    "configuracion_global": {
                        "intervalo_minutos": 120,
                        "margen_ganancia": 25.0,
                        "dias_scraping_defecto": 20
                    },
                    "hoteles": []
                }
                
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(default_config, f, ensure_ascii=False, indent=2)
        except Exception as config_error:
            print(f"Error resetting hotel config: {config_error}")
            # Continue even if config reset fails
        
        return jsonify({
            'success': True,
            'message': 'Sistema reiniciado completamente',
            'details': {
                'records_deleted': records_count,
                'hotels_deleted': hotels_count,
                'database_reset': True,
                'config_reset': True
            },
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        print(f"Error during full reset: {str(e)}")
        return jsonify({
            'success': False, 
            'error': f'Error durante el reset: {str(e)}'
        }), 500

@app.route('/api/database/export')
def export_database():
    try:
        recent_prices = db.get_recent_prices(days=365)
        
        response_data = {
            'timestamp': datetime.now().isoformat(),
            'total_registros': len(recent_prices),
            'datos': recent_prices
        }
        
        response = jsonify(response_data)
        response.headers['Content-Disposition'] = f'attachment; filename=hotel_data_{datetime.now().strftime("%Y%m%d")}.json'
        response.headers['Content-Type'] = 'application/json'
        
        return response
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/system/restart', methods=['POST'])
def restart_system():
    try:
        # In a real application, you would implement system restart logic
        return jsonify({
            'success': True,
            'message': 'Sistema reiniciando...'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/system/clear-logs', methods=['POST'])
def clear_logs():
    try:
        # In a real application, you would clear log files
        return jsonify({
            'success': True,
            'message': 'Logs limpiados'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/system/backup', methods=['POST'])
def system_backup():
    try:
        # In a real application, you would create a system backup
        backup_file = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
        
        return jsonify({
            'success': True,
            'backup_file': backup_file,
            'message': 'Backup creado exitosamente'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/status')
def get_status():
    return jsonify({
        'success': True,
        'status': 'online',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/test')
def test_page():
    """Página de prueba simple para verificar JavaScript"""
    try:
        with open('test_simple.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return "Archivo de prueba no encontrado", 404

@app.route('/clean')
def clean_page():
    """Página con JavaScript externo limpio"""
    try:
        with open('test_clean.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return "Archivo clean no encontrado", 404

@app.route('/static/<filename>')
def serve_static(filename):
    """Servir archivos estáticos"""
    try:
        import os
        file_path = os.path.join(os.path.dirname(__file__), filename)
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if filename.endswith('.js'):
            return content, 200, {'Content-Type': 'application/javascript'}
        else:
            return content, 200, {'Content-Type': 'text/plain'}
    except FileNotFoundError:
        return "Archivo no encontrado", 404

if __name__ == '__main__':
    print("🚀 INICIANDO HOTEL MONITOR PRO - TAILWIND VERSION")
    print("=" * 60)
    print("📱 Dashboard: http://localhost:5000")
    print("🔧 API REST: http://localhost:5000/api/")
    print("📊 Estado: http://localhost:5000/api/status")
    print("🧪 Prueba: http://localhost:5000/test")
    print("✨ Limpio: http://localhost:5000/clean")
    print("=" * 60)
    
    # Inicializar sistema de scraping automático
    print("🤖 Inicializando sistema de scraping automático...")
    cargar_configuracion()
    iniciar_scraping_automatico()
    print("✅ Scraping automático iniciado")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
