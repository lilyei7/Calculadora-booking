import sqlite3
from datetime import datetime, timedelta

conn = sqlite3.connect('hoteles_precios.db')
cursor = conn.cursor()

# Verificar fechas de los datos
cursor.execute('SELECT COUNT(*) FROM precios_historicos')
total = cursor.fetchone()[0]
print(f"📊 Total de registros: {total}")

cursor.execute('SELECT COUNT(*) FROM precios_historicos WHERE fecha_obtencion >= datetime("now", "-7 days")')
last_7_days = cursor.fetchone()[0]
print(f"📅 Registros últimos 7 días: {last_7_days}")

cursor.execute('SELECT COUNT(*) FROM precios_historicos WHERE fecha_obtencion >= datetime("now", "-1 days")')
last_1_day = cursor.fetchone()[0]
print(f"📅 Registros último día: {last_1_day}")

cursor.execute('SELECT fecha_obtencion, fecha_checkin FROM precios_historicos LIMIT 5')
print("\n📋 Primeras 5 fechas:")
for row in cursor.fetchall():
    print(f"   Obtenido: {row[0]}, Check-in: {row[1]}")

# Probar la consulta que usa get_recent_prices con days=1000 (muy amplio)
cursor.execute('SELECT COUNT(*) FROM precios_historicos WHERE fecha_obtencion >= datetime("now", "-1000 days")')
wide_range = cursor.fetchone()[0]
print(f"\n🔍 Registros últimos 1000 días: {wide_range}")

conn.close()
