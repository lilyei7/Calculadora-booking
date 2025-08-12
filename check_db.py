import sqlite3

# Conectar a la base de datos
conn = sqlite3.connect('hoteles_precios.db')
cursor = conn.cursor()

# Listar todas las tablas
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("📋 Tablas en la base de datos:")
for table in tables:
    print(f"  - {table[0]}")

# Si hay tablas, mostrar el contenido de cada una
for table in tables:
    table_name = table[0]
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    print(f"\n📊 Tabla '{table_name}': {count} registros")
    
    if count > 0:
        cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
        rows = cursor.fetchall()
        print("   Primeros registros:")
        for row in rows:
            print(f"     {row}")

conn.close()
