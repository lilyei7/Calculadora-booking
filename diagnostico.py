#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SCRIPT DE PRUEBA PARA DIAGNOSTICAR EL PROBLEMA
==============================================
"""

import sys
import os
sys.path.append('.')

def test_scraper_integrado():
    """Probar el scraper integrado"""
    try:
        print("🧪 PROBANDO SCRAPER INTEGRADO")
        print("=" * 50)
        
        from scraper_integrado import extraer_precio_booking_real
        
        url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html"
        fecha = "2025-08-13"
        
        print(f"🏨 URL: {url}")
        print(f"📅 Fecha: {fecha}")
        
        resultado = extraer_precio_booking_real(url, fecha)
        
        print("\n🎯 RESULTADO:")
        print("=" * 30)
        for key, value in resultado.items():
            print(f"{key}: {value}")
            
        return resultado
        
    except Exception as e:
        print(f"❌ Error en test: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_web_app():
    """Probar la función de scraping de la aplicación web"""
    try:
        print("\n🌐 PROBANDO FUNCIÓN WEB APP")
        print("=" * 50)
        
        from web_app_tailwind import scrape_booking_price
        
        url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html"
        fecha = "2025-08-13"
        
        print(f"🏨 URL: {url}")
        print(f"📅 Fecha: {fecha}")
        
        resultado = scrape_booking_price(url, fecha)
        
        print("\n🎯 RESULTADO WEB APP:")
        print("=" * 30)
        for key, value in resultado.items():
            print(f"{key}: {value}")
            
        return resultado
        
    except Exception as e:
        print(f"❌ Error en web app test: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_configuracion():
    """Probar la configuración de hoteles"""
    try:
        print("\n⚙️ PROBANDO CONFIGURACIÓN")
        print("=" * 50)
        
        import json
        
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
            
        print("📋 Configuración cargada:")
        print(f"Hoteles: {len(config.get('hoteles', []))}")
        
        for hotel in config.get('hoteles', []):
            print(f"- {hotel['nombre']}: {hotel['activo']}")
            print(f"  URL: {hotel['url'][:100]}...")
            
        return config
        
    except Exception as e:
        print(f"❌ Error en configuración: {e}")
        return None

if __name__ == "__main__":
    print("🚀 DIAGNÓSTICO COMPLETO")
    print("=" * 80)
    
    # Test 1: Scraper integrado
    resultado1 = test_scraper_integrado()
    
    # Test 2: Configuración
    config = test_configuracion()
    
    # Test 3: Web app
    resultado2 = test_web_app()
    
    print("\n📊 RESUMEN:")
    print("=" * 40)
    print(f"Scraper integrado: {'✅' if resultado1 and resultado1.get('status') == 'precio_disponible' else '❌'}")
    print(f"Configuración: {'✅' if config and config.get('hoteles') else '❌'}")
    print(f"Web app: {'✅' if resultado2 and resultado2.get('status') == 'precio_disponible' else '❌'}")
