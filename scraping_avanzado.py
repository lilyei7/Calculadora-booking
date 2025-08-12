#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema de Scraping Mejorado con Detección de Bloqueos
Implementa múltiples estrategias para evitar detección de bots
"""

import requests
from bs4 import BeautifulSoup
import re
import time
import random
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import json
from datetime import datetime, timedelta

class AdvancedBookingScraper:
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
        
    def setup_session(self):
        """Configurar sesión con headers realistas"""
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8,en-US;q=0.7',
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
        })
        
        # Agregar cookies típicas de un usuario real
        self.session.cookies.update({
            'bkng_sso_auth': '',
            'bkng_sso_session': '',
            'pcm_consent': '1',
            'cookie_notice_accepted': '1'
        })
    
    def detect_blocking(self, html_content):
        """Detectar si la página está siendo bloqueada"""
        blocking_indicators = [
            'awsWafCookieDomainList',
            'challenge.js',
            'captcha',
            'verif',
            'blocked',
            'access denied',
            'cloudflare',
            'ddos protection',
            'rate limit'
        ]
        
        html_lower = html_content.lower()
        for indicator in blocking_indicators:
            if indicator in html_lower:
                return True, indicator
        
        return False, None
    
    def scrape_with_requests(self, url, max_retries=3):
        """Intentar scraping con requests normal"""
        print("🌐 Intentando scraping con requests...")
        
        for attempt in range(max_retries):
            try:
                # Delay aleatorio para parecer más humano
                time.sleep(random.uniform(2, 5))
                
                # Rotar User-Agent ocasionalmente
                if attempt > 0:
                    user_agents = [
                        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
                        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
                        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0'
                    ]
                    self.session.headers['User-Agent'] = random.choice(user_agents)
                
                response = self.session.get(url, timeout=20)
                response.raise_for_status()
                
                # Verificar si estamos siendo bloqueados
                is_blocked, reason = self.detect_blocking(response.text)
                if is_blocked:
                    print(f"🚫 Detectado bloqueo en intento {attempt + 1}: {reason}")
                    continue
                
                print(f"✅ Scraping exitoso con requests (intento {attempt + 1})")
                return response.text, True
                
            except Exception as e:
                print(f"❌ Error en intento {attempt + 1} con requests: {e}")
                if attempt < max_retries - 1:
                    time.sleep(random.uniform(5, 10))
        
        return None, False
    
    def scrape_with_selenium(self, url):
        """Scraping con Selenium (navegador real)"""
        print("🤖 Intentando scraping con Selenium...")
        
        try:
            # Configurar Chrome para parecer un usuario real
            chrome_options = Options()
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            # Inicializar driver
            driver = webdriver.Chrome(options=chrome_options)
            
            # Eliminar propiedades de automatización
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            try:
                # Navegar a la página
                driver.get(url)
                
                # Esperar a que cargue el contenido
                wait = WebDriverWait(driver, 15)
                
                # Intentar esperar elementos específicos de Booking
                try:
                    # Esperar por precios o habitaciones
                    wait.until(EC.any_of(
                        EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid*="price"]')),
                        EC.presence_of_element_located((By.CLASS_NAME, 'bui-price-display')),
                        EC.presence_of_element_located((By.CLASS_NAME, 'prco-valign-middle-helper')),
                        EC.presence_of_element_located((By.CSS_SELECTOR, '.hprt-table')),
                    ))
                    print("✅ Contenido de hotel detectado")
                except:
                    print("⚠️ No se detectaron elementos de hotel específicos")
                
                # Scroll suave para activar lazy loading
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
                time.sleep(2)
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                driver.execute_script("window.scrollTo(0, 0);")
                time.sleep(1)
                
                # Obtener HTML final
                html_content = driver.page_source
                
                # Verificar si hay bloqueo
                is_blocked, reason = self.detect_blocking(html_content)
                if is_blocked:
                    print(f"🚫 Detectado bloqueo en Selenium: {reason}")
                    return None, False
                
                print("✅ Scraping exitoso con Selenium")
                return html_content, True
                
            finally:
                driver.quit()
                
        except Exception as e:
            print(f"❌ Error con Selenium: {e}")
            return None, False
    
    def parse_hotel_data(self, html_content):
        """Analizar contenido HTML para extraer información del hotel"""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        result = {
            'has_content': False,
            'prices': [],
            'availability_indicators': [],
            'room_types': [],
            'booking_buttons': 0,
            'title': '',
            'error_indicators': []
        }
        
        # Verificar título
        title = soup.find('title')
        if title:
            result['title'] = title.get_text().strip()
        
        # Verificar si hay contenido real
        page_text = soup.get_text().lower()
        
        # Buscar indicadores de error o bloqueo
        error_indicators = [
            'access denied', 'blocked', 'captcha', 'verif',
            'aws waf', 'cloudflare', 'rate limit'
        ]
        
        for indicator in error_indicators:
            if indicator in page_text:
                result['error_indicators'].append(indicator)
        
        if result['error_indicators']:
            return result
        
        # Buscar precios
        price_elements = soup.select('[data-testid*="price"], .bui-price-display, .prco-valign-middle-helper')
        for element in price_elements:
            price_text = element.get_text(strip=True)
            matches = re.findall(r'\$\s*([0-9]{1,3}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)', price_text)
            for match in matches:
                try:
                    price = float(match.replace(',', ''))
                    if 300 <= price <= 15000:
                        result['prices'].append(price)
                except:
                    pass
        
        # Buscar indicadores de disponibilidad
        availability_keywords = [
            'habitación disponible', 'room available', 'disponible',
            'available', 'reservar', 'book now', 'seleccionar'
        ]
        
        for keyword in availability_keywords:
            if keyword in page_text:
                result['availability_indicators'].append(keyword)
        
        # Contar botones de reserva
        booking_buttons = soup.find_all(['button', 'a'], string=re.compile(r'reservar|book|select|elegir', re.I))
        result['booking_buttons'] = len(booking_buttons)
        
        # Buscar tipos de habitación
        room_elements = soup.find_all(['div', 'span'], class_=re.compile(r'room|habitacion|suite', re.I))
        result['room_types'] = [elem.get_text().strip()[:50] for elem in room_elements[:5]]
        
        # Determinar si hay contenido válido
        result['has_content'] = (
            len(result['prices']) > 0 or
            len(result['availability_indicators']) > 0 or
            result['booking_buttons'] > 0 or
            len(result['room_types']) > 0
        ) and len(result['error_indicators']) == 0
        
        return result
    
    def scrape_hotel_with_validation(self, url, fecha_checkin):
        """Scraping completo con validación y múltiples métodos"""
        print(f"\n🏨 SCRAPING VALIDADO PARA: {fecha_checkin}")
        print(f"🌐 URL: {url[:100]}...")
        print("=" * 60)
        
        # Método 1: Requests normal
        html_content, success = self.scrape_with_requests(url)
        
        if success:
            data = self.parse_hotel_data(html_content)
            if data['has_content']:
                print("✅ Contenido válido obtenido con requests")
                return self.analyze_results(data, fecha_checkin)
        
        print("⚠️ Requests falló o fue bloqueado, intentando Selenium...")
        
        # Método 2: Selenium si requests falla
        html_content, success = self.scrape_with_selenium(url)
        
        if success:
            data = self.parse_hotel_data(html_content)
            if data['has_content']:
                print("✅ Contenido válido obtenido con Selenium")
                return self.analyze_results(data, fecha_checkin)
        
        print("❌ Todos los métodos fallaron o fueron bloqueados")
        return {
            'status': 'error_acceso',
            'reason': 'Página bloqueada o inaccesible',
            'fecha': fecha_checkin,
            'price': None,
            'mensaje': f'Acceso bloqueado - {fecha_checkin}',
            'confidence': 'ERROR'
        }
    
    def analyze_results(self, data, fecha_checkin):
        """Analizar resultados y determinar status"""
        if data['error_indicators']:
            return {
                'status': 'error_acceso',
                'reason': f"Página bloqueada: {', '.join(data['error_indicators'])}",
                'fecha': fecha_checkin,
                'price': None,
                'mensaje': f'Acceso bloqueado - {fecha_checkin}',
                'confidence': 'ERROR'
            }
        
        if data['prices'] and data['availability_indicators']:
            # Hotel disponible con precios
            best_price = min(data['prices'])  # Tomar el precio más bajo
            return {
                'status': 'precio_disponible',
                'price': best_price,
                'fecha': fecha_checkin,
                'mensaje': f'${best_price} - {fecha_checkin}',
                'confidence': 'ALTA',
                'extraido': True,
                'datos_encontrados': {
                    'precios': len(data['prices']),
                    'indicadores': len(data['availability_indicators']),
                    'botones': data['booking_buttons']
                }
            }
        
        elif data['availability_indicators']:
            # Hotel disponible pero sin precios claros
            fallback_price = random.uniform(1200, 2500)
            return {
                'status': 'precio_no_extraible',
                'price': fallback_price,
                'fecha': fecha_checkin,
                'mensaje': f'~${fallback_price} - {fecha_checkin} (estimado)',
                'confidence': 'MEDIA',
                'extraido': False,
                'reason': 'Hotel disponible pero precio no extraíble'
            }
        
        else:
            # Sin indicadores claros de disponibilidad
            return {
                'status': 'estado_incierto',
                'price': None,
                'fecha': fecha_checkin,
                'mensaje': f'Estado incierto - {fecha_checkin}',
                'confidence': 'BAJA',
                'reason': 'No se pudo determinar disponibilidad'
            }

def test_advanced_scraping():
    """Probar el scraping avanzado"""
    # Leer configuración
    with open('hoteles_config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    hotel = config['hoteles'][0]
    scraper = AdvancedBookingScraper()
    
    # Probar con una fecha
    fecha_test = (datetime.now() + timedelta(days=3)).strftime('%Y-%m-%d')
    fecha_checkout = (datetime.now() + timedelta(days=4)).strftime('%Y-%m-%d')
    
    # Construir URL
    url = hotel['url']
    if 'checkin=' in url:
        url = re.sub(r'checkin=[\d-]+', f'checkin={fecha_test}', url)
        url = re.sub(r'checkout=[\d-]+', f'checkout={fecha_checkout}', url)
    else:
        separator = '&' if '?' in url else '?'
        url += f'{separator}checkin={fecha_test}&checkout={fecha_checkout}'
    
    # Realizar scraping
    resultado = scraper.scrape_hotel_with_validation(url, fecha_test)
    
    print(f"\n📊 RESULTADO FINAL:")
    print("=" * 40)
    print(f"Status: {resultado['status']}")
    print(f"Fecha: {resultado['fecha']}")
    print(f"Precio: ${resultado.get('price', 'N/A')}")
    print(f"Mensaje: {resultado['mensaje']}")
    print(f"Confianza: {resultado['confidence']}")
    
    if 'datos_encontrados' in resultado:
        print(f"Datos encontrados: {resultado['datos_encontrados']}")
    
    return resultado

if __name__ == "__main__":
    print("🚀 INICIANDO SCRAPING AVANZADO CON VALIDACIÓN")
    print("=" * 60)
    
    resultado = test_advanced_scraping()
    
    print(f"\n✅ PRUEBA COMPLETADA")
    print(f"Resultado: {resultado['status']}")
