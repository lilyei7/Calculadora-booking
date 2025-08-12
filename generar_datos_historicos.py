#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para generar más datos de ejemplo para demostrar 
la funcionalidad de filtros por hotel y fechas
"""

import sys
import os
from datetime import datetime, timedelta
import random
from database_manager import HotelPriceDatabase

def generar_datos_historicos():
    """
    Genera datos históricos de múltiples días para demostrar filtros
    """
    print("🔄 GENERANDO DATOS HISTÓRICOS ADICIONALES")
    print("=" * 50)
    
    # Crear instancia de base de datos
    db = HotelPriceDatabase()
    
    # Hoteles existentes
    hoteles = [
        {
            'id': 'hotel_mazatlan_1',
            'nombre': 'Park Inn by Radisson Mazatlán',
            'url': 'https://www.booking.com/hotel/mx/park-inn-by-radisson-mazatlan.html'
        },
        {
            'id': 'hotel_ejemplo_2',
            'nombre': 'Hotel de Ejemplo',
            'url': 'https://www.booking.com/hotel/example'
        }
    ]
    
    # Generar datos para los últimos 30 días
    fecha_inicio = datetime.now() - timedelta(days=30)
    contador_precios = 0
    
    for dia in range(30):
        fecha_actual = fecha_inicio + timedelta(days=dia)
        
        # Generar 3-5 fechas de estancia por día (próximos 20 días)
        num_fechas_estancia = random.randint(3, 5)
        
        for i in range(num_fechas_estancia):
            fecha_estancia = fecha_actual + timedelta(days=i + 1)
            
            for hotel in hoteles:
                # Generar precio base con variación realista
                precio_base = random.uniform(2200, 3200)
                
                # Agregar variación estacional (más caro los fines de semana)
                if fecha_estancia.weekday() >= 5:  # Sábado o domingo
                    precio_base *= 1.2
                
                # Agregar algo de ruido aleatorio
                precio_base *= random.uniform(0.95, 1.05)
                
                precio_aumentado = precio_base * 1.25  # 25% de aumento
                
                # Simular que no todos los scrapings fueron exitosos
                if random.random() > 0.85:  # 15% de fallos
                    continue
                
                # Guardar en la base de datos
                db.guardar_precio(
                    hotel_id=hotel['id'],
                    fecha_estancia=fecha_estancia.strftime('%Y-%m-%d'),
                    precio_original=round(precio_base, 2),
                    precio_con_aumento=round(precio_aumentado, 2),
                    aumento_porcentaje=25,
                    url_consulta=hotel['url'],
                    status='success'
                )
                contador_precios += 1
                
                # Simular timestamp de consulta realista
                import sqlite3
                timestamp_consulta = fecha_actual + timedelta(
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                )
                
                # Actualizar el timestamp en la base de datos
                with sqlite3.connect(db.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        UPDATE precios_historicos 
                        SET fecha_obtencion = ?
                        WHERE hotel_id = ? AND fecha_estancia = ? AND precio_original = ?
                    """, (
                        timestamp_consulta.isoformat(),
                        hotel['id'],
                        fecha_estancia.strftime('%Y-%m-%d'),
                        round(precio_base, 2)
                    ))
                    conn.commit()
    
    print(f"✅ {contador_precios} precios históricos generados")
    
    # Mostrar resumen actualizado
    info = db.obtener_info_database()
    print(f"\n📊 RESUMEN ACTUALIZADO DE LA BASE DE DATOS:")
    print(f"   • Total hoteles: {info['total_hoteles']}")
    print(f"   • Total precios: {info['total_precios']}")
    print(f"   • Tamaño archivo: {info['tamaño_mb']} MB")
    
    print(f"\n🎉 ¡Datos históricos generados exitosamente!")
    print(f"📊 Ahora puedes filtrar por:")
    print(f"   • Hotel específico (Park Inn o Hotel de Ejemplo)")
    print(f"   • Rango de fechas (últimos 30 días)")
    print(f"   • Ver tendencias día por día")
    print(f"🌐 Ve los resultados en: http://localhost:5000/precios")

if __name__ == "__main__":
    generar_datos_historicos()
