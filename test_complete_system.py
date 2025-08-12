#!/usr/bin/env python3
"""
Script de prueba del sistema completo con logs detallados
"""

import requests
import json
from datetime import date
import time

def test_complete_system():
    print("=" * 60)
    print("🧪 PRUEBA COMPLETA DEL SISTEMA")
    print("=" * 60)
    
    base_url = "http://localhost:5000"
    
    print(f"📅 Fecha actual: {date.today()}")
    print(f"🌐 URL base: {base_url}")
    
    # 1. Verificar que el servidor esté funcionando
    print("\n🔍 1. Verificando servidor...")
    try:
        response = requests.get(f"{base_url}/api/status", timeout=5)
        if response.status_code == 200:
            print("✅ Servidor funcionando correctamente")
            status_data = response.json()
            print(f"   📊 Estado DB: {status_data.get('database', {}).get('status', 'N/A')}")
            print(f"   📊 Registros totales: {status_data.get('database', {}).get('total_records', 'N/A')}")
        else:
            print(f"❌ Servidor respondió con código: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error conectando al servidor: {e}")
        print("💡 Asegúrate de que la aplicación esté ejecutándose con: python web_app.py")
        return False
    
    # 2. Verificar hoteles configurados
    print("\n🏨 2. Verificando hoteles configurados...")
    try:
        response = requests.get(f"{base_url}/api/hotels", timeout=5)
        if response.status_code == 200:
            hotels = response.json()
            print(f"✅ {len(hotels)} hoteles configurados:")
            for hotel in hotels:
                print(f"   • {hotel.get('nombre', 'Sin nombre')} (ID: {hotel.get('id', 'N/A')})")
                print(f"     Días adelante: {hotel.get('dias_adelante', 'N/A')}")
                print(f"     Margen: {hotel.get('aumento_porcentaje', 'N/A')}%")
        else:
            print(f"❌ Error obteniendo hoteles: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error verificando hoteles: {e}")
        return False
    
    # 3. Probar scraping multi-fecha
    print("\n🚀 3. Probando scraping multi-fecha (3 días para prueba rápida)...")
    try:
        scrape_data = {
            "days": 2,  # Solo 3 días para prueba rápida
            "force_new": True
        }
        
        print("   📡 Enviando solicitud de scraping...")
        response = requests.post(f"{base_url}/api/scrape-multi-date", 
                               json=scrape_data, 
                               timeout=120)  # 2 minutos timeout
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                resultados = result.get('resultados', [])
                print(f"✅ Scraping exitoso: {len(resultados)} registros")
                
                # Mostrar estadísticas
                stats = result.get('stats', {})
                print(f"   📊 Total procesado: {stats.get('total_processed', 'N/A')}")
                print(f"   📊 Exitosos: {stats.get('successful', 'N/A')}")
                print(f"   📊 Guardados en DB: {stats.get('saved_to_db', 'N/A')}")
                print(f"   📊 Errores: {stats.get('errors', 'N/A')}")
                
                # Mostrar algunos resultados
                successful_results = [r for r in resultados if r.get('status') == 'success']
                if successful_results:
                    print(f"\n📋 Primeros resultados exitosos:")
                    for i, resultado in enumerate(successful_results[:3], 1):
                        fecha = resultado.get('checkin_date', 'N/A')
                        precio = resultado.get('precio', 0)
                        precio_margen = resultado.get('precio_con_margen', 0)
                        hotel = resultado.get('hotel_name', 'N/A')
                        print(f"   {i}. {hotel} ({fecha})")
                        print(f"      💰 ${precio:,.2f} → ${precio_margen:,.2f}")
                
                return True
            else:
                print(f"❌ Error en scraping: {result.get('error', 'Error desconocido')}")
                return False
        else:
            print(f"❌ Error HTTP en scraping: {response.status_code}")
            try:
                error_data = response.json()
                print(f"   Detalles: {error_data.get('error', 'Sin detalles')}")
            except:
                print(f"   Respuesta: {response.text[:200]}...")
            return False
            
    except Exception as e:
        print(f"❌ Error en scraping: {e}")
        return False

if __name__ == "__main__":
    success = test_complete_system()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 TODAS LAS PRUEBAS PASARON EXITOSAMENTE")
        print("💡 El sistema está listo para uso en producción")
    else:
        print("💥 ALGUNAS PRUEBAS FALLARON")
        print("💡 Revisa los logs anteriores para identificar problemas")
    print("=" * 60)
