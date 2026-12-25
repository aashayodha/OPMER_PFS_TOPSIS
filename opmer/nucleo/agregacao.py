"""Etapa 2 — Ponderação e agregação dos PFN de cada paciente.

Reproduz a antiga página "2_Sinais_Vitais_Agregados.py": cada linha da matriz
7×3 é multiplicada pelo peso do sinal e as linhas são somadas, resultando
em um único trio (μ, ν, η) por paciente.

Pesos definidos pelo método MPSI-MARA (Gligorić et al., 2022) e validados
por médicos emergencistas. A soma é exatamente 1.

Correção de 2026-12 (versão 2.3.2): o peso da temperatura estava 0,0087 no
aplicativo original. O valor publicado é 0,0067 (doi 10.59254/sbpo-2025-212614).
"""

from __future__ import annotations

import numpy as np

# Ordem: SNC, FR, SatO2, FC, PAS, PAD, TC (a mesma de pfn.ORDEM_SINAIS).
PESOS: dict[str, float] = {
    "snc": 0.3384,
    "fr": 0.2413,
    "sato2": 0.0123,
    "fc": 0.2057,
    "pas": 0.0902,
    "pad": 0.1054,
    "tc": 0.0067,
}

VETOR_PESOS = np.array(list(PESOS.values()))

REFERENCIA_PESOS = (
    "Gligorić, M., Gligorić, Z., Lutovac, S., Negovanović, M., & Langović, Z. "
    "(2022). Novel hybrid MPSI–MARA decision-making model for support system "
    "selection in an underground mine. Systems, 10(6), 248."
)
DOI_PESOS = "https://doi.org/10.3390/systems10060248"


def agregar(matriz_pfn: np.ndarray, pesos: np.ndarray = VETOR_PESOS) -> np.ndarray:
    """Vetor agregado [μ, ν, η] = Σ (peso_i × PFN_i), arredondado a 4 casas."""
    ponderada = np.round(matriz_pfn * pesos[:, np.newaxis], 4)
    return np.round(ponderada.sum(axis=0), 4)
