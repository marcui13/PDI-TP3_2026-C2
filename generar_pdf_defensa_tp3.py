#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
GENERADOR DE GUÍA DE DEFENSA ORAL EN PDF - TRABAJO PRÁCTICO N° 3 (PDI)
===============================================================================
Materia: Procesamiento de Imágenes I (TUIA - FCEIA - UNR)
Año: 2026 - 2° Semestre

Genera `Defensa_Oral_TP3_PDI.pdf` con diseño A4 ReportLab consistente con TP2.
Autor: Agustín Marquardt
===============================================================================
"""

import os
from reportlab import rl_config

rl_config.useA85 = 0

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY


base_dir = os.path.dirname(os.path.abspath(__file__))
pdf_out = os.path.join(base_dir, "Defensa_Oral_TP3_PDI.pdf")


def add_page_number(canvas_obj, doc):
    canvas_obj.saveState()
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.setFillColor(colors.HexColor("#555555"))
    canvas_obj.drawString(
        40, 28, "UNR | FCEIA | TUIA — Guía de Defensa Oral — TP N° 3 (PDI)"
    )
    canvas_obj.drawRightString(A4[0] - 40, 28, f"Página {doc.page}")
    canvas_obj.restoreState()


def main():
    doc = SimpleDocTemplate(
        pdf_out,
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=46,
        bottomMargin=44,
        title="Guía de Defensa Oral TP3 - Detección de Carril (PDI)",
        author="Agustín Marquardt",
    )

    styles = getSampleStyleSheet()
    navy = colors.HexColor("#1B365D")
    slate = colors.HexColor("#2C3E50")

    s_title = ParagraphStyle(
        "TitleDef3",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=navy,
        alignment=TA_CENTER,
        spaceAfter=4,
    )
    s_sub = ParagraphStyle(
        "SubDef3",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=14,
        textColor=slate,
        alignment=TA_CENTER,
        spaceAfter=10,
    )
    s_h1 = ParagraphStyle(
        "H1Def3",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=16,
        textColor=navy,
        spaceBefore=10,
        spaceAfter=5,
    )
    s_body = ParagraphStyle(
        "BodyDef3",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        alignment=TA_JUSTIFY,
        spaceAfter=5,
    )
    s_cell = ParagraphStyle(
        "CellDef3",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=11,
    )

    story = []
    story.append(Paragraph("Universidad Nacional de Rosario — FCEIA — TUIA", s_sub))
    story.append(Paragraph("GUÍA DE DEFENSA ORAL — TP N° 3 (PDI)", s_title))
    story.append(
        Paragraph(
            "Detección Automática de Carril en Video | Autor: Agustín Marquardt",
            s_sub,
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.2, color=navy, spaceAfter=10))

    story.append(Paragraph("1. Resumen Ejecutivo (Pitch de 60 segundos)", s_h1))
    story.append(
        Paragraph(
            "El objetivo del trabajo fue detectar automáticamente las dos líneas del carril en "
            "<i>ruta_1.mp4</i> y <i>ruta_2.mp4</i> y exportar ambos videos con el carril resaltado en azul. "
            "Aprovechando que la cámara está fija, definimos una <b>ROI trapezoidal</b> con <i>cv2.fillPoly</i>, "
            "convertimos a escala de grises y calculamos el <b>umbral automático de Otsu únicamente dentro de la ROI</b> "
            "para que el cielo no distorsione el umbral. Luego aplicamos <b>cv2.HoughLines</b> por separado en la mitad "
            "izquierda y derecha con filtro angular, manteniendo la recta del frame anterior como respaldo temporal "
            "y logrando <b>100.0% de detección directa</b> en los 902 frames totales.",
            s_body,
        )
    )

    story.append(Paragraph("2. Decisiones Técnicas y Parámetros Clave", s_h1))
    tabla = [
        [Paragraph("<b>Etapa</b>", s_cell), Paragraph("<b>Implementación</b>", s_cell), Paragraph("<b>Justificación</b>", s_cell)],
        [Paragraph("ROI trapezoidal", s_cell), Paragraph("<i>cv2.fillPoly</i>, y_sup=0.60&middot;H", s_cell), Paragraph("Descarta cielo, vegetación y carriles vecinos.", s_cell)],
        [Paragraph("Umbral Otsu en ROI", s_cell), Paragraph("<i>cv2.threshold</i> sobre gris[ROI&gt;0]", s_cell), Paragraph("Histograma bimodal limpio: asfalto vs. pintura blanca/amarilla.", s_cell)],
        [Paragraph("Hough por mitades", s_cell), Paragraph("<i>cv2.HoughLines</i>, votos=0.10&middot;(H-y_sup)", s_cell), Paragraph("Toma la recta más votada de cada lado sin necesidad de regresión.", s_cell)],
        [Paragraph("Filtro angular", s_cell), Paragraph("Izq [15&deg;, 80&deg;], Der [100&deg;, 165&deg;]", s_cell), Paragraph("Elimina juntas transversales horizontales y bordes espurios.", s_cell)],
        [Paragraph("Respaldo y trazado", s_cell), Paragraph("Memoria previa + azul BGR (255,0,0)", s_cell), Paragraph("Evita parpadeos y cumple con la visualización solicitada.", s_cell)],
    ]
    tbl = Table(tabla, colWidths=[95, 175, 210])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F6F9")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 6))

    story.append(Paragraph("3. Problemas Encontrados y Soluciones", s_h1))
    problemas = [
        "<b>Sesgo de Otsu por el cielo:</b> Al calcular Otsu sobre todo el frame, el brillo del cielo subía el umbral y ocultaba la línea amarilla de <i>ruta_2.mp4</i>. Se resolvió calculando Otsu solo sobre los píxeles de la ROI.",
        "<b>Juntas horizontales y carriles vecinos:</b> Separar la máscara en mitad izquierda/derecha y acotar el ángulo de Hough evitó que juntas transversales del asfalto compitieran con las marcas del carril.",
        "<b>Limitaciones del modelo:</b> La ROI fija y el ajuste lineal asumen cámara fija y tramos rectos o suaves; curvas cerradas o sombras intensas requerirían segmentación en HLS o ajuste polinómico.",
    ]
    for p in problemas:
        story.append(Paragraph("&bull; " + p, s_body))

    story.append(Paragraph("4. Preguntas Frecuentes del Tribunal", s_h1))
    faqs = [
        "<b>1) ¿Por qué usar HoughLines en lugar de HoughLinesP?</b> Porque las líneas del carril son rectas bien definidas en la ROI y <i>HoughLines</i> entrega directamente la recta (<i>rho</i>, <i>theta</i>) más votada.",
        "<b>2) ¿Cómo dibujan la recta desde (rho, theta)?</b> Despejando <i>x = (rho - y&middot;sen(theta)) / cos(theta)</i> en los extremos verticales <i>y = alto - 1</i> e <i>y = y_sup</i>.",
        "<b>3) ¿Por qué baja el umbral de Otsu en ruta_2.mp4?</b> Porque la línea izquierda es amarilla (menor luminancia en grises que la blanca), desplazando el umbral óptimo de [157, 161] a [140, 154].",
        "<b>4) ¿Qué métricas obtuvieron?</b> 100.0% de detección directa en ambos videos: 221/221 frames en <i>ruta_1.mp4</i> y 681/681 frames en <i>ruta_2.mp4</i>, con ángulos estables entre 51&deg;–58&deg; (izq.) y 119&deg;–125&deg; (der.).",
    ]
    for f in faqs:
        story.append(Paragraph(f, s_body))

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"Guía de defensa oral generada correctamente: {pdf_out}")


if __name__ == "__main__":
    main()
