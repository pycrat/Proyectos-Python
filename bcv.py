import requests
from datetime import datetime
import sqlite3

def obtener_tasa_bcv_del_dia():
    """Obtiene la tasa BCV del día actual desde múltiples fuentes."""
    tasa = None
    
    # Intento 1: DolarToday
    try:
        url = "https://s3.amazonaws.com/dolartoday/data.json"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "_DolarToday" in data:
                tasa = float(data["_DolarToday"]["dolartoday"])
            elif "USD" in data:
                tasa = float(data["USD"]["dolartoday"])
            if tasa and tasa > 0:
                guardar_tasa_bcv(tasa)
                return tasa
    except Exception as e:
        print(f"Intento 1 fallido: {e}")
    
    # Intento 2: ExchangeRate
    try:
        url = "https://api.exchangerate-api.com/v4/latest/USD"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            tasa = float(data["rates"]["VES"])
            if tasa and tasa > 0:
                guardar_tasa_bcv(tasa)
                return tasa
    except Exception as e:
        print(f"Intento 2 fallido: {e}")
    
    # Intento 3: Última tasa guardada
    tasa_guardada = obtener_ultima_tasa_guardada()
    if tasa_guardada:
        print(f"Usando tasa guardada: {tasa_guardada}")
        return tasa_guardada
    
    # Valor por defecto
    tasa_default = 60.0
    print(f"Usando tasa por defecto: {tasa_default}")
    return tasa_default

def guardar_tasa_bcv(tasa):
    """Guarda la tasa BCV en la base de datos"""
    try:
        with sqlite3.connect("consultorio.db") as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasas_bcv (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha TEXT UNIQUE,
                    tasa REAL
                )
            """)
            fecha_hoy = datetime.now().strftime("%Y-%m-%d")
            cursor.execute("SELECT id FROM tasas_bcv WHERE fecha = ?", (fecha_hoy,))
            if cursor.fetchone():
                cursor.execute("UPDATE tasas_bcv SET tasa = ? WHERE fecha = ?", (tasa, fecha_hoy))
            else:
                cursor.execute("INSERT INTO tasas_bcv (fecha, tasa) VALUES (?, ?)", (fecha_hoy, tasa))
            conn.commit()
            print(f"Tasa BCV guardada: {tasa} - {fecha_hoy}")
    except Exception as e:
        print(f"Error al guardar tasa BCV: {e}")

def obtener_ultima_tasa_guardada():
    """Obtiene la última tasa guardada en la BD"""
    try:
        with sqlite3.connect("consultorio.db") as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT tasa FROM tasas_bcv ORDER BY id DESC LIMIT 1")
            resultado = cursor.fetchone()
            if resultado:
                return resultado[0]
    except Exception as e:
        print(f"Error al obtener tasa guardada: {e}")
    return None

def obtener_tasa_por_fecha(fecha_str):
    """Obtiene la tasa BCV para una fecha específica"""
    try:
        with sqlite3.connect("consultorio.db") as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT tasa FROM tasas_bcv WHERE fecha = ?", (fecha_str,))
            resultado = cursor.fetchone()
            if resultado:
                return resultado[0]
    except:
        pass
    
    print(f"No hay tasa guardada para {fecha_str}, usando tasa actual")
    return obtener_tasa_bcv_del_dia()