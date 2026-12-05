"""Análises do artigo (Additional file 2): amostra simulada de 300 pacientes.

Reproduz os números da seção Results do manuscrito:

1. posição mediana de cada nível AVPU-H, só pelo Csi (ξ) e na fila final;
2. correlação de Spearman entre o Csi e o NEWS2 de cada paciente;
3. posição mediana dos pacientes com NEWS2 >= 7;
4. sensibilidade aos pesos: 1000 sorteios com cada peso multiplicado por um
   fator uniforme entre 0,8 e 1,2 (renormalizados), comparados ao ranking
   original pelo tau de Kendall e pela sobreposição dos 30 mais urgentes;
5. exemplo de quatro pacientes em que um sinal crítico isolado (SatO2 84 %)
   é diluído pela agregação.

Uso (na raiz do repositório, com requirements-dev.txt instalado):

    python -m analises.analise_artigo

Suposições do NEWS2: ar ambiente (escala 1 da SpO2, sem pontos por oxigênio
suplementar) e níveis AVPU-H 1 a 3 contando 3 pontos, como "não alerta".
"""

from __future__ import annotations

import numpy as np
from scipy.stats import kendalltau, spearmanr

from opmer.nucleo.agregacao import VETOR_PESOS, agregar
from opmer.nucleo.avaliacao import avaliar
from opmer.nucleo.paciente import Paciente
from opmer.nucleo.pfn import ORDEM_SINAIS, matriz_pfn
from opmer.nucleo.topsis import aplicar_topsis
from opmer.web.amostra import avaliacao_simulada, resumo_por_nivel

SEMENTE, SORTEIOS, VARIACAO, TOPO = 2026, 1000, 0.2, 30


def news2(p: Paciente) -> int:
    """Pontuação NEWS2 (Royal College of Physicians, 2017), em ar ambiente."""
    s = 0
    s += 3 if p.fr <= 8 else 1 if p.fr <= 11 else 0 if p.fr <= 20 else 2 if p.fr <= 24 else 3
    s += 3 if p.sato2 <= 91 else 2 if p.sato2 <= 93 else 1 if p.sato2 <= 95 else 0
    s += 3 if p.pas <= 90 else 2 if p.pas <= 100 else 1 if p.pas <= 110 else 0 if p.pas <= 219 else 3
    s += 3 if p.fc <= 40 else 1 if p.fc <= 50 else 0 if p.fc <= 90 else 1 if p.fc <= 110 else 2 if p.fc <= 130 else 3
    s += 3 if p.tc <= 35 else 1 if p.tc <= 36 else 0 if p.tc <= 38 else 1 if p.tc <= 39 else 2
    s += 3 if p.snc in (1, 2, 3) else 0
    return s


def sensibilidade_pesos(resultados, sorteios: int = SORTEIOS, semente: int = SEMENTE) -> dict:
    """Recalcula o Csi com pesos perturbados e compara com o ranking original."""
    matrizes = [matriz_pfn({k: getattr(r.paciente, k) for k in ORDEM_SINAIS}) for r in resultados]
    base = np.array([r.csi for r in resultados])
    topo_base = set(np.argsort(base)[:TOPO])
    rng = np.random.default_rng(semente)
    taus, sobreposicao = [], []
    for _ in range(sorteios):
        w = VETOR_PESOS * rng.uniform(1 - VARIACAO, 1 + VARIACAO, len(VETOR_PESOS))
        w = w / w.sum()
        _, res = aplicar_topsis([tuple(agregar(m, w)) for m in matrizes])
        csi = np.array([x.csi for x in res])
        taus.append(kendalltau(base, csi)[0])
        sobreposicao.append(len(topo_base & set(np.argsort(csi)[:TOPO])))
    return {
        "tau_mediano": float(np.median(taus)),
        "tau_ic95": (float(np.percentile(taus, 2.5)), float(np.percentile(taus, 97.5))),
        "topo_mediano": float(np.median(sobreposicao)),
        "topo_p2_5": float(np.percentile(sobreposicao, 2.5)),
    }


EXEMPLO = [
    Paciente("A", 4, 16, 84, 80, 120, 75, 36.8),   # SatO2 84 %, demais normais
    Paciente("B", 5, 24, 95, 118, 165, 95, 37.5),  # agitado, vários sinais alterados
    Paciente("C", 4, 16, 98, 76, 118, 74, 36.7),   # normal
    Paciente("D", 3, 20, 94, 96, 140, 85, 37.2),   # responde à voz
]


def main() -> None:
    av = avaliacao_simulada()
    rs = av.resultados

    print("1. Posição mediana por nível AVPU-H (só Csi -> fila final)")
    for n in resumo_por_nivel(av):
        print(f"   nível {n.nivel}: {n.posicao_csi_mediana:6.1f} -> {n.posicao_mediana:6.1f}  "
              f"alarme {n.com_alarme}/{n.total}  Csi mediano {n.csi_mediano:.3f}  faixa {n.melhor}-{n.pior}")
    print(f"   pacientes com alarme: {sum(1 for r in rs if r.alertas)} de {len(rs)}")

    escores = np.array([news2(r.paciente) for r in rs])
    csi = np.array([r.csi for r in rs])
    rho, p = spearmanr(csi, escores)
    print(f"2. Spearman Csi x NEWS2: rho = {rho:.2f} (p = {p:.1e})")

    graves = escores >= 7
    pos_csi = np.array([r.posicao_csi for r in rs])
    pos_final = np.array([r.posicao for r in rs])
    print(f"3. NEWS2 >= 7: {graves.sum()} pacientes; posição mediana "
          f"{np.median(pos_csi[graves]):.1f} só pelo Csi, {np.median(pos_final[graves]):.1f} na fila final")

    s = sensibilidade_pesos(rs)
    print(f"4. Pesos ±{VARIACAO:.0%}, {SORTEIOS} sorteios: tau mediano {s['tau_mediano']:.2f} "
          f"(IC 95 % {s['tau_ic95'][0]:.2f} a {s['tau_ic95'][1]:.2f}); "
          f"dos {TOPO} mais urgentes ficam {s['topo_mediano']:.0f} (mediana), "
          f"pelo menos {s['topo_p2_5']:.0f} em 97,5 % dos sorteios")

    print("5. Exemplo de quatro pacientes")
    for r in avaliar(EXEMPLO).resultados:
        print(f"   {r.paciente.id}: Csi {r.csi:.3f}  posição só Csi {r.posicao_csi}  "
              f"fila final {r.posicao}  alarme: {'; '.join(a.texto() for a in r.alertas) or 'nenhum'}")


if __name__ == "__main__":
    main()
