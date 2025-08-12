#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper HTTP Directo - Máxima Evasión
Usa requests + BeautifulSoup para evitar detección de navegador
"""

import requests
from bs4 import BeautifulSoup
import re
import time
import random
import json
from datetime import datetime, timedelta
from urllib.parse import urlencode, urlparse, parse_qs

class BookingScraperHTTP:
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
        
    def setup_session(self):
        """Configurar sesión HTTP con headers realistas"""
        print("🌐 Configurando sesión HTTP realista...")
        
        # Headers que imitan un navegador real
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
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
            'sec-ch-ua-platform': '"Windows"'
        }
        
        self.session.headers.update(headers)
        
        # Configuraciones adicionales
        self.session.max_redirects = 10
        
        print("✅ Sesión HTTP configurada")
    
    def simular_navegacion_previa(self):
        """Simular navegación previa para establecer cookies y contexto"""
        print("🚶 Simulando navegación humana previa...")
        
        try:
            # 1. Visitar página principal
            print("🏠 Visitando Booking.com principal...")
            response = self.session.get('https://www.booking.com', timeout=30)
            time.sleep(random.uniform(2, 5))
            
            # 2. Visitar página de México
            print("🇲🇽 Visitando página de México...")
            response = self.session.get('https://www.booking.com/country/mx.es.html', timeout=30)
            time.sleep(random.uniform(1, 3))
            
            # 3. Aceptar cookies si es necesario
            print("🍪 Estableciendo cookies...")
            
            return True
            
        except Exception as e:
            print(f"⚠️ Error en navegación previa: {e}")
            return False
    
    def obtener_pagina_hotel(self, url):
        """Obtener contenido de la página del hotel con reintentos"""
        print(f"📥 Obteniendo página del hotel...")
        
        for intento in range(3):
            try:
                print(f"🔄 Intento {intento + 1}/3")
                
                # Simular pausa humana
                if intento > 0:
                    pausa = random.uniform(5, 12)
                    print(f"⏱️ Pausa entre intentos: {pausa:.1f}s")
                    time.sleep(pausa)
                
                # Hacer petición
                response = self.session.get(url, timeout=30)
                
                print(f"📊 Status: {response.status_code}")
                print(f"📄 Tamaño: {len(response.content)} bytes")
                
                if response.status_code == 200:
                    # Verificar que no sea una página de bloqueo
                    content_text = response.text.lower()
                    
                    if any(bloqueo in content_text for bloqueo in ['captcha', 'challenge', 'blocked', 'access denied']):
                        print(f"🚫 Página bloqueada detectada en intento {intento + 1}")
                        continue
                    
                    if len(response.content) < 10000:
                        print(f"⚠️ Contenido sospechosamente pequeño en intento {intento + 1}")
                        continue
                    
                    print(f"✅ Página obtenida exitosamente")
                    return response
                
                else:
                    print(f"❌ Status {response.status_code} en intento {intento + 1}")
                    
            except Exception as e:
                print(f"❌ Error en intento {intento + 1}: {e}")
        
        print("❌ Falló obtener página después de 3 intentos")
        return None
    
    def analizar_contenido_avanzado(self, html_content):
        """Análisis avanzado del contenido HTML"""
        print("🔍 Analizando contenido de la página...")
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Estadísticas básicas
            print(f"📄 Tamaño HTML: {len(html_content)} caracteres")
            print(f"🏷️ Total de elementos: {len(soup.find_all())}")
            
            # Verificar indicadores de disponibilidad
            disponibilidad_info = self.verificar_disponibilidad_http(soup, html_content)
            
            # Buscar precios
            precios_encontrados = self.buscar_precios_multiples_metodos(soup, html_content)
            
            return {
                'soup': soup,
                'disponibilidad': disponibilidad_info,
                'precios': precios_encontrados,
                'contenido_valido': True
            }
            
        except Exception as e:
            print(f"❌ Error analizando contenido: {e}")
            return {
                'soup': None,
                'disponibilidad': {'disponible': False, 'razon': f'Error análisis: {e}'},
                'precios': [],
                'contenido_valido': False
            }
    
    def verificar_disponibilidad_http(self, soup, html_content):
        """Verificar disponibilidad usando análisis de contenido"""
        print("🔍 Verificando disponibilidad...")
        
        text_content = html_content.lower()
        
        # Verificar bloqueos explícitos
        bloqueos = ['no hay disponibilidad', 'sin disponibilidad', 'sold out', 'agotado', 'fully booked']
        for bloqueo in bloqueos:
            if bloqueo in text_content:
                print(f"🚫 Bloqueo: {bloqueo}")
                return {'disponible': False, 'razon': f'Texto: {bloqueo}', 'tipo': 'no_disponible'}
        
        # Buscar indicadores positivos
        indicadores_positivos = 0
        
        # Selectores de elementos de disponibilidad
        selectores_disponibilidad = [
            '.bui-price-display',
            '[data-testid*="price"]',
            '.hprt-table',
            '.roomstable',
            '.sr-hotel__wrapper'
        ]
        
        for selector in selectores_disponibilidad:
            elementos = soup.select(selector)
            if elementos:
                indicadores_positivos += len(elementos)
                print(f"✅ {len(elementos)} elementos: {selector}")
        
        # Textos positivos
        textos_positivos = ['disponible', 'available', 'reservar', 'book', 'habitación', 'room', 'precio', 'price']
        textos_encontrados = sum(1 for texto in textos_positivos if texto in text_content)
        
        print(f"📊 Indicadores positivos: {indicadores_positivos}")
        print(f"📝 Textos positivos: {textos_encontrados}")
        
        # Scoring más permisivo
        score = indicadores_positivos + (textos_encontrados * 2)
        
        if score >= 10:
            return {'disponible': True, 'razon': f'Alta disponibilidad (score: {score})', 'tipo': 'disponible_alta'}
        elif score >= 5:
            return {'disponible': True, 'razon': f'Disponibilidad media (score: {score})', 'tipo': 'disponible_media'}
        elif score >= 2:
            return {'disponible': True, 'razon': f'Disponibilidad baja (score: {score})', 'tipo': 'disponible_baja'}
        else:
            return {'disponible': False, 'razon': f'Score insuficiente: {score}', 'tipo': 'score_bajo'}
    
    def buscar_precios_multiples_metodos(self, soup, html_content):
        """Buscar precios usando múltiples métodos"""
        print("💰 Buscando precios con múltiples métodos...")
        
        precios_encontrados = []
        
        # Método 1: Selectores CSS específicos
        precios_css = self.buscar_precios_css(soup)
        precios_encontrados.extend(precios_css)
        
        # Método 2: Regex en HTML
        precios_regex = self.buscar_precios_regex(html_content)
        precios_encontrados.extend(precios_regex)
        
        # Método 3: Texto visible
        precios_texto = self.buscar_precios_texto(soup)
        precios_encontrados.extend(precios_texto)
        
        # Filtrar y validar precios
        precios_validos = []
        for precio in precios_encontrados:
            if isinstance(precio, (int, float)) and 300 <= precio <= 25000:
                precios_validos.append(precio)
        
        # Eliminar duplicados
        precios_unicos = list(set(precios_validos))
        
        print(f"💰 Precios encontrados: {len(precios_unicos)}")
        for precio in precios_unicos:
            print(f"  💵 ${precio}")
        
        return precios_unicos
    
    def buscar_precios_css(self, soup):
        """Buscar precios usando selectores CSS"""
        selectores = [
            '.bui-price-display__value',
            '.bui-price-display__label',
            '.prco-valign-middle-helper',
            '[data-testid*="price"]',
            '.sr-price-description',
            '.hprt-price-block .bui-price-display__value'
        ]
        
        precios = []
        for selector in selectores:
            try:
                elementos = soup.select(selector)
                for elemento in elementos:
                    texto = elemento.get_text(strip=True)
                    precio = self.extraer_numero_precio(texto)
                    if precio:
                        precios.append(precio)
            except:
                continue
        
        return precios
    
    def buscar_precios_regex(self, html_content):
        """Buscar precios usando regex"""
        patrones = [
            r'\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'MX\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*MXN',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*pesos'
        ]
        
        precios = []
        for patron in patrones:
            matches = re.findall(patron, html_content, re.IGNORECASE)
            for match in matches:
                try:
                    precio = float(match.replace(',', ''))
                    precios.append(precio)
                except:
                    continue
        
        return precios
    
    def buscar_precios_texto(self, soup):
        """Buscar precios en texto visible"""
        try:
            texto_visible = soup.get_text()
            precio = self.extraer_numero_precio(texto_visible)
            return [precio] if precio else []
        except:
            return []
    
    def extraer_numero_precio(self, texto):
        """Extraer número de precio del texto"""
        if not texto or len(texto) > 500:  # Evitar textos muy largos
            return None
        
        # Patrones más específicos
        patrones = [
            r'\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'MX\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*(?:MXN|pesos)'
        ]
        
        for patron in patrones:
            matches = re.findall(patron, texto, re.IGNORECASE)
            for match in matches:
                try:
                    numero = float(match.replace(',', ''))
                    if 300 <= numero <= 25000:  # Rango realista
                        return numero
                except:
                    continue
        
        return None
    
    def scraping_http_principal(self, url, fecha_checkin):
        """Función principal de scraping HTTP"""
        print(f"\n🌐 SCRAPING HTTP DIRECTO INICIADO")
        print(f"📅 Fecha: {fecha_checkin}")
        print(f"🔗 URL: {url[:100]}...")
        print("=" * 80)
        
        try:
            # Navegación previa para establecer contexto
            if not self.simular_navegacion_previa():
                print("⚠️ Navegación previa falló, continuando...")
            
            # Obtener página del hotel
            response = self.obtener_pagina_hotel(url)
            if not response:
                return {
                    'status': 'error_red',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"Error de red - {fecha_checkin}",
                    'razon': 'No se pudo obtener la página'
                }
            
            # Analizar contenido
            analisis = self.analizar_contenido_avanzado(response.text)
            
            if not analisis['contenido_valido']:
                return {
                    'status': 'error_analisis',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"Error análisis - {fecha_checkin}",
                    'razon': 'Contenido no válido'
                }
            
            # Verificar disponibilidad
            disponibilidad = analisis['disponibilidad']
            precios = analisis['precios']
            
            print(f"\n📊 RESULTADO ANÁLISIS:")
            print(f"Disponible: {disponibilidad['disponible']}")
            print(f"Razón: {disponibilidad['razon']}")
            print(f"Precios encontrados: {len(precios)}")
            
            # Seleccionar mejor precio
            if precios:
                # Usar precio más común o mínimo razonable
                from collections import Counter
                contador = Counter(precios)
                precio_final = contador.most_common(1)[0][0]
                
                print(f"✅ PRECIO EXTRAÍDO: ${precio_final}")
                
                return {
                    'status': 'precio_disponible',
                    'price': precio_final,
                    'fecha': fecha_checkin,
                    'mensaje': f"${precio_final} - {fecha_checkin} (HTTP)",
                    'extraido': True,
                    'metodo': 'http_directo',
                    'disponibilidad': disponibilidad
                }
            
            # Sin precios pero con disponibilidad
            elif disponibilidad['disponible']:
                return {
                    'status': 'precio_no_extraible',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"Precio no extraíble - {fecha_checkin}",
                    'razon': 'Hotel disponible pero precio no visible',
                    'disponibilidad': disponibilidad
                }
            
            # Sin disponibilidad
            else:
                return {
                    'status': 'no_disponible',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"No disponible - {fecha_checkin}",
                    'razon': disponibilidad['razon'],
                    'disponibilidad': disponibilidad
                }
                
        except Exception as e:
            print(f"❌ Error en scraping HTTP: {e}")
            return {
                'status': 'error_scraping',
                'price': None,
                'fecha': fecha_checkin,
                'mensaje': f"Error scraping - {fecha_checkin}",
                'razon': str(e)
            }

def probar_scraper_http():
    """Probar scraper HTTP"""
    print("🌐 PROBANDO SCRAPER HTTP DIRECTO")
    print("🎯 Sin navegador - Máxima velocidad")
    print("=" * 80)
    
    try:
        scraper = BookingScraperHTTP()
        
        # URLs de prueba
        base_url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html"
        fechas_prueba = [
            ("2025-08-13", "2025-08-14"),
            ("2025-08-14", "2025-08-15")
        ]
        
        resultados = []
        
        for fecha_checkin, fecha_checkout in fechas_prueba:
            print(f"\n🧪 PROBANDO FECHA: {fecha_checkin}")
            print("-" * 50)
            
            url_completa = f"{base_url}?checkin={fecha_checkin}&checkout={fecha_checkout}"
            resultado = scraper.scraping_http_principal(url_completa, fecha_checkin)
            
            resultados.append(resultado)
            
            print(f"\n📋 RESULTADO {fecha_checkin}:")
            print(f"Status: {resultado['status']}")
            print(f"Precio: {resultado.get('price', 'N/A')}")
            print(f"Mensaje: {resultado.get('mensaje', 'N/A')}")
            
            # Pausa entre requests
            time.sleep(random.uniform(3, 7))
        
        print(f"\n📊 RESUMEN FINAL:")
        print("=" * 50)
        for i, resultado in enumerate(resultados):
            fecha = fechas_prueba[i][0]
            status = resultado['status']
            precio = resultado.get('price', 'N/A')
            print(f"📅 {fecha}: {status} - ${precio}")
        
        return resultados
        
    except Exception as e:
        print(f"❌ Error en pruebas HTTP: {e}")
        return None

if __name__ == "__main__":
    resultados = probar_scraper_http()
    
    if resultados:
        precios_exitosos = [r for r in resultados if r.get('price')]
        print(f"\n🎯 ÉXITO HTTP:")
        print(f"✅ Precios extraídos: {len(precios_exitosos)}/{len(resultados)}")
        
        if precios_exitosos:
            print("💰 Precios HTTP encontrados:")
            for r in precios_exitosos:
                print(f"  - {r['fecha']}: ${r['price']}")
    else:
        print("\n❌ PRUEBAS HTTP FALLARON")
