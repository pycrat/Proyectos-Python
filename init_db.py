import sqlite3
import os

def inicializar_base_datos():
    """Elimina y recrea todas las tablas con la estructura correcta"""
    
    if os.path.exists("consultorio.db"):
        os.remove("consultorio.db")
        print("🔄 Base de datos anterior eliminada")
    
    with sqlite3.connect("consultorio.db") as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE citas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT,
                horario TEXT,
                paciente TEXT,
                monto_usd REAL,
                propina_usd REAL,
                tasa_bcv_dia REAL,
                estatus TEXT
            )
        """)
        print("✅ Tabla 'citas' creada")
        
        cursor.execute("""
            CREATE TABLE clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT,
                telefono TEXT
            )
        """)
        print("✅ Tabla 'clientes' creada")
        
        cursor.execute("""
            CREATE TABLE gastos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT,
                descripcion TEXT,
                monto REAL,
                moneda TEXT,
                tasa_bcv_dia REAL,
                categoria TEXT
            )
        """)
        print("✅ Tabla 'gastos' creada")
        
        cursor.execute("""
            CREATE TABLE tasas_bcv (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT UNIQUE,
                tasa REAL
            )
        """)
        print("✅ Tabla 'tasas_bcv' creada")
        
        conn.commit()
        print("\n🎉 Base de datos inicializada correctamente")

if __name__ == "__main__":
    inicializar_base_datos()