"""Gera a amostra SIMULADA de 300 pacientes: 60 em cada nível de consciência (AVPU-H).

Uso:
    python3 -m opmer.dados.gerar_simulada

- Nenhum paciente é real: os valores são sorteados, com semente fixa (2026),
  dentro das faixas abaixo. Rodar de novo gera exatamente a mesma amostra.
- Cada sinal é sorteado com distribuição uniforme dentro da faixa do nível,
  para que as faixas sejam fáceis de conferir. A PAD fica sempre pelo menos
  20 mmHg abaixo da PAS.
- As faixas foram propostas para uso didático: valores compatíveis com cada
  nível de consciência (por exemplo, o paciente inconsciente pode estar em
  choque ou em crise hipertensiva; o agitado tende a taquicardia e pressão alta).
  Ajuste FAIXAS e rode de novo para gerar outra amostra.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

POR_NIVEL, SEMENTE = 60, 2026
SAIDA = Path(__file__).resolve().parent / "amostra_simulada_300.csv"

# nível AVPU-H → sinal → (mínimo, máximo)
FAIXAS: dict[int, dict[str, tuple[float, float]]] = {
    1: {"fr": (6, 30), "sato2": (80, 94), "fc": (40, 140), "pas": (70, 200), "pad": (40, 110), "tc": (34.5, 39.5)},  # inconsciente
    2: {"fr": (10, 30), "sato2": (85, 96), "fc": (50, 130), "pas": (80, 190), "pad": (45, 105), "tc": (35.0, 39.5)},  # responde à dor
    3: {"fr": (12, 26), "sato2": (88, 97), "fc": (55, 120), "pas": (90, 180), "pad": (50, 100), "tc": (35.5, 39.0)},  # responde à voz
    4: {"fr": (12, 22), "sato2": (93, 99), "fc": (60, 105), "pas": (100, 150), "pad": (60, 95), "tc": (36.0, 37.8)},  # alerta
    5: {"fr": (18, 30), "sato2": (92, 99), "fc": (90, 140), "pas": (130, 190), "pad": (80, 110), "tc": (36.5, 38.5)},  # hiperalerta
}
COLUNAS = ["snc", "fr", "sato2", "fc", "pas", "pad", "tc"]


def gerar(semente: int = SEMENTE) -> list[dict[str, float]]:
    rnd = random.Random(semente)
    linhas = []
    for nivel, faixa in FAIXAS.items():
        for _ in range(POR_NIVEL):
            p: dict[str, float] = {"snc": nivel}
            for chave in ("fr", "sato2", "fc", "pas"):
                p[chave] = rnd.randint(int(faixa[chave][0]), int(faixa[chave][1]))
            lo, hi = faixa["pad"]
            p["pad"] = rnd.randint(int(lo), int(min(hi, p["pas"] - 20)))
            lo, hi = faixa["tc"]
            p["tc"] = round(rnd.uniform(lo, hi), 1)
            linhas.append(p)
    rnd.shuffle(linhas)  # a ordem do arquivo não revela o nível
    return linhas


def main() -> None:
    linhas = gerar()
    with open(SAIDA, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS)
        w.writeheader()
        w.writerows(linhas)
    print(f"{len(linhas)} pacientes simulados → {SAIDA}")


if __name__ == "__main__":
    main()
