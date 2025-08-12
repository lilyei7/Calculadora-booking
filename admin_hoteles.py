#!/usr/bin/env python3
"""
Script para agregar hoteles rápidamente al monitor
"""
import json
import os
import sys
from datetime import datetime

def load_config():
    """Carga la configuración actual"""
    if os.path.exists('hoteles_config.json'):
        with open('hoteles_config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        return {
            "configuracion_global": {
                "dias_adelante": 20,
                "aumento_porcentaje": 25,
                "intervalo_minutos": 1,
                "fecha_inicio_auto": True
            },
            "hoteles": []
        }

def save_config(config):
    """Guarda la configuración"""
    with open('hoteles_config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

def add_hotel_interactive():
    """Agrega un hotel de forma interactiva"""
    print("🏨 AGREGAR NUEVO HOTEL AL MONITOR")
    print("=" * 40)
    
    # Solicitar datos
    nombre = input("📝 Nombre del hotel: ").strip()
    if not nombre:
        print("❌ El nombre es requerido")
        return False
    
    print("\n📋 Pega la URL completa de Booking.com:")
    print("   (Puede ser muy larga, pégala completa)")
    url = input("🔗 URL: ").strip()
    if not url:
        print("❌ La URL es requerida")
        return False
    
    # Parámetros opcionales
    print(f"\n⚙️  Configuración adicional:")
    
    try:
        dias = input("📅 Días adelante (default: 20): ").strip()
        dias = int(dias) if dias else 20
        
        aumento = input("📈 Aumento porcentual (default: 25): ").strip()
        aumento = int(aumento) if aumento else 25
        
    except ValueError:
        print("❌ Los valores numéricos deben ser enteros")
        return False
    
    # Confirmar
    print(f"\n📊 RESUMEN:")
    print(f"   Hotel: {nombre}")
    print(f"   URL: {url[:60]}...")
    print(f"   Días: {dias}")
    print(f"   Aumento: {aumento}%")
    
    confirmar = input("\n✅ ¿Confirmar? (s/N): ").strip().lower()
    if confirmar not in ['s', 'si', 'sí', 'y', 'yes']:
        print("❌ Operación cancelada")
        return False
    
    # Agregar hotel
    config = load_config()
    
    hotel_id = f"hotel_{len(config['hoteles']) + 1}_{int(datetime.now().timestamp())}"
    
    nuevo_hotel = {
        "id": hotel_id,
        "nombre": nombre,
        "url": url,
        "activo": True,
        "dias_adelante": dias,
        "aumento_porcentaje": aumento,
        "fecha_agregado": datetime.now().isoformat()
    }
    
    config['hoteles'].append(nuevo_hotel)
    save_config(config)
    
    print(f"\n✅ Hotel agregado exitosamente!")
    print(f"   ID: {hotel_id}")
    print(f"   El monitor lo detectará automáticamente en el próximo ciclo")
    
    return True

def list_hotels():
    """Lista todos los hoteles configurados"""
    config = load_config()
    hoteles = config.get('hoteles', [])
    
    if not hoteles:
        print("📭 No hay hoteles configurados aún")
        return
    
    print(f"🏨 HOTELES CONFIGURADOS ({len(hoteles)} total)")
    print("=" * 60)
    
    for i, hotel in enumerate(hoteles, 1):
        estado = "🟢 ACTIVO" if hotel.get('activo', True) else "🔴 INACTIVO"
        print(f"\n{i}. {hotel['nombre']}")
        print(f"   ID: {hotel['id']}")
        print(f"   Estado: {estado}")
        print(f"   Días: {hotel.get('dias_adelante', 20)} | Aumento: {hotel.get('aumento_porcentaje', 25)}%")
        print(f"   URL: {hotel['url'][:80]}...")

def toggle_hotel():
    """Activa/desactiva un hotel"""
    config = load_config()
    hoteles = config.get('hoteles', [])
    
    if not hoteles:
        print("📭 No hay hoteles configurados")
        return
    
    print("🔄 ACTIVAR/DESACTIVAR HOTEL")
    print("=" * 30)
    
    # Mostrar lista numerada
    for i, hotel in enumerate(hoteles, 1):
        estado = "🟢 ACTIVO" if hotel.get('activo', True) else "🔴 INACTIVO"
        print(f"{i}. {hotel['nombre']} - {estado}")
    
    try:
        seleccion = int(input(f"\nSelecciona hotel (1-{len(hoteles)}): ")) - 1
        if 0 <= seleccion < len(hoteles):
            hotel = hoteles[seleccion]
            nuevo_estado = not hotel.get('activo', True)
            hotel['activo'] = nuevo_estado
            
            save_config(config)
            
            estado_texto = "ACTIVADO" if nuevo_estado else "DESACTIVADO"
            print(f"✅ Hotel '{hotel['nombre']}' {estado_texto}")
        else:
            print("❌ Selección inválida")
    except ValueError:
        print("❌ Debe ingresar un número")

def show_menu():
    """Muestra el menú principal"""
    print("\n🏨 ADMINISTRADOR DE HOTELES")
    print("=" * 30)
    print("1. ➕ Agregar nuevo hotel")
    print("2. 📋 Listar hoteles")
    print("3. 🔄 Activar/Desactivar hotel")
    print("4. 📊 Ver estado del servicio")
    print("5. 🚀 Iniciar monitor (modo consola)")
    print("6. 🌐 Iniciar aplicación web")
    print("0. 🚪 Salir")
    print("=" * 30)

def show_service_status():
    """Muestra el estado del servicio"""
    print("📊 ESTADO DEL SERVICIO")
    print("=" * 25)
    
    config = load_config()
    hoteles = config.get('hoteles', [])
    activos = [h for h in hoteles if h.get('activo', True)]
    
    print(f"Total hoteles: {len(hoteles)}")
    print(f"Hoteles activos: {len(activos)}")
    print(f"Intervalo: {config.get('configuracion_global', {}).get('intervalo_minutos', 1)} minutos")
    
    if os.path.exists('resultados'):
        archivos = [f for f in os.listdir('resultados') if f.endswith('.json')]
        print(f"Archivos de resultados: {len(archivos)}")
    
    print(f"Configuración: {'hoteles_config.json' if os.path.exists('hoteles_config.json') else 'No encontrada'}")

def main():
    """Función principal"""
    if len(sys.argv) > 1:
        # Modo comando directo
        comando = sys.argv[1].lower()
        if comando == 'add':
            add_hotel_interactive()
        elif comando == 'list':
            list_hotels()
        elif comando == 'status':
            show_service_status()
        else:
            print("Comandos disponibles: add, list, status")
        return
    
    # Modo interactivo
    while True:
        show_menu()
        try:
            opcion = input("\nSelecciona una opción: ").strip()
            
            if opcion == '1':
                add_hotel_interactive()
            elif opcion == '2':
                list_hotels()
            elif opcion == '3':
                toggle_hotel()
            elif opcion == '4':
                show_service_status()
            elif opcion == '5':
                print("🚀 Iniciando monitor en modo consola...")
                os.system('python hotel_monitor_service.py')
            elif opcion == '6':
                print("🌐 Iniciando aplicación web...")
                print("   Accede a: http://localhost:5000")
                os.system('python web_app.py')
            elif opcion == '0':
                print("👋 ¡Hasta luego!")
                break
            else:
                print("❌ Opción inválida")
                
        except KeyboardInterrupt:
            print("\n👋 ¡Hasta luego!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
