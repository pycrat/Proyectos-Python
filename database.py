import sqlite3

class ServidorDatos:
    @staticmethod
    def inicializar_db():
        conexion = sqlite3.connect("consultorio.db")
        cursor = conexion.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS citas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                hora TEXT NOT NULL,
                nombre_cliente TEXT NOT NULL,
                estado TEXT DEFAULT 'Pendiente',
                servicio TEXT DEFAULT 'Quiropedia',
                precio REAL DEFAULT 0.0,
                propina REAL DEFAULT 0.0,
                tasa_bcv REAL DEFAULT 1.0,
                precio_bs REAL DEFAULT 0.0,
                propina_bs REAL DEFAULT 0.0
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gastos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                leyenda TEXT NOT NULL,
                monto REAL NOT NULL,
                tasa_bcv REAL DEFAULT 1.0,
                monto_bs REAL DEFAULT 0.0
            )
        """)
        conexion.commit()
        conexion.close()