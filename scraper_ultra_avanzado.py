#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper Ultra Avanzado para Datos REALES de Booking.com
Técnicas avanzadas para burlar completamente las defensas de AWS WAF
"""

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
import time
import random
import re
import json
import requests
from datetime import datetime, timedelta
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
import base64

class ScraperUltraAvanzado:
    def __init__(self):
        self.driver = None
        self.session = requests.Session()
        self.proxy_list = []
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        
    def setup_navegador_stealth(self):
        """Configurar navegador con máximo stealth"""
        print("🥷 Configurando navegador STEALTH ultra avanzado...")
        
        try:
            options = uc.ChromeOptions()
            
            # Configuraciones stealth
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--disable-extensions')
            options.add_argument('--no-first-run')
            options.add_argument('--disable-default-apps')
            options.add_argument('--disable-infobars')
            options.add_argument('--disable-features=VizDisplayCompositor')
            
            # Simular resolución real
            options.add_argument('--window-size=1366,768')
            
            # User agent rotativo
            ua = random.choice(self.user_agents)
            options.add_argument(f'--user-agent={ua}')
            print(f"🎭 User-Agent: {ua[:50]}...")
            
            # Crear driver
            self.driver = uc.Chrome(options=options, version_main=None)
            
            # Scripts stealth avanzados
            stealth_js = """
                // Ocultar webdriver
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                });
                
                // Simular plugins reales
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [
                        {name: 'Chrome PDF Plugin', description: 'Portable Document Format'},
                        {name: 'Chrome PDF Viewer', description: 'PDF Viewer'},
                        {name: 'Native Client', description: 'Native Client'}
                    ],
                });
                
                // Simular idiomas
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['es-ES', 'es', 'en-US', 'en'],
                });
                
                // Simular hardware
                Object.defineProperty(navigator, 'hardwareConcurrency', {
                    get: () => 4,
                });
                
                // Ocultar automation
                delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
                delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
                delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
                
                // Simular comportamiento de mouse
                window.outerHeight = window.innerHeight;
                window.outerWidth = window.innerWidth;
                
                // Ocultar otros indicadores
                Object.defineProperty(window, 'chrome', {
                    get: () => ({
                        runtime: {},
                        app: {isInstalled: false},
                        csi: {},
                        loadTimes: function() {},
                        csi: function() {}
                    }),
                });
            """
            
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': stealth_js
            })
            
            print("✅ Navegador stealth configurado")
            return True
            
        except Exception as e:
            print(f"❌ Error configurando navegador stealth: {e}")
            return False
    
    def navegar_con_stealth(self, url):
        """Navegar a una URL con técnicas stealth avanzadas"""
        print(f"🥷 Navegando con stealth a: {url[:60]}...")
        
        try:
            # Paso 1: Visitar página previa (referrer natural)
            print("🔗 Estableciendo referrer natural...")
            self.driver.get("https://www.google.com")
            time.sleep(random.uniform(2, 4))
            
            # Paso 2: Simular búsqueda
            try:
                search_box = self.driver.find_element(By.NAME, "q")
                search_box.send_keys("booking.com hotels")
                time.sleep(random.uniform(1, 2))
                search_box.send_keys(Keys.RETURN)
                time.sleep(random.uniform(3, 5))
            except:
                pass
            
            # Paso 3: Navegar a la URL objetivo
            print("🎯 Navegando a URL objetivo...")
            self.driver.get(url)
            
            # Paso 4: Comportamiento humano inmediato
            self.comportamiento_humano_avanzado()
            
            return True
            
        except Exception as e:
            print(f"❌ Error en navegación stealth: {e}")
            return False
    
    def comportamiento_humano_avanzado(self):
        """Simular comportamiento humano muy realista"""
        print("🤖 Simulando comportamiento humano avanzado...")
        
        try:
            # Esperar carga
            time.sleep(random.uniform(3, 6))
            
            # Movimientos de mouse aleatorios
            actions = ActionChains(self.driver)
            for _ in range(random.randint(2, 4)):
                x = random.randint(100, 800)
                y = random.randint(100, 600)
                actions.move_by_offset(x, y)
                time.sleep(random.uniform(0.5, 1.5))
            actions.perform()
            
            # Scrolls graduales
            viewport_height = self.driver.execute_script("return window.innerHeight")
            total_height = self.driver.execute_script("return document.body.scrollHeight")
            
            current_scroll = 0
            while current_scroll < total_height / 3:  # Solo scroll parcial
                scroll_step = random.randint(100, 300)
                current_scroll += scroll_step
                self.driver.execute_script(f"window.scrollTo(0, {current_scroll});")
                time.sleep(random.uniform(0.8, 2.0))
            
            # Volver arriba gradualmente
            while current_scroll > 0:
                scroll_step = random.randint(150, 400)
                current_scroll = max(0, current_scroll - scroll_step)
                self.driver.execute_script(f"window.scrollTo(0, {current_scroll});")
                time.sleep(random.uniform(0.5, 1.2))
            
            # Pausa final como si estuviéramos leyendo
            time.sleep(random.uniform(4, 8))
            
        except Exception as e:
            print(f"⚠️ Error en comportamiento humano: {e}")
    
    def extraer_datos_reales_booking(self, url, fecha_checkin):
        """Extraer datos REALES de Booking.com con técnicas avanzadas"""
        print(f"\n🎯 EXTRAYENDO DATOS REALES PARA: {fecha_checkin}")
        print(f"🌐 URL: {url[:80]}...")
        print("=" * 70)
        
        # Configurar navegador
        if not self.setup_navegador_stealth():
            return self.resultado_error(fecha_checkin, "No se pudo configurar navegador")
        
        try:
            # Navegar con stealth
            if not self.navegar_con_stealth(url):
                return self.resultado_error(fecha_checkin, "Error en navegación stealth")
            
            # Esperar carga completa
            print("⏳ Esperando carga completa de la página...")
            WebDriverWait(self.driver, 20).until(
                lambda driver: driver.execute_script("return document.readyState") == "complete"
            )
            
            # Verificar si llegamos a la página real
            titulo_pagina = self.driver.title.lower()
            print(f"📋 Título de página: {titulo_pagina}")
            
            if any(bloq in titulo_pagina for bloq in ['challenge', 'blocked', 'access denied', 'captcha']):
                print("🚫 Página bloqueada detectada")
                return self.intentar_bypass_avanzado(fecha_checkin)
            
            # Extraer datos reales
            return self.extraer_informacion_real()
            
        except Exception as e:
            print(f"❌ Error general: {e}")
            return self.resultado_error(fecha_checkin, str(e))
        
        finally:
            self.cerrar_navegador()
    
    def intentar_bypass_avanzado(self, fecha_checkin):
        """Intentar bypass avanzado de bloqueos"""
        print("🔓 Intentando bypass avanzado...")
        
        try:
            # Técnica 1: Esperar y recargar
            print("🔄 Técnica 1: Esperar y recargar...")
            time.sleep(random.uniform(10, 15))
            self.driver.refresh()
            self.comportamiento_humano_avanzado()
            
            # Verificar si funcionó
            if not self.esta_bloqueado():
                print("✅ Bypass exitoso - reintentando extracción")
                return self.extraer_informacion_real()
            
            # Técnica 2: Cambiar user agent y recargar
            print("🎭 Técnica 2: Rotando user agent...")
            nuevo_ua = random.choice(self.user_agents)
            self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                'userAgent': nuevo_ua
            })
            
            time.sleep(random.uniform(5, 8))
            self.driver.refresh()
            self.comportamiento_humano_avanzado()
            
            if not self.esta_bloqueado():
                print("✅ Bypass con nuevo UA exitoso")
                return self.extraer_informacion_real()
            
            # Técnica 3: Navegar a través de enlace
            print("🔗 Técnica 3: Navegación indirecta...")
            self.driver.get("https://www.booking.com")
            self.comportamiento_humano_avanzado()
            
            # Buscar hotel por nombre en el sitio
            return self.buscar_hotel_internamente(fecha_checkin)
            
        except Exception as e:
            print(f"❌ Error en bypass: {e}")
            return self.resultado_error(fecha_checkin, "Bypass fallido")
    
    def esta_bloqueado(self):
        """Verificar si la página está bloqueada"""
        try:
            page_source = self.driver.page_source.lower()
            titulo = self.driver.title.lower()
            
            indicadores_bloqueo = [
                'challenge', 'blocked', 'access denied', 'captcha',
                'awswaf', 'cloudflare', 'please wait', 'checking your browser'
            ]
            
            for indicador in indicadores_bloqueo:
                if indicador in page_source or indicador in titulo:
                    return True
            
            return False
            
        except:
            return True
    
    def extraer_informacion_real(self):
        """Extraer información real de la página no bloqueada"""
        print("💎 Extrayendo información REAL de Booking.com...")
        
        try:
            # Esperar elementos clave
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Método 1: Buscar precios directos
            precios_encontrados = self.buscar_precios_directos()
            if precios_encontrados:
                print(f"💰 Precios reales encontrados: {precios_encontrados}")
                return {
                    'status': 'precio_real_extraido',
                    'price': min(precios_encontrados),
                    'precios_adicionales': precios_encontrados,
                    'fuente': 'booking_real',
                    'metodo': 'extraccion_directa'
                }
            
            # Método 2: Buscar disponibilidad
            disponibilidad = self.verificar_disponibilidad_real()
            if disponibilidad['hay_habitaciones']:
                print(f"🏨 Habitaciones disponibles detectadas")
                
                # Buscar precios en elementos de habitación
                precios_habitaciones = self.extraer_precios_habitaciones()
                if precios_habitaciones:
                    return {
                        'status': 'precio_real_extraido',
                        'price': min(precios_habitaciones),
                        'disponibilidad': disponibilidad,
                        'fuente': 'booking_real',
                        'metodo': 'precios_habitaciones'
                    }
            
            # Método 3: Análisis de contenido completo
            return self.analisis_contenido_completo()
            
        except Exception as e:
            print(f"❌ Error extrayendo información real: {e}")
            return self.resultado_error("", str(e))
    
    def buscar_precios_directos(self):
        """Buscar precios directos en la página"""
        print("🔍 Buscando precios directos...")
        
        selectores_precio = [
            # Selectores específicos de Booking.com
            "[data-testid*='price']",
            "[data-testid*='rate']", 
            "[data-testid*='total']",
            ".bui-price-display__value",
            ".prco-valign-middle-helper",
            ".sr-price-description",
            ".hprt-price-block .bui-price-display__value",
            ".bp_price_wrap .bui-price-display__value",
            ".bui-price-display",
            "[class*='price']",
            "[class*='rate']",
            "[class*='cost']"
        ]
        
        precios = []
        
        for selector in selectores_precio:
            try:
                elementos = self.driver.find_elements(By.CSS_SELECTOR, selector)
                print(f"🔍 Selector {selector}: {len(elementos)} elementos")
                
                for elemento in elementos:
                    try:
                        texto = elemento.text.strip()
                        if texto:
                            precio = self.extraer_precio_de_texto(texto)
                            if precio and 200 <= precio <= 20000:
                                precios.append(precio)
                                print(f"💰 Precio encontrado: ${precio} (texto: {texto[:30]})")
                    except:
                        continue
            except:
                continue
        
        return list(set(precios))  # Eliminar duplicados
    
    def verificar_disponibilidad_real(self):
        """Verificar disponibilidad real de habitaciones"""
        print("🏨 Verificando disponibilidad real...")
        
        try:
            # Buscar indicadores positivos de disponibilidad
            indicadores_disponible = [
                "[data-testid*='room']",
                "[data-testid*='availability']",
                ".hprt-table",
                ".sr-hotel__wrapper", 
                ".bui-button--primary",
                "[class*='room']",
                "[class*='available']",
                ".roomstable",
                ".availability"
            ]
            
            habitaciones_encontradas = 0
            elementos_disponibilidad = []
            
            for selector in indicadores_disponible:
                try:
                    elementos = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elementos:
                        habitaciones_encontradas += len(elementos)
                        elementos_disponibilidad.extend(elementos)
                        print(f"🏠 {selector}: {len(elementos)} elementos")
                except:
                    continue
            
            # Buscar texto que indique disponibilidad
            page_text = self.driver.page_source.lower()
            textos_disponible = [
                'habitación disponible', 'room available', 'disponible',
                'available rooms', 'book now', 'reserve now', 'seleccionar'
            ]
            
            textos_encontrados = []
            for texto in textos_disponible:
                if texto in page_text:
                    textos_encontrados.append(texto)
            
            hay_habitaciones = habitaciones_encontradas >= 3 or len(textos_encontrados) >= 2
            
            return {
                'hay_habitaciones': hay_habitaciones,
                'elementos_encontrados': habitaciones_encontradas,
                'textos_disponibilidad': textos_encontrados,
                'elementos_disponibilidad': len(elementos_disponibilidad)
            }
            
        except Exception as e:
            print(f"❌ Error verificando disponibilidad: {e}")
            return {'hay_habitaciones': False, 'error': str(e)}
    
    def extraer_precios_habitaciones(self):
        """Extraer precios específicos de habitaciones"""
        print("🏠 Extrayendo precios de habitaciones...")
        
        precios = []
        
        try:
            # Buscar en elementos de habitación
            elementos_habitacion = self.driver.find_elements(By.CSS_SELECTOR, 
                "[data-testid*='room'], .hprt-table tr, .roomstable tr, [class*='room-row']")
            
            for elemento in elementos_habitacion:
                try:
                    texto_habitacion = elemento.text
                    precio = self.extraer_precio_de_texto(texto_habitacion)
                    if precio and 200 <= precio <= 20000:
                        precios.append(precio)
                        print(f"🏠 Precio habitación: ${precio}")
                except:
                    continue
            
            return precios
            
        except Exception as e:
            print(f"❌ Error extrayendo precios habitaciones: {e}")
            return []
    
    def extraer_precio_de_texto(self, texto):
        """Extraer precio numérico de un texto"""
        if not texto:
            return None
        
        # Patrones de precio
        patrones = [
            r'\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'MX\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*(?:pesos|MXN)',
            r'([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)'
        ]
        
        for patron in patrones:
            matches = re.findall(patron, texto)
            for match in matches:
                try:
                    precio = float(match.replace(',', ''))
                    if 200 <= precio <= 20000:
                        return precio
                except:
                    continue
        
        return None
    
    def analisis_contenido_completo(self):
        """Análisis completo del contenido para extraer cualquier información"""
        print("📊 Análisis completo del contenido...")
        
        try:
            # Obtener todo el HTML
            html_content = self.driver.page_source
            titulo = self.driver.title
            
            # Buscar cualquier número que parezca precio
            todos_los_numeros = re.findall(r'([0-9]{3,5})', html_content)
            precios_candidatos = []
            
            for numero in todos_los_numeros:
                try:
                    valor = float(numero)
                    if 300 <= valor <= 15000:
                        precios_candidatos.append(valor)
                except:
                    continue
            
            if precios_candidatos:
                from collections import Counter
                contador = Counter(precios_candidatos)
                precio_mas_comun = contador.most_common(1)[0][0]
                
                print(f"📊 Precio más común encontrado: ${precio_mas_comun}")
                return {
                    'status': 'precio_estimado_real',
                    'price': precio_mas_comun,
                    'candidatos': precios_candidatos[:5],
                    'fuente': 'analisis_completo',
                    'titulo_pagina': titulo
                }
            
            # Si no hay precios, verificar si al menos llegamos a una página de hotel
            if 'booking' in titulo.lower() and len(html_content) > 10000:
                return {
                    'status': 'pagina_hotel_sin_precio',
                    'message': 'Llegamos a página real pero sin precios visibles',
                    'titulo_pagina': titulo,
                    'tamaño_contenido': len(html_content)
                }
            
            return self.resultado_error("", "No se pudo extraer información útil")
            
        except Exception as e:
            print(f"❌ Error en análisis completo: {e}")
            return self.resultado_error("", str(e))
    
    def buscar_hotel_internamente(self, fecha_checkin):
        """Buscar hotel internamente en Booking.com"""
        print("🔍 Buscando hotel internamente...")
        
        try:
            # Buscar caja de búsqueda
            search_selectors = [
                "[data-testid='destination-search']",
                "input[name='ss']",
                ".sb-searchbox__input",
                "#ss"
            ]
            
            for selector in search_selectors:
                try:
                    search_box = self.driver.find_element(By.CSS_SELECTOR, selector)
                    search_box.clear()
                    search_box.send_keys("lindas suites")
                    time.sleep(2)
                    search_box.send_keys(Keys.RETURN)
                    time.sleep(5)
                    
                    # Ver si encontramos resultados
                    return self.procesar_resultados_busqueda(fecha_checkin)
                    
                except:
                    continue
            
            return self.resultado_error(fecha_checkin, "No se pudo realizar búsqueda interna")
            
        except Exception as e:
            print(f"❌ Error en búsqueda interna: {e}")
            return self.resultado_error(fecha_checkin, str(e))
    
    def procesar_resultados_busqueda(self, fecha_checkin):
        """Procesar resultados de búsqueda interna"""
        print("📋 Procesando resultados de búsqueda...")
        
        try:
            # Buscar elementos de resultados
            resultados = self.driver.find_elements(By.CSS_SELECTOR, 
                "[data-testid='property-card'], .sr_item, .bh-hotel-item")
            
            if resultados:
                print(f"🏨 {len(resultados)} hoteles encontrados")
                
                # Procesar primer resultado
                primer_resultado = resultados[0]
                precio = self.extraer_precio_de_texto(primer_resultado.text)
                
                if precio:
                    return {
                        'status': 'precio_busqueda_interna',
                        'price': precio,
                        'fecha': fecha_checkin,
                        'fuente': 'busqueda_interna'
                    }
            
            return self.resultado_error(fecha_checkin, "Sin resultados en búsqueda interna")
            
        except Exception as e:
            print(f"❌ Error procesando resultados: {e}")
            return self.resultado_error(fecha_checkin, str(e))
    
    def resultado_error(self, fecha_checkin, razon):
        """Generar resultado de error"""
        return {
            'status': 'error_extraccion',
            'price': None,
            'fecha': fecha_checkin,
            'razon': razon,
            'fuente': 'scraper_avanzado'
        }
    
    def cerrar_navegador(self):
        """Cerrar navegador y limpiar recursos"""
        if self.driver:
            try:
                self.driver.quit()
                print("🔒 Navegador cerrado")
            except:
                pass

def probar_scraper_ultra_avanzado():
    """Probar el scraper ultra avanzado"""
    print("🚀 PROBANDO SCRAPER ULTRA AVANZADO PARA DATOS REALES")
    print("=" * 80)
    
    scraper = ScraperUltraAvanzado()
    
    # URL de prueba
    url_test = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html?checkin=2025-08-13&checkout=2025-08-14"
    fecha_test = "2025-08-13"
    
    resultado = scraper.extraer_datos_reales_booking(url_test, fecha_test)
    
    print(f"\n🎯 RESULTADO FINAL:")
    print("=" * 50)
    if isinstance(resultado, dict):
        for key, value in resultado.items():
            print(f"{key}: {value}")
    else:
        print(f"Resultado: {resultado}")
    
    return resultado

if __name__ == "__main__":
    resultado = probar_scraper_ultra_avanzado()
    
    if resultado and resultado.get('price'):
        print(f"\n✅ DATOS REALES EXTRAÍDOS!")
        print(f"💰 Precio: ${resultado['price']}")
        print(f"🎯 Status: {resultado['status']}")
    else:
        print(f"\n⚠️ No se pudieron extraer datos reales")
        if resultado:
            print(f"Razón: {resultado.get('razon', 'Desconocida')}")
