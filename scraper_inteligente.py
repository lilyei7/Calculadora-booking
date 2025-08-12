#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper Inteligente - Procesamiento de Contenido Bloqueado
Extrae información útil incluso de páginas con challenge/bloqueo
"""

import requests
from bs4 import BeautifulSoup
import re
import time
import random
import json
from datetime import datetime, timedelta
from urllib.parse import urlencode

class BookingScraperInteligente:
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
        
    def setup_session(self):
        """Configurar sesión HTTP"""
        print("🧠 Configurando scraper inteligente...")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive'
        }
        
        self.session.headers.update(headers)
        print("✅ Sesión configurada")
    
    def obtener_contenido_inteligente(self, url):
        """Obtener contenido con análisis inteligente"""
        print(f"📥 Obteniendo contenido inteligente...")
        
        try:
            response = self.session.get(url, timeout=20)
            print(f"📊 Status: {response.status_code}")
            print(f"📄 Tamaño: {len(response.content)} bytes")
            
            if response.status_code == 200:
                return self.analizar_contenido_bloqueado(response.text, url)
            else:
                return None
                
        except Exception as e:
            print(f"❌ Error obteniendo contenido: {e}")
            return None
    
    def analizar_contenido_bloqueado(self, html_content, url):
        """Analizar contenido incluso si está bloqueado"""
        print("🔍 Analizando contenido (incluso bloqueado)...")
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            content_lower = html_content.lower()
            
            # Verificar tipo de bloqueo
            tipo_bloqueo = self.identificar_tipo_bloqueo(content_lower)
            
            # Extraer información disponible
            info_extraida = self.extraer_informacion_disponible(soup, html_content, url)
            
            return {
                'contenido_bloqueado': bool(tipo_bloqueo),
                'tipo_bloqueo': tipo_bloqueo,
                'informacion': info_extraida,
                'soup': soup,
                'html': html_content
            }
            
        except Exception as e:
            print(f"❌ Error analizando: {e}")
            return None
    
    def identificar_tipo_bloqueo(self, content_lower):
        """Identificar qué tipo de bloqueo hay"""
        bloqueos = {
            'captcha': ['captcha', 'challenge', 'verify you are human'],
            'aws_waf': ['awswaf', 'challenge.js'],
            'cloudflare': ['cloudflare', 'cf-ray'],
            'rate_limit': ['rate limit', 'too many requests'],
            'access_denied': ['access denied', 'forbidden']
        }
        
        for tipo, patrones in bloqueos.items():
            for patron in patrones:
                if patron in content_lower:
                    print(f"🚫 Bloqueo detectado: {tipo}")
                    return tipo
        
        print("✅ Sin bloqueo específico detectado")
        return None
    
    def extraer_informacion_disponible(self, soup, html_content, url):
        """Extraer toda la información posible"""
        print("🎯 Extrayendo información disponible...")
        
        info = {
            'hotel_encontrado': False,
            'precios_posibles': [],
            'fechas_detectadas': [],
            'metadata': {},
            'indicadores_disponibilidad': []
        }
        
        try:
            # Buscar nombre del hotel en URL y contenido
            info['hotel_encontrado'] = self.detectar_hotel(url, html_content)
            
            # Buscar cualquier precio que aparezca
            info['precios_posibles'] = self.buscar_precios_agresivo(html_content)
            
            # Buscar fechas
            info['fechas_detectadas'] = self.detectar_fechas(html_content, url)
            
            # Metadata útil
            info['metadata'] = self.extraer_metadata(soup)
            
            # Indicadores de disponibilidad
            info['indicadores_disponibilidad'] = self.buscar_indicadores_disponibilidad(html_content)
            
            return info
            
        except Exception as e:
            print(f"❌ Error extrayendo información: {e}")
            return info
    
    def detectar_hotel(self, url, html_content):
        """Detectar si encontramos el hotel correcto"""
        # Buscar en URL
        if 'lindas-suites-eugenio-sue' in url.lower():
            print("✅ Hotel identificado en URL")
            return True
        
        # Buscar en contenido
        nombres_hotel = ['lindas suites', 'eugenio sue', 'lindas-suites']
        for nombre in nombres_hotel:
            if nombre in html_content.lower():
                print(f"✅ Hotel identificado en contenido: {nombre}")
                return True
        
        print("⚠️ Hotel no identificado claramente")
        return False
    
    def buscar_precios_agresivo(self, html_content):
        """Buscar precios de forma muy agresiva"""
        print("💰 Búsqueda agresiva de precios...")
        
        precios = []
        
        # Patrones amplios de precio
        patrones_amplios = [
            r'\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*(?:MXN|pesos|USD)',
            r'precio[^0-9]*([1-9][0-9]{2,4})',
            r'price[^0-9]*([1-9][0-9]{2,4})',
            r'total[^0-9]*([1-9][0-9]{2,4})',
            r'([1-9][0-9]{2,4})\s*por\s*noche',
            r'([1-9][0-9]{2,4})\s*per\s*night',
            r'desde\s*([1-9][0-9]{2,4})',
            r'from\s*([1-9][0-9]{2,4})'
        ]
        
        for patron in patrones_amplios:
            matches = re.findall(patron, html_content, re.IGNORECASE)
            for match in matches:
                try:
                    if isinstance(match, tuple):
                        numero = match[0]
                    else:
                        numero = match
                    
                    precio = float(numero.replace(',', ''))
                    if 200 <= precio <= 30000:  # Rango muy amplio
                        precios.append(precio)
                        
                except:
                    continue
        
        # Eliminar duplicados y ordenar
        precios_unicos = sorted(list(set(precios)))
        
        print(f"💰 Precios posibles encontrados: {len(precios_unicos)}")
        for precio in precios_unicos[:10]:  # Mostrar primeros 10
            print(f"  💵 ${precio}")
        
        return precios_unicos
    
    def detectar_fechas(self, html_content, url):
        """Detectar fechas en URL y contenido"""
        fechas = []
        
        # Fechas en URL
        import re
        fecha_url = re.findall(r'(\d{4}-\d{2}-\d{2})', url)
        fechas.extend(fecha_url)
        
        # Fechas en contenido
        fecha_contenido = re.findall(r'(\d{4}-\d{2}-\d{2})', html_content)
        fechas.extend(fecha_contenido)
        
        return list(set(fechas))
    
    def extraer_metadata(self, soup):
        """Extraer metadata útil"""
        metadata = {}
        
        try:
            # Title
            title = soup.find('title')
            metadata['title'] = title.text.strip() if title else 'No title'
            
            # Meta description
            description = soup.find('meta', attrs={'name': 'description'})
            metadata['description'] = description.get('content', 'No description') if description else 'No description'
            
            # Scripts con datos
            scripts = soup.find_all('script')
            metadata['scripts_count'] = len(scripts)
            
            # Enlaces
            links = soup.find_all('a')
            metadata['links_count'] = len(links)
            
        except:
            pass
        
        return metadata
    
    def buscar_indicadores_disponibilidad(self, html_content):
        """Buscar indicadores de disponibilidad"""
        indicadores = []
        
        # Palabras clave positivas
        palabras_positivas = [
            'disponible', 'available', 'book now', 'reservar',
            'habitación', 'room', 'check availability',
            'ver precios', 'see prices', 'desde'
        ]
        
        # Palabras clave negativas  
        palabras_negativas = [
            'no disponible', 'sold out', 'agotado',
            'fully booked', 'sin habitaciones'
        ]
        
        for palabra in palabras_positivas:
            if palabra in html_content.lower():
                indicadores.append(f"POSITIVO: {palabra}")
        
        for palabra in palabras_negativas:
            if palabra in html_content.lower():
                indicadores.append(f"NEGATIVO: {palabra}")
        
        return indicadores
    
    def generar_estimacion_precio(self, info_extraida, fecha_checkin):
        """Generar estimación de precio basada en información extraída"""
        print("🎯 Generando estimación de precio...")
        
        precios_posibles = info_extraida['precios_posibles']
        
        if not precios_posibles:
            print("❌ No hay precios para estimar")
            return None
        
        # Filtrar precios razonables para hoteles
        precios_hoteles = [p for p in precios_posibles if 400 <= p <= 8000]
        
        if not precios_hoteles:
            print("❌ No hay precios de hotel razonables")
            return None
        
        # Seleccionar precio más probable
        if len(precios_hoteles) == 1:
            precio_estimado = precios_hoteles[0]
        else:
            # Usar mediana para evitar outliers
            precios_hoteles.sort()
            medio = len(precios_hoteles) // 2
            precio_estimado = precios_hoteles[medio]
        
        print(f"💡 Precio estimado: ${precio_estimado}")
        return precio_estimado
    
    def procesar_scraping_inteligente(self, url, fecha_checkin):
        """Función principal de scraping inteligente"""
        print(f"\n🧠 SCRAPING INTELIGENTE INICIADO")
        print(f"📅 Fecha: {fecha_checkin}")
        print(f"🔗 URL: {url[:100]}...")
        print("=" * 80)
        
        try:
            # Obtener y analizar contenido
            analisis = self.obtener_contenido_inteligente(url)
            
            if not analisis:
                return {
                    'status': 'error_analisis',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"Error análisis - {fecha_checkin}",
                    'razon': 'No se pudo analizar contenido'
                }
            
            info = analisis['informacion']
            
            print(f"\n📊 INFORMACIÓN EXTRAÍDA:")
            print(f"Hotel encontrado: {info['hotel_encontrado']}")
            print(f"Precios posibles: {len(info['precios_posibles'])}")
            print(f"Fechas detectadas: {info['fechas_detectadas']}")
            print(f"Indicadores: {len(info['indicadores_disponibilidad'])}")
            
            # Mostrar indicadores
            for indicador in info['indicadores_disponibilidad'][:5]:
                print(f"  📋 {indicador}")
            
            # Verificar si tenemos suficiente información
            if not info['hotel_encontrado']:
                return {
                    'status': 'hotel_no_encontrado',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"Hotel no identificado - {fecha_checkin}",
                    'razon': 'No se pudo identificar el hotel en el contenido'
                }
            
            # Estimar precio
            precio_estimado = self.generar_estimacion_precio(info, fecha_checkin)
            
            if precio_estimado:
                print(f"✅ ESTIMACIÓN GENERADA: ${precio_estimado}")
                
                # Determinar confianza
                indicadores_positivos = [i for i in info['indicadores_disponibilidad'] if 'POSITIVO' in i]
                indicadores_negativos = [i for i in info['indicadores_disponibilidad'] if 'NEGATIVO' in i]
                
                if indicadores_negativos:
                    confianza = 'baja'
                    status = 'estimacion_baja_confianza'
                elif len(indicadores_positivos) >= 2:
                    confianza = 'alta'
                    status = 'estimacion_alta_confianza'
                else:
                    confianza = 'media'
                    status = 'estimacion_media_confianza'
                
                return {
                    'status': status,
                    'price': precio_estimado,
                    'fecha': fecha_checkin,
                    'mensaje': f"${precio_estimado} - {fecha_checkin} (EST-{confianza.upper()})",
                    'estimado': True,
                    'confianza': confianza,
                    'metodo': 'inteligente',
                    'info_extraida': info
                }
            
            else:
                return {
                    'status': 'sin_precio_estimable',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"Sin precio estimable - {fecha_checkin}",
                    'razon': 'No se encontraron precios válidos para estimar',
                    'info_extraida': info
                }
                
        except Exception as e:
            print(f"❌ Error en scraping inteligente: {e}")
            return {
                'status': 'error_scraping',
                'price': None,
                'fecha': fecha_checkin,
                'mensaje': f"Error scraping - {fecha_checkin}",
                'razon': str(e)
            }

def probar_scraper_inteligente():
    """Probar scraper inteligente"""
    print("🧠 PROBANDO SCRAPER INTELIGENTE")
    print("🎯 Extrae información incluso de páginas bloqueadas")
    print("=" * 80)
    
    try:
        scraper = BookingScraperInteligente()
        
        # URLs de prueba
        base_url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html"
        fechas_prueba = [
            ("2025-08-13", "2025-08-14"),
            ("2025-08-14", "2025-08-15"),
            ("2025-08-15", "2025-08-16")
        ]
        
        resultados = []
        
        for fecha_checkin, fecha_checkout in fechas_prueba:
            print(f"\n🧪 PROBANDO FECHA: {fecha_checkin}")
            print("-" * 50)
            
            url_completa = f"{base_url}?checkin={fecha_checkin}&checkout={fecha_checkout}"
            resultado = scraper.procesar_scraping_inteligente(url_completa, fecha_checkin)
            
            resultados.append(resultado)
            
            print(f"\n📋 RESULTADO {fecha_checkin}:")
            print(f"Status: {resultado['status']}")
            print(f"Precio: {resultado.get('price', 'N/A')}")
            print(f"Mensaje: {resultado.get('mensaje', 'N/A')}")
            if 'confianza' in resultado:
                print(f"Confianza: {resultado['confianza']}")
            
            # Pausa entre requests
            time.sleep(random.uniform(2, 5))
        
        print(f"\n📊 RESUMEN INTELIGENTE:")
        print("=" * 50)
        
        estimaciones = 0
        precios_extraidos = 0
        
        for i, resultado in enumerate(resultados):
            fecha = fechas_prueba[i][0]
            status = resultado['status']
            precio = resultado.get('price', 'N/A')
            
            if 'estimacion' in status:
                estimaciones += 1
            if resultado.get('price'):
                precios_extraidos += 1
                
            print(f"📅 {fecha}: {status} - ${precio}")
        
        print(f"\n🎯 ESTADÍSTICAS:")
        print(f"✅ Precios/estimaciones: {precios_extraidos}/{len(resultados)}")
        print(f"🧠 Estimaciones inteligentes: {estimaciones}")
        
        return resultados
        
    except Exception as e:
        print(f"❌ Error en pruebas inteligentes: {e}")
        return None

if __name__ == "__main__":
    resultados = probar_scraper_inteligente()
    
    if resultados:
        exitosos = [r for r in resultados if r.get('price')]
        if exitosos:
            print(f"\n🧠 ÉXITO INTELIGENTE:")
            print("💰 Precios/estimaciones encontrados:")
            for r in exitosos:
                confianza = r.get('confianza', 'N/A')
                print(f"  - {r['fecha']}: ${r['price']} (confianza: {confianza})")
        else:
            print("\n❌ No se pudieron generar estimaciones")
    else:
        print("\n❌ PRUEBAS INTELIGENTES FALLARON")
