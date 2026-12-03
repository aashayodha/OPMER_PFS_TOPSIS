"""Exemplo do mapa de dispersão: 300 pacientes com dados clínicos simulados,
meramente ilustrativos (60 em cada nível de consciência), gerados por
opmer/dados/gerar_simulada.py. Códigos S1 a S300. Nenhum paciente é real.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from statistics import median

from opmer.nucleo.avaliacao import Avaliacao, avaliar
from opmer.nucleo.paciente import Paciente, validar

ARQUIVO_SIMULADA = Path(__file__).resolve().parents[1] / "dados" / "amostra_simulada_300.csv"


def _avaliar_csv(arquivo: Path, prefixo: str) -> Avaliacao:
    with open(arquivo, encoding="utf-8") as f:
        pacientes = [Paciente(f"{prefixo}{i}", **validar(linha)) for i, linha in enumerate(csv.DictReader(f), 1)]
    return avaliar(pacientes)


@lru_cache(maxsize=1)
def avaliacao_simulada() -> Avaliacao:
    return _avaliar_csv(ARQUIVO_SIMULADA, "S")


@dataclass
class ResumoNivel:
    nivel: int
    total: int
    com_alarme: int
    csi_mediano: float
    posicao_csi_mediana: float   # só pelo Csi
    posicao_mediana: float       # na fila final, com os sinais de alarme
    melhor: int                  # melhor (menor) posição na fila final
    pior: int                    # pior (maior) posição na fila final


def resumo_por_nivel(av: Avaliacao) -> list[ResumoNivel]:
    """Uma linha por nível de consciência: onde os pacientes desse nível ficam na fila."""
    linhas = []
    for nivel in sorted({r.paciente.snc for r in av.resultados}):
        rs = [r for r in av.resultados if r.paciente.snc == nivel and r.csi is not None]
        if not rs:
            continue
        linhas.append(ResumoNivel(
            nivel, len(rs), sum(1 for r in rs if r.alertas), median(r.csi for r in rs),
            median(r.posicao_csi for r in rs), median(r.posicao for r in rs),
            min(r.posicao for r in rs), max(r.posicao for r in rs)))
    return linhas


def meios(av: Avaliacao) -> tuple[float, float]:
    """Linhas dos quadrantes: ponto médio entre o menor e o maior D+ e D-."""
    pontos = [r for r in av.resultados if r.csi is not None]
    xs = [r.d_mais for r in pontos]
    ys = [r.d_menos for r in pontos]
    return (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2


@dataclass
class Quadrantes:
    total: int
    urgente: int        # D+ alto e D- baixo: perto da pior situação (embaixo, à direita)
    estavel: int        # D+ baixo e D- alto: perto da melhor situação (em cima, à esquerda)
    intermediario: int  # demais
    primeiros: list     # 5 primeiros da fila


def quadrantes(av: Avaliacao) -> Quadrantes:
    xm, ym = meios(av)
    pontos = [r for r in av.resultados if r.csi is not None]
    urg = sum(1 for r in pontos if r.d_mais >= xm and r.d_menos < ym)
    est = sum(1 for r in pontos if r.d_mais < xm and r.d_menos >= ym)
    return Quadrantes(len(pontos), urg, est, len(pontos) - urg - est, pontos[:5])
