import flet as ft
import sqlite3
from datetime import datetime, timedelta

def obtener_vista_reportes(page: ft.Page, txt_tasa_bcv_hoy: ft.TextField):
    meses_nombres = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", 
                     "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    mes_actual = datetime.now().month
    anio_actual = datetime.now().year
    
    dropdown_mes = ft.Dropdown(
        label="Seleccionar mes",
        width=150,
        options=[ft.dropdown.Option(str(i), f"{meses_nombres[i-1]} {anio_actual}") for i in range(1, 13)],
        value=str(mes_actual)
    )
    
    dropdown_anio = ft.Dropdown(
        label="Año",
        width=100,
        options=[ft.dropdown.Option(str(a), str(a)) for a in range(anio_actual-2, anio_actual+1)],
        value=str(anio_actual)
    )

    txt_ingresos_mes_bs = ft.Text(value="Bs. 0.00", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_700)
    txt_gastos_mes_bs = ft.Text(value="Bs. 0.00", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700)
    txt_balance_neto_bs = ft.Text(value="Bs. 0.00", size=20, weight=ft.FontWeight.BOLD)
    txt_ganancia_real = ft.Text(value="Bs. 0.00", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700)
    
    lista_balance_semanal = ft.Column(spacing=5, scroll=ft.ScrollMode.ALWAYS)
    lista_gastos_categoria = ft.Column(spacing=5)

    def cargar_ventana_reportes(e=None):
        lista_balance_semanal.controls.clear()
        lista_gastos_categoria.controls.clear()
        
        try:
            mes = int(dropdown_mes.value)
            anio = int(dropdown_anio.value)
        except:
            mes = datetime.now().month
            anio = datetime.now().year
        
        inicio_mes = datetime(anio, mes, 1)
        if mes == 12:
            fin_mes = datetime(anio+1, 1, 1) - timedelta(days=1)
        else:
            fin_mes = datetime(anio, mes+1, 1) - timedelta(days=1)
        
        ingresos_mes_bs = 0
        gastos_mes_bs = 0
        ganancia_real_bs = 0
        balance_por_semana = {}
        gastos_por_categoria = {}
        
        try:
            with sqlite3.connect("consultorio.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT fecha, monto_usd, propina_usd, tasa_bcv_dia 
                    FROM citas 
                    WHERE estatus = 'Realizada'
                """)
                for f_str, monto, propina, tasa in cursor.fetchall():
                    if not tasa:
                        continue
                    try:
                        f_date = datetime.strptime(f_str.split(" ")[0], "%Y-%m-%d")
                    except:
                        continue
                    
                    if inicio_mes <= f_date <= fin_mes:
                        ingreso_bs = (monto + propina) * tasa
                        ganancia_bs = ((monto * 0.45) + propina) * tasa
                        ingresos_mes_bs += ingreso_bs
                        ganancia_real_bs += ganancia_bs
                        
                        semana = (f_date - inicio_mes).days // 7 + 1
                        balance_por_semana[semana] = balance_por_semana.get(semana, 0) + ingreso_bs
                
                cursor.execute("""
                    SELECT fecha, monto, moneda, tasa_bcv_dia, categoria 
                    FROM gastos
                """)
                for f_str, monto, moneda, tasa, cat in cursor.fetchall():
                    try:
                        f_date = datetime.strptime(f_str, "%Y-%m-%d")
                    except:
                        continue
                    
                    if inicio_mes <= f_date <= fin_mes:
                        gasto_bs = monto * tasa if moneda == "USD" and tasa else monto
                        gastos_mes_bs += gasto_bs
                        
                        semana = (f_date - inicio_mes).days // 7 + 1
                        balance_por_semana[semana] = balance_por_semana.get(semana, 0) - gasto_bs
                        
                        gastos_por_categoria[cat] = gastos_por_categoria.get(cat, 0) + gasto_bs
                        
        except Exception as ex:
            print("Error al generar reportes:", ex)
        
        balance_neto = ingresos_mes_bs - gastos_mes_bs
        
        txt_ingresos_mes_bs.value = f"Bs. {ingresos_mes_bs:,.2f}"
        txt_gastos_mes_bs.value = f"Bs. {gastos_mes_bs:,.2f}"
        txt_balance_neto_bs.value = f"Bs. {balance_neto:,.2f}"
        txt_balance_neto_bs.color = ft.Colors.GREEN_700 if balance_neto >= 0 else ft.Colors.RED_700
        txt_ganancia_real.value = f"Bs. {ganancia_real_bs:,.2f}"
        
        for semana, balance in sorted(balance_por_semana.items()):
            color = ft.Colors.GREEN_700 if balance >= 0 else ft.Colors.RED_700
            emoji = "📈" if balance >= 0 else "📉"
            lista_balance_semanal.controls.append(
                ft.Container(
                    bgcolor=ft.Colors.WHITE,
                    padding=8,
                    border_radius=6,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(f"{emoji} Semana {semana}", size=13, weight=ft.FontWeight.BOLD),
                            ft.Text(f"Bs. {balance:,.2f}", size=13, weight=ft.FontWeight.BOLD, color=color)
                        ]
                    )
                )
            )
        
        if gastos_por_categoria:
            lista_gastos_categoria.controls.append(
                ft.Text("🗂️ Gastos por categoría:", weight=ft.FontWeight.BOLD, size=13)
            )
            for cat, total in sorted(gastos_por_categoria.items(), key=lambda x: x[1], reverse=True):
                lista_gastos_categoria.controls.append(
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        padding=8,
                        border_radius=6,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(f"• {cat}", size=12),
                                ft.Text(f"Bs. {total:,.2f}", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700)
                            ]
                        )
                    )
                )
        else:
            lista_gastos_categoria.controls.append(
                ft.Text("No hay gastos registrados este mes", italic=True, size=12, color=ft.Colors.GREY_500)
            )
        
        page.update()

    dropdown_mes.on_change = cargar_ventana_reportes
    dropdown_anio.on_change = cargar_ventana_reportes

    layout = ft.Column(
        spacing=12,
        expand=True,
        scroll=ft.ScrollMode.ALWAYS,
        controls=[
            ft.Text(value="📊 Reportes y Estadísticas", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY_900),
            
            ft.Row([
                dropdown_mes,
                dropdown_anio,
            ], alignment=ft.MainAxisAlignment.CENTER),
            
            ft.Divider(),
            
            ft.Text("💰 Resumen Financiero", weight=ft.FontWeight.BOLD, size=15),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                controls=[
                    ft.Column([ft.Text("Ingresos", size=11), txt_ingresos_mes_bs], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Column([ft.Text("Gastos", size=11), txt_gastos_mes_bs], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ]
            ),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                controls=[
                    ft.Column([ft.Text("Balance Neto", size=11), txt_balance_neto_bs], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Column([ft.Text("🎯 Tu Ganancia (45%)", size=11), txt_ganancia_real], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ]
            ),
            
            ft.Divider(),
            
            ft.Text("📅 Balance por Semana", weight=ft.FontWeight.BOLD, size=14),
            lista_balance_semanal,
            
            ft.Divider(),
            
            lista_gastos_categoria
        ]
    )

    layout.init_callback = cargar_ventana_reportes
    return layout