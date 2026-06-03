import flet as ft
import sqlite3
from datetime import datetime, timedelta
import bcv

def obtener_vista_citas(page: ft.Page, txt_tasa_bcv_hoy: ft.TextField):
    lista_citas = ft.Column(spacing=5, scroll=ft.ScrollMode.ALWAYS, expand=True)
    
    fecha_selector = ft.TextField(
        label="Fecha (YYYY-MM-DD)",
        value=datetime.now().strftime("%Y-%m-%d"),
        text_style=ft.TextStyle(size=14),
        width=150
    )
    
    check_fecha_pasada = ft.Checkbox(
        label="Registrar día anterior",
        value=False,
    )
    
    input_paciente = ft.TextField(label="Nombre del Paciente", text_style=ft.TextStyle(size=14))
    input_monto = ft.TextField(label="Costo del servicio ($)", text_style=ft.TextStyle(size=14), keyboard_type=ft.KeyboardType.NUMBER)
    input_propina = ft.TextField(label="Propina ($)", value="0", text_style=ft.TextStyle(size=14), keyboard_type=ft.KeyboardType.NUMBER)
    
    dropdown_horario = ft.Dropdown(
        label="Horario disponible",
        width=200,
        options=[]
    )
    
    txt_ganancia_estimada = ft.Text("", size=12, color=ft.Colors.GREEN_700, weight=ft.FontWeight.BOLD)
    txt_tasa_mostrada = ft.Text("", size=11, color=ft.Colors.BLUE_GREY_500)

    def obtener_horarios_ocupados(fecha_str):
        ocupados = []
        try:
            with sqlite3.connect("consultorio.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT horario FROM citas 
                    WHERE fecha = ? AND estatus != 'Cancelada'
                """, (fecha_str,))
                ocupados = [row[0] for row in cursor.fetchall()]
        except:
            pass
        return ocupados

    def actualizar_horarios_disponibles():
        fecha_str = fecha_selector.value
        if not fecha_str:
            return
        
        ocupados = obtener_horarios_ocupados(fecha_str)
        horarios_todos = []
        hora = 10
        while hora <= 19:
            horario_str = f"{hora:02d}:00"
            disponible = horario_str not in ocupados
            horarios_todos.append(
                ft.dropdown.Option(
                    key=horario_str,
                    text=f"{horario_str} {'✅ Disponible' if disponible else '❌ Ocupado'}",
                    disabled=not disponible
                )
            )
            hora += 1
        
        dropdown_horario.options = horarios_todos
        dropdown_horario.value = None
        page.update()

    def actualizar_tasa_segun_fecha():
        fecha_str = fecha_selector.value
        if check_fecha_pasada.value and fecha_str:
            tasa = bcv.obtener_tasa_por_fecha(fecha_str)
            txt_tasa_mostrada.value = f"Tasa del {fecha_str}: Bs. {tasa:,.2f}"
        else:
            tasa = bcv.obtener_tasa_bcv_del_dia()
            txt_tasa_mostrada.value = f"Tasa actual: Bs. {tasa:,.2f}"
        page.update()

    def actualizar_ganancia_estimada():
        try:
            monto = float(input_monto.value) if input_monto.value else 0
            propina = float(input_propina.value) if input_propina.value else 0
            ganancia = (monto * 0.45) + propina
            txt_ganancia_estimada.value = f"💵 Tu ganancia: ${ganancia:.2f} (45% de ${monto:.2f} + ${propina:.2f} propina)"
        except:
            txt_ganancia_estimada.value = ""
        page.update()

    def cargar_lista_citas():
        lista_citas.controls.clear()
        fecha_str = fecha_selector.value
        try:
            with sqlite3.connect("consultorio.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS citas (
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
                cursor.execute("""
                    SELECT id, fecha, horario, paciente, monto_usd, propina_usd, tasa_bcv_dia, estatus 
                    FROM citas 
                    WHERE fecha = ? 
                    ORDER BY horario ASC
                """, (fecha_str,))
                filas = cursor.fetchall()
        except Exception as ex:
            print("Error al cargar citas:", ex)
            return

        total_dia_bs = 0
        total_ganancia_dia = 0
        
        for id_cita, fecha, horario, paciente, monto, propina, tasa, estatus in filas:
            def cambiar_estatus(e, cid=id_cita, nuevo_estatus="Realizada"):
                try:
                    with sqlite3.connect("consultorio.db") as conn:
                        cur = conn.cursor()
                        cur.execute("UPDATE citas SET estatus = ? WHERE id = ?", (nuevo_estatus, cid))
                        conn.commit()
                except Exception as ex:
                    print("Error al actualizar cita:", ex)
                cargar_lista_citas()
                actualizar_horarios_disponibles()

            color_borde = ft.Colors.GREEN_400 if estatus == "Realizada" else ft.Colors.ORANGE_400
            
            ingreso_bs = (monto + propina) * tasa if tasa else monto + propina
            ganancia_usd = (monto * 0.45) + propina
            ganancia_bs = ganancia_usd * tasa if tasa else ganancia_usd
            
            if estatus == "Realizada":
                total_dia_bs += ingreso_bs
                total_ganancia_dia += ganancia_bs

            lista_citas.controls.append(
                ft.Container(
                    border=ft.Border(
                        left=ft.BorderSide(1, color_borde),
                        top=ft.BorderSide(1, color_borde),
                        right=ft.BorderSide(1, color_borde),
                        bottom=ft.BorderSide(1, color_borde),
                    ),
                    padding=10,
                    border_radius=8,
                    bgcolor=ft.Colors.WHITE,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column([
                                ft.Text(f"{horario} - {paciente}", weight=ft.FontWeight.BOLD, size=14),
                                ft.Text(f"Servicio: ${monto:.2f} | Propina: ${propina:.2f}", size=11, color=ft.Colors.BLUE_GREY_600),
                                ft.Text(f"💰 Tu ganancia: ${ganancia_usd:.2f} (Bs. {ganancia_bs:,.2f})", 
                                       size=11, color=ft.Colors.GREEN_700, weight=ft.FontWeight.BOLD),
                                ft.Text(f"Ingreso total: Bs. {ingreso_bs:,.2f} | Tasa: {tasa:.2f}", size=10, color=ft.Colors.GREY_500),
                                ft.Text(f"Estado: {estatus}", size=11, color=color_borde, weight=ft.FontWeight.BOLD)
                            ]),
                            ft.Row([
                                ft.IconButton(
                                    icon=ft.Icons.CHECK_CIRCLE,
                                    icon_color=ft.Colors.GREEN_700,
                                    visible=(estatus == "Pendiente"),
                                    on_click=cambiar_estatus
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.CANCEL,
                                    icon_color=ft.Colors.RED_700,
                                    visible=(estatus == "Pendiente"),
                                    on_click=lambda e, cid=id_cita: cambiar_estatus(e, cid, "Cancelada")
                                )
                            ])
                        ]
                    )
                )
            )
        
        if total_ganancia_dia > 0:
            lista_citas.controls.insert(0, 
                ft.Container(
                    bgcolor=ft.Colors.GREEN_50,
                    padding=10,
                    border_radius=8,
                    content=ft.Column([
                        ft.Text(f"💵 Ingreso total del día: Bs. {total_dia_bs:,.2f}", 
                               weight=ft.FontWeight.BOLD, size=13, color=ft.Colors.GREEN_700),
                        ft.Text(f"🎯 Tu ganancia del día: Bs. {total_ganancia_dia:,.2f} (45% + propinas)", 
                               weight=ft.FontWeight.BOLD, size=13, color=ft.Colors.BLUE_700),
                    ])
                )
            )
        
        page.update()

    def agendar_cita(e):
        if input_paciente.value.strip() and input_monto.value and dropdown_horario.value:
            fecha_str = fecha_selector.value
            horario_str = dropdown_horario.value
            
            if check_fecha_pasada.value:
                tasa_dia = bcv.obtener_tasa_por_fecha(fecha_str)
            else:
                tasa_dia = bcv.obtener_tasa_bcv_del_dia()
            
            try:
                with sqlite3.connect("consultorio.db") as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """INSERT INTO citas (fecha, horario, paciente, monto_usd, propina_usd, tasa_bcv_dia, estatus) 
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (fecha_str, horario_str, input_paciente.value.strip(), 
                         float(input_monto.value), float(input_propina.value or 0),
                         tasa_dia, "Pendiente")
                    )
                    conn.commit()
            except Exception as ex:
                print("Error al agendar cita:", ex)
            
            input_paciente.value = ""
            input_monto.value = ""
            input_propina.value = "0"
            dropdown_horario.value = None
            cargar_lista_citas()
            actualizar_horarios_disponibles()

    fecha_selector.on_change = lambda e: [cargar_lista_citas(), actualizar_horarios_disponibles(), actualizar_tasa_segun_fecha()]
    input_monto.on_change = lambda e: actualizar_ganancia_estimada()
    input_propina.on_change = lambda e: actualizar_ganancia_estimada()
    check_fecha_pasada.on_change = lambda e: actualizar_tasa_segun_fecha()

    layout = ft.Column(
        spacing=12,
        expand=True,
        controls=[
            ft.Text(value="📅 Control de Citas y Consultas", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY_900),
            ft.Row([fecha_selector, check_fecha_pasada]),
            txt_tasa_mostrada,
            ft.Row([dropdown_horario]),
            ft.Row([input_paciente]),
            ft.Row([input_monto, input_propina]),
            txt_ganancia_estimada,
            ft.ElevatedButton("Agendar Nueva Cita", icon=ft.Icons.ADD, on_click=agendar_cita, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            ft.Divider(height=1),
            lista_citas
        ]
    )

    def init():
        cargar_lista_citas()
        actualizar_horarios_disponibles()
        actualizar_tasa_segun_fecha()
    
    layout.init_callback = init
    return layout