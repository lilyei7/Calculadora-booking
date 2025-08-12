#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TEST COMPLETO - SCRAPING MANUAL
===============================
Vamos a hacer un scraping manual para demostrar que funciona
"""

import sys
import json
import sqlite3
from datetime import datetime, timedelta

# Importar nuestro scraper
sys.path.append('.')
from scraper_integrado import extraer_precio_booking_real

def cargar_hoteles():
    """Cargar hoteles desde la configuración"""
    try:
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config.get('hoteles', [])
    except Exception as e:
        print(f"❌ Error cargando hoteles: {e}")
        return []

def guardar_precio(hotel, precio_data, margen=25):
    """Guardar precio en la base de datos"""
    try:
        conn = sqlite3.connect('hoteles_precios.db')
        cursor = conn.cursor()
        
        # Verificar si la tabla existe
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS precios_historicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hotel_id TEXT NOT NULL,
                hotel_name TEXT NOT NULL,
                precio_original REAL,
                precio_con_margen REAL,
                url TEXT,
                fecha_checkin TEXT NOT NULL,
                fecha_obtencion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                disponible INTEGER DEFAULT 1,
                status TEXT DEFAULT 'precio_disponible',
                mensaje TEXT DEFAULT ''
            )
        """)
        
        # Calcular precio con margen
        precio_original = precio_data.get('price', 0)
        precio_con_margen = round(precio_original * (1 + margen/100), 2) if precio_original else 0
        
        # Insertar registro
        cursor.execute("""
            INSERT INTO precios_historicos 
            (hotel_id, hotel_name, precio_original, precio_con_margen, url, 
             fecha_checkin, disponible, status, mensaje)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            hotel['id'], hotel['nombre'], precio_original, precio_con_margen,
            hotel['url'], precio_data['fecha'], 
            1 if precio_data.get('status') == 'precio_disponible' else 0,
            precio_data.get('status', 'error'),
            precio_data.get('mensaje', '')
        ))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Precio guardado: ${precio_original} → ${precio_con_margen}")
        return True
        
    except Exception as e:
        print(f"❌ Error guardando precio: {e}")
        return False

def scraping_manual():
    """Hacer scraping manual de todos los hoteles"""
    print("🚀 INICIANDO SCRAPING MANUAL")
    print("=" * 60)
    
    # Cargar hoteles
    hoteles = cargar_hoteles()
    print(f"🏨 Hoteles encontrados: {len(hoteles)}")
    
    if not hoteles:
        print("❌ No hay hoteles configurados")
        return
    
    # Hacer scraping para los próximos 3 días
    dias_scraping = 3
    resultados = []
    
    for hotel in hoteles:
        if not hotel.get('activo', True):
            print(f"⏭️ Saltando hotel inactivo: {hotel['nombre']}")
            continue
            
        print(f"\n🏨 Procesando: {hotel['nombre']}")
        print(f"🔗 URL: {hotel['url'][:80]}...")
        
        for dia in range(1, dias_scraping + 1):
            fecha_checkin = (datetime.now() + timedelta(days=dia)).strftime('%Y-%m-%d')
            
            print(f"\n📅 Scraping para {fecha_checkin}...")
            
            # Extraer precio real
            resultado = extraer_precio_booking_real(hotel['url'], fecha_checkin)
            
            # Mostrar resultado
            if resultado['status'] == 'precio_disponible':
                print(f"✅ ÉXITO: ${resultado['price']} (REAL)")
                guardado = guardar_precio(hotel, resultado)
                if guardado:
                    resultados.append({'hotel': hotel['nombre'], 'fecha': fecha_checkin, 'precio': resultado['price'], 'status': 'success'})
                else:
                    print("❌ Error al guardar")
            else:
                print(f"❌ FALLO: {resultado['status']} - {resultado.get('reason', 'Sin razón')}")
                guardado = guardar_precio(hotel, resultado)
                resultados.append({'hotel': hotel['nombre'], 'fecha': fecha_checkin, 'precio': None, 'status': 'failed'})
    
    # Resumen final
    print("\n" + "=" * 60)
    print("📊 RESUMEN FINAL")
    print("=" * 60)
    
    exitosos = [r for r in resultados if r['status'] == 'success']
    fallidos = [r for r in resultados if r['status'] == 'failed']
    
    print(f"✅ Exitosos: {len(exitosos)}")
    print(f"❌ Fallidos: {len(fallidos)}")
    print(f"📊 Total procesados: {len(resultados)}")
    
    if exitosos:
        print("\n💰 PRECIOS EXTRAÍDOS:")
        for r in exitosos:
            print(f"  - {r['hotel']} ({r['fecha']}): ${r['precio']}")
    
    # Verificar base de datos
    conn = sqlite3.connect('hoteles_precios.db')
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM precios_historicos')
    total_db = cursor.fetchone()[0]
    conn.close()
    
    print(f"\n📈 Registros en base de datos: {total_db}")
    
    return resultados

if __name__ == "__main__":
    resultados = scraping_manual()
