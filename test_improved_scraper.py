#!/usr/bin/env python3
"""
Test mejorado para verificar la extracción de precios y disponibilidad
"""

from hotel_price_scraper import HotelPriceScraper
from datetime import datetime, timedelta

def test_improved_scraper():
    """Prueba el scraper mejorado con casos realistas"""
    
    scraper = HotelPriceScraper('https://www.booking.com/hotel/mx/park-inn-by-radisson-mazatlan.html')
    
    print("=" * 60)
    print("🔧 TEST DEL SCRAPER MEJORADO")
    print("=" * 60)
    
    # Test 1: HTML con precio disponible (simulando la imagen que mostraste)
    print("\n🧪 TEST 1: HTML con precio MXN 1,338 disponible")
    html_with_price = """
    <html>
    <body>
        <div class="hprt-table">
            <div class="bui-price-display__value">MXN 1,338</div>
            <div class="property-view__price-display">
                <span class="bui-price-display__value">1338</span>
            </div>
        </div>
        <div class="hprt-table tbody">
            <tr class="room-row">
                <td>Habitación - 1 cama extragrande - No fumadores</td>
                <td class="hprt-table-cell-price">
                    <div class="bui-price-display__value">MXN 1,338</div>
                </td>
            </tr>
        </div>
    </body>
    </html>
    """
    
    # Test de extracción de precio
    print("🔍 Probando extracción de precio...")
    price = scraper.extract_price_from_page(html_with_price)
    print(f"💰 Precio extraído: ${price:.2f}" if price else "❌ No se pudo extraer precio")
    
    # Test de disponibilidad
    print("\n🔍 Probando detección de disponibilidad...")
    availability = scraper.check_availability(html_with_price)
    print(f"✅ Disponible: {availability['disponible']}")
    print(f"📊 Status: {availability['status']}")
    print(f"📝 Mensaje: {availability['mensaje']}")
    
    # Test 2: HTML sin disponibilidad real
    print("\n\n🧪 TEST 2: HTML sin disponibilidad real")
    html_no_availability = """
    <html>
    <body>
        <div class="bui-banner--error">
            <p>No hay habitaciones disponibles para estas fechas</p>
        </div>
        <div class="no-results">
            <h2>Lo sentimos, no hay habitaciones disponibles</h2>
        </div>
    </body>
    </html>
    """
    
    print("🔍 Probando detección de no disponibilidad...")
    availability2 = scraper.check_availability(html_no_availability)
    print(f"❌ Disponible: {availability2['disponible']}")
    print(f"📊 Status: {availability2['status']}")
    print(f"📝 Mensaje: {availability2['mensaje']}")
    
    # Test 3: Precio con formato mexicano
    print("\n\n🧪 TEST 3: Formatos de precio mexicanos")
    price_formats = [
        "MXN 1,338",
        "$ 1,338",
        "1338 pesos",
        "Total: 1,338",
        "MX$ 1338.50"
    ]
    
    for format_test in price_formats:
        test_html = f'<div class="price">{format_test}</div>'
        extracted_price = scraper.extract_price_from_page(test_html)
        result = f"✅ ${extracted_price:.2f}" if extracted_price else "❌ No extraído"
        print(f"'{format_test}' → {result}")

def test_real_booking_url():
    """Prueba con una URL real de Booking.com"""
    
    print("\n\n" + "=" * 60)
    print("🌐 TEST CON URL REAL DE BOOKING.COM")
    print("=" * 60)
    
    scraper = HotelPriceScraper('https://www.booking.com/hotel/mx/park-inn-by-radisson-mazatlan.html')
    
    # Fecha de mañana
    tomorrow = datetime.now() + timedelta(days=1)
    day_after = tomorrow + timedelta(days=1)
    
    print(f"📅 Probando fechas: {tomorrow.strftime('%d/%m/%Y')} - {day_after.strftime('%d/%m/%Y')}")
    
    try:
        result = scraper.scrape_price_for_date(tomorrow, day_after)
        
        print(f"\n📊 RESULTADO:")
        print(f"💰 Precio: ${result['precio_original']:.2f}" if result['precio_original'] else "❌ Sin precio")
        print(f"📈 Estado: {result.get('status', 'unknown')}")
        print(f"✅ Disponibilidad: {result.get('availability_status', 'unknown')}")
        print(f"📝 Mensaje: {result.get('status_mensaje', 'Sin mensaje')}")
        print(f"🔗 URL: {result.get('url', 'Sin URL')}")
        
    except Exception as e:
        print(f"❌ Error en la prueba real: {str(e)}")

if __name__ == "__main__":
    test_improved_scraper()
    test_real_booking_url()
