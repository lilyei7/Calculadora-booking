#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper Ultra Robusto con Detección Avanzada de Disponibilidad
Mejora significativa en la identificación de precios y disponibilidad
"""

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.action_chains import ActionChains
import time
import random
import re
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

class BookingScraperUltraRobusto:
    def __init__(self):
        self.driver = None
        self.setup_driver()
        
    def setup_driver(self):
        """Configurar Chrome con máxima robustez"""
        print("🤖 Configurando navegador ultra robusto...")
        
        try:
            # Opciones optimizadas para máxima detección
            options = uc.ChromeOptions()
            
            # Headless pero con perfil completo
            options.add_argument('--headless=new')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--window-size=1920,1080')
            
            # User agents rotativos
            user_agents = [
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            ]
            
            options.add_argument(f'--user-agent={random.choice(user_agents)}')
            
            # Configuraciones adicionales para máximo realismo
            options.add_argument('--disable-web-security')
            options.add_argument('--allow-running-insecure-content')
            options.add_argument('--disable-features=VizDisplayCompositor')
            
            try:
                self.driver = uc.Chrome(options=options, version_main=None)
                print("✅ Undetected Chrome configurado")
            except:
                # Fallback a Chrome estándar
                from selenium import webdriver
                from selenium.webdriver.chrome.options import Options
                
                chrome_options = Options()
                chrome_options.add_argument('--headless')
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--window-size=1920,1080')
                chrome_options.add_argument(f'--user-agent={random.choice(user_agents)}')
                
                self.driver = webdriver.Chrome(options=chrome_options)
                print("✅ Chrome estándar configurado")
            
            # Scripts anti-detección
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
            self.driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['es-ES', 'es', 'en-US', 'en']})")
            
            return True
            
        except Exception as e:
            print(f"❌ Error configurando navegador: {e}")
            return False
    
    def comportamiento_super_humano(self):
        """Comportamiento súper realista"""
        # Pausa variable más larga
        tiempo_pausa = random.uniform(3, 8)
        print(f"⏱️ Comportamiento humano: {tiempo_pausa:.1f}s")
        time.sleep(tiempo_pausa)
        
        try:
            # Múltiples scrolls como humano real
            for _ in range(random.randint(2, 4)):
                scroll_amount = random.randint(300, 1000)
                self.driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
                time.sleep(random.uniform(0.8, 2.0))
            
            # Scroll hacia arriba
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(random.uniform(1.0, 2.5))
            
            # Mover mouse simulado
            try:
                actions = ActionChains(self.driver)
                body = self.driver.find_element(By.TAG_NAME, "body")
                actions.move_to_element_with_offset(body, 
                    random.randint(100, 800), 
                    random.randint(100, 600)).perform()
                time.sleep(random.uniform(0.5, 1.5))
            except:
                pass
        except:
            pass
    
    def verificar_disponibilidad_avanzada(self):
        """Verificación ultra robusta de disponibilidad"""
        print("🔍 Verificación avanzada de disponibilidad...")
        
        # Esperar más tiempo para carga completa
        time.sleep(5)
        
        try:
            # Obtener HTML completo
            html_content = self.driver.page_source
            soup = BeautifulSoup(html_content, 'html.parser')
            page_text = html_content.lower()
            
            print(f"📄 Tamaño de página: {len(html_content)} caracteres")
            
            # === VERIFICACIÓN NIVEL 1: BLOQUEOS ===
            bloqueos = [
                'captcha', 'blocked', 'access denied', 'challenge',
                'awswafcookiedomainlist', 'challenge.js', 'bot detection'
            ]
            
            for bloqueo in bloqueos:
                if bloqueo in page_text:
                    print(f"🚫 BLOQUEO DETECTADO: {bloqueo}")
                    return {
                        'disponible': False,
                        'razon': f'Página bloqueada: {bloqueo}',
                        'tipo': 'bloqueo'
                    }
            
            # === VERIFICACIÓN NIVEL 2: DISPONIBILIDAD NEGATIVA ===
            no_disponible_patrones = [
                r'no\s+hay\s+disponibilidad',
                r'sin\s+disponibilidad',
                r'sold\s+out',
                r'no\s+rooms?\s+available',
                r'completamente\s+reservado',
                r'agotado',
                r'no\s+vacancy',
                r'fully\s+booked',
                r'no\s+tenemos\s+habitaciones',
                r'todas\s+las\s+habitaciones\s+están\s+ocupadas'
            ]
            
            for patron in no_disponible_patrones:
                if re.search(patron, page_text, re.IGNORECASE):
                    print(f"🚫 NO DISPONIBLE: {patron}")
                    return {
                        'disponible': False,
                        'razon': f'Texto encontrado: {patron}',
                        'tipo': 'no_disponible'
                    }
            
            # === VERIFICACIÓN NIVEL 3: ELEMENTOS POSITIVOS ===
            elementos_positivos = 0
            
            # Selectores de disponibilidad
            selectores_disponibilidad = [
                "[data-testid*='availability']",
                "[data-testid*='price']",
                "[data-testid*='room']", 
                "[data-testid*='rate']",
                ".bui-price-display",
                ".prco-valign-middle-helper",
                ".hprt-table",
                ".sr-hotel__wrapper",
                ".bui-button--primary",
                ".hprt-cheapest-block",
                ".hprt-price-block",
                ".roomstable",
                ".sr-price-description"
            ]
            
            for selector in selectores_disponibilidad:
                try:
                    elementos = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elementos:
                        elementos_positivos += len(elementos)
                        print(f"✅ {len(elementos)} elementos: {selector}")
                except:
                    continue
            
            # Verificar texto positivo
            textos_positivos = [
                'habitación disponible', 'room available', 'disponible',
                'available', 'reservar', 'book now', 'seleccionar',
                'elegir habitación', 'choose room', 'reserve now',
                'ver habitaciones', 'see rooms', 'check availability',
                'precio por noche', 'price per night', 'desde',
                'starting from', 'incluye', 'includes'
            ]
            
            textos_encontrados = 0
            for texto in textos_positivos:
                if texto in page_text:
                    textos_encontrados += 1
            
            print(f"📊 Elementos positivos: {elementos_positivos}")
            print(f"📝 Textos positivos: {textos_encontrados}")
            
            # === VERIFICACIÓN NIVEL 4: ANÁLISIS DE PRECIOS ===
            precios_detectados = self.detectar_precios_en_pagina(page_text)
            print(f"💰 Precios detectados: {len(precios_detectados)}")
            
            # === DECISIÓN FINAL ===
            puntuacion_disponibilidad = elementos_positivos + (textos_encontrados * 2) + (len(precios_detectados) * 3)
            print(f"🎯 Puntuación de disponibilidad: {puntuacion_disponibilidad}")
            
            # Criterios más flexibles
            if puntuacion_disponibilidad >= 15:
                return {
                    'disponible': True,
                    'razon': f'Alta disponibilidad detectada (score: {puntuacion_disponibilidad})',
                    'tipo': 'disponible_alta',
                    'elementos': elementos_positivos,
                    'textos': textos_encontrados,
                    'precios': len(precios_detectados)
                }
            elif puntuacion_disponibilidad >= 8:
                return {
                    'disponible': True,
                    'razon': f'Disponibilidad probable (score: {puntuacion_disponibilidad})',
                    'tipo': 'disponible_media',
                    'elementos': elementos_positivos,
                    'textos': textos_encontrados,
                    'precios': len(precios_detectados)
                }
            elif puntuacion_disponibilidad >= 3:
                return {
                    'disponible': True,
                    'razon': f'Disponibilidad baja pero detectable (score: {puntuacion_disponibilidad})',
                    'tipo': 'disponible_baja',
                    'elementos': elementos_positivos,
                    'textos': textos_encontrados,
                    'precios': len(precios_detectados)
                }
            else:
                return {
                    'disponible': False,
                    'razon': f'Disponibilidad insuficiente (score: {puntuacion_disponibilidad})',
                    'tipo': 'no_disponible_score',
                    'elementos': elementos_positivos,
                    'textos': textos_encontrados,
                    'precios': len(precios_detectados)
                }
                
        except Exception as e:
            print(f"⚠️ Error en verificación: {e}")
            return {
                'disponible': False,
                'razon': f'Error en verificación: {str(e)}',
                'tipo': 'error'
            }
    
    def detectar_precios_en_pagina(self, page_text):
        """Detectar todos los precios en la página"""
        patrones_precio = [
            r'\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'MX\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*pesos',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*MXN'
        ]
        
        precios = []
        for patron in patrones_precio:
            matches = re.findall(patron, page_text, re.IGNORECASE)
            for match in matches:
                try:
                    precio = float(match.replace(',', ''))
                    if 300 <= precio <= 25000:  # Rango más amplio
                        precios.append(precio)
                except:
                    continue
        
        return list(set(precios))  # Eliminar duplicados
    
    def extraer_precio_ultra_robusto(self):
        """Extracción de precio con máxima robustez"""
        print("💰 Extracción ultra robusta de precios...")
        
        # Esperar carga adicional
        time.sleep(3)
        
        # Lista de todos los métodos posibles
        metodos_extraccion = [
            self.extraer_precio_data_testid_avanzado,
            self.extraer_precio_clases_booking,
            self.extraer_precio_xpath_avanzado,
            self.extraer_precio_texto_visible,
            self.extraer_precio_regex_page_source,
            self.extraer_precio_elementos_genericos
        ]
        
        precios_encontrados = []
        
        for i, metodo in enumerate(metodos_extraccion, 1):
            try:
                print(f"🔍 Método {i}: {metodo.__name__}")
                precio = metodo()
                if precio and isinstance(precio, (int, float)) and precio > 0:
                    precios_encontrados.append(precio)
                    print(f"✅ Precio {i}: ${precio}")
                else:
                    print(f"❌ Método {i}: Sin resultado válido")
            except Exception as e:
                print(f"❌ Método {i} error: {e}")
        
        if precios_encontrados:
            # Elegir el precio más común o el mínimo razonable
            from collections import Counter
            contador = Counter(precios_encontrados)
            precio_final = contador.most_common(1)[0][0]
            print(f"🎯 PRECIO FINAL SELECCIONADO: ${precio_final}")
            return precio_final
        
        print("❌ No se pudo extraer precio con ningún método")
        return None
    
    def extraer_precio_data_testid_avanzado(self):
        """Método 1: Data-testid avanzado"""
        selectores = [
            "[data-testid*='price']",
            "[data-testid*='rate']", 
            "[data-testid*='total']",
            "[data-testid*='amount']",
            "[data-testid*='cost']"
        ]
        
        for selector in selectores:
            try:
                elementos = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elemento in elementos:
                    texto = elemento.text.strip()
                    precio = self.extraer_numero_precio_robusto(texto)
                    if precio:
                        return precio
            except:
                continue
        return None
    
    def extraer_precio_clases_booking(self):
        """Método 2: Clases específicas de Booking"""
        selectores = [
            ".bui-price-display__value",
            ".bui-price-display__label", 
            ".prco-valign-middle-helper",
            ".sr-price-description",
            ".bp_price_wrap .bui-price-display__value",
            ".hprt-price-block .bui-price-display__value",
            ".bui-price-display",
            ".sr-price-wrap",
            ".hprt-cheapest-block"
        ]
        
        for selector in selectores:
            try:
                elementos = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elemento in elementos:
                    texto = elemento.text.strip()
                    precio = self.extraer_numero_precio_robusto(texto)
                    if precio:
                        return precio
            except:
                continue
        return None
    
    def extraer_precio_xpath_avanzado(self):
        """Método 3: XPath avanzado"""
        xpaths = [
            "//span[contains(text(), '$')]",
            "//div[contains(text(), '$')]",
            "//span[contains(text(), 'MX')]",
            "//div[contains(text(), 'peso')]",
            "//*[contains(@class, 'price')]",
            "//*[contains(@id, 'price')]"
        ]
        
        for xpath in xpaths:
            try:
                elementos = self.driver.find_elements(By.XPATH, xpath)
                for elemento in elementos:
                    texto = elemento.text.strip()
                    precio = self.extraer_numero_precio_robusto(texto)
                    if precio:
                        return precio
            except:
                continue
        return None
    
    def extraer_precio_texto_visible(self):
        """Método 4: Texto visible en pantalla"""
        try:
            body = self.driver.find_element(By.TAG_NAME, "body")
            texto_completo = body.text
            return self.extraer_numero_precio_robusto(texto_completo)
        except:
            return None
    
    def extraer_precio_regex_page_source(self):
        """Método 5: Regex en código fuente"""
        try:
            page_source = self.driver.page_source
            precios = self.detectar_precios_en_pagina(page_source)
            if precios:
                return min(precios)  # Precio mínimo
        except:
            pass
        return None
    
    def extraer_precio_elementos_genericos(self):
        """Método 6: Elementos genéricos"""
        try:
            # Buscar todos los elementos que podrían contener precios
            elementos = self.driver.find_elements(By.XPATH, "//*[text()]")
            
            for elemento in elementos:
                try:
                    texto = elemento.text.strip()
                    if any(indicador in texto.lower() for indicador in ['$', 'mxn', 'peso', 'price']):
                        precio = self.extraer_numero_precio_robusto(texto)
                        if precio:
                            return precio
                except:
                    continue
        except:
            pass
        return None
    
    def extraer_numero_precio_robusto(self, texto):
        """Extracción robusta de número de precio"""
        if not texto or len(texto) > 200:  # Evitar textos muy largos
            return None
        
        # Patrones más específicos
        patrones = [
            r'\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'MX\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*MXN',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*pesos'
        ]
        
        for patron in patrones:
            matches = re.findall(patron, texto, re.IGNORECASE)
            for match in matches:
                try:
                    numero = float(match.replace(',', ''))
                    if 300 <= numero <= 25000:  # Rango realista ampliado
                        return numero
                except:
                    continue
        
        return None
    
    def extraer_precio_booking_ultra_robusto(self, url, fecha_checkin):
        """Función principal ultra robusta"""
        print(f"\n🎯 SCRAPING ULTRA ROBUSTO INICIADO")
        print(f"📅 Fecha: {fecha_checkin}")
        print(f"🌐 URL: {url[:100]}...")
        print("=" * 80)
        
        try:
            # Navegar con reintentos
            for intento in range(3):
                try:
                    print(f"🚀 Navegando (intento {intento + 1})...")
                    self.driver.get(url)
                    break
                except Exception as e:
                    print(f"⚠️ Error navegación intento {intento + 1}: {e}")
                    if intento == 2:
                        raise
                    time.sleep(5)
            
            # Comportamiento humano extendido
            self.comportamiento_super_humano()
            
            # Esperar carga completa
            print("⏳ Esperando carga completa...")
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Verificación de disponibilidad
            disponibilidad = self.verificar_disponibilidad_avanzada()
            
            print(f"\n📊 RESULTADO DISPONIBILIDAD:")
            print(f"Disponible: {disponibilidad['disponible']}")
            print(f"Razón: {disponibilidad['razon']}")
            print(f"Tipo: {disponibilidad['tipo']}")
            
            if not disponibilidad['disponible'] and disponibilidad['tipo'] in ['bloqueo', 'no_disponible']:
                return {
                    'status': 'no_disponible',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"No disponible - {fecha_checkin}",
                    'razon': disponibilidad['razon'],
                    'tipo': disponibilidad['tipo']
                }
            
            # Intentar extraer precio incluso con disponibilidad baja
            print(f"\n💰 INICIANDO EXTRACCIÓN DE PRECIO...")
            precio = self.extraer_precio_ultra_robusto()
            
            if precio and precio > 0:
                print(f"✅ PRECIO EXTRAÍDO EXITOSAMENTE: ${precio}")
                return {
                    'status': 'precio_disponible',
                    'price': precio,
                    'fecha': fecha_checkin,
                    'mensaje': f"${precio} - {fecha_checkin} (REAL)",
                    'extraido': True,
                    'metodo': 'ultra_robusto',
                    'disponibilidad': disponibilidad
                }
            else:
                # Si hay indicios de disponibilidad pero no precio, marcar como extraíble
                if disponibilidad['disponible']:
                    print("⚠️ Hotel disponible pero precio no extraíble")
                    return {
                        'status': 'precio_no_extraible',
                        'price': None,
                        'fecha': fecha_checkin,
                        'mensaje': f"Precio no extraíble - {fecha_checkin}",
                        'razon': 'Hotel disponible pero precio no visible',
                        'disponibilidad': disponibilidad
                    }
                else:
                    print("🚫 Sin disponibilidad confirmada")
                    return {
                        'status': 'no_disponible',
                        'price': None,
                        'fecha': fecha_checkin,
                        'mensaje': f"No disponible - {fecha_checkin}",
                        'razon': disponibilidad['razon'],
                        'disponibilidad': disponibilidad
                    }
                    
        except Exception as e:
            print(f"❌ Error en scraping ultra robusto: {e}")
            return {
                'status': 'error_scraping',
                'price': None,
                'fecha': fecha_checkin,
                'mensaje': f"Error scraping - {fecha_checkin}",
                'razon': str(e)
            }
    
    def cerrar(self):
        """Cerrar navegador"""
        if self.driver:
            try:
                self.driver.quit()
                print("🔒 Navegador cerrado")
            except:
                pass

def probar_scraper_ultra_robusto():
    """Probar con fechas específicas problemáticas"""
    print("🚀 PROBANDO SCRAPER ULTRA ROBUSTO")
    print("🎯 Verificando fechas 13-14 agosto específicamente")
    print("=" * 80)
    
    scraper = None
    try:
        scraper = BookingScraperUltraRobusto()
        
        if not scraper.driver:
            print("❌ No se pudo inicializar navegador")
            return
        
        # URLs de prueba para fechas problemáticas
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
            resultado = scraper.extraer_precio_booking_ultra_robusto(url_completa, fecha_checkin)
            
            resultados.append(resultado)
            
            print(f"\n📋 RESULTADO {fecha_checkin}:")
            print(f"Status: {resultado['status']}")
            print(f"Precio: {resultado.get('price', 'N/A')}")
            print(f"Razón: {resultado.get('razon', 'N/A')}")
            
            # Pausa entre pruebas
            time.sleep(10)
        
        print(f"\n📊 RESUMEN DE TODAS LAS PRUEBAS:")
        print("=" * 50)
        for i, resultado in enumerate(resultados):
            fecha = fechas_prueba[i][0]
            status = resultado['status']
            precio = resultado.get('price', 'N/A')
            print(f"📅 {fecha}: {status} - ${precio}")
        
        return resultados
        
    except Exception as e:
        print(f"❌ Error en pruebas: {e}")
        return None
        
    finally:
        if scraper:
            scraper.cerrar()

if __name__ == "__main__":
    resultados = probar_scraper_ultra_robusto()
    
    if resultados:
        precios_exitosos = [r for r in resultados if r.get('price')]
        print(f"\n🎯 RESUMEN FINAL:")
        print(f"✅ Precios extraídos: {len(precios_exitosos)}/{len(resultados)}")
        
        if precios_exitosos:
            print("💰 Precios encontrados:")
            for r in precios_exitosos:
                print(f"  - {r['fecha']}: ${r['price']}")
    else:
        print("\n❌ PRUEBAS FALLARON")
