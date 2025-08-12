#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script para agregar datos de ejemplo a la base de datos
para demostrar la funcionalidad en tiempo real
"""

import sys
import os
from datetime import datetime, timedelta
from database_manager import HotelPriceDatabase

def agregar_datos_ejemplo():
    """
    Agrega datos de ejemplo a la base de datos para demostrar la funcionalidad
    """
    print("🧪 AGREGANDO DATOS DE EJEMPLO A LA BASE DE DATOS")
    print("=" * 50)
    
    # Crear instancia de base de datos
    db = HotelPriceDatabase()
    
    # Datos de ejemplo para hoteles
    hoteles_ejemplo = [
        {
            'id': 'hotel_mazatlan_1',
            'nombre': 'Park Inn by Radisson Mazatlán',
            'url': 'https://www.booking.com/hotel/mx/park-inn-by-radisson-mazatlan.html',
            'activo': True,
            'dias_adelante': 20,
            'aumento_porcentaje': 25
        },
        {
            'id': 'hotel_ejemplo_2', 
            'nombre': 'Hotel de Ejemplo',
            'url': 'https://www.booking.com/hotel/example',
            'activo': True,
            'dias_adelante': 20,
            'aumento_porcentaje': 25
        }
    ]
    
    # Agregar hoteles a la base de datos
    for hotel in hoteles_ejemplo:
        db.agregar_hotel(hotel)
        print(f"✅ Hotel agregado: {hotel['nombre']}")
    
    # Agregar datos de precios de ejemplo
    fechas_ejemplo = [
        datetime.now() + timedelta(days=i) for i in range(1, 8)
    ]
    
    precios_base = [2500, 2650, 2800, 2450, 2750, 2600, 2900]
    
    contador_precios = 0
    for hotel in hoteles_ejemplo:
        hotel_id = hotel['id']
        
        for i, fecha in enumerate(fechas_ejemplo):
            precio_base = precios_base[i]
            precio_aumentado = precio_base * 1.25  # 25% de aumento
            
            # Guardar precio en la base de datos
            db.guardar_precio(
                hotel_id=hotel_id,
                fecha_estancia=fecha.strftime('%Y-%m-%d'),
                precio_original=precio_base,
                precio_con_aumento=precio_aumentado,
                aumento_porcentaje=25,
                url_consulta=hotel['url'],
                status='success'
            )
            contador_precios += 1
    
    print(f"✅ {contador_precios} precios de ejemplo agregados")
    
    # Mostrar resumen
    info = db.obtener_info_database()
    print(f"\n📊 RESUMEN DE LA BASE DE DATOS:")
    print(f"   • Total hoteles: {info['total_hoteles']}")
    print(f"   • Total precios: {info['total_precios']}")
    print(f"   • Tamaño archivo: {info['tamaño_mb']} MB")
    
    print(f"\n🎉 ¡Datos de ejemplo agregados exitosamente!")
    print(f"🌐 Ahora puedes ver los datos en tiempo real en: http://localhost:5000")
    print(f"🔄 Los datos se actualizarán automáticamente en el panel web")

if __name__ == "__main__":
    agregar_datos_ejemplo()
