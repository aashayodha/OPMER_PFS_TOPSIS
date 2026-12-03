"""Tradução dos valores agregados (μ, ν, η) em categorias de linguagem simples.

Faixas copiadas das antigas páginas 5 e 6 (intervalos de 0,2).
"""

from __future__ import annotations

_FAIXAS = (0.2, 0.4, 0.6, 0.8)

CATEGORIAS_POSITIVO = ("muito crítico", "crítico", "instável",
                       "próximo dos limites normais", "normal")
CATEGORIAS_NEGATIVO = ("risco muito baixo", "risco baixo", "risco moderado",
                       "risco alto", "risco muito alto")
CATEGORIAS_NEUTRO = ("muito pouca incerteza", "pouca incerteza",
                     "incerteza moderada", "considerável incerteza",
                     "muita incerteza")

FORA_DA_ESCALA = "fora da escala válida"


def _faixa(valor: float, nomes: tuple[str, ...]) -> str:
    if not 0.0 <= valor <= 1.0:
        return FORA_DA_ESCALA
    for limite, nome in zip(_FAIXAS, nomes):
        if valor < limite:
            return nome
    return nomes[-1]


def estado_geral(mu: float) -> str:
    """Criticidade a partir do valor positivo (μ)."""
    return _faixa(mu, CATEGORIAS_POSITIVO)


def risco(nu: float) -> str:
    """Tendência de deterioração a partir do valor negativo (ν)."""
    return _faixa(nu, CATEGORIAS_NEGATIVO)


def incerteza(eta: float) -> str:
    """Grau de incerteza a partir do valor neutro (η)."""
    return _faixa(eta, CATEGORIAS_NEUTRO)
