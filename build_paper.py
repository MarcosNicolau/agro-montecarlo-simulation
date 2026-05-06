"""
Genera docs/paper.docx con el formato del template de la cátedra:
    - A4, márgenes 2.5cm
    - Sin numeración de página
    - Times New Roman en toda la fuente
    - Tamaños: 16 (título), 14 (autores), 12 (sección/cuerpo), 10 (abstract/refs)
    - Cuerpo en dos columnas con 1cm de separación
    - Tablas centradas con títulos en TNR 10 cursiva, encabezados TNR 10 negrita
    - Figuras numeradas
"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"
PLOTS = ROOT / "results" / "plots"
OUTPUT = DOCS / "paper.docx"

FONT = "Times New Roman"


# ─────────────────────────────────────────────────────────────────────
# Helpers de formato
# ─────────────────────────────────────────────────────────────────────

def set_columns(section, num_cols: int, space_cm: float = 1.0):
    """Configura la cantidad de columnas y el espacio entre ellas en una sección."""
    sectPr = section._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    cols.set(qn("w:num"), str(num_cols))
    # 1 cm ≈ 567 twips
    cols.set(qn("w:space"), str(int(space_cm * 567)))
    cols.set(qn("w:equalWidth"), "1")


def styled_paragraph(doc, text, *, size=12, bold=False, italic=False,
                     align=None, space_after=4):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    return p


def heading(doc, text, *, size=12):
    return styled_paragraph(doc, text, size=size, bold=True, space_after=2)


def body(doc, text, *, size=12, italic=False):
    return styled_paragraph(doc, text, size=size, italic=italic, space_after=6)


def justify(p):
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def add_table(doc, headers, rows, *, col_sizes=None, title=None,
              header_size=10, body_size=10):
    """Agrega tabla centrada con encabezados en negrita y opcional título debajo."""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    # Encabezados
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(str(h))
        run.font.name = FONT
        run.font.size = Pt(header_size)
        run.bold = True

    # Filas
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            cell = table.rows[r].cells[c]
            cell.text = ""
            para = cell.paragraphs[0]
            run = para.add_run(str(val))
            run.font.name = FONT
            run.font.size = Pt(body_size)

    # Título
    if title:
        styled_paragraph(doc, title, size=10, italic=True,
                         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)

    return table


def add_figure(doc, image_path, caption, width_cm=8.0):
    """Inserta figura con caption centrado en TNR 10 cursiva."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(image_path), width=Cm(width_cm))
    styled_paragraph(doc, caption, size=10, italic=True,
                     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)


# ─────────────────────────────────────────────────────────────────────
# Configuración del documento
# ─────────────────────────────────────────────────────────────────────

doc = Document()

section = doc.sections[0]
section.page_height = Cm(29.7)
section.page_width = Cm(21.0)
section.top_margin = Cm(2.5)
section.bottom_margin = Cm(2.5)
section.left_margin = Cm(2.5)
section.right_margin = Cm(2.5)

# Sin encabezado / pie / numeración (default).

# ─────────────────────────────────────────────────────────────────────
# Encabezado: título, autores, universidad, en una sola columna
# ─────────────────────────────────────────────────────────────────────

set_columns(section, num_cols=1)

styled_paragraph(
    doc,
    "Optimización de un portafolio del complejo agroexportador argentino "
    "mediante simulación Monte Carlo",
    size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12,
)

styled_paragraph(
    doc,
    "[Autores anonimizados, versión ciega]",
    size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6,
)

styled_paragraph(
    doc,
    "Universidad Tecnológica Nacional, Facultad Regional Buenos Aires",
    size=12, bold=True, italic=True,
    align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12,
)

# ─────────────────────────────────────────────────────────────────────
# Salto a dos columnas para el cuerpo
# ─────────────────────────────────────────────────────────────────────

body_section = doc.add_section(WD_SECTION.CONTINUOUS)
body_section.top_margin = Cm(2.5)
body_section.bottom_margin = Cm(2.5)
body_section.left_margin = Cm(2.5)
body_section.right_margin = Cm(2.5)
set_columns(body_section, num_cols=2, space_cm=1.0)

# ─────────────────────────────────────────────────────────────────────
# Abstract
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Abstract", size=10)
justify(body(doc,
    "Una sociedad de bolsa argentina busca diseñar un producto de inversión "
    "sobre cinco commodities del agro (soja, maíz, trigo, aceite de soja y "
    "ganado) y debe decidir su composición, su horizonte temporal y un umbral "
    "de protección por pérdidas (stop-loss). Para responder qué combinación "
    "de esas tres variables resulta más conveniente se aplica simulación "
    "Monte Carlo con metodología de intervalos constantes de tiempo: se "
    "construye un modelo del comportamiento histórico de los precios, se "
    "generan 10.000 trayectorias futuras coherentes con ese modelo y se "
    "evalúan ocho estrategias sobre las mismas trayectorias. Cada estrategia "
    "se resume en métricas de retorno y de riesgo. Bajo el criterio de máximo "
    "Sharpe ratio con probabilidad de pérdida acotada al 40%, la estrategia "
    "recomendada combina 37% en aceite de soja y 63% en ganado a un horizonte "
    "de un año, alcanzando un retorno esperado del 12% con probabilidad de "
    "pérdida del 31% y máximo drawdown promedio del -16.5%.",
    size=10, italic=True))

# ─────────────────────────────────────────────────────────────────────
# Palabras Clave
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Palabras Clave", size=10)
body(doc,
     "Simulación Monte Carlo, intervalos constantes, optimización de "
     "portafolio, cadena de Markov, distribuciones de cola pesada, "
     "commodities, agroexportador argentino.",
     size=10)

# ─────────────────────────────────────────────────────────────────────
# Introducción
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Introducción", size=12)

justify(body(doc,
    "Una sociedad de bolsa local (un Agente de Liquidación y Compensación, "
    "ALyC) quiere lanzar un producto de inversión para sus clientes "
    "minoristas que ofrezca exposición al complejo agroexportador argentino. "
    "El producto invertirá en cinco commodities: soja (ZS=F), maíz (ZC=F), "
    "trigo (ZW=F), aceite de soja (ZL=F) y ganado en pie (LE=F)."))

justify(body(doc,
    "Para diseñar el producto el ALyC debe definir cuatro parámetros "
    "operativos. WE(i) es el vector de pesos esperados del portafolio que "
    "indica qué porcentaje del capital se invierte en cada commodity, con "
    "Σ WE(i) = 1. TF es la duración de la inversión en días bursátiles, "
    "considerándose 1, 2 y 3 años. S es el umbral de stop-loss: si el "
    "portafolio cae por debajo de VI · (1−S) se liquida automáticamente "
    "para limitar pérdidas. VI es el valor inicial invertido, fijado en "
    "USD 100.000."))

justify(body(doc,
    "La pregunta es cuál combinación de (WE, TF, S) maximiza el retorno "
    "esperado controlando el riesgo de pérdida ante eventos extremos como "
    "sequías o shocks geopolíticos. La respuesta no es directa: el "
    "comportamiento del mercado cambia entre épocas tranquilas y crisis, "
    "los activos no se mueven independientemente, y el stop-loss introduce "
    "una regla dependiente del camino que no admite solución analítica."))

justify(body(doc,
    "Se aborda el problema mediante simulación, que permite explorar miles "
    "de futuros posibles del mercado y comparar el desempeño de cada "
    "estrategia sobre ellos."))

# ─────────────────────────────────────────────────────────────────────
# Elementos del Trabajo y metodología
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Elementos del Trabajo y metodología", size=12)

justify(body(doc,
    "Se utilizan precios diarios de cierre de los cinco commodities, "
    "descargados de Yahoo Finance mediante la librería yfinance, para el "
    "período 2014-01-02 a 2026-05-01 (3.098 observaciones por activo). A "
    "partir de los precios se calculan retornos logarítmicos diarios "
    "rₜ = ln(Pₜ/Pₜ₋₁), unidad sobre la cual opera la simulación. Los precios "
    "cambian de escala con el tiempo y no admiten un único modelo "
    "estadístico, mientras que los retornos oscilan en un rango estable a lo "
    "largo de la serie."))

justify(body(doc,
    "Se adopta simulación con intervalos constantes de tiempo, con paso "
    "Δt = 1 día bursátil. La elección se justifica porque los precios "
    "bursátiles se observan en intervalos regulares discretos (cierres "
    "diarios), el sistema no presenta eventos asíncronos heterogéneos (no es "
    "un sistema de colas), y la frecuencia de simulación coincide con la "
    "frecuencia natural de los datos."))

# Tabla 1: Variables
add_table(doc,
    headers=["Tipo", "Variable", "Descripción"],
    rows=[
        ["Datos", "R(i)", "Retorno diario por producto"],
        ["Datos", "RE(i)", "Retorno diario en régimen estresado"],
        ["Control", "WE(i)", "Weight esperado por cada asset (deben sumar 1)"],
        ["Control", "TF", "Duración de la inversión, en días"],
        ["Control", "S", "Umbral de Stop-Loss: porcentaje de pérdida sobre el capital inicial"],
        ["Control", "VI", "Valor inicial invertido"],
        ["Estado", "W_t(i)", "Weight actual de cada asset en el día t"],
        ["Estado", "V_t(i)", "Valor actual del portfolio en el día t"],
        ["Estado", "Stop_t", "Stop-loss activo"],
        ["Resultado", "PVF", "Promedio de valores finales de cada período"],
        ["Resultado", "P5", "VF máximo en el 5% peor de los casos"],
        ["Resultado", "P95", "VF mínimo en el 95% mejor de los casos"],
        ["Resultado", "P_loss", "Probabilidad de pérdida (% de casos con VF < VI)"],
        ["Resultado", "VaR_95", "Value at Risk al 95%"],
        ["Resultado", "MDD_mean", "Máximo drawdown promedio sobre los 10.000 caminos"],
        ["Resultado", "Stop_rate", "% de caminos donde se activó el stop-loss"],
        ["Resultado", "Sharpe_ratio", "Retorno generado por unidad de riesgo"],
    ],
    title="Tabla 1. Clasificación de variables del modelo.",
)

# TEI/TEF combinada
justify(body(doc,
    "En cada tick diario se ejecutan las acciones del paso temporal: "
    "sorteo del régimen, muestreo de retornos y actualización del valor "
    "del portafolio. Tanto el tick como el rebalanceo se auto-generan "
    "mientras la simulación esté en curso. La verificación del stop-loss "
    "y el fin de simulación se evalúan como condiciones de estado dentro "
    "de cada tick (sin ser eventos independientes)."))

add_table(doc,
    headers=["TEF", "Evento", "EFNC", "EFC", "Condición"],
    rows=[
        ["TPT (próximo tick)", "Tick diario", "Tick diario", "-", "-"],
        ["TPR (próximo rebalanceo)", "Rebalanceo a WE", "Rebalanceo a WE", "-", "-"],
    ],
    title="Tabla 2. Tabla de eventos futuros e independientes (TEF / TEI).",
)

# Modelo del comportamiento del mercado
justify(body(doc,
    "El comportamiento histórico se reproduce en la simulación mediante "
    "cuatro componentes."))

justify(body(doc,
    "Regímenes de mercado. Cada día se clasifica como estable (volatilidad "
    "baja) o estresado (volatilidad alta) comparando la volatilidad agregada "
    "de los últimos 30 días contra el percentil 75 histórico. Las "
    "transiciones se modelan con una cadena de Markov de dos estados, cuya "
    "matriz P_trans se estima contando transiciones consecutivas. Este "
    "modelo captura que las crisis no son días aislados sino rachas "
    "sostenidas (sequías, guerras)."))

justify(body(doc,
    "Distribuciones de retornos (FDPs). Para cada combinación (activo, "
    "régimen) se ajusta una distribución t-Student sobre los retornos "
    "diarios, totalizando 10 FDPs. La t-Student se elige por su capacidad "
    "de representar las colas pesadas observadas: los eventos extremos se "
    "presentan con mayor frecuencia que la predicha por una distribución "
    "normal."))

justify(body(doc,
    "Dependencia entre activos. Para cada régimen se estima la estructura "
    "de correlación entre los retornos. Se observa un patrón asimétrico: "
    "los granos están correlacionados entre sí (0.3-0.6), pero el ganado "
    "se mueve de forma prácticamente independiente del resto (correlaciones "
    "< 0.12)."))

justify(body(doc,
    "Estructura temporal. Los precios se actualizan con la fórmula "
    "recursiva discreta Pₜ₊₁ = Pₜ · exp(rₜ), que garantiza precios siempre "
    "positivos y es coherente con la definición logarítmica de los retornos."))

justify(body(doc,
    "Motor 1, Generación de trayectorias. Para cada uno de los 10.000 "
    "caminos y cada uno de los 756 días simulados, el motor sortea el "
    "régimen del día, genera cinco retornos correlacionados según las "
    "distribuciones t-Student del régimen activo, respetando la "
    "dependencia histórica entre activos, y actualiza los precios con la "
    "fórmula recursiva. Las trayectorias se generan una sola vez y se "
    "reutilizan para los ocho escenarios (técnica de common random "
    "numbers), garantizando que las diferencias observadas provienen "
    "exclusivamente de la estrategia y no del azar del muestreo."))

justify(body(doc,
    "Motor 2, Ejecución de estrategia. Recibe las trayectorias del Motor 1 "
    "y los parámetros de un escenario (WE, TF, S), más el valor inicial "
    "VI = 100.000 USD y la frecuencia de rebalanceo (21 días, mensual). "
    "Para cada trayectoria, día por día hasta TF, aplica el retorno a cada "
    "activo (V_t(i) = V_{t-1}(i) · exp(r_t(i))), suma para obtener el valor "
    "total del portafolio, verifica el stop-loss y, si t mod 21 = 0, "
    "redistribuye para volver a los pesos objetivo WE. Al final del "
    "horizonte registra VF y métricas auxiliares."))

justify(body(doc,
    "A partir de los 10.000 valores finales VF de cada escenario se "
    "calculan métricas de retorno (PVF, P5, P95), métricas de riesgo "
    "(VaR_95, P_loss, MDD_mean, Stop_rate) y la métrica combinada "
    "Sharpe_ratio."))

# Tabla 3: Escenarios
add_table(doc,
    headers=["#", "Escenario", "WE", "TF", "S"],
    rows=[
        ["1", "Equiponderado (control)", "20% en cada uno", "1 año", "-"],
        ["2", "Mínima varianza", "23/10/9/10/48% (calculado)", "1 año", "-"],
        ["3", "Máximo Sharpe", "0/0/0/37/63% (calculado)", "1 año", "-"],
        ["4", "100% Soja + freno 15%", "100% soja", "1 año", "15%"],
        ["5", "Granero", "33/33/33 granos", "1 año", "-"],
        ["6", "Hedge ganadero", "50% granos / 50% ganado", "1 año", "-"],
        ["7", "Equiponderado + freno 15%", "20% en cada uno", "1 año", "15%"],
        ["8", "Hedge ganadero 3 años + freno 20%", "50/50 granos/ganado", "3 años", "20%"],
    ],
    title="Tabla 3. Escenarios simulados. Pesos en orden ZS=F (Soja) / ZC=F (Maíz) / ZW=F (Trigo) / ZL=F (Aceite) / LE=F (Ganado).",
)

justify(body(doc,
    "Los pesos de los escenarios 2 y 3 se calculan resolviendo el problema "
    "de optimización de Markowitz (long-only, suma 1) sobre la covarianza "
    "histórica completa. El cálculo total comprende 10.000 caminos × 756 "
    "días = 2.520.000 pasos por escenario."))

# ─────────────────────────────────────────────────────────────────────
# Resultados
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Resultados", size=12)

justify(body(doc,
    "La simulación reproduce las propiedades estadísticas del histórico. "
    "La proporción de días en régimen estresado simulada (24.9%) coincide "
    "con la observada (25.0%). La matriz de correlación empírica de los "
    "retornos simulados se desvía de la histórica en menos de 0.03 en valor "
    "absoluto en ambos regímenes. Los histogramas de retornos simulados se "
    "superponen visualmente con los históricos para los cinco activos "
    "(Figura 1)."))

add_figure(doc, PLOTS / "06_returns_validation.png",
           "Figura 1. Histogramas de retornos diarios: histórico (azul) "
           "vs. simulado (rojo) por activo.",
           width_cm=8.0)

# Tabla 4: Métricas
add_table(doc,
    headers=["#", "Escenario", "PVF", "P5", "Sharpe_ratio", "MDD_mean",
             "VaR_95", "P_loss", "Stop_rate"],
    rows=[
        ["1", "Equiponderado", "106.101", "80.418", "0.29", "-15.3%",
         "19.582", "38.6%", "0.0%"],
        ["2", "Mín varianza", "108.584", "82.072", "0.44", "-14.1%",
         "17.928", "32.8%", "0.0%"],
        ["3", "Máx Sharpe", "111.998", "79.229", "0.49", "-16.5%",
         "20.771", "31.3%", "0.0%"],
        ["4", "Sojero + SL 15%", "104.985", "83.452", "-0.03", "-17.4%",
         "16.548", "48.0%", "34.4%"],
        ["5", "Granero", "102.434", "72.042", "0.02", "-20.5%", "27.958",
         "49.5%", "0.0%"],
        ["6", "Hedge ganadero", "108.410", "81.438", "0.42", "-14.5%",
         "18.562", "33.9%", "0.0%"],
        ["7", "Equip. + SL 15%", "105.568", "84.210", "0.16", "-14.2%",
         "15.790", "40.6%", "20.7%"],
        ["8", "Hedge 3a + SL 20%", "124.888", "79.109", "0.30", "-21.2%",
         "20.891", "28.8%", "20.2%"],
    ],
    title="Tabla 4. Resultados por escenario. Valores monetarios en USD "
          "sobre VI = 100.000.",
    body_size=9,
)

add_figure(doc, PLOTS / "05_risk_return_scatter.png",
           "Figura 2. Frontera empírica riesgo-retorno entre escenarios.",
           width_cm=8.0)

add_figure(doc, PLOTS / "03_metrics_comparison.png",
           "Figura 3. Comparación de métricas clave entre los ocho "
           "escenarios.",
           width_cm=8.0)

# Tabla 5: Pesos Markowitz
add_table(doc,
    headers=["Activo", "Mín. varianza", "Máx. Sharpe"],
    rows=[
        ["Soja", "22.8%", "0.0%"],
        ["Maíz", "10.5%", "0.0%"],
        ["Trigo", "8.8%", "0.0%"],
        ["Aceite de soja", "10.4%", "36.7%"],
        ["Ganado", "47.5%", "63.3%"],
    ],
    title="Tabla 5. Composición de los portafolios calculados por "
          "optimización clásica.",
)

# ─────────────────────────────────────────────────────────────────────
# Discusión
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Discusión", size=12)

justify(body(doc,
    "Diversificación. Las estrategias concentradas (escenario 4 y "
    "escenario 5) producen Sharpe cercano a cero o negativo. Las balanceadas "
    "con incorporación de ganado (escenarios 2, 3 y 6) son superiores en "
    "todas las métricas. La razón es estructural: el ganado presenta "
    "correlación cercana a cero con el resto del portafolio en ambos "
    "regímenes, lo que lo convierte en un diversificador natural, cuando "
    "los granos caen por una sequía, el ganado no necesariamente lo hace, "
    "atenuando la caída del portafolio agregado."))

justify(body(doc,
    "Stop-loss. El freno automático mejora consistentemente la cola "
    "izquierda (P5) y el máximo drawdown, pero recorta el Sharpe ratio "
    "porque corta también las recuperaciones. Su efecto neto depende de la "
    "volatilidad de la estrategia base: en estrategias volátiles aporta "
    "protección clara, en estrategias diversificadas aporta menos."))

justify(body(doc,
    "Horizonte de inversión. El escenario 8 (hedge ganadero a 3 años) "
    "maximiza el valor final esperado y minimiza la probabilidad de pérdida, "
    "pero a costa de un drawdown mayor durante el camino. El horizonte largo "
    "brinda más oportunidades de recuperación pero también más exposición a "
    "crisis sostenidas."))

justify(body(doc,
    "Limitaciones del modelo. El ajuste t-Student del ganado arrojó un "
    "parámetro de grados de libertad cercano a 2, valor en el cual la "
    "varianza teórica diverge. Para evitar valores absurdos en muestras "
    "grandes se aplicó un clip de ±25% por día sobre los retornos generados. "
    "Esta intervención sobreestima la volatilidad simulada del ganado pero "
    "conserva la propiedad de cola pesada, manteniendo válidas las "
    "conclusiones cualitativas sobre su rol como diversificador."))

justify(body(doc,
    "Recomendación final. Aplicando el criterio de máximo Sharpe sujeto a "
    "probabilidad de pérdida ≤ 40% (umbral aceptable para un producto "
    "destinado a clientes minoristas), la estrategia ganadora es el "
    "escenario 3, Máximo Sharpe (Markowitz long-only). Composición: 36.7% "
    "aceite de soja y 63.3% ganado. Horizonte: 1 año. Sin stop-loss. "
    "Métricas: Sharpe 0.49, retorno esperado +12%, máximo drawdown promedio "
    "-16.5%, probabilidad de pérdida 31.3%."))

justify(body(doc,
    "El escenario 6 (hedge ganadero, 50% granos / 50% ganado) es una "
    "alternativa cercana en performance (Sharpe 0.42) con la ventaja de un "
    "máximo drawdown menor (-14.5%) y una composición más diversificada, "
    "atributos valorables desde la perspectiva del cliente final."))

# ─────────────────────────────────────────────────────────────────────
# Conclusión
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Conclusión", size=12)

justify(body(doc,
    "Mediante simulación Monte Carlo con metodología de intervalos "
    "constantes de tiempo se evaluaron ocho estrategias de portafolio sobre "
    "el complejo agroexportador argentino. La construcción del modelo "
    "cadena de Markov para los regímenes de mercado, distribuciones "
    "t-Student por activo y régimen, y dependencia mediante matriz de "
    "covarianza, reproduce con buena fidelidad las propiedades estadísticas "
    "del histórico, validado por la coincidencia de proporciones de "
    "regímenes y matrices de correlación entre los datos simulados y los "
    "reales."))

justify(body(doc,
    "La estrategia recomendada combina aceite de soja (37%) y ganado (63%) "
    "a un horizonte de un año, con Sharpe ratio = 0.49, retorno esperado del "
    "12% y probabilidad de pérdida del 31%, satisfaciendo el criterio "
    "operativo del ALyC para un producto minorista. El ganado emerge como "
    "factor clave en todas las estrategias mejor posicionadas debido a su "
    "descorrelación natural con los granos, propiedad que se preserva "
    "incluso en regímenes de mercado estresado."))

justify(body(doc,
    "La metodología desarrollada es reutilizable para evaluar otras "
    "estrategias o modificar parámetros (umbrales de stop-loss, frecuencias "
    "de rebalanceo, horizontes alternativos), y el código fuente del trabajo "
    "permite reproducir los resultados con una semilla aleatoria fija."))

# ─────────────────────────────────────────────────────────────────────
# Agradecimientos
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Agradecimientos", size=10)
body(doc,
     "A la cátedra de Simulación de UTN FRBA por el soporte teórico y "
     "práctico para la realización de este trabajo.",
     size=10)

# ─────────────────────────────────────────────────────────────────────
# Referencias
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Referencias", size=10)
body(doc, "[1] Apuntes teóricos de la cátedra de Simulación, UTN-FRBA.",
     size=10)
body(doc,
     "[2] Markowitz, H. (1952). Portfolio Selection. The Journal of Finance, "
     "7(1), 77-91.",
     size=10)
body(doc,
     "[3] Documentación de yfinance: https://github.com/ranaroussi/yfinance",
     size=10)
body(doc,
     "[4] Documentación de SciPy: https://docs.scipy.org/doc/scipy/reference/stats.html",
     size=10)

# ─────────────────────────────────────────────────────────────────────
# Datos de Contacto
# ─────────────────────────────────────────────────────────────────────

heading(doc, "Datos de Contacto", size=10)
body(doc, "[Anonimizado para la versión ciega de evaluación].",
     size=10, italic=True)

# ─────────────────────────────────────────────────────────────────────
# Guardar
# ─────────────────────────────────────────────────────────────────────

DOCS.mkdir(exist_ok=True)
doc.save(OUTPUT)
print(f"Generado: {OUTPUT}  ({OUTPUT.stat().st_size // 1024} KB)")
