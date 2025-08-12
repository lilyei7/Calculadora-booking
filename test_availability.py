#!/usr/bin/env python3
"""
Test de la funcionalidad de detección de disponibilidad
"""

from hotel_price_scraper import HotelPriceScraper

def test_availability_detection():
    """Prueba la detección de disponibilidad"""
    
    scraper = HotelPriceScraper('https://www.booking.com/hotel/example')
    
    # Test 1: HTML con no disponibilidad
    print("=" * 50)
    print("TEST 1: No hay disponibilidad")
    test_html_1 = """
    <div class='sr-detail'>
        <p>No hay disponibilidad para estas fechas</p>
        <span class='price'>$150</span>
    </div>
    """
    
    result1 = scraper.check_availability(test_html_1)
    print(f"Status: {result1['status']}")
    print(f"Mensaje: {result1['mensaje']}")
    print(f"Disponible: {result1['disponible']}")
    
    # Test 2: HTML con precio disponible
    print("\n" + "=" * 50)
    print("TEST 2: Precio disponible")
    test_html_2 = """
    <div class='sr-detail'>
        <span class='bui-price-display__value'>$150</span>
        <p>Disponible</p>
    </div>
    """
    
    result2 = scraper.check_availability(test_html_2)
    print(f"Status: {result2['status']}")
    print(f"Mensaje: {result2['mensaje']}")
    print(f"Disponible: {result2['disponible']}")
    
    # Test 3: HTML con sold out
    print("\n" + "=" * 50)
    print("TEST 3: Sold out")
    test_html_3 = """
    <div class='property-card'>
        <span>Sold out</span>
        <p>This property is currently unavailable</p>
    </div>
    """
    
    result3 = scraper.check_availability(test_html_3)
    print(f"Status: {result3['status']}")
    print(f"Mensaje: {result3['mensaje']}")
    print(f"Disponible: {result3['disponible']}")

if __name__ == "__main__":
    test_availability_detection()
