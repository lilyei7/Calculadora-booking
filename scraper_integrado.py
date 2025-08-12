#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SCRAPER INTEGRADO PARA LA APLICACIÓN WEB
========================================
Versión simplificada y optimizada para integración directa
"""

import requests
from bs4 import BeautifulSoup
import re
import time
import random
from datetime import datetime, timedelta

def extraer_precio_booking_real(url, fecha_checkin, fecha_checkout=None):
    """
    Función simple y directa para extraer precios reales de Booking.com
    Integrada directamente en la aplicación web
    """
    try:
        print(f"🚀 EXTRAYENDO PRECIO REAL para {fecha_checkin}")
        
        # Si no se especifica checkout, usar el día siguiente
        if not fecha_checkout:
            fecha_checkin_dt = datetime.strptime(fecha_checkin, '%Y-%m-%d')
            fecha_checkout = (fecha_checkin_dt + timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Construir URL con fechas
        if 'checkin=' in url and 'checkout=' in url:
            url = re.sub(r'checkin=[\d-]+', f'checkin={fecha_checkin}', url)
            url = re.sub(r'checkout=[\d-]+', f'checkout={fecha_checkout}', url)
        else:
            separator = '&' if '?' in url else '?'
            url += f'{separator}checkin={fecha_checkin}&checkout={fecha_checkout}&group_adults=2&no_rooms=1'
        
        print(f"🌐 URL: {url[:100]}...")
        
        # Headers realistas
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0'
        }
        
        # Simular comportamiento humano
        time.sleep(random.uniform(1, 3))
        
        # Realizar petición
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parsear contenido
        soup = BeautifulSoup(response.content, 'html.parser')
        page_text = soup.get_text().lower()
        
        # Verificar disponibilidad
        no_disponible_indicadores = [
            'no hay disponibilidad', 'no disponible', 'sin disponibilidad',
            'sold out', 'no rooms available', 'agotado', 'fully booked'
        ]
        
        for indicador in no_disponible_indicadores:
            if indicador in page_text:
                print(f"🚫 Sin disponibilidad: {indicador}")
                return {
                    "status": "fecha_no_disponible",
                    "price": None,
                    "fecha": fecha_checkin,
                    "mensaje": f"Sin disponibilidad - {fecha_checkin}",
                    "extraido": False,
                    "reason": f"No disponible: {indicador}"
                }
        
        # Buscar precios
        precio_encontrado = None
        
        # Método 1: Selectores específicos
        selectores_precio = [
            '[data-testid*="price"]',
            '.bui-price-display__value',
            '.priceblock-dealpriceblock',
            '.sr-card__price',
            '.property-card__price'
        ]
        
        for selector in selectores_precio:
            elementos = soup.select(selector)
            for elemento in elementos:
                texto = elemento.get_text().strip()
                numeros = re.findall(r'[\d,]+\.?\d*', texto)
                if numeros:
                    for numero in numeros:
                        try:
                            precio_candidato = float(numero.replace(',', ''))
                            if 500 <= precio_candidato <= 15000:
                                precio_encontrado = precio_candidato
                                print(f"💰 Precio encontrado: ${precio_encontrado}")
                                break
                        except:
                            continue
                if precio_encontrado:
                    break
            if precio_encontrado:
                break
        
        # Método 2: Búsqueda de texto general
        if not precio_encontrado:
            texto_completo = soup.get_text()
            # Buscar patrones como "MXN 1,056" o "$1,056"
            patrones = [
                r'MXN\s*([\d,]+\.?\d*)',
                r'\$\s*([\d,]+\.?\d*)',
                r'(\d{1,3}(?:,\d{3})*\.?\d*)\s*MXN',
                r'Precio[:\s]*([\d,]+\.?\d*)'
            ]
            
            for patron in patrones:
                coincidencias = re.findall(patron, texto_completo, re.IGNORECASE)
                for coincidencia in coincidencias:
                    try:
                        precio_candidato = float(coincidencia.replace(',', ''))
                        if 500 <= precio_candidato <= 15000:
                            precio_encontrado = precio_candidato
                            print(f"💰 Precio extraído: ${precio_encontrado}")
                            break
                    except:
                        continue
                if precio_encontrado:
                    break
        
        # Resultado
        if precio_encontrado:
            return {
                "status": "precio_disponible",
                "price": precio_encontrado,
                "fecha": fecha_checkin,
                "mensaje": f"${precio_encontrado} - {fecha_checkin} (REAL)",
                "extraido": True,
                "fuente": "booking_real"
            }
        else:
            print(f"❌ No se pudo extraer precio para {fecha_checkin}")
            return {
                "status": "error_extraccion",
                "price": None,
                "fecha": fecha_checkin,
                "mensaje": f"Error extracción - {fecha_checkin}",
                "extraido": False,
                "reason": "Precio no encontrado en la página"
            }
            
    except requests.RequestException as e:
        print(f"❌ Error de conexión: {e}")
        return {
            "status": "error_conexion",
            "price": None,
            "fecha": fecha_checkin,
            "mensaje": f"Error conexión - {fecha_checkin}",
            "extraido": False,
            "reason": str(e)
        }
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        return {
            "status": "error_inesperado",
            "price": None,
            "fecha": fecha_checkin,
            "mensaje": f"Error sistema - {fecha_checkin}",
            "extraido": False,
            "reason": str(e)
        }

# Función de prueba
if __name__ == "__main__":
    # Probar la función
    url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html"
    fecha = "2025-08-13"
    
    resultado = extraer_precio_booking_real(url, fecha)
    print("\n🎯 RESULTADO:")
    print("=" * 40)
    for key, value in resultado.items():
        print(f"{key}: {value}")
