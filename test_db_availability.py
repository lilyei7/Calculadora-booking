#!/usr/bin/env python3
"""
Test para verificar los datos de disponibilidad en la base de datos
"""

from database_manager import HotelPriceDatabase
import json

def test_database_availability():
    """Verifica que la base de datos esté guardando información de disponibilidad"""
    
    db = HotelPriceDatabase()
    
    print("=" * 60)
    print("📊 VERIFICACIÓN DE DATOS DE DISPONIBILIDAD")
    print("=" * 60)
    
    # Obtener datos recientes
    print("\n🔍 Consultando últimos 10 registros...")
    
    import sqlite3
    with sqlite3.connect(db.db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT hotel_id, fecha_estancia, precio_original, 
                   availability_status, status_mensaje, fecha_obtencion
            FROM precios_historicos 
            ORDER BY fecha_obtencion DESC 
            LIMIT 10
        """)
        
        registros = cursor.fetchall()
        
        print(f"\n📈 Total de registros encontrados: {len(registros)}")
        print("\n" + "-" * 100)
        
        for i, (hotel_id, fecha, precio, disponibilidad, mensaje, fecha_consulta) in enumerate(registros, 1):
            precio_str = f"${precio:.2f}" if precio else "N/A"
            
            # Icono según disponibilidad
            icono = "✅" if disponibilidad == "available" else "❌" if disponibilidad == "unavailable" else "⚠️"
            
            print(f"{i:2}. {icono} {hotel_id} | {fecha} | {precio_str} | {disponibilidad or 'unknown'}")
            if mensaje:
                print(f"    📝 {mensaje}")
            print(f"    🕒 {fecha_consulta}")
            print()

    # Estadísticas de disponibilidad
    print("\n📊 ESTADÍSTICAS DE DISPONIBILIDAD")
    print("-" * 50)
    
    with sqlite3.connect(db.db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                availability_status,
                COUNT(*) as cantidad,
                ROUND((COUNT(*) * 100.0 / (SELECT COUNT(*) FROM precios_historicos)), 2) as porcentaje
            FROM precios_historicos 
            GROUP BY availability_status
            ORDER BY cantidad DESC
        """)
        
        stats = cursor.fetchall()
        
        for status, cantidad, porcentaje in stats:
            status_name = status or "unknown"
            icono = "✅" if status == "available" else "❌" if status == "unavailable" else "⚠️"
            print(f"{icono} {status_name:12} : {cantidad:3} registros ({porcentaje:5.1f}%)")

if __name__ == "__main__":
    test_database_availability()
