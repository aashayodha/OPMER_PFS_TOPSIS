"""Etapa 3 — Ordenação dos pacientes pelo método TOPSIS.

Reproduz a antiga página "3_Prioridades_de_Atendimento.py":

    SIP (Solução Ideal Positiva) = (maior μ, menor ν, menor η) do grupo
    SIN (Solução Ideal Negativa) = (menor μ, maior ν, maior η) do grupo
    D+  = distância euclidiana do paciente até a SIP
    D-  = distância euclidiana do paciente até a SIN
    Csi = D- / (D+ + D-)       (coeficiente de proximidade relativa, ξ)

Csi menor = paciente mais próximo da pior situação = maior prioridade.
O ranking é "denso": empates recebem a mesma posição.

Diferença em relação ao original: quando D+ + D- = 0 (um único paciente ou
pacientes idênticos) o Csi é indefinido. O original exibia "NaN"; aqui o
valor fica como None e a interface explica o motivo.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Referencias:
    sip: tuple[float, float, float]
    sin: tuple[float, float, float]


@dataclass(frozen=True)
class ResultadoTopsis:
    d_mais: float
    d_menos: float
    csi: float | None
    ranking: int | None


def solucoes_ideais(agregados: list[tuple[float, float, float]]) -> Referencias:
    mu = [a[0] for a in agregados]
    nu = [a[1] for a in agregados]
    eta = [a[2] for a in agregados]
    return Referencias(
        sip=(max(mu), min(nu), min(eta)),
        sin=(min(mu), max(nu), max(eta)),
    )


def _distancia(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def ranking_denso(valores: list[float | None]) -> list[int | None]:
    """Posição de cada valor em ordem crescente; empates dividem a posição."""
    distintos = sorted({v for v in valores if v is not None})
    posicao = {v: i + 1 for i, v in enumerate(distintos)}
    return [posicao[v] if v is not None else None for v in valores]


def aplicar_topsis(agregados: list[tuple[float, float, float]]) -> tuple[Referencias, list[ResultadoTopsis]]:
    if not agregados:
        raise ValueError("É preciso ao menos um paciente.")
    refs = solucoes_ideais(agregados)
    d_mais = [_distancia(a, refs.sip) for a in agregados]
    d_menos = [_distancia(a, refs.sin) for a in agregados]
    csi = [
        (dm / (dp + dm)) if (dp + dm) > 0 else None
        for dp, dm in zip(d_mais, d_menos)
    ]
    posicoes = ranking_denso(csi)
    return refs, [
        ResultadoTopsis(dp, dm, c, r)
        for dp, dm, c, r in zip(d_mais, d_menos, csi, posicoes)
    ]
