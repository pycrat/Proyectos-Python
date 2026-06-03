import flet as ft
import sqlite3
from datetime import datetime
import bcv

def obtener_vista_gastos(page: ft.Page, txt_tasa_bcv_hoy: ft.TextField):
    lista_gastos = ft.Column(spacing=5, scroll=ft.ScrollMode.ALWAYS, expand=True)
    
    dlg_resumen_gastos = ft.AlertDialog(
        title=ft.Text("📊 Gastos Agrupados por Categoría"),
        content=ft.Column(scroll=ft.ScrollMode.ALWAYS, height=400),
    )

    input_monto_gasto = ft.TextField(label="Monto", text_style=ft.TextStyle(size=14), keyboard_type=ft.KeyboardType.NUMBER)
    input_descripcion = ft.TextField(label="Descripción (opcional)", text_style=ft.TextStyle(size=14))
    input_cat_gasto = ft.Dropdown(
        label="Categoría",
        options=[
            ft.dropdown.Option("Alimentación"),
            ft.dropdown.Option("Transporte"),
            ft.dropdown.Option("Insumos Médicos"),
            ft.dropdown.Option("Yummy / Delivery"),
            ft.dropdown.Option("Servicios"),
            ft.dropdown.Option("Alquiler"),
            ft.dropdown.Option("Otros Varios")
        ]
    )
    radio_moneda = ft.RadioGroup(content=ft.Row([
        ft.Radio(value="USD", label="USD ($)"),
        ft.Radio(value="VES", label="Bolívares (Bs)")
    ]))
    radio_moneda.value = "USD"

    def cargar_lista_gastos():
        lista_gastos.controls.clear()
        try:
            with sqlite3.connect("consultorio.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS gastos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        fecha TEXT,
                        descripcion TEXT,
                        monto REAL,
                        moneda TEXT,
                        tasa_bcv_dia REAL,
                        categoria TEXT
                    )
                """)
                cursor.execute("SELECT fecha, descripcion, monto, moneda, tasa_bcv_dia, categoria FROM gastos ORDER BY id DESC LIMIT 50")
                filas = cursor.fetchall()
        except Exception as ex:
            print("Error al cargar gastos:", ex)
            return

        for fecha, desc, monto, moneda, tasa, cat in filas:
            simbolo = "$" if moneda == "USD" else "Bs."
            monto_bs = monto * tasa if moneda == "USD" and tasa else monto
            lista_gastos.controls.append(
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.MONEY_OFF_OUTLINED, color=ft.Colors.RED_400),
                    title=ft.Text(f"{cat} — {simbolo}{monto:.2f}"),
                    subtitle=ft.Text(f"Bs. {monto_bs:,.2f} | {fecha} | {desc or 'Sin descripción'}", size=11)
                )
            )
        page.update()

    def mostrar_resumen_agrupado(e):
        gastos_por_categoria = {}
        total_mes_bs = 0
        fecha_actual = datetime.now()
        inicio_mes = fecha_actual.replace(day=1).strftime("%Y-%m-%d")
        
        try:
            with sqlite3.connect("consultorio.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT monto, moneda, tasa_bcv_dia, categoria 
                    FROM gastos 
                    WHERE fecha >= ?
                """, (inicio_mes,))
                
                for monto, moneda, tasa, cat in cursor.fetchall():
                    monto_bs = monto * tasa if moneda == "USD" and tasa else monto
                    gastos_por_categoria[cat] = gastos_por_categoria.get(cat, 0) + monto_bs
                    total_mes_bs += monto_bs
        except Exception as ex:
            print("Error al agrupar gastos:", ex)

        contenido = []
        for cat, total in sorted(gastos_por_categoria.items(), key=lambda x: x[1], reverse=True):
            porcentaje = (total / total_mes_bs * 100) if total_mes_bs > 0 else 0
            contenido.append(
                ft.Container(
                    bgcolor=ft.Colors.WHITE,
                    padding=10,
                    border_radius=8,
                    content=ft.Column([
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(cat, weight=ft.FontWeight.BOLD, size=14),
                                ft.Text(f"Bs. {total:,.2f}", size=14, color=ft.Colors.RED_700)
                            ]
                        ),
                        ft.ProgressBar(value=porcentaje/100, color=ft.Colors.RED_400, bgcolor=ft.Colors.GREY_200),
                        ft.Text(f"{porcentaje:.1f}% del total", size=11, color=ft.Colors.GREY_600)
                    ])
                )
            )
        
        contenido.append(ft.Divider())
        contenido.append(
            ft.Text(f"💸 TOTAL MES: Bs. {total_mes_bs:,.2f}", 
                   weight=ft.FontWeight.BOLD, size=16, color=ft.Colors.RED_700)
        )
        
        dlg_resumen_gastos.content = ft.Column(controls=contenido, scroll=ft.ScrollMode.ALWAYS)
        page.dialog = dlg_resumen_gastos
        dlg_resumen_gastos.open = True
        page.update()

    def registrar_gasto(e):
        if input_monto_gasto.value and input_cat_gasto.value:
            fecha_hoy = datetime.now().strftime("%Y-%m-%d")
            tasa_dia = bcv.obtener_tasa_bcv_del_dia()
            moneda = radio_moneda.value
            
            try:
                with sqlite3.connect("consultorio.db") as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT INTO gastos (fecha, descripcion, monto, moneda, tasa_bcv_dia, categoria) VALUES (?, ?, ?, ?, ?, ?)",
                        (fecha_hoy, input_descripcion.value.strip(), float(input_monto_gasto.value), 
                         moneda, tasa_dia if moneda == "USD" else 1, input_cat_gasto.value)
                    )
                    conn.commit()
            except Exception as ex:
                print("Error al registrar gasto:", ex)
            
            input_monto_gasto.value = ""
            input_descripcion.value = ""
            cargar_lista_gastos()

    layout = ft.Column(
        spacing=12,
        expand=True,
        controls=[
            ft.Text(value="💸 Registro de Egresos y Gastos", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY_900),
            input_monto_gasto,
            input_descripcion,
            radio_moneda,
            input_cat_gasto,
            ft.ElevatedButton("Registrar Gasto", icon=ft.Icons.SAVE, on_click=registrar_gasto, bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE),
            ft.ElevatedButton("📊 Ver Resumen Agrupado", on_click=mostrar_resumen_agrupado, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            ft.Divider(height=1),
            ft.Text("Últimos 50 gastos:", size=13, weight=ft.FontWeight.BOLD),
            lista_gastos
        ]
    )

    layout.init_callback = cargar_lista_gastos
    return layout