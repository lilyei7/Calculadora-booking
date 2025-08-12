#!/usr/bin/env python3
"""
Script de prueba para el scraping multi-fecha
"""

from simple_scraper import SimpleHotelScraper
import json
from datetime import date, datetime

def test_multi_date_scraping():
    print("=" * 60)
    print("🧪 PRUEBA DE SCRAPING MULTI-FECHA")
    print("=" * 60)
    
    # Mostrar fecha actual del servidor
    today = date.today()
    print(f"📅 Fecha actual del servidor: {today}")
    print(f"📅 Formato ISO: {today.isoformat()}")
    
    # Cargar configuración de hoteles
    try:
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        hoteles = config.get('hoteles', [])
        print(f"🏨 Hoteles cargados: {len(hoteles)}")
        
        for hotel in hoteles:
            print(f"  • {hotel.get('nombre', 'Sin nombre')} ({hotel.get('id', 'Sin ID')})")
            
    except Exception as e:
        print(f"❌ Error cargando configuración: {e}")
        return
    
    if not hoteles:
        print("⚠️ No hay hoteles configurados para probar")
        return
    
    # Crear scraper
    scraper = SimpleHotelScraper()
    
    # Probar con 3 días para verificar funcionamiento
    print(f"\n🔍 Probando scraping multi-fecha (3 días) para verificar...")
    print(f"📍 Fechas: {today} hasta {today.replace(day=today.day+2)}")
    
    try:
        # Solo el primer hotel para prueba rápida
        test_hotels = [hoteles[0]]
        print(f"🎯 Hotel de prueba: {test_hotels[0]['nombre']}")
        
        # Ejecutar scraping multi-fecha
        resultados = scraper.scrape_hotels_multiple_dates(
            test_hotels, 
            days_ahead=2,  # Solo 3 días para prueba rápida
            custom_margins=None
        )
        
        print(f"\n📊 RESULTADOS:")
        print(f"✅ Total de registros: {len(resultados)}")
        
        # Mostrar detalles de cada resultado
        for i, resultado in enumerate(resultados, 1):
            fecha = resultado.get('checkin_date', 'N/A')
            precio = resultado.get('precio', 0)
            precio_margen = resultado.get('precio_con_margen', 0)
            hotel = resultado.get('hotel_name', 'N/A')
            status = resultado.get('status', 'unknown')
            
            print(f"  📋 [{i}] {hotel}")
            print(f"      📅 Fecha: {fecha}")
            print(f"      💰 Precio original: ${precio:,.2f}")
            print(f"      💵 Precio con margen: ${precio_margen:,.2f}")
            print(f"      ✅ Status: {status}")
            print("")
            
        # Verificar que las fechas son correctas
        fechas_obtenidas = [r.get('checkin_date') for r in resultados if r.get('checkin_date')]
        print(f"🗓️ Fechas procesadas: {len(fechas_obtenidas)}")
        for fecha in fechas_obtenidas:
            print(f"  • {fecha}")
            
    except Exception as e:
        print(f"💥 Error durante scraping: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_multi_date_scraping()
