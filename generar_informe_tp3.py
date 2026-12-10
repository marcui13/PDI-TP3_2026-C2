#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
GENERADOR DEL INFORME ACADÉMICO FORMAL EN PDF - TRABAJO PRÁCTICO N° 3 (PDI)
===============================================================================
Materia: Procesamiento de Imágenes I (TUIA - FCEIA - UNR)
Año: 2026 - 2° Semestre

Genera `Informe_TP3_PDI.pdf` con diseño A4 ReportLab consistente con TP1 y TP2.
Autor: Agustín Marquardt
===============================================================================
"""

import os
from PIL import Image as PILImage

from reportlab import rl_config

rl_config.useA85 = 0

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    Table,
    TableStyle,
    PageBreak,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT


base_dir = os.path.dirname(os.path.abspath(__file__))
dir_res = os.path.join(base_dir, "resultados")
pdf_out = os.path.join(base_dir, "Informe_TP3_PDI.pdf")


def load_proportional_image(path, target_width=470, max_height=None):
    with PILImage.open(path) as im:
        w, h = im.size
    aspect = h / float(w)
    target_height = target_width * aspect
    if max_height is not None and target_height > max_height:
        target_height = max_height
        target_width = target_height / aspect
    return Image(path, width=target_width, height=target_height)


def add_page_number(canvas_obj, doc):
    canvas_obj.saveState()
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.setFillColor(colors.HexColor("#555555"))
    canvas_obj.drawString(
        40, 28, "UNR | FCEIA | TUIA — Procesamiento de Imágenes I — TP N° 3"
    )
    canvas_obj.drawRightString(A4[0] - 40, 28, f"Página {doc.page}")
    canvas_obj.restoreState()


def main():
    doc = SimpleDocTemplate(
        pdf_out,
        pagesize=A4,
        leftMargin=45,
        rightMargin=45,
        topMargin=50,
        bottomMargin=48,
        title="Informe TP3 - Detección de Carril (PDI)",
        author="Agustín Marquardt",
    )

    styles = getSampleStyleSheet()
    navy = colors.HexColor("#1B365D")
    slate = colors.HexColor("#2C3E50")

    s_title = ParagraphStyle(
        "TitleTP3",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=24,
        textColor=navy,
        alignment=TA_CENTER,
        spaceAfter=6,
    )
    s_sub = ParagraphStyle(
        "SubTP3",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        textColor=slate,
        alignment=TA_CENTER,
        spaceAfter=14,
    )
    s_h1 = ParagraphStyle(
        "H1TP3",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=navy,
        spaceBefore=12,
        spaceAfter=6,
    )
    s_body = ParagraphStyle(
        "BodyTP3",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        alignment=TA_JUSTIFY,
        spaceAfter=7,
    )
    s_cap = ParagraphStyle(
        "CapTP3",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#444444"),
        alignment=TA_CENTER,
        spaceAfter=10,
    )

    story = []
    story.append(Paragraph("Universidad Nacional de Rosario — FCEIA — TUIA", s_sub))
    story.append(Paragraph("TRABAJO PRÁCTICO N° 3: DETECCIÓN DE CARRIL EN VIDEO", s_title))
    story.append(
        Paragraph(
            "Procesamiento de Imágenes I (IA 4.4) — Año 2026 - 2° Semestre<br/>Autor: Agustín Marquardt",
            s_sub,
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.2, color=navy, spaceAfter=12))

    story.append(Paragraph("1. Objetivo y Planteamiento del Problema", s_h1))
    story.append(
        Paragraph(
            "El presente trabajo práctico aborda la detección automática del carril de circulación "
            "en los videos <b>ruta_1.mp4</b> y <b>ruta_2.mp4</b> (resolución 960x540 px, 25 fps), "
            "registrados desde una cámara fija montada en el interior de un vehículo. Se requiere "
            "identificar las dos líneas que delimitan el carril actual (Punto A) y generar los videos "
            "de salida con dichas líneas resaltadas en color azul, informando los resultados de cada "
            "etapa relevante del procesamiento (Punto B).",
            s_body,
        )
    )

    story.append(Paragraph("2. Metodología y Etapas del Pipeline", s_h1))
    etapas_texto = [
        "<b>Etapa 1 — Preprocesamiento y Realce Cromático (Unidades 1 y 5):</b> Se convierte cada frame "
        "a escala de grises y al espacio <b>HLS</b>. Se construye una máscara binaria combinando marcas "
        "blancas (luminancia L &ge; 195) y amarillas (H &isin; [15, 35], L &isin; [30, 220], S &ge; 90), "
        "esencial para preservar la línea amarilla continua de <i>ruta_2.mp4</i>. Luego se aplica suavizado "
        "Gaussiano 5x5 para atenuar la textura granular del asfalto.",
        "<b>Etapa 2 — Detección de Bordes (Unidad 3):</b> Se aplica el operador de <b>Canny</b> "
        "(<i>threshold1</i> = 50, <i>threshold2</i> = 150) sobre la imagen suavizada en intensidad y sobre "
        "la imagen enmascarada cromáticamente, combinando ambos mapas mediante OR lógico.",
        "<b>Etapa 3 — Región de Interés (ROI) Poligonal:</b> Mediante <i>cv2.fillPoly</i> se define un "
        "trapecio adaptado a la perspectiva vial (vértices: [76, 540], [432, 324], [537, 324], [912, 540]), "
        "aislando exclusivamente el carril frente al vehículo.",
        "<b>Etapa 4 — Transformada de Hough Probabilística:</b> Se detectan segmentos rectos con "
        "<i>cv2.HoughLinesP</i> (<i>rho</i>=1, <i>theta</i>=&pi;/180, <i>threshold</i>=25, "
        "<i>minLineLength</i>=20, <i>maxLineGap</i>=40).",
        "<b>Etapa 5 — Filtrado Geométrico, Ajuste Robusto y Suavizado Temporal:</b> Se filtran segmentos "
        "por pendiente (0.45 &le; |m| &le; 2.20) para descartar grietas transversales, se clasifican en "
        "carril izquierdo (m &lt; 0) y derecho (m &gt; 0), se rechazan <i>outliers</i> por mediana (MAD) en "
        "la proyección inferior y se ajusta una recta ponderada por longitud. Finalmente se aplica un filtro "
        "temporal EMA (&alpha; = 0.25) para estabilizar las líneas discontinuas.",
        "<b>Etapa 6 — Renderizado en Color Azul y Exportación:</b> Ambas rectas extrapoladas se trazan en "
        "color azul BGR (255, 0, 0) con grosor de 8 px sobre el frame original y se exportan los videos "
        "procesados.",
    ]
    for txt in etapas_texto:
        story.append(Paragraph(txt, s_body))

    story.append(Paragraph("3. Resultados Cuantitativos", s_h1))
    tabla_datos = [
        ["Video", "Frames", "HoughP prom.", "Detección directa (Izq / Der)", "Carril estabilizado"],
        ["ruta_1.mp4", "221", "15.14 segs/frame", "221/221 (100%) / 221/221 (100%)", "221/221 (100.0%)"],
        ["ruta_2.mp4", "681", "16.17 segs/frame", "681/681 (100%) / 681/681 (100%)", "681/681 (100.0%)"],
    ]
    tbl = Table(tabla_datos, colWidths=[80, 50, 95, 145, 105])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F6F9")]),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 10))

    story.append(PageBreak())
    story.append(Paragraph("4. Evidencia Visual por Etapas", s_h1))

    fig1 = os.path.join(dir_res, "ruta_1_etapas.png")
    if os.path.exists(fig1):
        story.append(load_proportional_image(fig1, target_width=485))
        story.append(
            Paragraph(
                "Figura 1: Etapas del pipeline sobre ruta_1.mp4 (línea izquierda discontinua blanca, derecha continua blanca).",
                s_cap,
            )
        )

    fig2 = os.path.join(dir_res, "ruta_2_etapas.png")
    if os.path.exists(fig2):
        story.append(load_proportional_image(fig2, target_width=485))
        story.append(
            Paragraph(
                "Figura 2: Etapas del pipeline sobre ruta_2.mp4 (línea izquierda continua amarilla, derecha discontinua blanca).",
                s_cap,
            )
        )

    story.append(Paragraph("5. Conclusiones", s_h1))
    story.append(
        Paragraph(
            "La combinación de realce cromático en espacio HLS con detección de bordes de Canny, "
            "enmascaramiento mediante ROI poligonal y Transformada de Hough Probabilística permitió "
            "detectar el carril en el 100% de los frames de ambos videos (902 frames totales). El "
            "rechazo de segmentos espurios por pendiente y desviación respecto a la mediana, junto con "
            "la regresión lineal ponderada y el suavizado temporal EMA, aseguró un trazado continuo, "
            "estable y sin oscilaciones sobre líneas discontinuas y marcas amarillas.",
            s_body,
        )
    )

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"Informe generado correctamente: {pdf_out}")


if __name__ == "__main__":
    main()
