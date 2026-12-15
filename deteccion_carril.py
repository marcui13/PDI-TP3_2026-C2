"""
Trabajo Práctico N° 3 — Detección de Carril en Video
Procesamiento de Imágenes I (IA 4.4) — TUIA - FCEIA - UNR

Versión simplificada del pipeline de detección de carril:
  1. Definición de una Región de Interés (ROI) trapezoidal con `cv2.fillPoly`.
  2. Conversión a escala de grises y umbralización automática de Otsu calculada
     únicamente sobre los píxeles dentro de la ROI.
  3. Detección de rectas mediante Transformada de Hough estándar (`cv2.HoughLines`)
     evaluada por separado en la mitad izquierda y derecha de la ROI.
  4. Continuidad temporal simple: si en un frame no se detecta una de las líneas,
     se conserva la última recta válida del frame anterior.
  5. Renderizado de ambas líneas del carril en color azul, exportación del video
     y generación de figuras diagnósticas por etapas.
"""

import argparse
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


AZUL_BGR = (255, 0, 0)
VERDE_BGR = (0, 220, 0)
AMARILLO_RGB = (255, 220, 0)


def crear_mascara_roi(alto: int, ancho: int):
    """Construye la máscara binaria trapezoidal de la ROI y devuelve sus vértices."""
    y_sup = int(0.60 * alto)
    vertices = np.array(
        [
            [int(0.10 * ancho), alto - 1],
            [int(0.45 * ancho), y_sup],
            [int(0.55 * ancho), y_sup],
            [int(0.95 * ancho), alto - 1],
        ],
        dtype=np.int32,
    )
    mascara = np.zeros((alto, ancho), dtype=np.uint8)
    cv2.fillPoly(mascara, [vertices], 255)
    return mascara, vertices, y_sup


def segmentar_marcas_otsu(gris: np.ndarray, mascara_roi: np.ndarray):
    """Calcula el umbral de Otsu solo sobre la ROI y devuelve la máscara binaria."""
    pixeles_roi = gris[mascara_roi > 0]
    umbral, _ = cv2.threshold(
        pixeles_roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )
    _, binaria = cv2.threshold(gris, umbral, 255, cv2.THRESH_BINARY)
    binaria_roi = cv2.bitwise_and(binaria, binaria, mask=mascara_roi)
    return binaria_roi, float(umbral)


def buscar_linea_hough(binaria_roi: np.ndarray, lado: str, umbral_votos: int):
    """
    Aplica HoughLines sobre la mitad correspondiente ('izquierda' o 'derecha')
    y devuelve (rho, theta) de la recta más votada dentro del rango angular válido.
    """
    _, ancho = binaria_roi.shape
    mitad = binaria_roi.copy()
    if lado == "izquierda":
        mitad[:, ancho // 2 :] = 0
        ang_min, ang_max = np.deg2rad(15), np.deg2rad(80)
    else:
        mitad[:, : ancho // 2] = 0
        ang_min, ang_max = np.deg2rad(100), np.deg2rad(165)

    lineas = cv2.HoughLines(mitad, rho=1, theta=np.pi / 180, threshold=umbral_votos)
    if lineas is None:
        return None

    for linea in lineas:
        rho, theta = float(linea[0][0]), float(linea[0][1])
        if ang_min <= theta <= ang_max:
            return rho, theta
    return None


def trazar_linea_polar(
    imagen: np.ndarray,
    rho: float,
    theta: float,
    y_inf: int,
    y_sup: int,
    color: tuple,
    grosor: int,
):
    """Dibuja una recta en coordenadas polares (rho, theta) entre y_inf e y_sup."""
    cos_t = np.cos(theta)
    if abs(cos_t) < 1e-6:
        return
    sin_t = np.sin(theta)
    x_inf = int(round((rho - y_inf * sin_t) / cos_t))
    x_sup = int(round((rho - y_sup * sin_t) / cos_t))
    cv2.line(imagen, (x_inf, y_inf), (x_sup, y_sup), color, grosor)


def calcular_acumulador_hough(binaria_roi: np.ndarray):
    """Calcula el espacio acumulador A(rho, theta) para los píxeles blancos de la ROI."""
    alto, ancho = binaria_roi.shape
    diag = int(np.ceil(np.hypot(alto, ancho)))
    thetas = np.deg2rad(np.arange(0, 180))
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    ys, xs = np.nonzero(binaria_roi)

    rhos = np.round(xs[:, None] * cos_t[None, :] + ys[:, None] * sin_t[None, :]).astype(np.int32) + diag
    acumulador = np.zeros((2 * diag + 1, len(thetas)), dtype=np.int32)
    for i in range(len(thetas)):
        np.add.at(acumulador[:, i], rhos[:, i], 1)
    return acumulador, diag


def guardar_figura_etapas(
    ruta_png: Path,
    nombre_video: str,
    frame_bgr: np.ndarray,
    gris: np.ndarray,
    mascara_roi: np.ndarray,
    vertices: np.ndarray,
    umbral_otsu: float,
    binaria_roi: np.ndarray,
    izq,
    der,
    resultado_bgr: np.ndarray,
    y_sup: int,
):
    """Genera una figura resumen de 7 paneles con las etapas del primer frame."""
    alto = frame_bgr.shape[0]
    frame_roi = frame_bgr.copy()
    cv2.polylines(frame_roi, [vertices], isClosed=True, color=VERDE_BGR, thickness=3)

    img_hough = cv2.cvtColor(binaria_roi, cv2.COLOR_GRAY2RGB)
    if izq is not None:
        trazar_linea_polar(img_hough, izq[0], izq[1], alto - 1, y_sup, AMARILLO_RGB, 4)
    if der is not None:
        trazar_linea_polar(img_hough, der[0], der[1], alto - 1, y_sup, AMARILLO_RGB, 4)

    acumulador, diag = calcular_acumulador_hough(binaria_roi)

    fig = plt.figure(figsize=(17, 8.2))
    fig.suptitle(f"Etapas del procesamiento — {nombre_video} (Frame 0)", fontsize=14, fontweight="bold")
    gs = fig.add_gridspec(2, 12)

    ax1 = fig.add_subplot(gs[0, 0:3])
    ax1.imshow(cv2.cvtColor(frame_roi, cv2.COLOR_BGR2RGB))
    ax1.set_title("1. Frame original + ROI trapezoidal")
    ax1.axis("off")

    ax2 = fig.add_subplot(gs[0, 3:6])
    ax2.imshow(cv2.bitwise_and(gris, gris, mask=mascara_roi), cmap="gray")
    ax2.set_title("2. Escala de grises en ROI")
    ax2.axis("off")

    ax3 = fig.add_subplot(gs[0, 6:9])
    ax3.hist(gris[mascara_roi > 0].ravel(), bins=256, range=(0, 256), color="#3B6998")
    ax3.axvline(umbral_otsu, color="red", linestyle="--", linewidth=2, label=f"Otsu = {umbral_otsu:.0f}")
    ax3.set_title(f"3. Histograma ROI (Otsu = {umbral_otsu:.0f})")
    ax3.set_xlim(0, 255)
    ax3.legend(loc="upper right")

    ax4 = fig.add_subplot(gs[0, 9:12])
    ax4.imshow(binaria_roi, cmap="gray")
    ax4.set_title("4. Umbralización binaria (Otsu)")
    ax4.axis("off")

    ax5 = fig.add_subplot(gs[1, 0:4])
    ax5.imshow(
        np.sqrt(acumulador),
        cmap="gray",
        aspect="auto",
        extent=[0, 180, diag, -diag],
    )
    if izq is not None:
        ax5.scatter([np.rad2deg(izq[1])], [izq[0]], s=140, facecolors="none", edgecolors="red", linewidths=2)
    if der is not None:
        ax5.scatter([np.rad2deg(der[1])], [der[0]], s=140, facecolors="none", edgecolors="red", linewidths=2)
    ax5.set_title(r"5. Transformada de Hough $A(\rho, \theta)$")
    ax5.set_xlabel(r"$\theta$ (grados)")
    ax5.set_ylabel(r"$\rho$ (px)")

    ax6 = fig.add_subplot(gs[1, 4:8])
    ax6.imshow(img_hough)
    ax6.set_title("6. Rectas de Hough por mitades")
    ax6.axis("off")

    ax7 = fig.add_subplot(gs[1, 8:12])
    ax7.imshow(cv2.cvtColor(resultado_bgr, cv2.COLOR_BGR2RGB))
    ax7.set_title("7. Carril resaltado en azul")
    ax7.axis("off")

    plt.tight_layout()
    fig.savefig(ruta_png, dpi=150, bbox_inches="tight")
    plt.close(fig)


def procesar_video(ruta_video: Path, dir_resultados: Path, mostrar: bool = False) -> dict:
    """Procesa un video completo, guarda el video con el carril en azul y su figura."""
    cap = cv2.VideoCapture(str(ruta_video))
    if not cap.isOpened():
        raise RuntimeError(f"No se pudo abrir el video: {ruta_video}")

    ancho = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    alto = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

    nombre_base = ruta_video.stem
    ruta_salida = dir_resultados / f"{nombre_base}_carril.mp4"
    ruta_figura = dir_resultados / f"{nombre_base}_etapas.png"

    # Crea el archivo de video que vamos a escribir
    writer = cv2.VideoWriter(
        str(ruta_salida), cv2.VideoWriter_fourcc(*"mp4v"), fps, (ancho, alto)
    )

    mascara_roi, vertices, y_sup = crear_mascara_roi(alto, ancho)
    umbral_votos = int(0.10 * (alto - y_sup))

    ultima_izq = None
    ultima_der = None
    umbrales_otsu = []
    sin_izq = 0
    sin_der = 0
    n_frame = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        binaria_roi, umbral_otsu = segmentar_marcas_otsu(gris, mascara_roi)
        umbrales_otsu.append(umbral_otsu)

        izq = buscar_linea_hough(binaria_roi, "izquierda", umbral_votos)
        der = buscar_linea_hough(binaria_roi, "derecha", umbral_votos)

        if izq is not None:
            ultima_izq = izq
        else:
            sin_izq += 1

        if der is not None:
            ultima_der = der
        else:
            sin_der += 1

        resultado = frame.copy()
        if ultima_izq is not None:
            trazar_linea_polar(resultado, ultima_izq[0], ultima_izq[1], alto - 1, y_sup, AZUL_BGR, 8)
        if ultima_der is not None:
            trazar_linea_polar(resultado, ultima_der[0], ultima_der[1], alto - 1, y_sup, AZUL_BGR, 8)

        if n_frame == 0:
            guardar_figura_etapas(
                ruta_figura,
                ruta_video.name,
                frame,
                gris,
                mascara_roi,
                vertices,
                umbral_otsu,
                binaria_roi,
                ultima_izq,
                ultima_der,
                resultado,
                y_sup,
            )

        # Guardar el frame procesado en el video de salida
        writer.write(resultado)
        if mostrar:
            vista = cv2.resize(resultado, (ancho // 2, alto // 2))
            cv2.imshow(f"Carril - {ruta_video.name}", vista)
            if cv2.waitKey(25) & 0xFF == ord("q"):
                break

        n_frame += 1

    # Liberar recursos
    cap.release()
    writer.release()
    if mostrar:
        cv2.destroyAllWindows()

    resumen = {
        "video": ruta_video.name,
        "resolucion": f"{ancho}x{alto}",
        "fps": fps,
        "frames": n_frame,
        "otsu_min": min(umbrales_otsu) if umbrales_otsu else 0,
        "otsu_max": max(umbrales_otsu) if umbrales_otsu else 0,
        "sin_izq": sin_izq,
        "sin_der": sin_der,
        "salida_video": str(ruta_salida),
        "salida_figura": str(ruta_figura),
    }
    return resumen


def main():
    parser = argparse.ArgumentParser(description="TP3 PDI - Detección de carril simplificada")
    parser.add_argument(
        "--videos",
        nargs="+",
        default=["ruta_1.mp4", "ruta_2.mp4"],
        help="Lista de videos a procesar dentro de la carpeta del TP.",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Muestra el video procesado en pantalla en tiempo real.",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent
    dir_resultados = base_dir / "resultados"
    dir_resultados.mkdir(exist_ok=True)

    for nombre in args.videos:
        ruta_video = base_dir / nombre
        resumen = procesar_video(ruta_video, dir_resultados, mostrar=args.show)
        det_izq = resumen["frames"] - resumen["sin_izq"]
        det_der = resumen["frames"] - resumen["sin_der"]
        print(
            f"[{resumen['video']}] {resumen['resolucion']} @ {resumen['fps']:.2f} fps | "
            f"Frames: {resumen['frames']} | Otsu: [{resumen['otsu_min']:.0f}, {resumen['otsu_max']:.0f}] | "
            f"Detección directa Izq: {det_izq}/{resumen['frames']} ({100*det_izq/resumen['frames']:.1f}%), "
            f"Der: {det_der}/{resumen['frames']} ({100*det_der/resumen['frames']:.1f}%) | "
            f"Sin detección (Izq/Der): {resumen['sin_izq']}/{resumen['sin_der']}"
        )


if __name__ == "__main__":
    main()
