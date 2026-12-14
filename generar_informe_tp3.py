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
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY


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
        fontSize=8.2,
        leading=10,
        textColor=colors.HexColor("#444444"),
        alignment=TA_CENTER,
        spaceAfter=5,
    )

    story = []
    # Carátula (Página 1)
    story.append(Spacer(1, 130))
    story.append(Paragraph("Universidad Nacional de Rosario", s_sub))
    story.append(Paragraph("Facultad de Ciencias Exactas, Ingeniería y Agrimensura", s_sub))
    story.append(Paragraph("Tecnicatura Universitaria en Inteligencia Artificial", s_sub))
    story.append(Spacer(1, 24))
    story.append(HRFlowable(width="70%", thickness=1.5, color=navy, spaceAfter=24))
    story.append(Paragraph("TRABAJO PRÁCTICO N° 3", s_title))
    story.append(Paragraph("DETECCIÓN AUTOMÁTICA DE CARRIL EN VIDEO", s_title))
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="70%", thickness=1.5, color=navy, spaceAfter=30))
    story.append(Paragraph("<b>Asignatura:</b> Procesamiento de Imágenes I (IA 4.4)", s_sub))
    story.append(Paragraph("<b>Año Académico:</b> 2026 — 2° Cuatrimestre", s_sub))
    story.append(Paragraph("<b>Alumno:</b> Agustín Marquardt", s_sub))
    story.append(PageBreak())

    story.append(Paragraph("1. Objetivo y Planteamiento del Problema", s_h1))
    story.append(
        Paragraph(
            "El presente trabajo práctico aborda la detección automática del carril de circulación "
            "en los videos <b>ruta_1.mp4</b> y <b>ruta_2.mp4</b> (resolución 960x540 px, 25 fps), "
            "registrados desde una cámara fija montada en el interior de un vehículo. Se requiere "
            "identificar las dos líneas que delimitan el carril actual (Punto A) y generar los videos "
            "de salida con dichas líneas resaltadas en color azul, informando y mostrando claramente "
            "los resultados de cada etapa relevante del procesamiento (Punto B).",
            s_body,
        )
    )

    story.append(Paragraph("2. Problemas Encontrados y Soluciones Aplicadas", s_h1))
    problemas = [
        "<b>1) Sesgo del umbral de Otsu por el cielo y el entorno:</b> Al calcular Otsu sobre la imagen completa "
        "en escala de grises, la gran proporción de píxeles brillantes del cielo desplaza el umbral hacia valores "
        "altos e impide detectar las marcas viales (en particular la línea amarilla de <i>ruta_2.mp4</i>, cuya "
        "luminancia es menor que la blanca). <i>Solución:</i> restringir el cálculo de Otsu únicamente a los píxeles "
        "dentro de la ROI, obteniendo un histograma bimodal limpio entre asfalto (~90–100) y pintura (~195–245).",
        "<b>2) Rectas espurias por juntas del asfalto y carriles vecinos:</b> Aplicar Hough sobre toda la ROI "
        "simultáneamente puede priorizar líneas horizontales (juntas o sombras transversales) o marcas de otros carriles. "
        "<i>Solución:</i> separar la búsqueda por mitades (izquierda/derecha) y acotar el rango angular aceptado "
        "([15&deg;, 80&deg;] y [100&deg;, 165&deg;]), eliminando falsos positivos horizontales y verticales.",
        "<b>3) Posible pérdida momentánea en líneas discontinuas:</b> En tramos con pintura discontinua corta, "
        "un frame aislado podría quedar por debajo del umbral de votos de Hough. <i>Solución:</i> incorporar "
        "memoria del último par (<i>rho</i>, <i>theta</i>) válido por lado para sostener la continuidad visual "
        "(aunque con el umbral elegido se alcanzó 100.0% de detección directa en los 902 frames analizados).",
        "<b>4) Limitaciones del modelo lineal y ROI fija:</b> El enfoque asume cámara fija y tramos rectos o de "
        "curvatura suave. Ante curvas pronunciadas, sombras intensas o cambios bruscos de iluminación, una ROI "
        "estática y rectas globales requerirían segmentación cromática adicional (ej. espacio HLS) o ajuste polinómico.",
    ]
    for p in problemas:
        story.append(Paragraph(p, s_body))

    story.append(Paragraph("3. Metodología y Etapas del Pipeline", s_h1))
    etapas_texto = [
        "<b>Etapa 1 — Región de Interés (ROI) Poligonal:</b> Aprovechando que la cámara permanece fija, "
        "se construye mediante <i>cv2.fillPoly</i> una máscara trapezoidal adaptada a la perspectiva de la calzada "
        "(techo superior en <i>y_sup</i> = 0.60&middot;<i>alto</i> = 324 px, base inferior entre el 10% y el 95% del ancho). "
        "Esto aísla el carril propio y descarta cielo, vegetación, vehículos lejanos y carriles adyacentes.",
        "<b>Etapa 2 — Escala de Grises y Umbralización Automática de Otsu en ROI:</b> Cada frame se convierte "
        "a escala de grises y se calcula el umbral óptimo de <b>Otsu</b> exclusivamente sobre los píxeles "
        "pertenecientes a la ROI (<i>gris[mascara_roi &gt; 0]</i>). Al excluir el exterior, el histograma queda "
        "claramente bimodal (asfalto oscuro frente a pintura vial clara), permitiendo segmentar tanto líneas "
        "blancas como la línea amarilla continua de <i>ruta_2.mp4</i> sin umbrales manuales.",
        "<b>Etapa 3 — Transformada de Hough Estándar por Mitades:</b> Sobre la máscara binaria obtenida se "
        "evalúa <i>cv2.HoughLines</i> (<i>rho</i> = 1 px, <i>theta</i> = &pi;/180 rad, <i>threshold</i> = 0.10&middot;(<i>alto - y_sup</i>) = 21 votos) "
        "de forma independiente en la mitad izquierda y en la mitad derecha. Como OpenCV devuelve las rectas "
        "ordenadas de mayor a menor cantidad de votos, se toma la primera recta cuyo ángulo pertenezca al rango "
        "esperado ([15&deg;, 80&deg;] para la izquierda y [100&deg;, 165&deg;] para la derecha).",
        "<b>Etapa 4 — Continuidad Temporal y Renderizado en Color Azul:</b> Si en un frame puntual no se detecta "
        "alguna de las rectas, se conserva la última recta válida del frame anterior. Finalmente se despejan los "
        "extremos horizontales desde la ecuación polar (&rho; = x&middot;cos&theta; + y&middot;sen&theta;) entre la base "
        "del frame y <i>y_sup</i>, y se trazan ambas líneas en azul BGR (255, 0, 0) con grosor de 8 px.",
    ]
    for txt in etapas_texto:
        story.append(Paragraph(txt, s_body))

    story.append(PageBreak())
    story.append(Paragraph("4. Resultados Obtenidos", s_h1))
    tabla_datos = [
        ["Video", "Frames", "Umbral Otsu", "Detección directa (Izq / Der)", "Rango angular (Izq / Der)"],
        ["ruta_1.mp4", "221", "[157, 161]", "221/221 (100.0%) / 221/221 (100.0%)", "[51.0°, 57.0°] / [119.0°, 125.0°]"],
        ["ruta_2.mp4", "681", "[140, 154]", "681/681 (100.0%) / 681/681 (100.0%)", "[51.0°, 58.0°] / [119.0°, 125.0°]"],
    ]
    tbl = Table(tabla_datos, colWidths=[70, 45, 75, 155, 130])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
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
    story.append(Spacer(1, 6))

    fig1 = os.path.join(dir_res, "ruta_1_etapas.png")
    if os.path.exists(fig1):
        story.append(load_proportional_image(fig1, target_width=330, max_height=145))
        story.append(
            Paragraph(
                "Figura 1: Etapas del pipeline sobre ruta_1.mp4 (Frame 0, umbral Otsu = 160).",
                s_cap,
            )
        )

    fig2 = os.path.join(dir_res, "ruta_2_etapas.png")
    if os.path.exists(fig2):
        story.append(load_proportional_image(fig2, target_width=330, max_height=145))
        story.append(
            Paragraph(
                "Figura 2: Etapas del pipeline sobre ruta_2.mp4 (Frame 0, umbral Otsu = 148).",
                s_cap,
            )
        )

    story.append(Paragraph("5. Conclusiones", s_h1))
    conclusiones = [
        "Se logró detectar el carril de forma automática en el 100.0% de los frames de ambos videos "
        "(902 frames en total), exportando los resultados con las dos líneas resaltadas en color azul.",
        "Calcular el umbral de Otsu únicamente sobre los píxeles internos de la ROI fue determinante: "
        "evita que el cielo o el paisaje sesguen el umbral y permite adaptarse frame a frame sin ajustes manuales, "
        "incluyendo la línea amarilla de <i>ruta_2.mp4</i>.",
        "Dividir la búsqueda de Hough en dos mitades y acotar el rango angular de <i>theta</i> resolvió "
        "de manera simple la asignación izquierda/derecha y descartó rectas espurias transversales.",
        "La Transformada de Hough estándar (<i>cv2.HoughLines</i>) respondió con estabilidad ante líneas "
        "discontinuas, ya que los distintos trazos colineales acumulan votos sobre una misma recta.",
    ]
    for c in conclusiones:
        story.append(Paragraph("&bull;&nbsp;&nbsp;" + c, s_body))

    doc.build(story, onLaterPages=add_page_number)
    print(f"Informe generado correctamente: {pdf_out}")


if __name__ == "__main__":
    main()
