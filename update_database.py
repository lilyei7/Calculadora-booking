#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para actualizar la base de datos con las nuevas columnas de status y mensaje
"""

import sqlite3

def update_database():
    try:
        # Conectar a la base de datos
        conn = sqlite3.connect('hoteles_precios.db')
        cursor = conn.cursor()
        
        # Verificar si las columnas ya existen
        cursor.execute("PRAGMA table_info(precios_historicos)")
        columns = [column[1] for column in cursor.fetchall()]
        
        print("📋 Columnas actuales:", columns)
        
        # Agregar columna status si no existe
        if 'status' not in columns:
            cursor.execute('ALTER TABLE precios_historicos ADD COLUMN status TEXT DEFAULT "precio_disponible"')
            print("✅ Columna 'status' agregada")
        else:
            print("⚠️ Columna 'status' ya existe")
        
        # Agregar columna mensaje si no existe
        if 'mensaje' not in columns:
            cursor.execute('ALTER TABLE precios_historicos ADD COLUMN mensaje TEXT DEFAULT ""')
            print("✅ Columna 'mensaje' agregada")
        else:
            print("⚠️ Columna 'mensaje' ya existe")
        
        # Actualizar registros existentes con valores por defecto
        cursor.execute('UPDATE precios_historicos SET status = "precio_disponible" WHERE status IS NULL OR status = ""')
        cursor.execute('UPDATE precios_historicos SET mensaje = "" WHERE mensaje IS NULL')
        
        # Confirmar cambios
        conn.commit()
        
        # Verificar la estructura final
        cursor.execute("PRAGMA table_info(precios_historicos)")
        final_columns = [column[1] for column in cursor.fetchall()]
        print("📋 Columnas finales:", final_columns)
        
        conn.close()
        print("🎉 Base de datos actualizada exitosamente!")
        
    except Exception as e:
        print(f"❌ Error actualizando base de datos: {e}")

if __name__ == "__main__":
    update_database()
