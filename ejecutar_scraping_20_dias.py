#!/usr/bin/env python3
"""
Script para ejecutar scraping de 20 días
"""
import requests
import json
import time

def main():
    print("🚀 Iniciando scraping de 20 días...")
    
    try:
        # Verificar que el servidor esté funcionando
        print("📡 Verificando servidor...")
        status_response = requests.get('http://localhost:5000/api/status', timeout=10)
        if status_response.status_code == 200:
            print("✅ Servidor activo")
        else:
            print("❌ Servidor no responde")
            return
        
        # Configurar scraping de 20 días
        print("🔧 Configurando scraping de 20 días...")
        data = {
            'days': 20,
            'all_hotels': True
        }
        
        print("📤 Enviando solicitud...")
        response = requests.post('http://localhost:5000/api/scraping/start', json=data, timeout=120)
        
        if response.status_code == 200:
            result = response.json()
            print("📋 Resultado:")
            print(f"   ✅ Éxito: {result.get('success', False)}")
            
            if result.get('success'):
                print(f"   🏨 Hoteles procesados: {result.get('hoteles_procesados', 0)}")
                print(f"   📅 Fecha inicio: {result.get('fecha_inicio', 'N/A')}")
                print(f"   📅 Fecha fin: {result.get('fecha_fin', 'N/A')}")
                print(f"   💬 Mensaje: {result.get('message', 'N/A')}")
                print("")
                print("🎉 ¡Scraping de 20 días iniciado exitosamente!")
                print("💡 Puedes ver el progreso en el dashboard: http://localhost:5000")
            else:
                print(f"   ❌ Error: {result.get('error', 'Error desconocido')}")
        else:
            print(f"❌ Error HTTP: {response.status_code}")
            print(f"   Respuesta: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ No se puede conectar al servidor. Asegúrate de que esté ejecutándose en localhost:5000")
    except requests.exceptions.Timeout:
        print("❌ Timeout - El scraping puede estar tomando más tiempo del esperado")
        print("💡 Revisa el dashboard para ver el progreso")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")

if __name__ == "__main__":
    main()
    input("\nPresiona Enter para cerrar...")
