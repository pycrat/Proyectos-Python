import flet as ft
import sqlite3
from datetime import datetime, timedelta

def obtener_vista_clientes(page: ft.Page):
    lista_clientes = ft.Column(spacing=5, scroll=ft.ScrollMode.ALWAYS, expand=True)
    id_cliente_actual = [None]
    
    # Filtro de frecuencia
    filtro_frecuencia = ft.Dropdown(
        label="Filtrar por frecuencia",
        width=200,
        options=[
            ft.dropdown.Option("todos", "Todos los pacientes"),
            ft.dropdown.Option("mensual", "🟢 Mensual (cada mes)"),
            ft.dropdown.Option("bimestral", "🟡 Bimestral (cada 2 meses)"),
            ft.dropdown.Option("trimestral", "🟠 Trimestral (cada 3 meses)"),
            ft.dropdown.Option("esporadico", "🔴 Esporádico (más de 3 meses)"),
        ],
        value="todos"
    )

    txt_nuevo_nombre_input = ft.TextField(label="Editar Nombre Completo", text_style=ft.TextStyle(size=14))
    txt_nuevo_telefono_input = ft.TextField(label="Editar Teléfono / Contacto", text_style=ft.TextStyle(size=14), keyboard_type=ft.KeyboardType.PHONE)
    txt_nuevo_cliente = ft.TextField(label="Nombre del nuevo paciente", text_style=ft.TextStyle(size=14))
    txt_telefono_nuevo = ft.TextField(label="Teléfono", text_style=ft.TextStyle(size=14), keyboard_type=ft.KeyboardType.PHONE)

    panel_flotante_editar_cliente = ft.Container(
        bgcolor=ft.Colors.YELLOW_50,
        padding=12,
        border_radius=8,
        visible=False
    )

    def calcular_frecuencia(nombre_cliente):
        """Calcula la frecuencia de visitas de un cliente basado en sus citas realizadas"""
        try:
            with sqlite3.connect("consultorio.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT fecha FROM citas 
                    WHERE paciente = ? AND estatus = 'Realizada'
                    ORDER BY fecha DESC
                """, (nombre_cliente,))
                fechas = cursor.fetchall()
            
            if len(fechas) < 2:
                return "esporadico", "🔴 Esporádico", 0
            
            # Convertir fechas y calcular diferencias
            fechas_dt = []
            for f in fechas:
                try:
                    fechas_dt.append(datetime.strptime(f[0].split(" ")[0], "%Y-%m-%d"))
                except:
                    pass
            
            if len(fechas_dt) < 2:
                return "esporadico", "🔴 Esporádico", 0
            
            # Calcular promedio de días entre visitas
            diferencias = []
            for i in range(len(fechas_dt) - 1):
                diff = abs((fechas_dt[i] - fechas_dt[i+1]).days)
                diferencias.append(diff)
            
            promedio_dias = sum(diferencias) / len(diferencias)
            
            if promedio_dias <= 35:  # ~1 mes
                return "mensual", "🟢 Mensual", promedio_dias
            elif promedio_dias <= 65:  # ~2 meses
                return "bimestral", "🟡 Bimestral", promedio_dias
            elif promedio_dias <= 95:  # ~3 meses
                return "trimestral", "🟠 Trimestral", promedio_dias
            else:
                return "esporadico", "🔴 Esporádico", promedio_dias
                
        except Exception as e:
            print(f"Error calculando frecuencia: {e}")
            return "esporadico", "🔴 Esporádico", 0

    def cargar_lista_clientes(e=None):
        lista_clientes.controls.clear()
        filtro = filtro_frecuencia.value if filtro_frecuencia.value else "todos"
        
        try:
            with sqlite3.connect("consultorio.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS clientes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nombre TEXT,
                        telefono TEXT
                    )
                """)
                
                # Auto-registrar pacientes de citas
                cursor.execute("""
                    INSERT OR IGNORE INTO clientes (nombre, telefono)
                    SELECT DISTINCT paciente, '' FROM citas WHERE paciente NOT IN (SELECT nombre FROM clientes)
                """)
                conn.commit()
                
                cursor.execute("SELECT id, nombre, telefono FROM clientes ORDER BY nombre ASC")
                filas = cursor.fetchall()
        except Exception as ex:
            print("Error al cargar clientes:", ex)
            return

        for id_c, nom, tel in filas:
            # Calcular frecuencia
            tipo_frec, etiqueta_frec, prom_dias = calcular_frecuencia(nom)
            
            # Aplicar filtro
            if filtro != "todos" and tipo_frec != filtro:
                continue
            
            # Contar total de visitas
            try:
                with sqlite3.connect("consultorio.db") as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT COUNT(*) FROM citas WHERE paciente = ? AND estatus = 'Realizada'", (nom,))
                    total_visitas = cursor.fetchone()[0]
            except:
                total_visitas = 0

            def abrir_editor(id_cli=id_c, n=nom, t=tel):
                id_cliente_actual[0] = id_cli
                txt_nuevo_nombre_input.value = n
                txt_nuevo_telefono_input.value = t
                panel_flotante_editar_cliente.visible = True
                page.update()

            # Color según frecuencia
            color_frec = {
                "mensual": ft.Colors.GREEN_100,
                "bimestral": ft.Colors.YELLOW_100,
                "trimestral": ft.Colors.ORANGE_100,
                "esporadico": ft.Colors.RED_100
            }.get(tipo_frec, ft.Colors.WHITE)

            lista_clientes.controls.append(
                ft.Container(
                    bgcolor=color_frec,
                    padding=10,
                    border_radius=8,
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.PERSON, color=ft.Colors.BLUE_GREY_700),
                            ft.Column(
                                expand=True,
                                controls=[
                                    ft.Text(value=nom, weight=ft.FontWeight.BOLD, size=14),
                                    ft.Text(value=f"📞 {tel if tel else 'Sin teléfono'}", size=12, color=ft.Colors.BLUE_GREY_500),
                                    ft.Text(value=f"{etiqueta_frec} | {total_visitas} visita(s) | Promedio: {prom_dias:.0f} días", 
                                           size=11, color=ft.Colors.BLUE_GREY_700),
                                ]
                            ),
                            ft.IconButton(
                                icon=ft.Icons.EDIT,
                                icon_color=ft.Colors.BLUE_700,
                                icon_size=20,
                                on_click=lambda e, id_cli=id_c, n=nom, t=tel: abrir_editor(id_cli, n, t)
                            )
                        ]
                    )
                )
            )
        page.update()

    def agregar_nuevo_cliente(e):
        if txt_nuevo_cliente.value.strip():
            try:
                with sqlite3.connect("consultorio.db") as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT INTO clientes (nombre, telefono) VALUES (?, ?)",
                        (txt_nuevo_cliente.value.strip(), txt_telefono_nuevo.value.strip())
                    )
                    conn.commit()
            except Exception as ex:
                print("Error al agregar cliente:", ex)
            txt_nuevo_cliente.value = ""
            txt_telefono_nuevo.value = ""
            cargar_lista_clientes()

    def procesar_guardar_cambios_cliente(e):
        if id_cliente_actual[0] is not None and txt_nuevo_nombre_input.value.strip():
            try:
                with sqlite3.connect("consultorio.db") as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "UPDATE clientes SET nombre = ?, telefono = ? WHERE id = ?",
                        (txt_nuevo_nombre_input.value.strip(), txt_nuevo_telefono_input.value.strip(), id_cliente_actual[0])
                    )
                    conn.commit()
            except Exception as ex:
                print("Error al guardar cliente:", ex)
            panel_flotante_editar_cliente.visible = False
            cargar_lista_clientes()

    def cancelar_edicion(e):
        panel_flotante_editar_cliente.visible = False
        page.update()

    panel_flotante_editar_cliente.content = ft.Column(
        spacing=8,
        controls=[
            ft.Text(value="📝 Modificar Ficha del Cliente", size=13, weight=ft.FontWeight.BOLD),
            txt_nuevo_nombre_input,
            txt_nuevo_telefono_input,
            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    ft.ElevatedButton(
                        "Guardar Cambios",
                        on_click=procesar_guardar_cambios_cliente,
                        bgcolor=ft.Colors.GREEN_700,
                        color=ft.Colors.WHITE
                    ),
                    ft.TextButton("Cancelar", on_click=cancelar_edicion)
                ]
            )
        ]
    )

    layout = ft.Column(
        spacing=12,
        expand=True,
        controls=[
            ft.Text(value="👥 Directorio de Pacientes Frecuentes", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY_900),
            
            # Filtro de frecuencia
            ft.Text("Filtrar por frecuencia de visita:", size=12, color=ft.Colors.BLUE_GREY_600),
            filtro_frecuencia,
            
            ft.Divider(),
            
            ft.Text("Agregar nuevo paciente:", size=13, weight=ft.FontWeight.BOLD),
            txt_nuevo_cliente,
            txt_telefono_nuevo,
            ft.ElevatedButton("Agregar Paciente", icon=ft.Icons.PERSON_ADD, on_click=agregar_nuevo_cliente, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
            
            ft.Divider(),
            panel_flotante_editar_cliente,
            lista_clientes
        ]
    )

    # Conectar evento del filtro
    filtro_frecuencia.on_change = cargar_lista_clientes
    layout.init_callback = cargar_lista_clientes
    return layout