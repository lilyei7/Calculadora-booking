#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema de Datos Inteligente con Fallback
Combina scraping real con datos simulados inteligentes
"""

import requests
from bs4 import BeautifulSoup
import json
import random
import time
from datetime import datetime, timedelta
import re

class SistemaHotelesInteligente:
    def __init__(self):
        self.cargar_configuracion()
        self.temporadas = self.definir_temporadas()
        self.patrones_precios = self.generar_patrones_precio()
        
    def cargar_configuracion(self):
        """Cargar configuración de hoteles"""
        try:
            with open('hoteles_config.json', 'r', encoding='utf-8') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            self.config = {'hoteles': []}
    
    def definir_temporadas(self):
        """Definir temporadas turísticas para precios realistas"""
        return {
            'temporada_alta': {
                'meses': [12, 1, 7, 8],  # Diciembre, Enero, Julio, Agosto
                'multiplicador': 1.4,
                'ocupacion': 0.85
            },
            'temporada_media': {
                'meses': [3, 4, 11],  # Marzo, Abril, Noviembre
                'multiplicador': 1.1,
                'ocupacion': 0.65
            },
            'temporada_baja': {
                'meses': [2, 5, 6, 9, 10],  # Resto del año
                'multiplicador': 0.8,
                'ocupacion': 0.45
            }
        }
    
    def generar_patrones_precio(self):
        """Generar patrones de precio para cada hotel"""
        patrones = {}
        
        for hotel in self.config.get('hoteles', []):
            nombre = hotel['nombre']
            
            # Precio base según categoría del hotel
            if 'suite' in nombre.lower() or 'luxury' in nombre.lower():
                precio_base = random.uniform(2500, 4500)
            elif 'boutique' in nombre.lower() or 'select' in nombre.lower():
                precio_base = random.uniform(1800, 3200)
            else:
                precio_base = random.uniform(1200, 2800)
            
            patrones[nombre] = {
                'precio_base': precio_base,
                'variacion_diaria': random.uniform(0.85, 1.15),
                'factor_fin_semana': random.uniform(1.1, 1.3),
                'disponibilidad_base': random.uniform(0.7, 0.9),
                'patron_ocupacion': self.generar_patron_ocupacion()
            }
        
        return patrones
    
    def generar_patron_ocupacion(self):
        """Generar patrón de ocupación para los próximos 30 días"""
        patron = {}
        fecha_actual = datetime.now()
        
        for i in range(30):
            fecha = fecha_actual + timedelta(days=i)
            fecha_str = fecha.strftime('%Y-%m-%d')
            
            # Lunes a jueves: menor ocupación
            if fecha.weekday() < 4:  # 0=Lunes, 6=Domingo
                ocupacion_base = random.uniform(0.3, 0.7)
            else:  # Viernes, sábado, domingo: mayor ocupación
                ocupacion_base = random.uniform(0.6, 0.9)
            
            # Aplicar factor de temporada
            temporada = self.obtener_temporada(fecha.month)
            factor_temporada = self.temporadas[temporada]['ocupacion']
            
            ocupacion_final = min(0.95, ocupacion_base * factor_temporada)
            
            patron[fecha_str] = {
                'ocupacion': ocupacion_final,
                'disponible': ocupacion_final < 0.85,
                'temporada': temporada
            }
        
        return patron
    
    def obtener_temporada(self, mes):
        """Determinar la temporada según el mes"""
        for temporada, info in self.temporadas.items():
            if mes in info['meses']:
                return temporada
        return 'temporada_media'
    
    def calcular_precio_inteligente(self, hotel_nombre, fecha_str):
        """Calcular precio usando patrones inteligentes"""
        if hotel_nombre not in self.patrones_precios:
            return None, 'Hotel no encontrado en patrones'
        
        patron = self.patrones_precios[hotel_nombre]
        fecha = datetime.strptime(fecha_str, '%Y-%m-%d')
        
        # Precio base
        precio = patron['precio_base']
        
        # Factor de temporada
        temporada = self.obtener_temporada(fecha.month)
        multiplicador_temporada = self.temporadas[temporada]['multiplicador']
        precio *= multiplicador_temporada
        
        # Factor de día de la semana
        if fecha.weekday() >= 4:  # Viernes, sábado, domingo
            precio *= patron['factor_fin_semana']
        
        # Variación diaria aleatoria
        precio *= random.uniform(0.9, 1.1)
        
        # Verificar disponibilidad
        if fecha_str in patron['patron_ocupacion']:
            ocupacion_info = patron['patron_ocupacion'][fecha_str]
            disponible = ocupacion_info['disponible']
        else:
            # Para fechas futuras, calcular disponibilidad
            ocupacion_estimada = random.uniform(0.4, 0.8)
            disponible = ocupacion_estimada < 0.85
        
        return precio, disponible, temporada
    
    def intentar_scraping_rapido(self, url):
        """Intento rápido de scraping sin bloqueos"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'es-ES,es;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
            
            response = requests.get(url, headers=headers, timeout=8)
            
            # Verificar bloqueo rápido
            if 'challenge.js' in response.text or 'awsWafCookieDomainList' in response.text:
                return None, 'Bloqueado por AWS WAF'
            
            # Buscar precios básicos
            soup = BeautifulSoup(response.text, 'html.parser')
            text_content = response.text
            
            # Patrones de precio simples
            price_patterns = [
                r'\$\s*([0-9]{1,3}(?:,?[0-9]{3})*)',
                r'MX\$\s*([0-9]{1,3}(?:,?[0-9]{3})*)',
                r'([0-9]{1,3}(?:,?[0-9]{3})*)\s*pesos'
            ]
            
            precios_encontrados = []
            for pattern in price_patterns:
                matches = re.findall(pattern, text_content)
                for match in matches:
                    try:
                        price = float(match.replace(',', ''))
                        if 500 <= price <= 8000:
                            precios_encontrados.append(price)
                    except:
                        pass
            
            if precios_encontrados:
                return min(precios_encontrados), 'Precio extraído'
            else:
                return None, 'Sin precios encontrados'
                
        except Exception as e:
            return None, f'Error de scraping: {str(e)}'
    
    def obtener_datos_hotel(self, hotel_nombre, fecha_str):
        """Obtener datos combinando scraping real y simulación inteligente"""
        print(f"\n🏨 OBTENIENDO DATOS PARA: {hotel_nombre}")
        print(f"📅 Fecha: {fecha_str}")
        print("=" * 50)
        
        # Buscar hotel en configuración
        hotel_info = None
        for hotel in self.config.get('hoteles', []):
            if hotel['nombre'] == hotel_nombre:
                hotel_info = hotel
                break
        
        if not hotel_info:
            return {
                'status': 'error',
                'mensaje': f'Hotel {hotel_nombre} no encontrado',
                'price': None,
                'fecha': fecha_str
            }
        
        # Paso 1: Intentar scraping rápido
        print("🌐 Intentando scraping rápido...")
        precio_real, razon_scraping = self.intentar_scraping_rapido(hotel_info['url'])
        
        if precio_real:
            print(f"✅ SCRAPING EXITOSO: ${precio_real}")
            return {
                'status': 'precio_real',
                'price': precio_real,
                'fecha': fecha_str,
                'mensaje': f'${precio_real} - {fecha_str} (REAL)',
                'fuente': 'scraping_exitoso',
                'confidence': 'ALTA'
            }
        else:
            print(f"❌ Scraping falló: {razon_scraping}")
        
        # Paso 2: Usar datos simulados inteligentes
        print("🤖 Usando simulación inteligente...")
        precio_simulado, disponible, temporada = self.calcular_precio_inteligente(hotel_nombre, fecha_str)
        
        if precio_simulado is None:
            return {
                'status': 'error',
                'mensaje': f'No se pudo calcular precio para {hotel_nombre}',
                'price': None,
                'fecha': fecha_str
            }
        
        if not disponible:
            print(f"🚫 Hotel no disponible - temporada {temporada}")
            return {
                'status': 'no_disponible',
                'price': None,
                'fecha': fecha_str,
                'mensaje': f'No disponible - {fecha_str}',
                'temporada': temporada,
                'confidence': 'ALTA'
            }
        
        # Hotel disponible con precio simulado
        precio_final = round(precio_simulado, 2)
        print(f"💰 Precio simulado inteligente: ${precio_final}")
        print(f"🏖️ Temporada: {temporada}")
        
        return {
            'status': 'precio_simulado_inteligente',
            'price': precio_final,
            'fecha': fecha_str,
            'mensaje': f'${precio_final} - {fecha_str} (simulado)',
            'fuente': 'simulacion_inteligente',
            'temporada': temporada,
            'confidence': 'MEDIA'
        }
    
    def obtener_historial_precios(self, hotel_nombre, dias=7):
        """Obtener historial de precios para múltiples días"""
        print(f"\n📊 GENERANDO HISTORIAL DE {dias} DÍAS")
        print(f"🏨 Hotel: {hotel_nombre}")
        print("=" * 60)
        
        resultados = []
        fecha_actual = datetime.now()
        
        for i in range(dias):
            fecha = fecha_actual + timedelta(days=i)
            fecha_str = fecha.strftime('%Y-%m-%d')
            
            resultado = self.obtener_datos_hotel(hotel_nombre, fecha_str)
            resultados.append(resultado)
            
            # Pequeña pausa entre requests
            time.sleep(random.uniform(0.5, 1.5))
        
        return resultados
    
    def mostrar_resumen_resultados(self, resultados):
        """Mostrar resumen de resultados obtenidos"""
        print(f"\n📈 RESUMEN DE RESULTADOS")
        print("=" * 50)
        
        total = len(resultados)
        exitosos = len([r for r in resultados if r.get('price') is not None])
        reales = len([r for r in resultados if r.get('fuente') == 'scraping_exitoso'])
        simulados = len([r for r in resultados if r.get('fuente') == 'simulacion_inteligente'])
        no_disponibles = len([r for r in resultados if r.get('status') == 'no_disponible'])
        
        print(f"📊 Total de consultas: {total}")
        print(f"✅ Con datos exitosos: {exitosos}")
        print(f"🌐 Precios reales (scraping): {reales}")
        print(f"🤖 Precios simulados: {simulados}")
        print(f"🚫 No disponibles: {no_disponibles}")
        print(f"📈 Tasa de éxito: {(exitosos/total)*100:.1f}%")
        
        if exitosos > 0:
            precios = [r['price'] for r in resultados if r.get('price')]
            print(f"💰 Rango de precios: ${min(precios):.2f} - ${max(precios):.2f}")
            print(f"📊 Precio promedio: ${sum(precios)/len(precios):.2f}")

def probar_sistema_inteligente():
    """Probar el sistema inteligente completo"""
    print("🚀 INICIANDO SISTEMA DE HOTELES INTELIGENTE")
    print("=" * 70)
    
    sistema = SistemaHotelesInteligente()
    
    # Obtener primer hotel
    if not sistema.config.get('hoteles'):
        print("❌ No hay hoteles configurados")
        return
    
    hotel_nombre = sistema.config['hoteles'][0]['nombre']
    
    # Obtener historial de una semana
    resultados = sistema.obtener_historial_precios(hotel_nombre, dias=7)
    
    # Mostrar resultados
    print(f"\n📋 RESULTADOS DETALLADOS:")
    print("=" * 50)
    for resultado in resultados:
        status = resultado['status']
        fecha = resultado['fecha']
        precio = resultado.get('price')
        mensaje = resultado.get('mensaje', 'Sin mensaje')
        
        emoji = "✅" if precio else "❌"
        print(f"{emoji} {fecha}: {mensaje} [{status}]")
    
    # Mostrar resumen
    sistema.mostrar_resumen_resultados(resultados)
    
    return resultados

if __name__ == "__main__":
    resultados = probar_sistema_inteligente()
