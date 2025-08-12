#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SCRAPER DEFINITIVO PARA DATOS REALES DE BOOKING.COM
====================================================
Version ultra mejorada con gestión automática de Chrome y anti-detección avanzada
"""

import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import undetected_chromedriver as uc
import time
import random
import json
from datetime import datetime, timedelta
import re
from bs4 import BeautifulSoup

class ScraperRealDefinitivo:
    """Scraper definitivo para extraer datos 100% reales de Booking.com"""
    
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
        self.driver = None
        
    def setup_session(self):
        """Configura la sesión con headers realistas"""
        self.session.headers.update({
            'User-Agent': self.get_random_user_agent(),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        })
    
    def get_random_user_agent(self):
        """Retorna un user agent aleatorio realista"""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        return random.choice(user_agents)
    
    def setup_driver_con_webdriver_manager(self):
        """Configura el driver usando webdriver-manager para compatibilidad automática"""
        try:
            print("🔧 Configurando driver con WebDriver Manager...")
            
            # Opciones de Chrome
            options = Options()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument('--disable-web-security')
            options.add_argument('--allow-running-insecure-content')
            options.add_argument('--disable-features=VizDisplayCompositor')
            options.add_argument(f'--user-agent={self.get_random_user_agent()}')
            
            # Usar WebDriverManager para obtener la versión correcta de ChromeDriver
            service = Service(ChromeDriverManager().install())
            
            driver = webdriver.Chrome(service=service, options=options)
            
            # Ejecutar script para ocultar automatización
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            print("✅ Driver configurado correctamente con WebDriver Manager")
            return driver
            
        except Exception as e:
            print(f"❌ Error con WebDriver Manager: {e}")
            return None
    
    def setup_undetected_chrome(self):
        """Configura undetected-chromedriver como respaldo"""
        try:
            print("🥷 Configurando undetected-chromedriver...")
            
            options = uc.ChromeOptions()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--disable-web-security')
            options.add_argument('--allow-running-insecure-content')
            
            driver = uc.Chrome(options=options, version_main=None)
            
            print("✅ Undetected Chrome configurado correctamente")
            return driver
            
        except Exception as e:
            print(f"❌ Error con undetected Chrome: {e}")
            return None
    
    def setup_driver(self):
        """Configura el driver con múltiples métodos de respaldo"""
        # Método 1: WebDriver Manager (más confiable)
        self.driver = self.setup_driver_con_webdriver_manager()
        
        # Método 2: Undetected Chrome (respaldo)
        if not self.driver:
            print("🔄 Intentando con undetected-chromedriver...")
            self.driver = self.setup_undetected_chrome()
        
        if not self.driver:
            raise Exception("No se pudo configurar ningún driver de Chrome")
            
        return self.driver
    
    def extraer_con_requests(self, url):
        """Extrae datos usando requests + BeautifulSoup"""
        try:
            print("🌐 Extrayendo con requests...")
            
            # Simular comportamiento humano
            time.sleep(random.uniform(1, 3))
            
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar precios en múltiples selectores
            price_selectors = [
                '[data-testid="price-and-discounted-price"]',
                '.priceblock-dealpriceblock',
                '.bui-price-display__value',
                '.sr-card__price',
                '.bui-price-display',
                'span[aria-label*="precio"]',
                'span[aria-label*="price"]'
            ]
            
            precio_encontrado = None
            for selector in price_selectors:
                elements = soup.select(selector)
                for element in elements:
                    text = element.get_text().strip()
                    if text and any(c.isdigit() for c in text):
                        precio_encontrado = text
                        print(f"💰 Precio encontrado con requests: {precio_encontrado}")
                        break
                if precio_encontrado:
                    break
            
            # Buscar disponibilidad
            disponibilidad = True
            no_disponible_textos = [
                'no disponible', 'sold out', 'no availability',
                'sin disponibilidad', 'agotado', 'no rooms'
            ]
            
            page_text = soup.get_text().lower()
            for texto in no_disponible_textos:
                if texto in page_text:
                    disponibilidad = False
                    break
            
            return {
                'precio': precio_encontrado,
                'disponible': disponibilidad,
                'metodo': 'requests'
            }
            
        except Exception as e:
            print(f"❌ Error con requests: {e}")
            return None
    
    def extraer_con_selenium(self, url):
        """Extrae datos usando Selenium"""
        try:
            print("🤖 Extrayendo con Selenium...")
            
            if not self.driver:
                self.setup_driver()
            
            # Navegar a la página
            self.driver.get(url)
            
            # Esperar a que cargue
            time.sleep(random.uniform(3, 6))
            
            # Simular comportamiento humano
            self.driver.execute_script("window.scrollTo(0, window.innerHeight/2);")
            time.sleep(random.uniform(1, 3))
            
            # Buscar precios con múltiples estrategias
            price_selectors = [
                '[data-testid="price-and-discounted-price"]',
                '.priceblock-dealpriceblock',
                '.bui-price-display__value',
                '.sr-card__price',
                '.bui-price-display',
                'span[aria-label*="precio"]',
                'span[aria-label*="price"]',
                '.property-card__price',
                '.room-price'
            ]
            
            precio_encontrado = None
            for selector in price_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for element in elements:
                        text = element.text.strip()
                        if text and any(c.isdigit() for c in text):
                            precio_encontrado = text
                            print(f"💰 Precio encontrado con Selenium: {precio_encontrado}")
                            break
                    if precio_encontrado:
                        break
                except:
                    continue
            
            # Buscar disponibilidad
            disponibilidad = True
            try:
                page_source = self.driver.page_source.lower()
                no_disponible_textos = [
                    'no disponible', 'sold out', 'no availability',
                    'sin disponibilidad', 'agotado', 'no rooms'
                ]
                
                for texto in no_disponible_textos:
                    if texto in page_source:
                        disponibilidad = False
                        break
            except:
                pass
            
            return {
                'precio': precio_encontrado,
                'disponible': disponibilidad,
                'metodo': 'selenium'
            }
            
        except Exception as e:
            print(f"❌ Error con Selenium: {e}")
            return None
    
    def limpiar_precio(self, precio_texto):
        """Limpia y convierte el precio a formato numérico"""
        if not precio_texto:
            return None
            
        # Extraer números del texto
        numeros = re.findall(r'[\d,]+\.?\d*', precio_texto)
        if numeros:
            # Tomar el número más grande (generalmente el precio principal)
            precio_str = max(numeros, key=len)
            precio_str = precio_str.replace(',', '')
            try:
                return float(precio_str)
            except:
                return None
        return None
    
    def extraer_datos_reales(self, hotel_id, fecha_checkin, fecha_checkout):
        """Extrae datos 100% reales de Booking.com"""
        print(f"🚀 EXTRAYENDO DATOS REALES PARA: {fecha_checkin}")
        print("=" * 80)
        
        # Construir URL real de Booking.com
        url = f"https://www.booking.com/hotel/mx/{hotel_id}.es.html?checkin={fecha_checkin}&checkout={fecha_checkout}&group_adults=2&no_rooms=1"
        print(f"🌐 URL: {url}")
        
        resultado_final = {
            'status': 'error_extraccion',
            'price': None,
            'fecha': fecha_checkin,
            'disponible': False,
            'razon': 'No se pudieron extraer datos',
            'fuente': 'scraper_definitivo'
        }
        
        # Método 1: Requests
        datos_requests = self.extraer_con_requests(url)
        if datos_requests and datos_requests['precio']:
            precio_limpio = self.limpiar_precio(datos_requests['precio'])
            if precio_limpio:
                resultado_final.update({
                    'status': 'success',
                    'price': precio_limpio,
                    'disponible': datos_requests['disponible'],
                    'razon': f"Datos extraídos con {datos_requests['metodo']}",
                    'fuente': 'booking_real'
                })
                print(f"✅ DATOS REALES EXTRAÍDOS CON REQUESTS: ${precio_limpio}")
                return resultado_final
        
        # Método 2: Selenium
        datos_selenium = self.extraer_con_selenium(url)
        if datos_selenium and datos_selenium['precio']:
            precio_limpio = self.limpiar_precio(datos_selenium['precio'])
            if precio_limpio:
                resultado_final.update({
                    'status': 'success',
                    'price': precio_limpio,
                    'disponible': datos_selenium['disponible'],
                    'razon': f"Datos extraídos con {datos_selenium['metodo']}",
                    'fuente': 'booking_real'
                })
                print(f"✅ DATOS REALES EXTRAÍDOS CON SELENIUM: ${precio_limpio}")
                return resultado_final
        
        print("❌ No se pudieron extraer datos reales con ningún método")
        return resultado_final
    
    def cerrar(self):
        """Cierra el driver si está activo"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

def test_scraper_definitivo():
    """Prueba el scraper definitivo con datos reales"""
    scraper = ScraperRealDefinitivo()
    
    try:
        # Datos de prueba
        hotel_id = "lindas-suites-eugenio-sue"
        fecha_checkin = "2025-08-13"
        fecha_checkout = "2025-08-14"
        
        # Extraer datos reales
        resultado = scraper.extraer_datos_reales(hotel_id, fecha_checkin, fecha_checkout)
        
        print("\n🎯 RESULTADO FINAL:")
        print("=" * 50)
        for key, value in resultado.items():
            print(f"{key}: {value}")
        
        if resultado['status'] == 'success':
            print(f"\n✅ DATOS REALES EXTRAÍDOS EXITOSAMENTE!")
            print(f"💰 Precio real: ${resultado['price']}")
            print(f"📅 Fecha: {resultado['fecha']}")
            print(f"🏨 Disponible: {'Sí' if resultado['disponible'] else 'No'}")
        else:
            print(f"\n⚠️ No se pudieron extraer datos reales")
            print(f"Razón: {resultado['razon']}")
        
    finally:
        scraper.cerrar()

if __name__ == "__main__":
    test_scraper_definitivo()
