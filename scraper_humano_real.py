#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper Real con Comportamiento Humano - Selenium Headless
Simula navegador real para extraer precios de Booking.com sin bloqueos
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

class BookingScraperHumano:
    def __init__(self):
        self.driver = None
        self.setup_driver()
        
    def setup_driver(self):
        """Configurar Chrome para simular comportamiento humano"""
        print("🤖 Configurando navegador con comportamiento humano...")
        
        # Opciones de Chrome para máximo realismo
        options = uc.ChromeOptions()
        
        # Modo headless pero detectado como navegador real
        options.add_argument('--headless=new')
        
        # Configuraciones para parecer humano
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        
        # Tamaño de ventana realista
        options.add_argument('--window-size=1920,1080')
        
        # User agent realista
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Configuraciones adicionales para evitar detección
        options.add_argument('--disable-web-security')
        options.add_argument('--allow-running-insecure-content')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-plugins')
        
        try:
            # Crear driver con undetected-chromedriver
            self.driver = uc.Chrome(options=options, version_main=None)
            
            # Scripts para ocultar automation
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
            self.driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['es-ES', 'es', 'en-US', 'en']})")
            
            print("✅ Navegador configurado exitosamente")
            return True
            
        except Exception as e:
            print(f"❌ Error configurando navegador: {e}")
            # Fallback a Selenium normal
            try:
                print("🔄 Intentando con Selenium estándar...")
                from selenium import webdriver
                from selenium.webdriver.chrome.options import Options
                
                chrome_options = Options()
                chrome_options.add_argument('--headless')
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--window-size=1920,1080')
                chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
                
                self.driver = webdriver.Chrome(options=chrome_options)
                print("✅ Navegador estándar configurado")
                return True
                
            except Exception as e2:
                print(f"❌ Error con Selenium estándar: {e2}")
                return False
    
    def comportamiento_humano_navegacion(self):
        """Simular comportamiento humano al navegar"""
        # Pausa aleatoria como humano
        tiempo_pausa = random.uniform(2, 5)
        print(f"⏱️ Pausa humana: {tiempo_pausa:.1f}s")
        time.sleep(tiempo_pausa)
        
        # Scroll aleatorio para simular lectura
        try:
            scroll_amount = random.randint(200, 800)
            self.driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
            time.sleep(random.uniform(0.5, 1.5))
            
            # Volver arriba después de scroll
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(random.uniform(0.5, 1.0))
        except:
            pass
    
    def extraer_precio_booking(self, url, fecha_checkin):
        """Extraer precio real de Booking.com con comportamiento humano"""
        print(f"\n🎯 EXTRAYENDO PRECIO REAL PARA: {fecha_checkin}")
        print(f"🌐 URL: {url[:100]}...")
        print("=" * 60)
        
        try:
            # Navegar a la página
            print("🚀 Navegando a Booking.com...")
            self.driver.get(url)
            
            # Comportamiento humano inicial
            self.comportamiento_humano_navegacion()
            
            # Esperar a que la página cargue
            print("⏳ Esperando carga de página...")
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Verificar si hay bloqueo o captcha
            page_source = self.driver.page_source.lower()
            if any(block in page_source for block in ['captcha', 'blocked', 'access denied', 'challenge']):
                print("🚫 Página bloqueada o con captcha")
                return self.manejo_bloqueo()
            
            print("✅ Página cargada sin bloqueos")
            
            # Buscar indicadores de disponibilidad
            disponibilidad = self.verificar_disponibilidad()
            if not disponibilidad['disponible']:
                print(f"🚫 SIN DISPONIBILIDAD: {disponibilidad['razon']}")
                return {
                    'status': 'no_disponible',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"No disponible - {fecha_checkin}",
                    'razon': disponibilidad['razon']
                }
            
            # Extraer precio
            precio = self.extraer_precio_elementos()
            
            if precio and precio > 0:
                print(f"💰 PRECIO EXTRAÍDO: ${precio}")
                return {
                    'status': 'precio_disponible',
                    'price': precio,
                    'fecha': fecha_checkin,
                    'mensaje': f"${precio} - {fecha_checkin} (REAL)",
                    'extraido': True,
                    'metodo': 'selenium_humano'
                }
            else:
                print("⚠️ Precio no encontrado")
                return {
                    'status': 'precio_no_extraible',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"Precio no extraíble - {fecha_checkin}",
                    'razon': 'Hotel disponible pero precio no visible'
                }
                
        except TimeoutException:
            print("⏰ Timeout esperando página")
            return self.manejo_timeout(fecha_checkin)
            
        except Exception as e:
            print(f"❌ Error inesperado: {e}")
            return {
                'status': 'error_scraping',
                'price': None,
                'fecha': fecha_checkin,
                'mensaje': f"Error scraping - {fecha_checkin}",
                'razon': str(e)
            }
    
    def verificar_disponibilidad(self):
        """Verificar si hay habitaciones disponibles"""
        print("🔍 Verificando disponibilidad...")
        
        try:
            # Buscar indicadores de NO disponibilidad
            no_disponible_textos = [
                'no hay disponibilidad',
                'sin disponibilidad',
                'sold out',
                'no rooms available',
                'completamente reservado',
                'agotado',
                'no vacancy',
                'fully booked'
            ]
            
            page_text = self.driver.page_source.lower()
            
            for texto in no_disponible_textos:
                if texto in page_text:
                    return {
                        'disponible': False,
                        'razon': f'Texto encontrado: {texto}'
                    }
            
            # Buscar elementos positivos de disponibilidad
            disponible_selectores = [
                "[data-testid*='availability']",
                "[data-testid*='price']",
                ".bui-price-display",
                "[data-testid*='room']",
                ".hprt-table",
                ".sr-hotel__wrapper",
                ".bui-button--primary"
            ]
            
            elementos_encontrados = 0
            for selector in disponible_selectores:
                try:
                    elementos = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elementos:
                        elementos_encontrados += len(elementos)
                        print(f"✅ Encontrados {len(elementos)} elementos: {selector}")
                except:
                    continue
            
            if elementos_encontrados >= 3:
                print(f"✅ Hotel disponible - {elementos_encontrados} elementos encontrados")
                return {
                    'disponible': True,
                    'razon': f'{elementos_encontrados} elementos de disponibilidad encontrados'
                }
            else:
                print(f"❓ Disponibilidad incierta - solo {elementos_encontrados} elementos")
                return {
                    'disponible': False,
                    'razon': f'Pocos elementos de disponibilidad: {elementos_encontrados}'
                }
                
        except Exception as e:
            print(f"⚠️ Error verificando disponibilidad: {e}")
            return {
                'disponible': False,
                'razon': f'Error en verificación: {str(e)}'
            }
    
    def extraer_precio_elementos(self):
        """Extraer precio usando múltiples métodos"""
        print("💰 Extrayendo precio...")
        
        # Métodos de extracción en orden de prioridad
        metodos = [
            self.extraer_precio_data_testid,
            self.extraer_precio_clases_bui,
            self.extraer_precio_regex,
            self.extraer_precio_generico
        ]
        
        for i, metodo in enumerate(metodos, 1):
            try:
                print(f"🔍 Método {i}: {metodo.__name__}")
                precio = metodo()
                if precio and precio > 100:  # Precio mínimo realista
                    print(f"✅ Precio encontrado con método {i}: ${precio}")
                    return precio
            except Exception as e:
                print(f"❌ Método {i} falló: {e}")
                continue
        
        print("❌ Ningún método de extracción funcionó")
        return None
    
    def extraer_precio_data_testid(self):
        """Método 1: Extraer precio por data-testid"""
        selectores = [
            "[data-testid*='price-total']",
            "[data-testid*='final-price']",
            "[data-testid*='price']",
            "[data-testid*='rate']"
        ]
        
        for selector in selectores:
            try:
                elementos = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elemento in elementos:
                    texto = elemento.text.strip()
                    precio = self.extraer_numero_precio(texto)
                    if precio:
                        return precio
            except:
                continue
        return None
    
    def extraer_precio_clases_bui(self):
        """Método 2: Extraer precio por clases BUI de Booking"""
        selectores = [
            ".bui-price-display__value",
            ".bui-price-display__label",
            ".prco-valign-middle-helper",
            ".sr-price-description",
            ".bp_price_wrap .bui-price-display__value"
        ]
        
        for selector in selectores:
            try:
                elementos = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elemento in elementos:
                    texto = elemento.text.strip()
                    precio = self.extraer_numero_precio(texto)
                    if precio:
                        return precio
            except:
                continue
        return None
    
    def extraer_precio_regex(self):
        """Método 3: Extraer precio con regex del texto completo"""
        try:
            page_text = self.driver.page_source
            
            # Patrones de precio
            patrones = [
                r'\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
                r'MX\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
                r'([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*pesos',
                r'Price[:\s]*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
                r'Total[:\s]*\$?([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)'
            ]
            
            precios_encontrados = []
            for patron in patrones:
                matches = re.findall(patron, page_text, re.IGNORECASE)
                for match in matches:
                    try:
                        precio = float(match.replace(',', ''))
                        if 300 <= precio <= 15000:  # Rango realista
                            precios_encontrados.append(precio)
                    except:
                        continue
            
            if precios_encontrados:
                # Devolver el precio más común o el mínimo
                from collections import Counter
                contador = Counter(precios_encontrados)
                return contador.most_common(1)[0][0]
            
        except Exception as e:
            print(f"Error en regex: {e}")
        
        return None
    
    def extraer_precio_generico(self):
        """Método 4: Búsqueda genérica de precios"""
        try:
            # Buscar cualquier elemento que contenga números con formato de precio
            elementos_precio = self.driver.find_elements(By.XPATH, "//*[contains(text(), '$') or contains(text(), 'MX') or contains(text(), 'peso')]")
            
            for elemento in elementos_precio:
                texto = elemento.text.strip()
                precio = self.extraer_numero_precio(texto)
                if precio and 300 <= precio <= 15000:
                    return precio
            
        except Exception as e:
            print(f"Error en búsqueda genérica: {e}")
        
        return None
    
    def extraer_numero_precio(self, texto):
        """Extraer número de precio de un texto"""
        if not texto:
            return None
        
        # Limpiar y extraer número
        numeros = re.findall(r'([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)', texto)
        for numero_str in numeros:
            try:
                numero = float(numero_str.replace(',', ''))
                if 300 <= numero <= 15000:  # Rango realista para hoteles
                    return numero
            except:
                continue
        
        return None
    
    def manejo_bloqueo(self):
        """Manejar cuando la página está bloqueada"""
        print("🚫 Detectado bloqueo - intentando técnicas de evasión...")
        
        # Esperar y recargar
        time.sleep(random.uniform(5, 10))
        
        try:
            self.driver.refresh()
            self.comportamiento_humano_navegacion()
            
            # Verificar si el bloqueo se resolvió
            page_source = self.driver.page_source.lower()
            if not any(block in page_source for block in ['captcha', 'blocked', 'access denied']):
                print("✅ Bloqueo resuelto después de refresh")
                return self.extraer_precio_elementos()
        except:
            pass
        
        print("❌ No se pudo resolver el bloqueo")
        return None
    
    def manejo_timeout(self, fecha_checkin):
        """Manejar timeouts"""
        print("⏰ Timeout - reintentando...")
        
        try:
            # Esperar más tiempo
            time.sleep(5)
            
            # Verificar si la página se cargó parcialmente
            if self.driver.page_source and len(self.driver.page_source) > 1000:
                return self.extraer_precio_elementos()
                
        except:
            pass
        
        return {
            'status': 'timeout',
            'price': None,
            'fecha': fecha_checkin,
            'mensaje': f"Timeout - {fecha_checkin}",
            'razon': 'Página no cargó en tiempo esperado'
        }
    
    def cerrar(self):
        """Cerrar el navegador"""
        if self.driver:
            try:
                self.driver.quit()
                print("🔒 Navegador cerrado")
            except:
                pass

def probar_scraper_humano():
    """Probar el scraper con comportamiento humano"""
    print("🚀 PROBANDO SCRAPER CON COMPORTAMIENTO HUMANO")
    print("=" * 70)
    
    scraper = None
    try:
        # Crear scraper
        scraper = BookingScraperHumano()
        
        if not scraper.driver:
            print("❌ No se pudo inicializar el navegador")
            return
        
        # URL de prueba
        url_test = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html?checkin=2025-08-15&checkout=2025-08-16"
        fecha_test = "2025-08-15"
        
        # Extraer precio
        resultado = scraper.extraer_precio_booking(url_test, fecha_test)
        
        print(f"\n🎯 RESULTADO FINAL:")
        print("=" * 40)
        if isinstance(resultado, dict):
            for key, value in resultado.items():
                print(f"{key}: {value}")
        else:
            print(f"Resultado: {resultado}")
        
        return resultado
        
    except Exception as e:
        print(f"❌ Error en prueba: {e}")
        return None
        
    finally:
        if scraper:
            scraper.cerrar()

if __name__ == "__main__":
    resultado = probar_scraper_humano()
    
    if resultado and resultado.get('price'):
        print(f"\n✅ PRUEBA EXITOSA")
        print(f"💰 Precio extraído: ${resultado['price']}")
        print(f"🎯 Status: {resultado['status']}")
    else:
        print(f"\n❌ PRUEBA FALLÓ")
        if resultado:
            print(f"Razón: {resultado.get('razon', 'Desconocida')}")
