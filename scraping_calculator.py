#!/usr/bin/env python3
"""
Calculadora de Tiempo de Scraping
Estima el tiempo necesario para scraping masivo de hoteles
"""

import math
from datetime import datetime, timedelta

def calculate_scraping_time():
    print("🧮 CALCULADORA DE TIEMPO DE SCRAPING")
    print("=" * 60)
    
    # Parámetros base
    hoteles = 50
    dias_adelante = 20
    delay_entre_requests = 2  # segundos entre cada request
    delay_entre_hoteles = 5   # segundos entre hoteles
    timeout_request = 15      # timeout por request
    workers_concurrentes = 5  # hilos paralelos
    
    print(f"📈 ESCENARIO:")
    print(f"   • Hoteles: {hoteles}")
    print(f"   • Días por hotel: {dias_adelante}")
    print(f"   • Total requests: {hoteles * dias_adelante:,}")
    print(f"   • Delay entre requests: {delay_entre_requests}s")
    print(f"   • Delay entre hoteles: {delay_entre_hoteles}s")
    print(f"   • Timeout por request: {timeout_request}s")
    
    print(f"\n⏱️  CÁLCULOS DE TIEMPO:")
    
    # 1. Scraping Secuencial (uno por uno)
    tiempo_secuencial = (hoteles * dias_adelante * (delay_entre_requests + timeout_request)) + (hoteles * delay_entre_hoteles)
    horas_secuencial = tiempo_secuencial / 3600
    
    print(f"   1️⃣ SECUENCIAL (uno por uno):")
    print(f"      └─ Tiempo total: {tiempo_secuencial:,.0f} segundos")
    print(f"      └─ Equivale a: {horas_secuencial:.1f} horas")
    print(f"      └─ Equivale a: {horas_secuencial/24:.1f} días")
    
    # 2. Scraping con Workers Paralelos
    requests_por_worker = math.ceil((hoteles * dias_adelante) / workers_concurrentes)
    tiempo_paralelo = (requests_por_worker * (delay_entre_requests + timeout_request)) + (hoteles * delay_entre_hoteles / workers_concurrentes)
    horas_paralelo = tiempo_paralelo / 3600
    
    print(f"\n   2️⃣ CON {workers_concurrentes} WORKERS PARALELOS:")
    print(f"      └─ Requests por worker: {requests_por_worker}")
    print(f"      └─ Tiempo total: {tiempo_paralelo:,.0f} segundos")
    print(f"      └─ Equivale a: {horas_paralelo:.1f} horas")
    print(f"      └─ Equivale a: {horas_paralelo/24:.1f} días")
    
    # 3. Scraping Inteligente (por lotes)
    lotes = math.ceil(hoteles / 10)  # 10 hoteles por lote
    tiempo_por_lote = (10 * dias_adelante * delay_entre_requests) + (10 * delay_entre_hoteles)
    tiempo_inteligente = lotes * tiempo_por_lote
    horas_inteligente = tiempo_inteligente / 3600
    
    print(f"\n   3️⃣ SCRAPING INTELIGENTE (lotes de 10):")
    print(f"      └─ Lotes necesarios: {lotes}")
    print(f"      └─ Tiempo por lote: {tiempo_por_lote:,.0f}s")
    print(f"      └─ Tiempo total: {tiempo_inteligente:,.0f} segundos")
    print(f"      └─ Equivale a: {horas_inteligente:.1f} horas")
    
    print(f"\n🚀 OPTIMIZACIÓN RECOMENDADA:")
    print(f"   • Usar scraping paralelo con {workers_concurrentes} workers")
    print(f"   • Procesar en lotes de 10 hoteles")
    print(f"   • Tiempo estimado: {horas_paralelo:.1f} horas")
    
    # Frecuencia de actualización
    print(f"\n⏰ FRECUENCIA ÓPTIMA:")
    tiempo_ciclo_completo = horas_paralelo
    
    if tiempo_ciclo_completo < 1:
        frecuencia_recomendada = 30  # minutos
        ciclos_por_dia = 24 * 60 / frecuencia_recomendada
        print(f"   • Actualización cada: {frecuencia_recomendada} minutos")
        print(f"   • Ciclos completos por día: {ciclos_por_dia:.1f}")
    elif tiempo_ciclo_completo < 4:
        frecuencia_recomendada = 4  # horas
        ciclos_por_dia = 24 / frecuencia_recomendada
        print(f"   • Actualización cada: {frecuencia_recomendada} horas")
        print(f"   • Ciclos completos por día: {ciclos_por_dia:.1f}")
    else:
        frecuencia_recomendada = 24  # horas (diario)
        print(f"   • Actualización cada: {frecuencia_recomendada} horas (diario)")
        print(f"   • 1 ciclo completo por día")
    
    print(f"\n💡 ESTRATEGIAS ADICIONALES:")
    print(f"   • Cache de 2-4 horas para URLs ya scrapeadas")
    print(f"   • Scraping diferencial (solo fechas que cambiaron)")
    print(f"   • Priorizar hoteles con más demanda")
    print(f"   • User-Agent rotation para evitar bloqueos")
    print(f"   • Proxy rotation si es necesario")
    
    return {
        'hoteles': hoteles,
        'dias_adelante': dias_adelante,
        'tiempo_secuencial_horas': horas_secuencial,
        'tiempo_paralelo_horas': horas_paralelo,
        'tiempo_inteligente_horas': horas_inteligente,
        'frecuencia_recomendada': frecuencia_recomendada
    }

def calculate_booking_limits():
    print(f"\n🛡️  LÍMITES DE BOOKING.COM:")
    print(f"   • Rate limit típico: ~100 requests/hora por IP")
    print(f"   • Bloqueo temporal: después de 500+ requests rápidos")
    print(f"   • Recomendación: máximo 50 requests/hora")
    print(f"   • Delay mínimo entre requests: 2-3 segundos")
    
def recommend_architecture():
    print(f"\n🏗️  ARQUITECTURA RECOMENDADA:")
    print(f"""
   📋 COLA DE TAREAS:
      ├─ Redis/SQLite para cola de scraping
      ├─ Priorización por demanda
      └─ Retry automático con backoff
   
   🔄 WORKERS PARALELOS:
      ├─ 3-5 workers concurrentes
      ├─ Balanceador de carga
      └─ Monitoreo de health checks
   
   💾 CACHE INTELIGENTE:
      ├─ Cache por 2-4 horas
      ├─ Invalidación selectiva
      └─ Compresión de datos
   
   🔍 MONITOREO:
      ├─ Métricas de performance
      ├─ Alertas de bloqueos
      └─ Dashboard de estado
    """)

if __name__ == "__main__":
    results = calculate_scraping_time()
    calculate_booking_limits()
    recommend_architecture()
    
    print(f"\n✅ RESUMEN EJECUTIVO:")
    print(f"   Para {results['hoteles']} hoteles x {results['dias_adelante']} días:")
    print(f"   • Tiempo estimado: {results['tiempo_paralelo_horas']:.1f} horas")
    print(f"   • Frecuencia óptima: cada {results['frecuencia_recomendada']} minutos/horas")
    print(f"   • Arquitectura: Workers paralelos + Cache + Cola inteligente")
