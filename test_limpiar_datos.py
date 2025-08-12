#!/usr/bin/env python3
"""
Script para probar el limpiado de todos los datos históricos
"""
import requests
import json

def main():
    print("🧹 Probando funcionalidad de limpiar TODOS los datos históricos...")
    
    try:
        # Verificar cuántos registros hay antes
        print("📊 Verificando datos actuales...")
        info_response = requests.get('http://localhost:5000/api/database/info', timeout=10)
        if info_response.status_code == 200:
            info_data = info_response.json()
            print(f"   📋 Registros actuales: {info_data.get('total_registros', 'N/A')}")
        
        # Limpiar todos los datos históricos
        print("🗑️ Limpiando TODOS los datos históricos...")
        response = requests.post('http://localhost:5000/api/database/clear-all', timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Resultado exitoso:")
            print(f"   🗑️ Registros eliminados: {result.get('registros_eliminados', 0)}")
            print(f"   📊 Total que había: {result.get('registros_totales', 0)}")
            print(f"   💬 Mensaje: {result.get('message', 'N/A')}")
            
            # Verificar que efectivamente se limpiaron
            print("\n🔍 Verificando limpieza...")
            verify_response = requests.get('http://localhost:5000/api/database/info', timeout=10)
            if verify_response.status_code == 200:
                verify_data = verify_response.json()
                registros_restantes = verify_data.get('total_registros', 0)
                print(f"   📋 Registros restantes: {registros_restantes}")
                
                if registros_restantes == 0:
                    print("   ✅ ¡Perfecto! Todos los datos históricos fueron eliminados")
                else:
                    print(f"   ⚠️ Atención: Aún quedan {registros_restantes} registros")
            
        else:
            print(f"❌ Error HTTP: {response.status_code}")
            print(f"   Respuesta: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ No se puede conectar al servidor. Asegúrate de que esté ejecutándose en localhost:5000")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")

if __name__ == "__main__":
    main()
    input("\nPresiona Enter para cerrar...")
