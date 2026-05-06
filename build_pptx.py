"""
Genera docs/presentacion.pptx con estilo blanco/negro académico.

Compatible con Microsoft PowerPoint y Google Slides.
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Cm, Inches, Pt

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"
PLOTS = ROOT / "results" / "plots"
OUT = DOCS / "presentacion.pptx"

FONT = "Times New Roman"
BLACK = RGBColor(0x00, 0x00, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GRAY = RGBColor(0x55, 0x55, 0x55)
LINE = RGBColor(0xCC, 0xCC, 0xCC)


# ─────────────────────────────────────────────────────────────────────
# Setup
# ─────────────────────────────────────────────────────────────────────

prs = Presentation()
# 16:9 widescreen
prs.slide_width = Cm(33.867)
prs.slide_height = Cm(19.05)

SW = prs.slide_width
SH = prs.slide_height
MARGIN = Cm(1.2)


def blank_slide():
    layout = prs.slide_layouts[6]  # blank
    return prs.slides.add_slide(layout)


def add_text(slide, text, *, left, top, width, height, size=18,
             bold=False, italic=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, color=BLACK):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Cm(0)
    tf.margin_right = Cm(0)
    tf.margin_top = Cm(0)
    tf.margin_bottom = Cm(0)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return tb


def add_bullets(slide, items, *, left, top, width, height,
                size=18, bold=False, line_space=1.25):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Cm(0)
    tf.margin_right = Cm(0)
    tf.margin_top = Cm(0)
    tf.margin_bottom = Cm(0)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = line_space
        p.space_after = Pt(6)
        run = p.add_run()
        run.text = "•   " + item
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = BLACK
    return tb


def add_title(slide, text):
    add_text(slide, text, left=MARGIN, top=Cm(0.8),
             width=SW - 2 * MARGIN, height=Cm(1.6),
             size=28, bold=True)
    # Línea horizontal debajo
    line = slide.shapes.add_connector(
        1, MARGIN, Cm(2.4), SW - MARGIN, Cm(2.4),
    )
    line.line.color.rgb = BLACK
    line.line.width = Pt(1)


def add_footer(slide, num, total):
    add_text(slide, f"{num} / {total}",
             left=SW - Cm(2.5), top=SH - Cm(1.0),
             width=Cm(2.0), height=Cm(0.6),
             size=10, color=GRAY, align=PP_ALIGN.RIGHT)
    add_text(slide, "TP4 · Simulación · UTN FRBA",
             left=MARGIN, top=SH - Cm(1.0),
             width=Cm(15), height=Cm(0.6),
             size=10, color=GRAY)


def add_image(slide, path, *, left, top, width=None, height=None):
    if width is not None:
        slide.shapes.add_picture(str(path), left, top, width=width)
    else:
        slide.shapes.add_picture(str(path), left, top, height=height)


def add_simple_table(slide, headers, rows, *, left, top, width, height,
                     header_size=12, body_size=11):
    tbl_shape = slide.shapes.add_table(
        rows=1 + len(rows), cols=len(headers),
        left=left, top=top, width=width, height=height,
    )
    table = tbl_shape.table

    # Headers
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = BLACK
        tf = cell.text_frame
        tf.margin_left = Cm(0.15)
        tf.margin_right = Cm(0.15)
        tf.margin_top = Cm(0.05)
        tf.margin_bottom = Cm(0.05)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = str(h)
        run.font.name = FONT
        run.font.size = Pt(header_size)
        run.font.bold = True
        run.font.color.rgb = WHITE

    # Cuerpo
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            cell = table.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE
            tf = cell.text_frame
            tf.margin_left = Cm(0.15)
            tf.margin_right = Cm(0.15)
            tf.margin_top = Cm(0.05)
            tf.margin_bottom = Cm(0.05)
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 1 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(val)
            run.font.name = FONT
            run.font.size = Pt(body_size)
            run.font.color.rgb = BLACK


def add_notes(slide, text):
    notes = slide.notes_slide
    tf = notes.notes_text_frame
    tf.text = text
    for para in tf.paragraphs:
        for run in para.runs:
            run.font.name = FONT
            run.font.size = Pt(11)


# ─────────────────────────────────────────────────────────────────────
# Slides
# ─────────────────────────────────────────────────────────────────────

TOTAL = 12

# ─── Slide 1: Portada ──────────────────────────────────────────────
s = blank_slide()
add_text(s, "Optimización de un portafolio del complejo agroexportador "
            "argentino mediante simulación Monte Carlo",
         left=MARGIN, top=Cm(5.5), width=SW - 2 * MARGIN, height=Cm(4),
         size=32, bold=True, align=PP_ALIGN.CENTER)
# Línea horizontal
line = s.shapes.add_connector(1, Cm(8), Cm(10), SW - Cm(8), Cm(10))
line.line.color.rgb = BLACK
line.line.width = Pt(1.5)
add_text(s, "Trabajo Práctico Nº 4",
         left=MARGIN, top=Cm(11), width=SW - 2 * MARGIN, height=Cm(1),
         size=18, italic=True, align=PP_ALIGN.CENTER, color=GRAY)
add_text(s, "Cátedra de Simulación · UTN FRBA · Grupo Nº 10",
         left=MARGIN, top=Cm(12.5), width=SW - 2 * MARGIN, height=Cm(1),
         size=14, align=PP_ALIGN.CENTER, color=GRAY)
add_notes(s,
    "Buenos días. Vamos a presentar nuestro trabajo, donde aplicamos "
    "simulación Monte Carlo a un caso de inversión sobre el complejo "
    "agroexportador argentino. La idea fue construir un modelo del "
    "comportamiento histórico de los precios, generar miles de futuros "
    "posibles, y evaluar distintas estrategias de inversión sobre esos "
    "futuros para recomendar la mejor.")

# ─── Slide 2: El problema ──────────────────────────────────────────
s = blank_slide()
add_title(s, "El problema")
add_text(s, "Una sociedad de bolsa (ALyC) quiere lanzar un producto de "
            "inversión sobre cinco commodities del agro argentino:",
         left=MARGIN, top=Cm(3.2), width=SW - 2 * MARGIN, height=Cm(1.5),
         size=18)
# Lista de commodities
add_bullets(s, ["Soja (ZS=F)", "Maíz (ZC=F)", "Trigo (ZW=F)",
                "Aceite de soja (ZL=F)", "Ganado en pie (LE=F)"],
            left=Cm(2.5), top=Cm(5.5), width=Cm(12), height=Cm(6),
            size=18)
# Cuatro decisiones
add_text(s, "Para diseñar el producto debe decidir cuatro parámetros:",
         left=Cm(17), top=Cm(3.2), width=Cm(15), height=Cm(1.5),
         size=18)
add_bullets(s, [
    "WE(i), composición del portafolio (% en cada activo)",
    "TF, duración de la inversión (1, 2 o 3 años)",
    "S, umbral de stop-loss (freno automático ante pérdidas)",
    "VI, valor inicial invertido",
], left=Cm(17), top=Cm(5.5), width=Cm(15), height=Cm(6), size=16)
add_text(s, "¿Cuál combinación de (WE, TF, S) ofrece el mejor resultado?",
         left=MARGIN, top=Cm(15), width=SW - 2 * MARGIN, height=Cm(1.5),
         size=20, italic=True, bold=True, align=PP_ALIGN.CENTER)
add_footer(s, 2, TOTAL)
add_notes(s,
    "El planteo es el siguiente: una sociedad de bolsa local, conocida como "
    "ALyC, quiere ofrecer a sus clientes un producto de inversión que les "
    "dé exposición al complejo agroexportador argentino. Eligió cinco "
    "commodities representativos: soja, maíz, trigo, aceite de soja y "
    "ganado. Para diseñar el producto tiene que tomar tres decisiones: "
    "cómo repartir el capital entre los activos, por cuánto tiempo dejar "
    "la inversión, y a qué nivel de pérdida cortar y vender automáticamente "
    "para limitar caídas catastróficas. La pregunta del trabajo es cuál "
    "combinación de esas tres decisiones es la mejor.")

# ─── Slide 3: ¿Por qué simulación? ─────────────────────────────────
s = blank_slide()
add_title(s, "¿Por qué simulación?")
add_text(s, "No podemos conocer los precios futuros. Pero sí podemos:",
         left=MARGIN, top=Cm(3.5), width=SW - 2 * MARGIN, height=Cm(1.5),
         size=20)
add_bullets(s, [
    "Aprender los patrones del histórico (12+ años de datos).",
    "Inventar 10.000 futuros posibles coherentes con esos patrones.",
    "Probar cada estrategia sobre cada futuro.",
    "Comparar resultados y elegir la mejor.",
], left=Cm(3), top=Cm(5.5), width=SW - Cm(6), height=Cm(8), size=20)
add_text(s, "Simulación Monte Carlo: cuando no se puede calcular algo de "
            "forma exacta, se generan muchas muestras aleatorias y se "
            "trabaja sobre los resultados.",
         left=MARGIN, top=Cm(15), width=SW - 2 * MARGIN, height=Cm(2),
         size=16, italic=True, align=PP_ALIGN.CENTER, color=GRAY)
add_footer(s, 3, TOTAL)
add_notes(s,
    "La pregunta del problema no se puede responder analíticamente: el "
    "comportamiento del mercado es complejo, los activos no se mueven de "
    "forma independiente, y las reglas operativas como el stop-loss "
    "dependen del camino que toma cada trayectoria. Por eso usamos "
    "simulación Monte Carlo: aprendemos los patrones del histórico, "
    "construimos un modelo, generamos miles de futuros posibles, y "
    "comparamos cómo se comporta cada estrategia sobre todos esos "
    "futuros. La estrategia que se desempeñe mejor en la mayoría de los "
    "escenarios es la que recomendamos.")

# ─── Slide 4: Datos ─────────────────────────────────────────────────
s = blank_slide()
add_title(s, "Datos")
add_bullets(s, [
    "Precios diarios de cierre desde Yahoo Finance.",
    "Período: 2014-01-02 a 2026-05-01 (3.098 observaciones por activo).",
    "Trabajamos con retornos logarítmicos diarios:",
], left=MARGIN, top=Cm(3.5), width=SW - 2 * MARGIN, height=Cm(5),
   size=20)
# Formula box
add_text(s, "rₜ  =  ln(Pₜ / Pₜ₋₁)",
         left=Cm(8), top=Cm(9.5), width=Cm(18), height=Cm(2),
         size=28, italic=True, bold=True, align=PP_ALIGN.CENTER)
add_text(s, "Los precios cambian de escala con el tiempo (la soja en 2014 "
            "valía 1300, en 2026 vale 1200). Los retornos diarios oscilan "
            "en un rango estable y son comparables a lo largo de toda la "
            "serie.",
         left=Cm(2), top=Cm(13), width=SW - Cm(4), height=Cm(3),
         size=16, italic=True, align=PP_ALIGN.CENTER, color=GRAY)
add_footer(s, 4, TOTAL)
add_notes(s,
    "Bajamos los precios diarios de los cinco commodities desde Yahoo "
    "Finance, durante un período de 12 años. En lugar de modelar los "
    "precios directamente, trabajamos con los retornos logarítmicos "
    "diarios, que son básicamente cuánto cambió el precio entre dos "
    "días en porcentaje. Esto se hace porque los precios cambian de "
    "escala a lo largo del tiempo, la soja no vale lo mismo en 2014 "
    "que en 2026, mientras que los retornos diarios oscilan siempre "
    "en un rango estable y son comparables.")

# ─── Slide 5: Modelo del mercado ───────────────────────────────────
s = blank_slide()
add_title(s, "Modelo del comportamiento del mercado")
add_text(s, "El comportamiento histórico se reproduce con cuatro componentes:",
         left=MARGIN, top=Cm(3.2), width=SW - 2 * MARGIN, height=Cm(1.5),
         size=18)

add_text(s, "1. Regímenes de mercado", left=Cm(2), top=Cm(5),
         width=Cm(13), height=Cm(0.8), size=16, bold=True)
add_text(s, "Cada día se etiqueta como estable o estresado según la "
            "volatilidad agregada (~75% / 25%).",
         left=Cm(2), top=Cm(5.8), width=Cm(13), height=Cm(2.5), size=14)

add_text(s, "2. Cadena de Markov (2 estados)", left=Cm(2), top=Cm(8.8),
         width=Cm(13), height=Cm(0.8), size=16, bold=True)
add_text(s, "Modela las transiciones entre regímenes. Genera rachas "
            "realistas: las crisis duran semanas o meses.",
         left=Cm(2), top=Cm(9.6), width=Cm(13), height=Cm(2.5), size=14)

add_text(s, "3. Distribuciones t-Student", left=Cm(2), top=Cm(12.6),
         width=Cm(13), height=Cm(0.8), size=16, bold=True)
add_text(s, "Una FDP por activo y régimen (10 en total). Capturan colas "
            "pesadas: los eventos extremos son frecuentes.",
         left=Cm(2), top=Cm(13.4), width=Cm(13), height=Cm(2.5), size=14)

# Matriz Markov a la derecha
add_text(s, "Matriz P_trans (estimada del histórico):",
         left=Cm(17), top=Cm(5.5), width=Cm(15), height=Cm(0.8),
         size=14, bold=True)
add_simple_table(s,
    headers=["", "→ estable", "→ estresado"],
    rows=[
        ["Estable", "0.98", "0.02"],
        ["Estresado", "0.05", "0.95"],
    ],
    left=Cm(17), top=Cm(6.5), width=Cm(13), height=Cm(3),
    header_size=13, body_size=12,
)

add_text(s, "4. Estructura de correlación", left=Cm(17), top=Cm(11),
         width=Cm(15), height=Cm(0.8), size=16, bold=True)
add_text(s, "Captura cómo se mueven juntos los activos. Granos "
            "correlacionados (0.3-0.6); ganado descorrelacionado (<0.12).",
         left=Cm(17), top=Cm(11.8), width=Cm(15), height=Cm(3), size=14)

add_footer(s, 5, TOTAL)
add_notes(s,
    "El modelo del mercado tiene cuatro piezas. Primero, identificamos dos "
    "regímenes: días estables y días estresados, según la volatilidad "
    "reciente. Segundo, modelamos las transiciones entre regímenes con "
    "una cadena de Markov de dos estados, lo que produce rachas realistas "
    "una crisis no son días sueltos, dura semanas o meses. Tercero, "
    "para cada combinación de activo y régimen ajustamos una distribución "
    "t-Student, que captura mejor los eventos extremos que una distribución "
    "normal. Cuarto, calculamos la matriz de covarianza por régimen para "
    "modelar cómo se mueven juntos los activos. Un hallazgo importante: "
    "los granos están correlacionados entre sí, pero el ganado se mueve "
    "casi independientemente del resto.")

# ─── Slide 6: Motor 1 ──────────────────────────────────────────────
s = blank_slide()
add_title(s, "Motor 1, Generación de trayectorias")
add_text(s, "Para cada uno de los 10.000 caminos × 756 días, en cada día:",
         left=MARGIN, top=Cm(3.5), width=SW - 2 * MARGIN, height=Cm(1.5),
         size=18)

steps = [
    ("1.", "Sortear régimen del día",
     "según P_trans y régimen del día anterior (Markov)"),
    ("2.", "Muestrear retornos correlacionados",
     "cinco valores t-Student que respetan la dependencia histórica entre activos"),
    ("3.", "Actualizar precios",
     "Pₜ = Pₜ₋₁ · exp(rₜ)  →  garantiza precios siempre positivos"),
]
y = Cm(5.5)
for num, title, desc in steps:
    add_text(s, num, left=Cm(2), top=y, width=Cm(1.2), height=Cm(1.2),
             size=22, bold=True)
    add_text(s, title, left=Cm(3.5), top=y, width=Cm(15), height=Cm(1),
             size=18, bold=True)
    add_text(s, desc, left=Cm(3.5), top=y + Cm(0.8),
             width=Cm(28), height=Cm(1.5), size=14, color=GRAY)
    y += Cm(2.7)

add_text(s, "Las 10.000 trayectorias se generan una sola vez y se reutilizan "
            "en los 8 escenarios (common random numbers).",
         left=MARGIN, top=Cm(15.5), width=SW - 2 * MARGIN, height=Cm(2),
         size=14, italic=True, align=PP_ALIGN.CENTER, color=GRAY)
add_footer(s, 6, TOTAL)
add_notes(s,
    "El Motor 1 es el corazón de la simulación. Para cada uno de los "
    "10.000 caminos posibles, día por día, hace tres cosas: primero "
    "sortea el régimen del día, estable o estresado, según la cadena "
    "de Markov; segundo, muestrea cinco retornos para los cinco activos "
    "usando las distribuciones t-Student del régimen y los ajusta para "
    "que respeten la correlación histórica entre activos; tercero, "
    "actualiza los precios con la fórmula recursiva. El resultado son "
    "10.000 historias alternativas del mercado, todas coherentes con los "
    "patrones del histórico. Algo importante: estas trayectorias se "
    "generan una sola vez y se usan para los ocho escenarios, así "
    "garantizamos que las diferencias entre escenarios vienen de la "
    "estrategia y no del azar.")

# ─── Slide 7: Validación ────────────────────────────────────────────
s = blank_slide()
add_title(s, "Validación del modelo")
add_text(s, "Los retornos simulados (rojo) coinciden con los históricos "
            "(azul) en los cinco activos:",
         left=MARGIN, top=Cm(3.2), width=SW - 2 * MARGIN, height=Cm(1.2),
         size=16)
# Imagen
add_image(s, PLOTS / "06_returns_validation.png",
          left=Cm(4), top=Cm(4.8), width=Cm(26))
add_text(s, "Además: 24.9% días estresados simulados vs 25.0% históricos · "
            "matrices de correlación con desvío < 0.03",
         left=MARGIN, top=Cm(16.5), width=SW - 2 * MARGIN, height=Cm(1.2),
         size=13, italic=True, align=PP_ALIGN.CENTER, color=GRAY)
add_footer(s, 7, TOTAL)
add_notes(s,
    "Antes de usar el modelo para decisiones, hay que validarlo. La "
    "imagen muestra los histogramas de retornos diarios para los cinco "
    "activos: en azul los históricos, en rojo los simulados. Las dos "
    "distribuciones se superponen casi perfectamente, lo que significa "
    "que la simulación reproduce el comportamiento real. Además "
    "validamos numéricamente: la proporción de días en régimen "
    "estresado simulada coincide con la histórica, y las matrices de "
    "correlación se desvían menos de 0.03 en valor absoluto.")

# ─── Slide 8: Motor 2 ──────────────────────────────────────────────
s = blank_slide()
add_title(s, "Motor 2, Ejecución de estrategia")
add_text(s, "Sobre cada una de las 10.000 trayectorias, aplica los "
            "parámetros (WE, TF, S) del escenario:",
         left=MARGIN, top=Cm(3.5), width=SW - 2 * MARGIN, height=Cm(1.5),
         size=18)
add_bullets(s, [
    "Valor inicial VI = USD 100.000, repartido según los pesos WE(i).",
    "Cada día: aplicar el retorno a cada activo, sumar el portafolio.",
    "Verificar stop-loss: si V_t < VI·(1−S), liquidar a cash hasta el final.",
    "Cada 21 días: rebalancear → volver a los pesos objetivo WE.",
    "Al llegar a TF, registrar el valor final VF.",
], left=Cm(3), top=Cm(5.5), width=SW - Cm(6), height=Cm(9), size=18)
add_text(s, "Salida: 10.000 valores finales por escenario. Su distribución "
            "describe cómo se comporta esa estrategia.",
         left=MARGIN, top=Cm(15.5), width=SW - 2 * MARGIN, height=Cm(2),
         size=14, italic=True, align=PP_ALIGN.CENTER, color=GRAY)
add_footer(s, 8, TOTAL)
add_notes(s,
    "El Motor 2 toma las trayectorias del Motor 1 y aplica una estrategia "
    "específica sobre cada una. La estrategia se define con los tres "
    "parámetros del problema: W, cómo repartir el capital, T, horizonte, "
    "y S, el freno automático. Día por día actualiza el valor invertido "
    "en cada activo según el retorno simulado, suma para tener el "
    "portafolio total, verifica si se activa el stop-loss y, cada 21 "
    "días, rebalancea el portafolio para volver a los pesos originales. "
    "Al terminar registra el valor final. Como aplicamos esto a las "
    "10.000 trayectorias, terminamos con 10.000 valores finales que "
    "definen la distribución de resultados de esa estrategia.")

# ─── Slide 9: Los 8 escenarios ─────────────────────────────────────
s = blank_slide()
add_title(s, "Los 8 escenarios evaluados")
add_simple_table(s,
    headers=["#", "Estrategia", "WE", "TF", "S"],
    rows=[
        ["1", "Equiponderado (control)", "20% en cada uno", "1 año", "-"],
        ["2", "Mínima varianza (Markowitz)", "ZS 23 / ZC 10 / ZW 9 / ZL 10 / LE 48", "1 año", "-"],
        ["3", "Máximo Sharpe (Markowitz)", "ZS 0 / ZC 0 / ZW 0 / ZL 37 / LE 63", "1 año", "-"],
        ["4", "100% Soja + freno 15%", "100% soja", "1 año", "15%"],
        ["5", "Granero (33/33/33 granos)", "33% S / 33% M / 33% T", "1 año", "-"],
        ["6", "Hedge ganadero", "50% granos / 50% ganado", "1 año", "-"],
        ["7", "Equiponderado + freno 15%", "20% en cada uno", "1 año", "15%"],
        ["8", "Hedge 3 años + freno 20%", "50/50 granos/ganado", "3 años", "20%"],
    ],
    left=Cm(2), top=Cm(4), width=SW - Cm(4), height=Cm(13),
    header_size=14, body_size=13,
)
add_footer(s, 9, TOTAL)
add_notes(s,
    "Diseñamos ocho estrategias que representan distintas filosofías de "
    "inversión. La primera es el equiponderado, que sirve de control. "
    "Las dos siguientes son las que da el método clásico de Markowitz: "
    "mínima varianza y máximo Sharpe. La cuatro es una apuesta "
    "concentrada en soja con stop-loss. La cinco es solo granos sin "
    "ganado. La seis combina mitad granos y mitad ganado, lo que "
    "llamamos hedge ganadero. La siete agrega stop-loss al equiponderado. "
    "La ocho extiende el hedge ganadero a tres años con un stop-loss "
    "más laxo.")

# ─── Slide 10: Resultados ──────────────────────────────────────────
s = blank_slide()
add_title(s, "Resultados")
add_simple_table(s,
    headers=["#", "Escenario", "PVF", "Sharpe_ratio", "MDD_mean", "P_loss"],
    rows=[
        ["1", "Equiponderado", "106.101", "0.29", "-15.3%", "38.6%"],
        ["2", "Mínima varianza", "108.584", "0.44", "-14.1%", "32.8%"],
        ["3", "Máximo Sharpe", "111.998", "0.49", "-16.5%", "31.3%"],
        ["4", "Sojero + SL 15%", "104.985", "-0.03", "-17.4%", "48.0%"],
        ["5", "Granero", "102.434", "0.02", "-20.5%", "49.5%"],
        ["6", "Hedge ganadero", "108.410", "0.42", "-14.5%", "33.9%"],
        ["7", "Equip. + SL 15%", "105.568", "0.16", "-14.2%", "40.6%"],
        ["8", "Hedge 3a + SL 20%", "124.888", "0.30", "-21.2%", "28.8%"],
    ],
    left=Cm(1), top=Cm(3.3), width=Cm(15), height=Cm(13),
    header_size=12, body_size=11,
)
# Imagen del scatter a la derecha
add_image(s, PLOTS / "05_risk_return_scatter.png",
          left=Cm(17), top=Cm(3.3), width=Cm(16))
add_footer(s, 10, TOTAL)
add_notes(s,
    "Los resultados muestran que las estrategias más concentradas, como "
    "el sojero o el granero, son las peores: tienen Sharpe cercano a "
    "cero o negativo y la mayor probabilidad de pérdida. Las estrategias "
    "con ganado, máximo Sharpe, mínima varianza, hedge ganadero, son "
    "las mejores. El gráfico de la derecha muestra la frontera empírica: "
    "cada punto es una estrategia, y las que están arriba a la izquierda "
    "tienen mejor relación retorno-riesgo. Vemos claramente que el "
    "escenario 3 ofrece el mejor retorno y los escenarios 2, 6 y 8 le "
    "siguen de cerca con perfiles de riesgo distintos.")

# ─── Slide 11: Recomendación ───────────────────────────────────────
s = blank_slide()
add_title(s, "Recomendación")
add_text(s, "Criterio: máximo Sharpe ratio sujeto a probabilidad de "
            "pérdida ≤ 40%.",
         left=MARGIN, top=Cm(3.2), width=SW - 2 * MARGIN, height=Cm(1.2),
         size=18, italic=True)

# Caja del ganador
add_text(s, "ESCENARIO 3, Máximo Sharpe (Markowitz)",
         left=Cm(3), top=Cm(5.5), width=SW - Cm(6), height=Cm(1.5),
         size=24, bold=True, align=PP_ALIGN.CENTER)

# Línea
line = s.shapes.add_connector(1, Cm(8), Cm(7.5), SW - Cm(8), Cm(7.5))
line.line.color.rgb = BLACK
line.line.width = Pt(1)

# Métricas
add_simple_table(s,
    headers=["Composición", "Horizonte", "Stop-loss"],
    rows=[
        ["37% Aceite de soja  +  63% Ganado", "1 año", "desactivado"],
    ],
    left=Cm(3), top=Cm(8.5), width=SW - Cm(6), height=Cm(2),
    header_size=14, body_size=14,
)

add_simple_table(s,
    headers=["PVF", "Sharpe_ratio", "MDD_mean", "P_loss"],
    rows=[
        ["USD 111.998 (+12%)", "0.49", "-16.5%", "31.3%"],
    ],
    left=Cm(3), top=Cm(11.5), width=SW - Cm(6), height=Cm(2),
    header_size=14, body_size=14,
)

add_text(s, "Alternativa cercana: Escenario 6, Hedge ganadero (50% granos / "
            "50% ganado).",
         left=MARGIN, top=Cm(15), width=SW - 2 * MARGIN, height=Cm(1.5),
         size=14, italic=True, align=PP_ALIGN.CENTER, color=GRAY)
add_text(s, "Sharpe 0.42 y máximo drawdown menor (-14.5%), composición más "
            "diversificada.",
         left=MARGIN, top=Cm(16.2), width=SW - 2 * MARGIN, height=Cm(1.5),
         size=14, italic=True, align=PP_ALIGN.CENTER, color=GRAY)
add_footer(s, 11, TOTAL)
add_notes(s,
    "Aplicamos un criterio explícito: maximizar el Sharpe ratio sujeto "
    "a que la probabilidad de pérdida no supere el 40%, lo cual es un "
    "umbral aceptable para un producto destinado a clientes minoristas. "
    "El ganador es el escenario 3, Máximo Sharpe, con una composición "
    "de 37% de aceite de soja y 63% de ganado, horizonte de un año y "
    "sin stop-loss. Las métricas: retorno esperado del 12%, Sharpe de "
    "0.49, máximo drawdown promedio del 16.5%, probabilidad de pérdida "
    "del 31%. Mencionamos también el escenario 6, hedge ganadero, como "
    "alternativa cercana en performance pero con menor drawdown y "
    "composición más diversificada, que puede ser preferible si el ALyC "
    "valora la diversificación operativa.")

# ─── Slide 12: Conclusiones ────────────────────────────────────────
s = blank_slide()
add_title(s, "Conclusiones")

# Sección 1: Recomendación final
add_text(s, "Estrategia recomendada (criterio: máx Sharpe con P(pérdida) ≤ 40%)",
         left=Cm(2), top=Cm(3.2), width=SW - Cm(4), height=Cm(0.8),
         size=14, bold=True)
add_bullets(s, [
    "Escenario 3, 37% aceite de soja + 63% ganado, 1 año, sin stop-loss.",
    "E[VF] = USD 111.998 (+12%) · Sharpe 0.49 · MDD -16.5% · P(pérdida) 31%.",
], left=Cm(2.5), top=Cm(4), width=SW - Cm(5), height=Cm(2.5), size=14)

# Sección 2: Comparación con otras estrategias
add_text(s, "Otras opciones según prioridad del cliente",
         left=Cm(2), top=Cm(7), width=SW - Cm(4), height=Cm(0.8),
         size=14, bold=True)
add_bullets(s, [
    "Mayor retorno absoluto:  Escenario 8 (Hedge a 3 años) → +25%, "
    "pero MDD -21% y horizonte largo.",

    "Menor drawdown:  Escenario 6 (Hedge ganadero 50/50) → MDD -14.5%, "
    "Sharpe 0.42, composición más diversificada.",

    "Peores estrategias:  Escenario 4 (100% Soja) y Escenario 5 (Granero) "
    "→ Sharpe ≈ 0, P(pérdida) ≈ 50%.",
], left=Cm(2.5), top=Cm(7.8), width=SW - Cm(5), height=Cm(4), size=13)

# Sección 3: Aprendizajes del modelo
add_text(s, "Aprendizajes del modelo de simulación",
         left=Cm(2), top=Cm(12.4), width=SW - Cm(4), height=Cm(0.8),
         size=14, bold=True)
add_bullets(s, [
    "El ganado es el diversificador clave: descorrelación natural con "
    "los granos, mantenida incluso en regímenes estresados.",

    "El stop-loss protege la cola izquierda pero recorta upside; aporta "
    "más en estrategias volátiles que en diversificadas.",

    "La metodología es reutilizable: cambiar parámetros, agregar escenarios "
    "o modificar el universo es directo.",
], left=Cm(2.5), top=Cm(13.2), width=SW - Cm(5), height=Cm(4), size=13)

add_footer(s, 12, TOTAL)
add_notes(s,
    "Para cerrar, respondemos la pregunta del problema. Aplicando el "
    "criterio de máximo Sharpe con probabilidad de pérdida acotada al "
    "40%, recomendamos el Escenario 3: una composición de 37% en aceite "
    "de soja y 63% en ganado, con horizonte de un año y sin stop-loss. "
    "El retorno esperado es del 12%, con Sharpe 0.49 y probabilidad de "
    "pérdida del 31%. "
    "Si el cliente prioriza retorno absoluto, el Escenario 8 ofrece +25% "
    "pero con horizonte de tres años y mayor drawdown. Si prioriza "
    "estabilidad, el Escenario 6, hedge ganadero 50/50, tiene el menor "
    "drawdown y una composición más diversificada. Las estrategias "
    "concentradas, como apostar todo a la soja o solo a granos, son "
    "las peores: tienen Sharpe casi cero y probabilidad de pérdida "
    "cercana al 50%. "
    "Del modelo aprendimos que el ganado es el diversificador clave por "
    "su descorrelación natural con los granos, que el stop-loss tiene "
    "un trade-off claro entre protección y upside, y que la metodología "
    "que armamos es reutilizable para otros casos. "
    "Muchas gracias, abrimos a preguntas.")

# ─────────────────────────────────────────────────────────────────────
# Guardar
# ─────────────────────────────────────────────────────────────────────

DOCS.mkdir(exist_ok=True)
prs.save(OUT)
print(f"Generado: {OUT}  ({OUT.stat().st_size // 1024} KB)")
print(f"Slides totales: {len(prs.slides)}")
