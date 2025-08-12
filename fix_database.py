#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para actualizar la base de datos con las nuevas columnas
"""

import sqlite3
import os

def actualizar_base_datos():
    """Actualizar la base de datos agregando columnas status y mensaje"""
    
    db_path = 'hoteles_precios.db'
    
    print(f"🔧 ACTUALIZANDO BASE DE DATOS: {db_path}")
    print("=" * 50)
    
    try:
        # Conectar a la base de datos
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Verificar si las columnas ya existen
        cursor.execute("PRAGMA table_info(precios_historicos)")
        columns = [column[1] for column in cursor.fetchall()]
        
        print(f"📋 Columnas actuales: {columns}")
        
        # Agregar columna 'status' si no existe
        if 'status' not in columns:
            print("➕ Agregando columna 'status'...")
            cursor.execute("""
                ALTER TABLE precios_historicos 
                ADD COLUMN status TEXT DEFAULT 'precio_disponible'
            """)
            print("✅ Columna 'status' agregada")
        else:
            print("✅ Columna 'status' ya existe")
        
        # Agregar columna 'mensaje' si no existe
        if 'mensaje' not in columns:
            print("➕ Agregando columna 'mensaje'...")
            cursor.execute("""
                ALTER TABLE precios_historicos 
                ADD COLUMN mensaje TEXT DEFAULT ''
            """)
            print("✅ Columna 'mensaje' agregada")
        else:
            print("✅ Columna 'mensaje' ya existe")
        
        # Actualizar registros existentes sin status/mensaje
        print("🔄 Actualizando registros existentes...")
        cursor.execute("""
            UPDATE precios_historicos 
            SET status = 'precio_disponible',
                mensaje = CASE 
                    WHEN precio_con_margen IS NOT NULL THEN 
                        '$' || CAST(precio_con_margen AS TEXT) || ' - ' || fecha_checkin
                    WHEN precio_original IS NOT NULL THEN 
                        '$' || CAST(precio_original AS TEXT) || ' - ' || fecha_checkin
                    ELSE 
                        'Sin precio - ' || fecha_checkin
                END
            WHERE status IS NULL OR status = '' OR mensaje IS NULL OR mensaje = ''
        """)
        
        rows_updated = cursor.rowcount
        print(f"✅ {rows_updated} registros actualizados")
        
        # Confirmar cambios
        conn.commit()
        
        # Verificar la estructura final
        cursor.execute("PRAGMA table_info(precios_historicos)")
        final_columns = [column[1] for column in cursor.fetchall()]
        
        print(f"\n📊 ESTRUCTURA FINAL:")
        print(f"Columnas: {final_columns}")
        
        # Verificar algunos registros
        cursor.execute("SELECT COUNT(*) FROM precios_historicos")
        total_records = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM precios_historicos 
            WHERE status IS NOT NULL AND mensaje IS NOT NULL
        """)
        valid_records = cursor.fetchone()[0]
        
        print(f"📈 Registros totales: {total_records}")
        print(f"✅ Registros con status/mensaje: {valid_records}")
        
        # Mostrar algunos ejemplos
        if total_records > 0:
            print(f"\n📋 EJEMPLOS DE REGISTROS:")
            cursor.execute("""
                SELECT fecha_checkin, precio_original, precio_con_margen, status, mensaje 
                FROM precios_historicos 
                LIMIT 3
            """)
            
            for row in cursor.fetchall():
                fecha, precio, precio_margen, status, mensaje = row
                print(f"  📅 {fecha}: {status} - {mensaje}")
        
        conn.close()
        
        print(f"\n🎉 BASE DE DATOS ACTUALIZADA EXITOSAMENTE")
        return True
        
    except Exception as e:
        print(f"❌ Error actualizando base de datos: {e}")
        return False

if __name__ == "__main__":
    actualizar_base_datos()
