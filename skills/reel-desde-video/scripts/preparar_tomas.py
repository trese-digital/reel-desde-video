"""Une las tomas de tomas.json (o solo algunas) a resolución nativa 9:16 en un solo mp4, listo para
escalar con IA. Cada toma se recorta a 9:16 si hace falta (horizontales: alrededor de `cx`), se lleva
al fps exacto y a un número EXACTO de cuadros, para poder partir el resultado escalado por índice.

Solo hace falta si vas a escalar con IA o a empalmar un parche: el camino sin IA lo hace solo
`procesar_tomas.py` (le pasas la carpeta de videos o no le pasas entrada).

Uso: python preparar_tomas.py <tomas.json> <salida.mp4> [--solo 3,7] [--alto 1024]
  --solo  índices de toma (base 0). Se unen en el orden de la lista de tomas (ascendente).
  --alto  alto nativo de la salida (1024 -> 576x1024).
"""
import argparse

from _comun import Plan, exigir_herramientas, unir_tomas


def main():
    ap = argparse.ArgumentParser(description="Une las tomas elegidas a resolución nativa 9:16.")
    ap.add_argument("tomas")
    ap.add_argument("salida")
    ap.add_argument("--solo", help="índices de toma separados por coma (base 0)")
    ap.add_argument("--alto", type=int, default=1024)
    a = ap.parse_args()
    exigir_herramientas("ffmpeg", "ffprobe")

    plan = Plan(a.tomas)
    idx = plan.indices(a.solo)
    nw, nh, esperado = unir_tomas(plan, idx, a.alto, a.salida)
    seg = sum(plan.nf[i] for i in idx) / plan.fps
    print(f"{a.salida}  {nw}x{nh}  tomas {idx}  cuadros: {esperado} ({seg:.2f} s)")
    print(f"Duración del reel completo: {plan.dur_total:.2f} s (tomas {plan.dur_tomas:.2f} s + "
          f"{plan.dur_total - plan.dur_tomas:.2f} s que las capas se extienden después de la última toma)")


if __name__ == "__main__":
    main()
