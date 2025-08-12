#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper Anti-Detección con Máxima Evasión
Sistema avanzado para evitar captchas y bloqueos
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
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import requests
import json

class BookingScraperAntiDeteccion:
    def __init__(self):
        self.driver = None
        self.session = requests.Session()
        self.setup_session()
        self.setup_driver()
        
    def setup_session(self):
        """Configurar sesión HTTP con headers realistas"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }
        self.session.headers.update(headers)
        
    def setup_driver(self):
        """Configurar driver con máxima evasión"""
        print("🥷 Configurando navegador anti-detección...")
        
        try:
            options = uc.ChromeOptions()
            
            # Configuración stealth
            options.add_argument('--no-first-run')
            options.add_argument('--no-service-autorun')
            options.add_argument('--no-default-browser-check')
            options.add_argument('--password-store=basic')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Simular navegador real
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-background-timer-throttling')
            options.add_argument('--disable-backgrounding-occluded-windows')
            options.add_argument('--disable-renderer-backgrounding')
            options.add_argument('--disable-features=TranslateUI')
            options.add_argument('--disable-ipc-flooding-protection')
            
            # Configuración de ventana real
            options.add_argument('--window-size=1366,768')
            options.add_argument('--start-maximized')
            
            # User agent rotativo
            user_agents = [
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36'
            ]
            user_agent = random.choice(user_agents)
            options.add_argument(f'--user-agent={user_agent}')
            
            # Crear driver
            self.driver = uc.Chrome(options=options, version_main=None)
            
            # Scripts anti-detección avanzados
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.driver.execute_script("delete navigator.__proto__.webdriver")
            
            # Configurar navigator properties
            self.driver.execute_script("""
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [{
                        name: 'Chrome PDF Plugin',
                        description: 'Portable Document Format',
                        filename: 'internal-pdf-viewer'
                    }]
                });
                
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['es-MX', 'es', 'en-US', 'en']
                });
                
                Object.defineProperty(navigator, 'platform', {
                    get: () => 'Win32'
                });
                
                Object.defineProperty(screen, 'colorDepth', {
                    get: () => 24
                });
                
                Object.defineProperty(screen, 'pixelDepth', {
                    get: () => 24
                });
            """)
            
            print("✅ Driver anti-detección configurado")
            return True
            
        except Exception as e:
            print(f"❌ Error configurando driver: {e}")
            return False
    
    def navegacion_humana_avanzada(self, url):
        """Navegación que simula comportamiento humano real"""
        print("🚶 Simulando navegación humana avanzada...")
        
        try:
            # 1. Visitar página principal primero
            print("🏠 Visitando booking.com principal...")
            self.driver.get("https://www.booking.com")
            self.comportamiento_exploratorio()
            
            # 2. Simular búsqueda
            print("🔍 Simulando búsqueda...")
            time.sleep(random.uniform(3, 6))
            
            # 3. Navegar a URL objetivo
            print("🎯 Navegando a hotel específico...")
            self.driver.get(url)
            
            # 4. Comportamiento post-navegación
            self.comportamiento_exploratorio()
            
            return True
            
        except Exception as e:
            print(f"❌ Error en navegación humana: {e}")
            return False
    
    def comportamiento_exploratorio(self):
        """Comportamiento exploratorio muy humano"""
        acciones = random.randint(3, 7)
        print(f"🎭 Realizando {acciones} acciones humanas...")
        
        try:
            for i in range(acciones):
                accion = random.choice([
                    'scroll_suave',
                    'hover_aleatorio', 
                    'pausa_lectura',
                    'click_inocente',
                    'movimiento_mouse'
                ])
                
                if accion == 'scroll_suave':
                    self.scroll_humano()
                elif accion == 'hover_aleatorio':
                    self.hover_aleatorio()
                elif accion == 'pausa_lectura':
                    self.pausa_lectura()
                elif accion == 'click_inocente':
                    self.click_inocente()
                elif accion == 'movimiento_mouse':
                    self.movimiento_mouse()
                
                time.sleep(random.uniform(1.5, 4.0))
                
        except Exception as e:
            print(f"⚠️ Error en comportamiento: {e}")
    
    def scroll_humano(self):
        """Scroll que imita movimiento humano"""
        try:
            # Múltiples scrolls pequeños
            for _ in range(random.randint(2, 5)):
                scroll_amount = random.randint(200, 500)
                direction = random.choice([1, -1])
                self.driver.execute_script(f"window.scrollBy(0, {scroll_amount * direction});")
                time.sleep(random.uniform(0.3, 0.8))
        except:
            pass
    
    def hover_aleatorio(self):
        """Hover sobre elementos aleatorios"""
        try:
            elementos = self.driver.find_elements(By.CSS_SELECTOR, "div, span, a")
            if elementos:
                elemento = random.choice(elementos[:20])  # Solo primeros 20
                ActionChains(self.driver).move_to_element(elemento).perform()
                time.sleep(random.uniform(0.5, 1.5))
        except:
            pass
    
    def pausa_lectura(self):
        """Pausa como si estuviera leyendo"""
        tiempo = random.uniform(2.0, 6.0)
        print(f"📖 Pausa de lectura: {tiempo:.1f}s")
        time.sleep(tiempo)
    
    def click_inocente(self):
        """Click en elementos no críticos"""
        try:
            selectores_inocentes = [
                "body", "main", ".content", "div"
            ]
            
            for selector in selectores_inocentes:
                try:
                    elemento = self.driver.find_element(By.CSS_SELECTOR, selector)
                    ActionChains(self.driver).click(elemento).perform()
                    time.sleep(random.uniform(0.5, 1.0))
                    break
                except:
                    continue
        except:
            pass
    
    def movimiento_mouse(self):
        """Movimiento natural del mouse"""
        try:
            for _ in range(random.randint(1, 3)):
                x = random.randint(100, 1200)
                y = random.randint(100, 600)
                ActionChains(self.driver).move_by_offset(x, y).perform()
                time.sleep(random.uniform(0.2, 0.6))
        except:
            pass
    
    def detectar_y_sortear_bloqueos(self):
        """Detectar y intentar sortear bloqueos"""
        print("🛡️ Verificando bloqueos...")
        
        try:
            page_source = self.driver.page_source.lower()
            
            # Detectar tipos de bloqueo
            if 'captcha' in page_source or 'challenge' in page_source:
                print("🚫 CAPTCHA/Challenge detectado")
                return self.manejar_captcha()
            
            if 'blocked' in page_source or 'access denied' in page_source:
                print("🚫 Acceso bloqueado")
                return self.manejar_bloqueo()
            
            if 'awswaf' in page_source:
                print("🚫 AWS WAF detectado")
                return self.manejar_waf()
            
            print("✅ Sin bloqueos detectados")
            return True
            
        except Exception as e:
            print(f"⚠️ Error verificando bloqueos: {e}")
            return False
    
    def manejar_captcha(self):
        """Intentar manejar captcha/challenge"""
        print("🔧 Intentando sortear captcha...")
        
        try:
            # Esperar más tiempo
            time.sleep(random.uniform(10, 20))
            
            # Intentar recargar
            self.driver.refresh()
            time.sleep(random.uniform(5, 10))
            
            # Comportamiento humano adicional
            self.comportamiento_exploratorio()
            
            # Verificar si se resolvió
            page_source = self.driver.page_source.lower()
            if 'captcha' not in page_source and 'challenge' not in page_source:
                print("✅ Captcha aparentemente resuelto")
                return True
            
            print("❌ Captcha persistente")
            return False
            
        except Exception as e:
            print(f"❌ Error manejando captcha: {e}")
            return False
    
    def manejar_bloqueo(self):
        """Manejar bloqueo de acceso"""
        print("🔧 Intentando sortear bloqueo...")
        
        try:
            # Simular abandono y regreso
            self.driver.get("https://www.google.com")
            time.sleep(random.uniform(5, 10))
            
            # Regresar con comportamiento diferente
            self.driver.back()
            time.sleep(random.uniform(3, 7))
            
            return True
            
        except Exception as e:
            print(f"❌ Error manejando bloqueo: {e}")
            return False
    
    def manejar_waf(self):
        """Manejar AWS WAF"""
        print("🔧 Intentando sortear AWS WAF...")
        
        try:
            # Comportamiento más humano
            self.comportamiento_exploratorio()
            
            # Esperar más tiempo
            time.sleep(random.uniform(15, 25))
            
            return True
            
        except Exception as e:
            print(f"❌ Error manejando WAF: {e}")
            return False
    
    def extraer_precio_con_fallbacks(self):
        """Extracción con múltiples fallbacks"""
        print("💰 Extrayendo precio con fallbacks...")
        
        metodos = [
            self.metodo_precio_1_rapido,
            self.metodo_precio_2_completo,
            self.metodo_precio_3_regex,
            self.metodo_precio_4_desesperado
        ]
        
        for i, metodo in enumerate(metodos, 1):
            try:
                print(f"🔄 Método {i}: {metodo.__name__}")
                precio = metodo()
                if precio and precio > 0:
                    print(f"✅ Precio extraído con método {i}: ${precio}")
                    return precio
            except Exception as e:
                print(f"❌ Método {i} falló: {e}")
        
        print("❌ Todos los métodos fallaron")
        return None
    
    def metodo_precio_1_rapido(self):
        """Método rápido con selectores comunes"""
        selectores = [
            ".bui-price-display__value",
            "[data-testid*='price']",
            ".sr-price-description"
        ]
        
        for selector in selectores:
            try:
                elemento = self.driver.find_element(By.CSS_SELECTOR, selector)
                texto = elemento.text.strip()
                precio = self.extraer_numero_precio(texto)
                if precio:
                    return precio
            except:
                continue
        return None
    
    def metodo_precio_2_completo(self):
        """Método completo con más selectores"""
        selectores = [
            ".bui-price-display",
            ".prco-valign-middle-helper", 
            ".hprt-price-block",
            ".bp_price_wrap",
            "[class*='price']",
            "[id*='price']"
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
    
    def metodo_precio_3_regex(self):
        """Método regex en página completa"""
        try:
            page_text = self.driver.page_source
            precios = re.findall(r'\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*)', page_text)
            
            for precio_str in precios:
                try:
                    precio = float(precio_str.replace(',', ''))
                    if 300 <= precio <= 15000:
                        return precio
                except:
                    continue
        except:
            pass
        return None
    
    def metodo_precio_4_desesperado(self):
        """Método desesperado - buscar cualquier número que parezca precio"""
        try:
            body = self.driver.find_element(By.TAG_NAME, "body")
            texto_completo = body.text
            
            # Buscar patrones de precio más amplios
            patrones = [
                r'\$\s*([0-9,]+)',
                r'([0-9,]+)\s*MXN',
                r'([0-9,]+)\s*pesos'
            ]
            
            for patron in patrones:
                matches = re.findall(patron, texto_completo)
                for match in matches:
                    try:
                        precio = float(match.replace(',', ''))
                        if 300 <= precio <= 15000:
                            return precio
                    except:
                        continue
        except:
            pass
        return None
    
    def extraer_numero_precio(self, texto):
        """Extraer número de precio del texto"""
        if not texto:
            return None
        
        # Patrones de precio
        patrones = [
            r'\$\s*([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)',
            r'([1-9][0-9]{2,4}(?:,?[0-9]{3})*(?:\.[0-9]{2})?)\s*MXN'
        ]
        
        for patron in patrones:
            match = re.search(patron, texto)
            if match:
                try:
                    numero = float(match.group(1).replace(',', ''))
                    if 300 <= numero <= 15000:
                        return numero
                except:
                    continue
        
        return None
    
    def scraping_principal(self, url, fecha_checkin):
        """Función principal de scraping"""
        print(f"\n🎯 SCRAPING ANTI-DETECCIÓN INICIADO")
        print(f"📅 Fecha: {fecha_checkin}")
        print(f"🌐 URL: {url[:100]}...")
        print("=" * 80)
        
        try:
            # Navegación humana
            if not self.navegacion_humana_avanzada(url):
                return self.resultado_error("Error en navegación", fecha_checkin)
            
            # Esperar carga completa
            print("⏳ Esperando carga completa...")
            WebDriverWait(self.driver, 25).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Detectar y manejar bloqueos
            if not self.detectar_y_sortear_bloqueos():
                return self.resultado_error("Página bloqueada", fecha_checkin)
            
            # Verificar contenido básico
            page_source = self.driver.page_source
            if len(page_source) < 10000:
                return self.resultado_error("Página incompleta", fecha_checkin)
            
            # Extraer precio
            precio = self.extraer_precio_con_fallbacks()
            
            if precio and precio > 0:
                print(f"✅ PRECIO EXTRAÍDO: ${precio}")
                return {
                    'status': 'precio_disponible',
                    'price': precio,
                    'fecha': fecha_checkin,
                    'mensaje': f"${precio} - {fecha_checkin} (ANTI-DETECCIÓN)",
                    'extraido': True,
                    'metodo': 'anti_deteccion'
                }
            else:
                print("❌ No se pudo extraer precio")
                return {
                    'status': 'precio_no_extraible',
                    'price': None,
                    'fecha': fecha_checkin,
                    'mensaje': f"Precio no extraíble - {fecha_checkin}",
                    'razon': 'Precio no encontrado con métodos anti-detección'
                }
                
        except Exception as e:
            print(f"❌ Error en scraping: {e}")
            return self.resultado_error(str(e), fecha_checkin)
    
    def resultado_error(self, razon, fecha):
        """Generar resultado de error"""
        return {
            'status': 'error_scraping',
            'price': None,
            'fecha': fecha,
            'mensaje': f"Error - {fecha}",
            'razon': razon
        }
    
    def cerrar(self):
        """Cerrar recursos"""
        if self.driver:
            try:
                self.driver.quit()
                print("🔒 Navegador cerrado")
            except:
                pass

def probar_anti_deteccion():
    """Probar scraper anti-detección"""
    print("🥷 PROBANDO SCRAPER ANTI-DETECCIÓN")
    print("🎯 Sistema avanzado de evasión")
    print("=" * 80)
    
    scraper = None
    try:
        scraper = BookingScraperAntiDeteccion()
        
        if not scraper.driver:
            print("❌ No se pudo inicializar navegador")
            return
        
        # URL de prueba
        base_url = "https://www.booking.com/hotel/mx/lindas-suites-eugenio-sue.es.html"
        fecha_checkin = "2025-08-13"
        fecha_checkout = "2025-08-14"
        
        url_completa = f"{base_url}?checkin={fecha_checkin}&checkout={fecha_checkout}"
        
        print(f"\n🧪 PROBANDO CON ANTI-DETECCIÓN")
        print(f"📅 Fecha: {fecha_checkin}")
        print("-" * 50)
        
        resultado = scraper.scraping_principal(url_completa, fecha_checkin)
        
        print(f"\n📋 RESULTADO FINAL:")
        print(f"Status: {resultado['status']}")
        print(f"Precio: {resultado.get('price', 'N/A')}")
        print(f"Mensaje: {resultado.get('mensaje', 'N/A')}")
        print(f"Razón: {resultado.get('razon', 'N/A')}")
        
        return resultado
        
    except Exception as e:
        print(f"❌ Error en pruebas: {e}")
        return None
        
    finally:
        if scraper:
            scraper.cerrar()

if __name__ == "__main__":
    resultado = probar_anti_deteccion()
    
    if resultado and resultado.get('price'):
        print(f"\n🎯 ¡ÉXITO! Precio extraído: ${resultado['price']}")
    else:
        print("\n❌ No se pudo extraer precio")
