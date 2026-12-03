"""Etapa 1 — Transformação de cada sinal vital em um Número Fuzzy de Imagem (PFN).

Reproduz exatamente o cálculo da antiga página "1_Registro_dos_Sinais_Vitais.py",
mas sem depender da biblioteca scikit-fuzzy: as duas funções usadas dela
(gaussmf e interp_membership) são fórmulas curtas, escritas abaixo para que
possam ser conferidas. O teste tests/test_equivalencia_skfuzzy.py compara
o resultado com o scikit-fuzzy quando ele está instalado.

Um PFN é o trio (μ, ν, η):
    μ  positivo — grau em que o sinal está dentro do normal;
    ν  negativo — grau em que o sinal indica estado crítico;
    η  neutro   — grau de incerteza (sinal alterado, mas não extremo).
"""

from __future__ import annotations

import numpy as np


def gaussmf(x: np.ndarray, media: float, desvio: float) -> np.ndarray:
    """Função de pertinência gaussiana: exp(-(x - média)² / (2·desvio²))."""
    return np.exp(-((x - media) ** 2.0) / (2 * desvio ** 2.0))


def interp_membership(universo: np.ndarray, pertinencia: np.ndarray, valor: float) -> float:
    """Grau de pertinência de `valor`, interpolado linearmente no universo discreto.

    Igual ao scikit-fuzzy (zero_outside_x=True): fora do universo o grau é 0.
    Por isso `pertinencias` limita o valor ao universo antes de chamar esta
    função (ver CORREÇÃO 2026-12 abaixo).
    """
    return float(np.interp(valor, universo, pertinencia, left=0.0, right=0.0))


# Universo de discurso e termos linguísticos (média, desvio) de cada sinal.
# Valores copiados sem alteração do código original.
UNIVERSOS: dict[str, np.ndarray] = {
    "snc": np.arange(1, 5.1, 0.1),
    "fr": np.arange(0, 51, 1),
    "sato2": np.arange(0, 101, 1),
    "fc": np.arange(0, 301, 1),
    "pas": np.arange(0, 251, 1),
    "pad": np.arange(0, 131, 1),
    "tc": np.arange(32, 44, 1),
}

TERMOS: dict[str, dict[str, tuple[float, float]]] = {
    "snc": {
        "Inconsciente": (1, 0.1),
        "Responde a Dor": (2, 0.1),
        "Responde a Voz": (3, 0.1),
        "Alerta": (4, 0.1),
        "Hiperalerta": (5, 0.1),
    },
    "fr": {
        "Muito Baixa": (4, 4), "Baixa": (10, 2), "Normal": (16, 4),
        "Alta": (24, 4), "Muito Alta": (30, 4),
    },
    "sato2": {
        "Muito Baixa": (60, 10), "Baixa": (80, 10), "Normal": (93, 3),
        "Alta": (96, 1), "Muito Alta": (99, 1),
    },
    "fc": {
        "Muito Baixa": (20, 20), "Baixa": (40, 20), "Normal": (80, 20),
        "Alta": (120, 20), "Muito Alta": (180, 40),
    },
    "pas": {
        "Muito Baixa": (60, 10), "Baixa": (80, 10), "Normal": (105, 15),
        "Alta": (140, 20), "Muito Alta": (200, 40),
    },
    "pad": {
        "Muito Baixa": (30, 10), "Baixa": (50, 10), "Normal": (70, 10),
        "Alta": (90, 10), "Muito Alta": (120, 20),
    },
    "tc": {
        "Muito Baixa": (33, 1), "Baixa": (35, 1), "Normal": (37, 1),
        "Alta": (39, 1), "Muito Alta": (41, 1),
    },
}

# Como cada termo linguístico contribui para o PFN.
TERMOS_POSITIVOS = ("Normal", "Alerta")
TERMOS_NEGATIVOS = ("Muito Baixa", "Muito Alta", "Responde a Dor", "Inconsciente")
TERMOS_NEUTROS = ("Baixa", "Alta", "Hiperalerta", "Responde a Voz")

LIMIAR_CRITICO = 0.1   # pertinência acima disto em termo crítico...
REFORCO_NEGATIVO = 0.1  # ...soma este valor ao grau negativo (máx. 1)


def pertinencias(chave: str, valor: float) -> dict[str, float]:
    """Grau de pertinência do valor em cada termo linguístico do sinal.

    CORREÇÃO 2026-12 em relação ao app original: valores fora do universo
    do modelo são tratados como o limite mais próximo. No original, por
    exemplo, PAS > 250 mmHg ou PAD > 130 mmHg recebiam grau 0 em todos os
    termos, viravam PFN [0, 0, 0] e não somavam risco algum. Agora uma
    PAS de 280 mmHg é avaliada como 250 mmHg ("muito alta").
    Valores dentro do universo têm resultado idêntico ao original.
    """
    universo = UNIVERSOS[chave]
    valor = min(max(valor, universo[0]), universo[-1])
    return {
        termo: interp_membership(universo, gaussmf(universo, media, desvio), valor)
        for termo, (media, desvio) in TERMOS[chave].items()
    }


def calcular_pfn(chave: str, valor: float) -> np.ndarray:
    """Converte o valor de um sinal vital no vetor PFN [μ, ν, η], somando 1."""
    p = pertinencias(chave, valor)

    positivo = max(p.get(t, 0.0) for t in TERMOS_POSITIVOS)
    negativo = max(p.get(t, 0.0) for t in TERMOS_NEGATIVOS)
    neutro = max(p.get(t, 0.0) for t in TERMOS_NEUTROS)

    # Estados críticos recebem reforço na rejeição (prioriza o risco).
    if any(p.get(t, 0.0) > LIMIAR_CRITICO for t in TERMOS_NEGATIVOS):
        negativo = min(1.0, negativo + REFORCO_NEGATIVO)

    soma = positivo + negativo + neutro
    if soma > 0:
        positivo /= soma
        negativo /= soma
        neutro /= soma

    return np.array([round(positivo, 4), round(negativo, 4), round(neutro, 4)])


def fora_do_universo(chave: str, valor: float) -> bool:
    """True se o valor está fora da faixa do modelo (e foi tratado como o limite)."""
    universo = UNIVERSOS[chave]
    return not universo[0] <= valor <= universo[-1]


ORDEM_SINAIS =("snc", "fr", "sato2", "fc", "pas", "pad", "tc")


def matriz_pfn(valores: dict[str, float]) -> np.ndarray:
    """Matriz 7×3 do paciente: uma linha [μ, ν, η] por sinal, na ordem ORDEM_SINAIS."""
    return np.vstack([calcular_pfn(chave, valores[chave]) for chave in ORDEM_SINAIS])
