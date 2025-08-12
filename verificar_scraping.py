#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema de Verificación y Validación de Scraping
Herramientas para verificar la precisión de los resultados del scraping
"""

import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime, timedelta
import json

def verificar_url_manualmente(url, fecha_checkin):
    """
    Verificación manual de una URL específica para validar los resultados
    """
    print(f"\n🔍 VERIFICACIÓN MANUAL PARA: {fecha_checkin}")
    print(f"🌐 URL: {url}")
    print("=" * 80)
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive'
        }
        
        response = requests.get(url, headers=headers, timeout=20)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Guardar HTML para inspección manual
        with open(f'debug_scraping_{fecha_checkin}.html', 'w', encoding='utf-8') as f:
            f.write(soup.prettify())
        
        print(f"📄 HTML guardado en: debug_scraping_{fecha_checkin}.html")
        
        # Análisis del contenido
        page_text = soup.get_text().lower()
        
        print("\n📊 ANÁLISIS DE CONTENIDO:")
        print("-" * 40)
        
        # 1. Buscar indicadores de disponibilidad
        availability_indicators = [
            'habitación disponible', 'room available', 'disponible',
            'available', 'reservar', 'book now', 'seleccionar',
            'elegir habitación', 'choose room'
        ]
        
        disponibility_found = []
        for indicator in availability_indicators:
            if indicator in page_text:
                disponibility_found.append(indicator)
        
        if disponibility_found:
            print(f"✅ INDICADORES DE DISPONIBILIDAD ENCONTRADOS:")
            for indicator in disponibility_found:
                print(f"   - '{indicator}'")
        else:
            print("❌ NO se encontraron indicadores de disponibilidad")
        
        # 2. Buscar indicadores de NO disponibilidad
        no_availability_indicators = [
            'no hay disponibilidad', 'no disponible', 'sin disponibilidad',
            'sold out', 'no rooms available', 'no hay habitaciones',
            'completamente reservado', 'agotado', 'no vacancy', 'fully booked'
        ]
        
        no_availability_found = []
        for indicator in no_availability_indicators:
            if indicator in page_text:
                no_availability_found.append(indicator)
        
        if no_availability_found:
            print(f"🚫 INDICADORES DE NO DISPONIBILIDAD ENCONTRADOS:")
            for indicator in no_availability_found:
                print(f"   - '{indicator}'")
        else:
            print("✅ NO se encontraron indicadores de NO disponibilidad")
        
        # 3. Buscar precios
        print(f"\n💰 BÚSQUEDA DE PRECIOS:")
        print("-" * 30)
        
        # Buscar todos los precios en la página
        price_patterns = [
            r'\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'MX\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*pesos'
        ]
        
        all_prices = []
        for pattern in price_patterns:
            matches = re.findall(pattern, page_text)
            for match in matches:
                try:
                    price = float(match.replace(',', ''))
                    if 300 <= price <= 15000:  # Rango realista
                        all_prices.append(price)
                except:
                    pass
        
        if all_prices:
            unique_prices = list(set(all_prices))
            unique_prices.sort()
            print(f"💵 PRECIOS ENCONTRADOS ({len(unique_prices)}):")
            for price in unique_prices[:10]:  # Mostrar primeros 10
                print(f"   - ${price}")
            if len(unique_prices) > 10:
                print(f"   ... y {len(unique_prices) - 10} precios más")
        else:
            print("❌ NO se encontraron precios en rango realista")
        
        # 4. Buscar elementos específicos de Booking.com
        print(f"\n🏨 ELEMENTOS ESPECÍFICOS DE BOOKING:")
        print("-" * 40)
        
        # Buscar elementos de habitaciones
        room_elements = soup.find_all(['div', 'span'], class_=re.compile(r'room|habitacion|suite', re.I))
        print(f"🏠 Elementos de habitación encontrados: {len(room_elements)}")
        
        # Buscar botones de reserva
        booking_buttons = soup.find_all(['button', 'a'], text=re.compile(r'reservar|book|select|elegir', re.I))
        print(f"🔘 Botones de reserva encontrados: {len(booking_buttons)}")
        
        # Buscar precios específicos de Booking
        price_elements = soup.select('[data-testid*="price"], .bui-price-display, .prco-valign-middle-helper')
        print(f"💲 Elementos de precio específicos: {len(price_elements)}")
        
        # 5. Verificar fechas en la página
        print(f"\n📅 VERIFICACIÓN DE FECHAS:")
        print("-" * 30)
        
        # Buscar la fecha en la página
        fecha_patterns = [
            fecha_checkin,
            fecha_checkin.replace('-', '/'),
            fecha_checkin.replace('-', '.')
        ]
        
        fecha_found = False
        for pattern in fecha_patterns:
            if pattern in page_text:
                fecha_found = True
                print(f"✅ Fecha encontrada en formato: {pattern}")
                break
        
        if not fecha_found:
            print(f"⚠️ La fecha {fecha_checkin} NO se encontró en la página")
        
        # 6. Título de la página
        title = soup.find('title')
        if title:
            print(f"\n📋 TÍTULO DE LA PÁGINA:")
            print(f"   {title.get_text().strip()}")
        
        # 7. CONCLUSIÓN AUTOMÁTICA
        print(f"\n🎯 CONCLUSIÓN AUTOMÁTICA:")
        print("=" * 50)
        
        if no_availability_found:
            conclusion = "❌ PÁGINA INDICA NO DISPONIBILIDAD"
            confidence = "ALTA"
        elif disponibility_found and all_prices:
            conclusion = "✅ PÁGINA INDICA DISPONIBILIDAD CON PRECIOS"
            confidence = "ALTA"
        elif disponibility_found:
            conclusion = "⚠️ PÁGINA INDICA DISPONIBILIDAD SIN PRECIOS CLAROS"
            confidence = "MEDIA"
        elif all_prices:
            conclusion = "💰 PÁGINA TIENE PRECIOS PERO DISPONIBILIDAD INCIERTA"
            confidence = "MEDIA"
        else:
            conclusion = "❓ PÁGINA NO TIENE INFORMACIÓN CLARA"
            confidence = "BAJA"
        
        print(f"RESULTADO: {conclusion}")
        print(f"CONFIANZA: {confidence}")
        
        return {
            'fecha': fecha_checkin,
            'url': url,
            'disponibility_indicators': disponibility_found,
            'no_availability_indicators': no_availability_found,
            'prices_found': all_prices,
            'room_elements': len(room_elements),
            'booking_buttons': len(booking_buttons),
            'price_elements': len(price_elements),
            'fecha_found': fecha_found,
            'conclusion': conclusion,
            'confidence': confidence,
            'html_saved': f'debug_scraping_{fecha_checkin}.html'
        }
        
    except Exception as e:
        print(f"❌ ERROR EN VERIFICACIÓN: {e}")
        return {
            'fecha': fecha_checkin,
            'url': url,
            'error': str(e),
            'conclusion': f"❌ ERROR DE VERIFICACIÓN: {e}",
            'confidence': 'ERROR'
        }

def verificar_fechas_problematicas():
    """
    Verificar fechas que el sistema marcó como no disponibles
    """
    print("\n🔍 VERIFICACIÓN DE FECHAS PROBLEMÁTICAS")
    print("=" * 60)
    
    # Leer configuración para obtener la URL del hotel
    try:
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        hoteles = config.get('hoteles', [])
        if not hoteles:
            print("❌ No hay hoteles configurados")
            return
        
        hotel = hoteles[0]  # Tomar el primer hotel
        url_base = hotel['url']
        hotel_name = hotel['nombre']
        
        print(f"🏨 Verificando hotel: {hotel_name}")
        print(f"🌐 URL base: {url_base}")
        
        # Fechas para verificar (algunas que típicamente deberían estar disponibles)
        fechas_verificar = []
        
        # Agregar fechas de los próximos días
        for i in range(1, 8):  # Próximos 7 días
            fecha = (datetime.now() + timedelta(days=i)).strftime('%Y-%m-%d')
            fechas_verificar.append(fecha)
        
        resultados = []
        
        for fecha in fechas_verificar:
            print(f"\n🔍 Verificando fecha: {fecha}")
            print("-" * 40)
            
            # Construir URL con fechas
            fecha_checkout = (datetime.strptime(fecha, '%Y-%m-%d') + timedelta(days=1)).strftime('%Y-%m-%d')
            
            url_verificacion = url_base
            if 'checkin=' in url_verificacion and 'checkout=' in url_verificacion:
                url_verificacion = re.sub(r'checkin=[\d-]+', f'checkin={fecha}', url_verificacion)
                url_verificacion = re.sub(r'checkout=[\d-]+', f'checkout={fecha_checkout}', url_verificacion)
            else:
                separator = '&' if '?' in url_verificacion else '?'
                url_verificacion += f'{separator}checkin={fecha}&checkout={fecha_checkout}'
            
            resultado = verificar_url_manualmente(url_verificacion, fecha)
            resultados.append(resultado)
            
            print("\n" + "="*60)
        
        # Resumen de resultados
        print(f"\n📊 RESUMEN DE VERIFICACIÓN")
        print("=" * 50)
        
        disponibles = [r for r in resultados if 'disponibilidad con precios' in r.get('conclusion', '').lower()]
        no_disponibles = [r for r in resultados if 'no disponibilidad' in r.get('conclusion', '').lower()]
        inciertas = [r for r in resultados if r not in disponibles and r not in no_disponibles]
        
        print(f"✅ Fechas DISPONIBLES: {len(disponibles)}")
        for r in disponibles:
            print(f"   - {r['fecha']}")
        
        print(f"🚫 Fechas NO DISPONIBLES: {len(no_disponibles)}")
        for r in no_disponibles:
            print(f"   - {r['fecha']}")
        
        print(f"❓ Fechas INCIERTAS: {len(inciertas)}")
        for r in inciertas:
            print(f"   - {r['fecha']}")
        
        # Guardar resultados detallados
        with open('verificacion_resultados.json', 'w', encoding='utf-8') as f:
            json.dump(resultados, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"\n📄 Resultados detallados guardados en: verificacion_resultados.json")
        
        return resultados
        
    except Exception as e:
        print(f"❌ Error en verificación: {e}")
        return []

if __name__ == "__main__":
    print("🔍 INICIANDO VERIFICACIÓN DE SCRAPING")
    print("=" * 60)
    
    # Ejecutar verificación completa
    resultados = verificar_fechas_problematicas()
    
    print(f"\n🎉 VERIFICACIÓN COMPLETADA")
    print(f"📊 {len(resultados)} fechas verificadas")
    print(f"📁 Archivos HTML guardados para inspección manual")
    print(f"📄 Resultados JSON guardados en verificacion_resultados.json")
