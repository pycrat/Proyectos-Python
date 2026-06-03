import flet as ft
import citas
import clientes
import gastos
import reportes
import bcv

def main(page: ft.Page):
    page.title = "Quiropedia"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 15
    
    # Detectar si es móvil o escritorio
    page.window.width = page.window.width if page.window.width > 0 else 420
    page.window.height = page.window.height if page.window.height > 0 else 700
    
    # Para móvil, usar scroll por si la pantalla es pequeña
    page.scroll = ft.ScrollMode.AUTO

    tasa_inicial = bcv.obtener_tasa_bcv_del_dia()
    
    txt_tasa_bcv_hoy = ft.TextField(
        value=str(tasa_inicial),
        label="Tasa BCV (Bs/$)",
        width=140,
        text_style=ft.TextStyle(size=12)
    )

    def actualizar_tasa_bcv(e):
        nueva_tasa = bcv.obtener_tasa_bcv_del_dia()
        txt_tasa_bcv_hoy.value = str(nueva_tasa)
        page.update()

    btn_actualizar_bcv = ft.IconButton(
        icon=ft.Icons.REFRESH,
        icon_size=16,
        on_click=actualizar_tasa_bcv,
        tooltip="Actualizar tasa BCV"
    )

    vista_citas = citas.obtener_vista_citas(page, txt_tasa_bcv_hoy)
    vista_clientes = clientes.obtener_vista_clientes(page)
    vista_gastos = gastos.obtener_vista_gastos(page, txt_tasa_bcv_hoy)
    vista_reportes = reportes.obtener_vista_reportes(page, txt_tasa_bcv_hoy)

    cont_citas = ft.Container(content=vista_citas, expand=True)
    cont_clientes = ft.Container(content=vista_clientes, expand=True)
    cont_gastos = ft.Container(content=vista_gastos, expand=True)
    cont_reportes = ft.Container(content=vista_reportes, expand=True)

    contenedores = [cont_citas, cont_clientes, cont_gastos, cont_reportes]
    vistas = [vista_citas, vista_clientes, vista_gastos, vista_reportes]

    def alternar_pestanas_navegacion(e):
        idx = e.control.selected_index
        for i, cont in enumerate(contenedores):
            cont.visible = (i == idx)
            if cont.visible and hasattr(vistas[i], 'init_callback'):
                vistas[i].init_callback()
        page.update()

    barra_navegacion_principal = ft.NavigationBar(
        selected_index=0,
        on_change=alternar_pestanas_navegacion,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.CALENDAR_MONTH, label="Citas"),
            ft.NavigationBarDestination(icon=ft.Icons.PEOPLE, label="Clientes"),
            ft.NavigationBarDestination(icon=ft.Icons.MONEY_OFF, label="Gastos"),
            ft.NavigationBarDestination(icon=ft.Icons.BAR_CHART, label="Reportes")
        ]
    )

    cont_citas.visible = True
    for cont in contenedores[1:]:
        cont.visible = False
    if hasattr(vista_citas, 'init_callback'):
        vista_citas.init_callback()

    page.add(
        ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text("🦶 QuiroApp v1.0", weight=ft.FontWeight.BOLD, size=16),
                ft.Row([
                    txt_tasa_bcv_hoy,
                    btn_actualizar_bcv
                ])
            ]
        ),
        ft.Divider(height=1, color=ft.Colors.BLUE_GREY_100),
        cont_citas,
        cont_clientes,
        cont_gastos,
        cont_reportes,
        barra_navegacion_principal
    )

ft.app(main)