# Guía de Estudio y Defensa Oral — TP N° 3 (PDI)

**Materia:** Procesamiento de Imágenes I (`IA 4.4`) — TUIA - FCEIA - UNR  
**Tema:** Detección automática de carril en video (`ruta_1.mp4` y `ruta_2.mp4`)  
**Autor:** Agustín Marquardt  

---

## 1. Pitch Inicial (Explicación en 60 segundos)

> *"En el TP3 implementamos un detector automático de carril para los videos `ruta_1.mp4` y `ruta_2.mp4`, grabados desde una cámara fija dentro del auto.  
> Como la cámara no se mueve, primero definimos una **ROI trapezoidal** sobre la calzada con `cv2.fillPoly`. Luego convertimos cada frame a escala de grises y aplicamos **umbralización automática de Otsu calculada solo sobre los píxeles de la ROI**, lo que evita que el cielo sesgue el umbral y separa limpiamente el asfalto de las líneas blancas y amarillas.  
> Después aplicamos la **Transformada de Hough estándar (`cv2.HoughLines`)** por separado en la mitad izquierda y derecha, eligiendo la recta más votada dentro de un rango angular válido para descartar juntas horizontales. Finalmente, si un frame pierde detección conservamos la recta previa, y trazamos ambas líneas en **color azul** sobre el video de salida."*

---

## 2. Pipeline Paso a Paso y Decisiones de Diseño

| Etapa | Técnica / Función OpenCV | Por qué se eligió | Valores clave |
| :--- | :--- | :--- | :--- |
| **1. ROI poligonal** | `cv2.fillPoly` | Cámara fija: aísla el carril frente al vehículo y descarta cielo y carriles vecinos. | `y_sup = 0.60 * alto` (`324 px`), base `[0.10W, 0.95W]`, techo `[0.45W, 0.55W]` |
| **2. Escala de grises + Otsu en ROI** | `cv2.cvtColor`, `cv2.threshold(..., THRESH_OTSU)` | Calcula el umbral solo sobre `gris[mascara_roi > 0]` para obtener un histograma bimodal limpio (asfalto vs. pintura). | `ruta_1`: Otsu `[157, 161]` / `ruta_2`: Otsu `[140, 154]` |
| **3. Hough por mitades** | `cv2.HoughLines` | Devuelve rectas `(rho, theta)` ordenadas por votos. Separar izquierda/derecha evita cruces y simplifica la selección. | `rho=1`, `theta=pi/180`, `threshold=0.10*(alto-y_sup)` (`21` votos) |
| **4. Filtro angular** | Rangos en `theta` | Descarta juntas transversales del asfalto (casi horizontales) o bordes verticales. | Izq: `[15°, 80°]` / Der: `[100°, 165°]` |
| **5. Continuidad y trazado** | Memoria `ultima_izq` / `ultima_der` + `cv2.line` | Evita parpadeos si falta pintura en un frame y dibuja el carril en azul `BGR=(255,0,0)`. | Grosor `8 px`, entre `alto-1` e `y_sup` |

---

## 3. Resultados Verificados

- **`ruta_1.mp4`** (`960x540` @ `25.00 fps`, `221` frames):
  - Umbral de Otsu: entre `157` y `161`.
  - Detección directa: `221/221` (`100.0%`) en izquierda y `221/221` (`100.0%`) en derecha.
  - Rango angular observado: izquierda `[51.0°, 57.0°]`, derecha `[119.0°, 125.0°]`.
- **`ruta_2.mp4`** (`960x540` @ `25.00 fps`, `681` frames):
  - Umbral de Otsu: entre `140` y `154` (más bajo por la línea amarilla izquierda).
  - Detección directa: `681/681` (`100.0%`) en izquierda y `681/681` (`100.0%`) en derecha.
  - Rango angular observado: izquierda `[51.0°, 58.0°]`, derecha `[119.0°, 125.0°]`.

---

## 4. Problemas Encontrados y Cómo los Resolvimos

1. **¿Qué pasaba si aplicábamos Otsu sobre todo el frame?**  
   El cielo y las nubes tienen mucha intensidad y gran cantidad de píxeles, lo que empujaba el umbral hacia arriba e impedía segmentar la línea amarilla de `ruta_2.mp4`. Al calcular Otsu **solo dentro de la ROI**, el histograma queda bimodal (asfalto ~90–100 y pintura ~195–245).
2. **¿Cómo evitamos detectar juntas transversales del asfalto o líneas de otros carriles?**  
   Dividiendo la máscara binaria en mitad izquierda y mitad derecha antes de llamar a `cv2.HoughLines`, y filtrando por ángulo (`[15°, 80°]` y `[100°, 165°]`).
3. **¿Qué limitaciones tiene esta versión simple?**  
   Asume cámara fija (por la ROI estática) y tramos predominantemente rectos (porque `HoughLines` ajusta rectas infinitas). En curvas cerradas o sombras muy fuertes requeriría ajuste polinómico o segmentación en HLS.

---

## 5. Preguntas Frecuentes de Defensa Oral

- **¿Por qué usaron `cv2.HoughLines` en lugar de `cv2.HoughLinesP`?**  
  Porque en estos videos las líneas del carril son rectas bien definidas dentro de la ROI y `HoughLines` devuelve directamente la recta `(rho, theta)` más votada sin necesidad de agrupar ni ajustar segmentos por regresión.
- **¿Cómo se pasa de `(rho, theta)` a coordenadas `(x, y)` para `cv2.line`?**  
  De la ecuación normal de la recta $\rho = x \cos\theta + y \sin\theta$, despejamos $x = (\rho - y \sin\theta) / \cos\theta$ para $y = \text{alto}-1$ y $y = y_{\text{sup}}$.
- **¿Por qué el umbral de Otsu en `ruta_2.mp4` es menor que en `ruta_1.mp4`?**  
  Porque la línea izquierda de `ruta_2.mp4` es amarilla, cuya luminancia en escala de grises (~200) es menor que la pintura blanca (~240), por lo que el punto de separación óptimo de Otsu baja de ~160 a ~148.
