# Trabajo Práctico N° 3 — Procesamiento de Imágenes I (TUIA - FCEIA - UNR)

**Asignatura:** Procesamiento de Imágenes I (`IA 4.4`)  
**Carrera:** Tecnicatura Universitaria en Inteligencia Artificial (TUIA) — FCEIA — Universidad Nacional de Rosario (UNR)  
**Año Académico:** 2026 — 2° Cuatrimestre (`2026-C2`)  
**Integrante:** Agustín Marquardt  

---

## 1. Descripción General del Proyecto

Este directorio contiene la resolución del **Trabajo Práctico N° 3 — Detección de carril**, implementada de forma clara y directa en [`deteccion_carril.py`](deteccion_carril.py) sobre los videos `ruta_1.mp4` y `ruta_2.mp4`:

- **Punto A:** Detección automática del carril por el cual circula el vehículo mediante la identificación de las dos líneas (izquierda y derecha) que lo delimitan.
- **Punto B:** Generación y guardado de cada video con las líneas del carril resaltadas en **color azul** (`BGR = (255, 0, 0)`), mostrando e informando los resultados obtenidos en cada etapa relevante del procesamiento.

---

## 2. Pipeline de Procesamiento por Frame

1. **Región de Interés (ROI) Poligonal (`cv2.fillPoly`):**
   - Se define una máscara trapezoidal fija sobre la zona de la calzada frente al vehículo (`y_sup = 0.60 * alto`), descartando cielo, vegetación y carriles externos.
2. **Conversión a Grises y Umbralización de Otsu en ROI:**
   - Se convierte cada frame a escala de grises y se calcula el **umbral automático de Otsu** exclusivamente sobre los píxeles internos de la ROI (`gris[mascara_roi > 0]`). De este modo, el brillo del cielo no sesga el umbral y se separan limpiamente el asfalto y las marcas viales (tanto blancas como la línea amarilla continua de `ruta_2.mp4`).
3. **Transformada de Hough por Mitades (`cv2.HoughLines`):**
   - Se evalúa la Transformada de Hough estándar de forma independiente sobre la mitad izquierda y la mitad derecha de la máscara binaria, con `threshold = int(0.10 * (alto - y_sup))`.
   - Se selecciona la primera recta (la más votada) cuyo ángulo `theta` pertenezca al rango válido de cada lado (`[15°, 80°]` para la izquierda y `[100°, 165°]` para la derecha), evitando líneas horizontales o espurias.
4. **Continuidad Temporal y Renderizado:**
   - Si en algún frame no se detecta una línea, se reutiliza la última recta válida del frame anterior.
   - Se trazan ambas rectas en color azul (`BGR = (255, 0, 0)`, grosor `8 px`) y se exportan los videos procesados junto con una figura diagnóstica de 6 etapas por video.

---

## 3. Instrucciones de Ejecución

Ubicarse en el directorio `TP3_2026-C2`:

```bash
# Procesar ruta_1.mp4 y ruta_2.mp4, generar videos, figuras e informe en consola
python deteccion_carril.py

# Procesar mostrando la ventana de video en tiempo real (presionar 'q' para salir)
python deteccion_carril.py --show

# Procesar un video específico
python deteccion_carril.py --videos ruta_1.mp4

# Regenerar los PDFs del informe y de la defensa oral
python generar_informe_tp3.py
python generar_pdf_defensa_tp3.py
```

---

## 4. Resultados Obtenidos

| Video | Resolución / FPS | Frames | Rango Umbral Otsu | Detección directa (Izq / Der) | Rango Angular (Izq / Der) | Salidas generadas |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `ruta_1.mp4` | `960x540` @ `25.00 fps` | `221` | `[157, 161]` | `221/221` (`100.0%`) / `221/221` (`100.0%`) | `[51°, 57°]` / `[119°, 125°]` | `resultados/ruta_1_carril.mp4`, `resultados/ruta_1_etapas.png` |
| `ruta_2.mp4` | `960x540` @ `25.00 fps` | `681` | `[140, 154]` | `681/681` (`100.0%`) / `681/681` (`100.0%`) | `[51°, 58°]` / `[119°, 125°]` | `resultados/ruta_2_carril.mp4`, `resultados/ruta_2_etapas.png` |
