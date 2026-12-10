# Trabajo Práctico N° 3 — Procesamiento de Imágenes I (TUIA - FCEIA - UNR)

**Asignatura:** Procesamiento de Imágenes I (`IA 4.4`)  
**Carrera:** Tecnicatura Universitaria en Inteligencia Artificial (TUIA) — FCEIA — Universidad Nacional de Rosario (UNR)  
**Año Académico:** 2026 — 2° Cuatrimestre (`2026-C2`)  
**Integrante:**
- **Agustín Marquardt**

---

## 1. Descripción General del Proyecto

Este directorio contiene la resolución integral del **Trabajo Práctico N° 3 — Detección de carril**, desarrollada aplicando los conceptos y herramientas de las **Unidades 1, 3 y 5** de la asignatura (filtrado espacial Gaussiano, detección de bordes mediante operador de Canny, segmentación cromática en espacio HLS, definición de Región de Interés poligonal con `cv2.fillPoly` y detección de segmentos rectos mediante Transformada de Hough Probabilística `cv2.HoughLinesP`).

El algoritmo desarrollado en `deteccion_carril.py` resuelve automáticamente ambos puntos del enunciado sobre los videos `ruta_1.mp4` y `ruta_2.mp4`:
- **Punto A:** Detección automática del carril por el cual circula el vehículo mediante la identificación de las dos líneas (izquierda y derecha) que lo delimitan.
- **Punto B:** Generación y guardado de cada video con las líneas del carril resaltadas en **color azul** (`BGR = (255, 0, 0)`), informando y mostrando claramente los resultados obtenidos en cada etapa relevante del procesamiento.

---

## 2. Pipeline de Procesamiento por Frame

1. **Preprocesamiento y Realce Cromático (Unidades 1 y 5):**
   - Conversión del frame a escala de grises y al espacio de color **HLS** (`cv2.COLOR_BGR2HLS`).
   - Máscara cromática para marcas viales **blancas** ($L \ge 195$) y **amarillas** ($H \in [15, 35],\; L \in [30, 220],\; S \ge 90$), garantizando contraste incluso sobre la línea amarilla continua de `ruta_2.mp4`.
   - Suavizado Gaussiano (`5x5`) para atenuar el ruido granular del asfalto.
2. **Detección de Bordes (Unidad 3):**
   - Operador de **Canny** (`threshold1 = 50`, `threshold2 = 150`) combinando el mapa de bordes en intensidad con el de la máscara cromática.
3. **Región de Interés (ROI) Poligonal (`cv2.fillPoly`, Ayuda #2):**
   - Trapecio adaptado a la perspectiva de cámara (`[0.08W, H]`, `[0.45W, 0.60H]`, `[0.56W, 0.60H]`, `[0.95W, H]`) para aislar únicamente el carril de circulación y descartar cielo, vegetación, carteles y vehículos distantes.
4. **Transformada de Hough Probabilística (`cv2.HoughLinesP`, Ayuda #1):**
   - `rho = 1`, `theta = pi/180`, `threshold = 25`, `minLineLength = 20`, `maxLineGap = 40`.
5. **Filtrado Geométrico, Ajuste Robusto y Suavizado Temporal:**
   - Filtrado por pendiente (`0.45 <= |m| <= 2.20`) para descartar grietas transversales del asfalto.
   - Clasificación en carril izquierdo ($m < 0$) y derecho ($m > 0$).
   - Rechazo de *outliers* mediante mediana (MAD) en la proyección inferior `x_bottom`, seguido de regresión lineal ponderada por la longitud de cada segmento.
   - Estabilización temporal mediante Media Móvil Exponencial (EMA, $\alpha = 0.25$) para mantener continuidad en líneas discontinuas.
6. **Renderizado y Reporte:**
   - Trazado de ambas líneas en azul (`BGR = (255, 0, 0)`, grosor `8 px`) y exportación de videos y figuras diagnósticas de 6 etapas.

---

## 3. Instrucciones de Ejecución

Ubicarse en el directorio `TP3_2026-C2` (o ejecutar desde la raíz del proyecto):

```bash
# Procesar ruta_1.mp4 y ruta_2.mp4, generar videos, figuras e informe en consola
python deteccion_carril.py

# Procesar mostrando la ventana de video en tiempo real (presionar 'q' para salir)
python deteccion_carril.py --show

# Procesar un video específico
python deteccion_carril.py --videos ruta_1.mp4

# Regenerar el informe técnico en PDF
python generar_informe_tp3.py
```

---

## 4. Resultados Cuantitativos Obtenidos

| Video | Resolución / FPS | Frames | Segmentos HoughP prom./frame | Detección directa (Izq / Der) | Carril completo estabilizado | Salidas generadas |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `ruta_1.mp4` | `960x540` @ `25.00 fps` | `221` | `15.14` | `221/221` (`100.0%`) / `221/221` (`100.0%`) | `221/221` (`100.0%`) | `resultados/ruta_1_carril.mp4`, `resultados/ruta_1_etapas.png` |
| `ruta_2.mp4` | `960x540` @ `25.00 fps` | `681` | `16.17` | `681/681` (`100.0%`) / `681/681` (`100.0%`) | `681/681` (`100.0%`) | `resultados/ruta_2_carril.mp4`, `resultados/ruta_2_etapas.png` |
