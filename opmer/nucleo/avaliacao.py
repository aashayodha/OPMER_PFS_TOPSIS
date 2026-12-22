"""Fluxo completo: pacientes → PFN → agregação ponderada → TOPSIS → alertas → fila.

É a função `avaliar` que a interface chama. Por ser recalculada a partir da
lista de pacientes sempre que necessário, não existe mais o risco (do app
Streamlit) de uma tela mostrar resultados antigos ou IDs trocados.

Ordem da fila: primeiro os pacientes com alerta absoluto (ver alertas.py),
depois os demais; dentro de cada grupo, a ordem do Csi. A posição só pelo
Csi (o resultado puro do PFS-TOPSIS) fica guardada em `posicao_csi`.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import classificacao
from .alertas import Alerta, alertas
from .agregacao import agregar
from .paciente import Paciente
from .pfn import matriz_pfn
from .topsis import Referencias, aplicar_topsis


@dataclass(frozen=True)
class ResultadoPaciente:
    paciente: Paciente
    matriz: np.ndarray        # 7×3, uma linha [μ, ν, η] por sinal
    mu: float                 # valores agregados
    nu: float
    eta: float
    d_mais: float
    d_menos: float
    csi: float | None
    posicao: int | None       # posição final na fila (1 = atender primeiro), com os alertas
    posicao_csi: int | None   # posição só pelo Csi (PFS-TOPSIS puro)
    alertas: tuple[Alerta, ...]
    estado_geral: str
    risco: str
    incerteza: str
    rotulo_trocado: bool      # o alarme substituiu um rótulo tranquilizador


@dataclass(frozen=True)
class Avaliacao:
    resultados: list[ResultadoPaciente]   # já ordenados pela fila
    referencias: Referencias | None

    @property
    def comparavel(self) -> bool:
        """TOPSIS só ordena quando há diferença entre os pacientes."""
        return any(r.csi is not None for r in self.resultados)

    def por_id(self, paciente_id: str) -> ResultadoPaciente | None:
        return next((r for r in self.resultados if r.paciente.id == paciente_id), None)


def avaliar(pacientes: list[Paciente]) -> Avaliacao:
    if not pacientes:
        return Avaliacao([], None)

    matrizes = [matriz_pfn(p.valores()) for p in pacientes]
    agregados = [tuple(float(x) for x in agregar(m)) for m in matrizes]
    refs, topsis = aplicar_topsis(agregados)

    lista_alertas = [tuple(alertas(p)) for p in pacientes]
    posicoes = posicao_com_alertas([t.ranking for t in topsis], [bool(al) for al in lista_alertas])

    resultados = [
        ResultadoPaciente(
            paciente=p, matriz=m, mu=a[0], nu=a[1], eta=a[2],
            d_mais=t.d_mais, d_menos=t.d_menos, csi=t.csi,
            posicao=pos, posicao_csi=t.ranking, alertas=al,
            estado_geral=estado, risco=risco,
            incerteza=classificacao.incerteza(a[2]), rotulo_trocado=trocado,
        )
        for p, m, a, t, pos, al in zip(pacientes, matrizes, agregados, topsis, posicoes, lista_alertas)
        for estado, risco, trocado in [classificacao.rotulos(a[0], a[1], bool(al))]
    ]
    # Fila: menor posição primeiro; sem posição (Csi indefinido) ao final;
    # empates mantêm a ordem de chegada.
    resultados.sort(key=lambda r: (r.posicao is None, r.posicao or 0, not r.alertas))
    return Avaliacao(resultados, refs)


def posicao_com_alertas(ranking_csi: list[int | None], com_alerta: list[bool]) -> list[int | None]:
    """Posição final: grupo com alerta antes do grupo sem alerta; dentro de cada
    grupo, a posição do Csi. Empates no Csi (no mesmo grupo) dividem a posição."""
    chaves = [(0 if al else 1, r) if r is not None else None for r, al in zip(ranking_csi, com_alerta)]
    distintas = sorted({c for c in chaves if c is not None})
    posicao = {c: i + 1 for i, c in enumerate(distintas)}
    return [posicao[c] if c is not None else None for c in chaves]
