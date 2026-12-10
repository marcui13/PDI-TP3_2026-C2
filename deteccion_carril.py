"""
Trabajo Práctico N° 3 — Detección de Carril en Video
Procesamiento de Imágenes I (IA 4.4) — TUIA - FCEIA - UNR

Resuelve de forma automática:
  A. Detección del carril por el cual circula el vehículo mediante la
     identificación de las dos líneas (izquierda y derecha) que lo delimitan.
  B. Generación y guardado de cada video con las líneas del carril
     resaltadas en color azul, informando y mostrando los resultados obtenidos
     en cada etapa relevante del procesamiento.

Pipeline aplicado por frame (Unidades 1, 3 y 5):
  1. Preprocesamiento: conversión a escala de grises + realce cromático en
     espacio HLS para marcas viales blancas y amarillas + suavizado Gaussiano.
  2. Detección de bordes mediante operador de Canny.
  3. Definición de Región de Interés (ROI) poligonal con `cv2.fillPoly`.
  4. Detección de segmentos rectos con `cv2.HoughLinesP`.
  5. Filtrado geométrico (pendiente y ubicación lateral), rechazo de outliers
     por mediana, regresión lineal ponderada por longitud y suavizado temporal
     EMA para estabilizar líneas discontinuas.
  6. Renderizado de las líneas del carril en color azul y exportación de video
     y figuras diagnósticas de cada etapa.
"""

import argparse
import os
import sys
from pathlib import Path

# Evita warnings de caché de Matplotlib en entornos sin $HOME/.matplotlib escribible
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------------------------
# Parámetros del pipeline
# ---------------------------------------------------------------------------
GAUSSIAN_KERNEL = (5, 5)
CANNY_LOW = 50
CANNY_HIGH = 150

# Umbrales HLS para marcas viales blancas (alta luminancia) y amarillas
HLS_WHITE_LOW = np.array([0, 195, 0], dtype=np.uint8)
HLS_WHITE_HIGH = np.array([180, 255, 255], dtype=np.uint8)
HLS_YELLOW_LOW = np.array([15, 30, 90], dtype=np.uint8)
HLS_YELLOW_HIGH = np.array([35, 220, 255], dtype=np.uint8)

# Transformada de Hough Probabilística (Ayuda #1)
HOUGH_RHO = 1
HOUGH_THETA = np.pi / 180
HOUGH_THRESHOLD = 25
HOUGH_MIN_LINE_LEN = 20
HOUGH_MAX_LINE_GAP = 40

# Filtrado geométrico y extrapolación
MIN_ABS_SLOPE = 0.45
MAX_ABS_SLOPE = 2.20
ROI_TOP_Y_RATIO = 0.60
DRAW_TOP_Y_RATIO = 0.61
EMA_ALPHA = 0.25

# Color azul en formato BGR para resaltar el carril (Punto B)
LANE_COLOR_BGR = (255, 0, 0)
LANE_THICKNESS = 8


def construir_roi_poligono(height, width):
    """
    Construye la máscara binaria de la Región de Interés (ROI) poligonal
    utilizando `cv2.fillPoly` (Ayuda #2).
    """
    mask = np.zeros((height, width), dtype=np.uint8)
    vertices = np.array(
        [[
            (int(0.08 * width), height),
            (int(0.45 * width), int(ROI_TOP_Y_RATIO * height)),
            (int(0.56 * width), int(ROI_TOP_Y_RATIO * height)),
            (int(0.95 * width), height),
        ]],
        dtype=np.int32,
    )
    cv2.fillPoly(mask, vertices, 255)
    return mask, vertices


def preprocesar_y_bordes(frame):
    """
    Etapas 1 y 2:
      - Escala de grises + máscara cromática HLS (blanco/amarillo).
      - Suavizado Gaussiano 5x5.
      - Detección de bordes con Canny combinando intensidad y realce cromático.
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    hls = cv2.cvtColor(frame, cv2.COLOR_BGR2HLS)

    mask_white = cv2.inRange(hls, HLS_WHITE_LOW, HLS_WHITE_HIGH)
    mask_yellow = cv2.inRange(hls, HLS_YELLOW_LOW, HLS_YELLOW_HIGH)
    color_mask = cv2.bitwise_or(mask_white, mask_yellow)

    gray_color = cv2.bitwise_and(gray, color_mask)

    blur_gray = cv2.GaussianBlur(gray, GAUSSIAN_KERNEL, 0)
    blur_color = cv2.GaussianBlur(gray_color, GAUSSIAN_KERNEL, 0)

    edges_gray = cv2.Canny(blur_gray, CANNY_LOW, CANNY_HIGH)
    edges_color = cv2.Canny(blur_color, CANNY_LOW, CANNY_HIGH)
    edges = cv2.bitwise_or(edges_gray, edges_color)

    return {
        "gray": gray,
        "color_mask": color_mask,
        "blur": blur_gray,
        "edges": edges,
    }


def ajustar_recta_robusta(segmentos, y_bottom, y_top):
    """
    Ajusta una única recta (x_bottom, x_top) a partir de un conjunto de segmentos
    [(x1, y1, x2, y2, length, x_bot), ...] rechazando outliers mediante desviación
    respecto a la mediana en `x_bottom` y aplicando regresión lineal ponderada
    por la longitud de cada segmento.
    """
    if not segmentos:
        return None

    arr = np.asarray(segmentos, dtype=np.float64)
    x_bots = arr[:, 5]

    if len(arr) >= 3:
        med = np.median(x_bots)
        mad = np.median(np.abs(x_bots - med))
        tol = max(35.0, 2.5 * mad)
        inliers = arr[np.abs(x_bots - med) <= tol]
        if len(inliers) > 0:
            arr = inliers

    ys = np.concatenate([arr[:, 1], arr[:, 3]])
    xs = np.concatenate([arr[:, 0], arr[:, 2]])
    weights = np.concatenate([arr[:, 4], arr[:, 4]])

    # Ajuste lineal x = a * y + b (evita singularidades con rectas muy empinadas)
    if np.ptp(ys) < 1e-3 or np.sum(weights) <= 0:
        return None

    a, b = np.polyfit(ys, xs, 1, w=weights)
    x_bottom = int(round(a * y_bottom + b))
    x_top = int(round(a * y_top + b))
    return (x_bottom, x_top)


def clasificar_y_ajustar_carril(lines, height, width):
    """
    Etapa 5: Filtra los segmentos de Hough por pendiente y posición lateral,
    clasifica en carril izquierdo y carril derecho, y ajusta una recta robusta
    para cada lado.
    """
    y_bottom = height
    y_top = int(DRAW_TOP_Y_RATIO * height)

    left_segs = []
    right_segs = []
    raw_count = 0

    if lines is not None:
        segs = lines.reshape(-1, 4)
        raw_count = len(segs)
        for x1, y1, x2, y2 in segs:
            dx = x2 - x1
            dy = y2 - y1
            if dx == 0:
                continue
            slope = dy / dx
            abs_slope = abs(slope)
            if not (MIN_ABS_SLOPE <= abs_slope <= MAX_ABS_SLOPE):
                continue

            length = float(np.hypot(dx, dy))
            # Proyección del segmento hasta el borde inferior para filtrar outliers
            x_bot = x1 + (y_bottom - y1) / slope

            if slope < 0 and x1 < width * 0.55 and x2 < width * 0.55:
                if -0.25 * width <= x_bot <= 0.55 * width:
                    left_segs.append((x1, y1, x2, y2, length, x_bot))
            elif slope > 0 and x1 > width * 0.45 and x2 > width * 0.45:
                if 0.45 * width <= x_bot <= 1.25 * width:
                    right_segs.append((x1, y1, x2, y2, length, x_bot))

    left_line = ajustar_recta_robusta(left_segs, y_bottom, y_top)
    right_line = ajustar_recta_robusta(right_segs, y_bottom, y_top)

    return {
        "raw_count": raw_count,
        "left_segs": left_segs,
        "right_segs": right_segs,
        "left_line": left_line,
        "right_line": right_line,
        "y_bottom": y_bottom,
        "y_top": y_top,
    }


def suavizar_ema(prev_state, nuevo, alpha=EMA_ALPHA):
    """Aplica Media Móvil Exponencial (EMA) para estabilizar la detección."""
    if nuevo is None:
        return prev_state
    if prev_state is None:
        return nuevo
    return (
        int(round(alpha * nuevo[0] + (1.0 - alpha) * prev_state[0])),
        int(round(alpha * nuevo[1] + (1.0 - alpha) * prev_state[1])),
    )


def dibujar_carril_azul(frame, left_line, right_line, y_bottom, y_top):
    """
    Etapa 6: Dibuja las dos líneas que delimitan el carril en color azul
    sobre una copia del frame original.
    """
    overlay = frame.copy()
    if left_line is not None:
        cv2.line(
            overlay,
            (left_line[0], y_bottom),
            (left_line[1], y_top),
            LANE_COLOR_BGR,
            LANE_THICKNESS,
            cv2.LINE_AA,
        )
    if right_line is not None:
        cv2.line(
            overlay,
            (right_line[0], y_bottom),
            (right_line[1], y_top),
            LANE_COLOR_BGR,
            LANE_THICKNESS,
            cv2.LINE_AA,
        )
    return cv2.addWeighted(frame, 0.25, overlay, 0.75, 0)


def guardar_figura_etapas(snapshot, output_path, video_name):
    """
    Genera una figura comparativa 2x3 con las 6 etapas relevantes del
    procesamiento sobre un frame representativo del video.
    """
    frame_rgb = cv2.cvtColor(snapshot["frame"], cv2.COLOR_BGR2RGB)
    hough_vis = snapshot["frame"].copy()
    cv2.polylines(hough_vis, snapshot["roi_vertices"], True, (0, 255, 255), 2)
    for seg in snapshot["left_segs"]:
        cv2.line(hough_vis, (int(seg[0]), int(seg[1])), (int(seg[2]), int(seg[3])), (0, 255, 0), 2)
    for seg in snapshot["right_segs"]:
        cv2.line(hough_vis, (int(seg[0]), int(seg[1])), (int(seg[2]), int(seg[3])), (0, 165, 255), 2)

    hough_rgb = cv2.cvtColor(hough_vis, cv2.COLOR_BGR2RGB)
    final_rgb = cv2.cvtColor(snapshot["result"], cv2.COLOR_BGR2RGB)

    fig, axes = plt.subplots(2, 3, figsize=(15, 8.5))
    fig.suptitle(
        f"Etapas del Pipeline de Detección de Carril — {video_name} (Frame #{snapshot['idx']})",
        fontsize=14,
        fontweight="bold",
    )

    paneles = [
        (axes[0, 0], frame_rgb, None, "1. Frame Original"),
        (axes[0, 1], snapshot["color_mask"], "gray", "2. Máscara Cromática HLS (Blanco/Amarillo)"),
        (axes[0, 2], snapshot["edges"], "gray", "3. Bordes Canny (Gauss 5x5 + U1=50, U2=150)"),
        (axes[1, 0], snapshot["roi_edges"], "gray", "4. Bordes Enmascarados por ROI Poligonal"),
        (axes[1, 1], hough_rgb, None, "5. Segmentos HoughP (Izq: Verde, Der: Naranja)"),
        (axes[1, 2], final_rgb, None, "6. Carril Detectado Resaltado en Azul"),
    ]

    for ax, img, cmap, titulo in paneles:
        if cmap:
            ax.imshow(img, cmap=cmap)
        else:
            ax.imshow(img)
        ax.set_title(titulo, fontsize=10.5, fontweight="bold")
        ax.axis("off")

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def procesar_video(video_path, output_dir, show=False, save_video=True):
    """Procesa un video completo e informa los resultados de cada etapa."""
    video_path = Path(video_path)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"No se pudo abrir el video: {video_path}")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    mask_roi, roi_vertices = construir_roi_poligono(height, width)

    out_video_path = output_dir / f"{video_path.stem}_carril.mp4"
    writer = None
    if save_video:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out_video_path), fourcc, fps, (width, height))

    print("=" * 72)
    print(f"PROCESANDO VIDEO: {video_path.name}")
    print(f"  Resolución: {width}x{height} px | FPS: {fps:.2f} | Frames totales: {n_frames}")
    print(f"  [Etapa 1] Preprocesamiento: Grayscale + Máscara HLS (Blanco/Amarillo) + Gauss {GAUSSIAN_KERNEL}")
    print(f"  [Etapa 2] Detección de Bordes: Canny (threshold1={CANNY_LOW}, threshold2={CANNY_HIGH})")
    print(f"  [Etapa 3] ROI Poligonal: cv2.fillPoly vértices={roi_vertices[0].tolist()}")
    print(
        f"  [Etapa 4] HoughLinesP: rho={HOUGH_RHO}, theta=pi/180, thr={HOUGH_THRESHOLD}, "
        f"minLen={HOUGH_MIN_LINE_LEN}, maxGap={HOUGH_MAX_LINE_GAP}"
    )

    state_left = None
    state_right = None
    raw_left_ok = 0
    raw_right_ok = 0
    final_both_ok = 0
    total_hough_segs = []
    left_segs_counts = []
    right_segs_counts = []
    snapshot = None
    snapshot_idx = n_frames // 2

    idx = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        prep = preprocesar_y_bordes(frame)
        roi_edges = cv2.bitwise_and(prep["edges"], mask_roi)

        lines = cv2.HoughLinesP(
            roi_edges,
            HOUGH_RHO,
            HOUGH_THETA,
            HOUGH_THRESHOLD,
            np.array([]),
            minLineLength=HOUGH_MIN_LINE_LEN,
            maxLineGap=HOUGH_MAX_LINE_GAP,
        )

        info = clasificar_y_ajustar_carril(lines, height, width)
        total_hough_segs.append(info["raw_count"])
        left_segs_counts.append(len(info["left_segs"]))
        right_segs_counts.append(len(info["right_segs"]))

        if info["left_line"] is not None:
            raw_left_ok += 1
        if info["right_line"] is not None:
            raw_right_ok += 1

        state_left = suavizar_ema(state_left, info["left_line"])
        state_right = suavizar_ema(state_right, info["right_line"])

        if state_left is not None and state_right is not None:
            final_both_ok += 1

        result = dibujar_carril_azul(
            frame, state_left, state_right, info["y_bottom"], info["y_top"]
        )

        if writer is not None:
            writer.write(result)

        if idx == snapshot_idx:
            snapshot = {
                "idx": idx,
                "frame": frame.copy(),
                "color_mask": prep["color_mask"],
                "edges": prep["edges"],
                "roi_edges": roi_edges,
                "roi_vertices": roi_vertices,
                "left_segs": info["left_segs"],
                "right_segs": info["right_segs"],
                "result": result.copy(),
            }

        if show:
            frame_show = cv2.resize(result, (int(width / 2), int(height / 2)))
            cv2.imshow(f"Deteccion de Carril - {video_path.name}", frame_show)
            if cv2.waitKey(20) & 0xFF == ord("q"):
                break

        idx += 1

    cap.release()
    if writer is not None:
        writer.release()
    if show:
        cv2.destroyAllWindows()

    fig_path = output_dir / f"{video_path.stem}_etapas.png"
    if snapshot is not None:
        guardar_figura_etapas(snapshot, fig_path, video_path.name)

    print(f"  [Etapa 5] Resultados de Segmentación y Ajuste ({idx} frames procesados):")
    print(f"    - Segmentos HoughP totales por frame (promedio): {np.mean(total_hough_segs):.2f}")
    print(f"    - Segmentos válidos carril izquierdo (promedio): {np.mean(left_segs_counts):.2f}")
    print(f"    - Segmentos válidos carril derecho  (promedio): {np.mean(right_segs_counts):.2f}")
    print(f"    - Detección directa (sin EMA) Izq: {raw_left_ok}/{idx} ({100*raw_left_ok/idx:.1f}%) | Der: {raw_right_ok}/{idx} ({100*raw_right_ok/idx:.1f}%)")
    print(f"    - Carril completo estabilizado (Izq + Der): {final_both_ok}/{idx} ({100*final_both_ok/idx:.1f}%)")
    print(f"  [Etapa 6] Salidas generadas:")
    if save_video:
        print(f"    - Video procesado: {out_video_path}")
    print(f"    - Figura de etapas: {fig_path}")

    return {
        "video": video_path.name,
        "frames": idx,
        "raw_left_ok": raw_left_ok,
        "raw_right_ok": raw_right_ok,
        "final_both_ok": final_both_ok,
        "avg_hough": float(np.mean(total_hough_segs)),
        "avg_left_segs": float(np.mean(left_segs_counts)),
        "avg_right_segs": float(np.mean(right_segs_counts)),
        "out_video": str(out_video_path) if save_video else None,
        "out_fig": str(fig_path),
    }


def main():
    base_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description="TP3 - Detección automática de carril en videos de ruta."
    )
    parser.add_argument(
        "--videos",
        nargs="+",
        default=["ruta_1.mp4", "ruta_2.mp4"],
        help="Videos a procesar (por defecto: ruta_1.mp4 ruta_2.mp4)",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Muestra el video procesado en ventana OpenCV (presionar 'q' para salir).",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="No guarda los videos de salida (útil para pruebas rápidas).",
    )
    args = parser.parse_args()

    output_dir = base_dir / "resultados"
    output_dir.mkdir(parents=True, exist_ok=True)

    resumen = []
    for vid in args.videos:
        vid_path = Path(vid)
        if not vid_path.is_absolute():
            vid_path = base_dir / vid_path
        res = procesar_video(
            vid_path, output_dir, show=args.show, save_video=not args.no_save
        )
        resumen.append(res)

    print("=" * 72)
    print("RESUMEN FINAL TP3:")
    for r in resumen:
        print(
            f"  * {r['video']}: {r['final_both_ok']}/{r['frames']} frames con carril completo "
            f"(Hough prom={r['avg_hough']:.1f} segs/frame)"
        )
    print("=" * 72)


if __name__ == "__main__":
    main()
