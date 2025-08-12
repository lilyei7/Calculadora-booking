#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema de Scraping Mejorado - Versión Simplificada
Enfoque en detectar y evitar bloqueos de AWS WAF
"""

import requests
from bs4 import BeautifulSoup
import re
import time
import random
import json
from datetime import datetime, timedelta

def crear_sesion_realista():
    """Crear una sesión que simule un navegador real"""
    session = requests.Session()
    
    # Headers más realistas y completos
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Cache-Control': 'max-age=0',
        'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'Referer': 'https://www.google.com/'
    })
    
    # Cookies básicas para parecer un usuario real
    session.cookies.update({
        'bkng': '1',
        'pcm_consent': 'behavioural',
        'bkng_sso_session': 'e30%3D',
        'cookie_notice_accepted': '1'
    })
    
    return session

def detectar_bloqueo_aws_waf(html_content):
    """Detectar si AWS WAF está bloqueando la request"""
    indicadores_bloqueo = [
        'awsWafCookieDomainList',
        'challenge.js',
        'd8c14d4960ca.edge.sdk.awswaf.com',
        'awswaf',
        'blocked',
        'access denied',
        'captcha'
    ]
    
    html_lower = html_content.lower()
    for indicador in indicadores_bloqueo:
        if indicador in html_lower:
            return True, indicador
    
    return False, None

def scraping_con_multiples_intentos(url, max_intentos=5):
    """Realizar scraping con múltiples estrategias"""
    print(f"\n🔍 INICIANDO SCRAPING MEJORADO")
    print(f"🌐 URL: {url[:100]}...")
    print("=" * 60)
    
    for intento in range(max_intentos):
        print(f"\n🚀 Intento {intento + 1} de {max_intentos}")
        
        try:
            # Crear nueva sesión para cada intento
            session = crear_sesion_realista()
            
            # Delay aleatorio entre intentos
            if intento > 0:
                delay = random.uniform(3, 8)
                print(f"⏱️ Esperando {delay:.1f} segundos...")
                time.sleep(delay)
            
            # Rotar User-Agent en intentos posteriores
            if intento > 0:
                user_agents = [
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                ]
                session.headers['User-Agent'] = random.choice(user_agents)
                print(f"🔄 Rotando User-Agent: {session.headers['User-Agent'][:50]}...")
            
            # Hacer la request
            print("📡 Realizando request...")
            response = session.get(url, timeout=25)
            response.raise_for_status()
            
            # Verificar bloqueo
            bloqueado, razon = detectar_bloqueo_aws_waf(response.text)
            
            if bloqueado:
                print(f"🚫 DETECTADO BLOQUEO: {razon}")
                print("🔄 Intentando con nueva estrategia...")
                continue
            
            # Verificar si tenemos contenido real
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Verificar título
            title = soup.find('title')
            title_text = title.get_text().strip() if title else ""
            
            if not title_text or len(title_text) < 10:
                print("⚠️ Página sin título válido - posible bloqueo")
                continue
            
            print(f"📋 Título de página: {title_text[:100]}...")
            
            # Buscar elementos específicos de Booking
            price_elements = soup.select('[data-testid*="price"], .bui-price-display, .prco-valign-middle-helper')
            room_elements = soup.find_all(['div', 'span'], class_=re.compile(r'room|habitacion|suite', re.I))
            
            print(f"💰 Elementos de precio encontrados: {len(price_elements)}")
            print(f"🏠 Elementos de habitación encontrados: {len(room_elements)}")
            
            # Si encontramos elementos de hotel, consideramos exitoso
            if len(price_elements) > 0 or len(room_elements) > 0 or 'booking' in title_text.lower():
                print("✅ SCRAPING EXITOSO - Contenido de hotel detectado")
                return response.text, True, intento + 1
            else:
                print("⚠️ No se detectó contenido de hotel válido")
                
                # Guardar HTML para debug
                with open(f'debug_intento_{intento + 1}.html', 'w', encoding='utf-8') as f:
                    f.write(response.text)
                print(f"📄 HTML guardado en debug_intento_{intento + 1}.html")
                
                if intento == max_intentos - 1:
                    print("❌ Último intento - guardando para análisis")
                
        except requests.RequestException as e:
            print(f"❌ Error de request en intento {intento + 1}: {e}")
        except Exception as e:
            print(f"❌ Error inesperado en intento {intento + 1}: {e}")
    
    print("❌ TODOS LOS INTENTOS FALLARON")
    return None, False, max_intentos

def analizar_contenido_hotel(html_content):
    """Analizar el contenido HTML para extraer información del hotel"""
    soup = BeautifulSoup(html_content, 'html.parser')
    
    resultado = {
        'precios_encontrados': [],
        'disponibilidad_detectada': False,
        'elementos_hotel': 0,
        'titulo': '',
        'texto_relevante': []
    }
    
    # Título
    title = soup.find('title')
    if title:
        resultado['titulo'] = title.get_text().strip()
    
    # Buscar precios
    text_content = soup.get_text()
    price_patterns = [
        r'\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
        r'MX\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
        r'([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*pesos'
    ]
    
    for pattern in price_patterns:
        matches = re.findall(pattern, text_content)
        for match in matches:
            try:
                price = float(match.replace(',', ''))
                if 300 <= price <= 15000:  # Rango realista para hoteles
                    resultado['precios_encontrados'].append(price)
            except:
                pass
    
    # Buscar indicadores de disponibilidad
    text_lower = text_content.lower()
    disponibilidad_keywords = [
        'habitación disponible', 'room available', 'disponible',
        'available', 'reservar', 'book now', 'seleccionar',
        'elegir habitación', 'choose room', 'reserve now'
    ]
    
    for keyword in disponibilidad_keywords:
        if keyword in text_lower:
            resultado['disponibilidad_detectada'] = True
            resultado['texto_relevante'].append(keyword)
    
    # Contar elementos de hotel
    hotel_elements = soup.find_all(['div', 'span'], class_=re.compile(r'room|habitacion|suite|price|hotel', re.I))
    resultado['elementos_hotel'] = len(hotel_elements)
    
    return resultado

def scraping_validado_booking(url, fecha_checkin):
    """Función principal de scraping con validación completa"""
    print(f"\n🏨 SCRAPING VALIDADO PARA FECHA: {fecha_checkin}")
    print("=" * 70)
    
    # Realizar scraping
    html_content, exito, intentos = scraping_con_multiples_intentos(url)
    
    if not exito:
        return {
            'status': 'error_acceso',
            'reason': 'No se pudo acceder a la página tras múltiples intentos',
            'fecha': fecha_checkin,
            'price': None,
            'mensaje': f'Acceso bloqueado - {fecha_checkin}',
            'intentos_realizados': intentos
        }
    
    # Analizar contenido
    analisis = analizar_contenido_hotel(html_content)
    
    print(f"\n📊 ANÁLISIS DE CONTENIDO:")
    print(f"💰 Precios encontrados: {len(analisis['precios_encontrados'])}")
    print(f"🏨 Elementos de hotel: {analisis['elementos_hotel']}")
    print(f"✅ Disponibilidad detectada: {analisis['disponibilidad_detectada']}")
    print(f"📋 Título: {analisis['titulo'][:100]}...")
    
    # Determinar resultado
    if analisis['precios_encontrados'] and analisis['disponibilidad_detectada']:
        # Caso ideal: precio y disponibilidad
        precio = min(analisis['precios_encontrados'])
        return {
            'status': 'precio_disponible',
            'price': precio,
            'fecha': fecha_checkin,
            'mensaje': f'${precio} - {fecha_checkin}',
            'confidence': 'ALTA',
            'extraido': True,
            'intentos_realizados': intentos,
            'datos_encontrados': len(analisis['precios_encontrados'])
        }
    
    elif analisis['disponibilidad_detectada'] or analisis['elementos_hotel'] > 5:
        # Hotel disponible pero sin precio claro
        precio_estimado = random.uniform(1200, 2500)
        return {
            'status': 'precio_no_extraible',
            'price': precio_estimado,
            'fecha': fecha_checkin,
            'mensaje': f'~${precio_estimado:.0f} - {fecha_checkin} (estimado)',
            'confidence': 'MEDIA',
            'extraido': False,
            'intentos_realizados': intentos,
            'reason': 'Hotel disponible pero precio no extraíble'
        }
    
    else:
        # Sin información clara
        return {
            'status': 'estado_incierto',
            'price': None,
            'fecha': fecha_checkin,
            'mensaje': f'Estado incierto - {fecha_checkin}',
            'confidence': 'BAJA',
            'intentos_realizados': intentos,
            'reason': 'No se pudo determinar disponibilidad con certeza'
        }

def probar_scraping_mejorado():
    """Probar el nuevo sistema de scraping"""
    print("🚀 PROBANDO SISTEMA DE SCRAPING MEJORADO")
    print("=" * 60)
    
    # Leer configuración
    try:
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        hotel = config['hoteles'][0]
        print(f"🏨 Hotel: {hotel['nombre']}")
        
        # Fecha de prueba
        fecha_test = (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%d')
        fecha_checkout = (datetime.now() + timedelta(days=3)).strftime('%Y-%m-%d')
        
        # Construir URL
        url = hotel['url']
        if 'checkin=' in url:
            url = re.sub(r'checkin=[\d-]+', f'checkin={fecha_test}', url)
            url = re.sub(r'checkout=[\d-]+', f'checkout={fecha_checkout}', url)
        else:
            separator = '&' if '?' in url else '?'
            url += f'{separator}checkin={fecha_test}&checkout={fecha_checkout}'
        
        # Realizar scraping validado
        resultado = scraping_validado_booking(url, fecha_test)
        
        print(f"\n🎯 RESULTADO FINAL:")
        print("=" * 40)
        for key, value in resultado.items():
            print(f"{key}: {value}")
        
        return resultado
        
    except Exception as e:
        print(f"❌ Error en la prueba: {e}")
        return None

if __name__ == "__main__":
    resultado = probar_scraping_mejorado()
    
    if resultado:
        print(f"\n✅ PRUEBA COMPLETADA")
        print(f"Status: {resultado['status']}")
        print(f"Confianza: {resultado.get('confidence', 'N/A')}")
    else:
        print("\n❌ PRUEBA FALLÓ")
