"""Testes do núcleo de cálculo.

O bloco de equivalência reconstrói o algoritmo das antigas páginas Streamlit
(scikit-fuzzy + pandas), linha a linha, e compara com o novo núcleo.
"""

from __future__ import annotations

import csv
import math
import random
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from opmer.nucleo import classificacao
from opmer.nucleo.agregacao import agregar
from opmer.nucleo.avaliacao import avaliar
from opmer.nucleo.paciente import ErrosValidacao, Paciente, validar
from opmer.nucleo.pfn import calcular_pfn
from opmer.nucleo.topsis import aplicar_topsis, ranking_denso

RAIZ = Path(__file__).resolve().parents[1]
ORDEM = ("snc", "fr", "sato2", "fc", "pas", "pad", "tc")

# ---------------------------------------------------------------------------
# Implementação de referência (cópia do app Streamlit original)
# ---------------------------------------------------------------------------
fuzz = pytest.importorskip("skfuzzy")
ctrl = pytest.importorskip("skfuzzy.control")


def _objetos_originais():
    SNC = ctrl.Antecedent(np.arange(1, 5.1, 0.1), "Neuroatividade")
    SNC["Inconsciente"] = fuzz.gaussmf(SNC.universe, 1, 0.1)
    SNC["Responde a Dor"] = fuzz.gaussmf(SNC.universe, 2, 0.1)
    SNC["Responde a Voz"] = fuzz.gaussmf(SNC.universe, 3, 0.1)
    SNC["Alerta"] = fuzz.gaussmf(SNC.universe, 4, 0.1)
    SNC["Hiperalerta"] = fuzz.gaussmf(SNC.universe, 5, 0.1)

    def cinco(nome, universo, params):
        obj = ctrl.Antecedent(universo, nome)
        for termo, (m, d) in zip(
            ["Muito Baixa", "Baixa", "Normal", "Alta", "Muito Alta"], params
        ):
            obj[termo] = fuzz.gaussmf(obj.universe, m, d)
        return obj

    return {
        "snc": SNC,
        "fr": cinco("FR", np.arange(0, 51, 1), [(4, 4), (10, 2), (16, 4), (24, 4), (30, 4)]),
        "sato2": cinco("Sat", np.arange(0, 101, 1), [(60, 10), (80, 10), (93, 3), (96, 1), (99, 1)]),
        "fc": cinco("FC", np.arange(0, 301, 1), [(20, 20), (40, 20), (80, 20), (120, 20), (180, 40)]),
        "pas": cinco("PAS", np.arange(0, 251, 1), [(60, 10), (80, 10), (105, 15), (140, 20), (200, 40)]),
        "pad": cinco("PAD", np.arange(0, 131, 1), [(30, 10), (50, 10), (70, 10), (90, 10), (120, 20)]),
        "tc": cinco("TC", np.arange(32, 44, 1), [(33, 1), (35, 1), (37, 1), (39, 1), (41, 1)]),
    }


def _pfn_original(valor, variavel_fuzzy):
    pertinencias = {
        termo: fuzz.interp_membership(variavel_fuzzy.universe, variavel_fuzzy[termo].mf, valor)
        for termo in variavel_fuzzy.terms
    }
    positivo = max(pertinencias.get("Normal", 0.0), pertinencias.get("Alerta", 0.0))
    negativo = max(pertinencias.get("Muito Baixa", 0.0), pertinencias.get("Muito Alta", 0.0),
                   pertinencias.get("Responde a Dor", 0.0), pertinencias.get("Inconsciente", 0.0))
    neutro = max(pertinencias.get("Baixa", 0.0), pertinencias.get("Alta", 0.0),
                 pertinencias.get("Hiperalerta", 0.0), pertinencias.get("Responde a Voz", 0.0))
    if (pertinencias.get("Muito Baixa", 0.0) > 0.1 or pertinencias.get("Muito Alta", 0.0) > 0.1
            or pertinencias.get("Responde a Dor", 0.0) > 0.1 or pertinencias.get("Inconsciente", 0.0) > 0.1):
        negativo = min(1.0, negativo + 0.1)
    soma = positivo + negativo + neutro
    if soma > 0:
        positivo /= soma
        negativo /= soma
        neutro /= soma
    return np.array([round(positivo, 4), round(negativo, 4), round(neutro, 4)])


def _limitar(valor, variavel_fuzzy):
    """Correção de 2026-12: valor fora do universo é avaliado no limite."""
    u = variavel_fuzzy.universe
    return min(max(valor, u[0]), u[-1])


def _fluxo_original(registros, corrigido=True):
    objs = _objetos_originais()
    pesos = np.array([0.3384, 0.2413, 0.0123, 0.2057, 0.0902, 0.1054, 0.0067])  # temperatura: 0,0087 no original, corrigido em 2026-12
    linhas = []
    for pid, valores in registros:
        m = np.vstack([
            _pfn_original(_limitar(valores[k], objs[k]) if corrigido else valores[k], objs[k])
            for k in ORDEM
        ])
        v = np.round(np.round(m * pesos[:, np.newaxis], 4).sum(axis=0), 4)
        linhas.append({"Paciente_ID": pid, "Positive": v[0], "Negative": v[1], "Neutral": v[2]})
    df = pd.DataFrame(linhas)
    SIP = (df["Positive"].max(), df["Negative"].min(), df["Neutral"].min())
    SIN = (df["Positive"].min(), df["Negative"].max(), df["Neutral"].max())
    df["D+"] = df.apply(lambda r: np.sqrt((r["Positive"] - SIP[0]) ** 2 + (r["Negative"] - SIP[1]) ** 2 + (r["Neutral"] - SIP[2]) ** 2), axis=1)
    df["D-"] = df.apply(lambda r: np.sqrt((r["Positive"] - SIN[0]) ** 2 + (r["Negative"] - SIN[1]) ** 2 + (r["Neutral"] - SIN[2]) ** 2), axis=1)
    df["Csi"] = df["D-"] / (df["D+"] + df["D-"])
    df["Ranking"] = df["Csi"].rank(ascending=True, method="dense")
    return df.set_index("Paciente_ID")


def _paciente_aleatorio(rng: random.Random, pid: str) -> Paciente:
    return Paciente(
        pid, rng.randint(1, 5), rng.randint(0, 50), rng.randint(0, 100), rng.randint(0, 300),
        rng.randint(0, 300), rng.randint(0, 150), round(rng.uniform(32, 43), 1),
    )


# ---------------------------------------------------------------------------
# Equivalência com o app original
# ---------------------------------------------------------------------------
def test_pfn_igual_ao_original_em_toda_a_faixa():
    """Dentro do universo: idêntico ao original. Fora: idêntico ao original no limite."""
    objs = _objetos_originais()
    faixas = {"snc": range(1, 6), "fr": range(0, 51), "sato2": range(0, 101),
              "fc": range(0, 301), "pas": range(0, 301), "pad": range(0, 151),
              "tc": [x / 10 for x in range(320, 431)]}
    for chave, valores in faixas.items():
        for v in valores:
            np.testing.assert_allclose(calcular_pfn(chave, v), _pfn_original(_limitar(v, objs[chave]), objs[chave]),
                                       atol=1e-12, err_msg=f"{chave}={v}")


def _comparar(pacientes):
    ref = _fluxo_original([(p.id, p.valores()) for p in pacientes])
    av = avaliar(pacientes)
    for r in av.resultados:
        o = ref.loc[r.paciente.id]
        assert (r.mu, r.nu, r.eta) == pytest.approx((o["Positive"], o["Negative"], o["Neutral"]), abs=1e-12)
        assert r.d_mais == pytest.approx(o["D+"], abs=1e-12)
        assert r.d_menos == pytest.approx(o["D-"], abs=1e-12)
        if math.isnan(o["Csi"]):
            assert r.csi is None and r.posicao_csi is None
        else:
            assert r.csi == pytest.approx(o["Csi"], abs=1e-12)
            # O ranking do algoritmo original é a posição só pelo Csi; a posição
            # final da fila também considera os alertas absolutos (alertas.py).
            assert r.posicao_csi == int(o["Ranking"])


def test_fluxo_completo_igual_ao_original_dados_de_exemplo():
    with open(RAIZ / "arquivo_dados.csv", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    pacientes = [
        Paciente(l["Paciente_ID"], int(float(l["Neuroatividade (SNC)"])),
                 float(l["Frequência Respiratória (FR)"]), float(l["Saturação de Oxigênio (SatO2)"]),
                 float(l["Frequência Cardíaca (FC)"]), float(l["Pressão Arterial Sistólica (PAS)"]),
                 float(l["Pressão Arterial Diastólica (PAD)"]), float(l["Temperatura Corporal (TC)"]))
        for l in linhas
    ]
    _comparar(pacientes)


@pytest.mark.parametrize("semente", range(30))
def test_fluxo_completo_igual_ao_original_aleatorio(semente):
    rng = random.Random(semente)
    n = rng.randint(2, 15)
    _comparar([_paciente_aleatorio(rng, f"P{i}") for i in range(1, n + 1)])


@pytest.mark.parametrize("semente", range(10))
def test_dentro_da_faixa_igual_ao_original_sem_correcao(semente):
    rng = random.Random(100 + semente)
    pacientes = []
    for i in range(1, rng.randint(2, 15) + 1):
        p = _paciente_aleatorio(rng, f"P{i}")
        p.pas, p.pad = min(p.pas, 250), min(p.pad, 130)
        pacientes.append(p)
    ref = _fluxo_original([(p.id, p.valores()) for p in pacientes], corrigido=False)
    for r in avaliar(pacientes).resultados:
        assert r.csi == pytest.approx(ref.loc[r.paciente.id]["Csi"], abs=1e-12)


# ---------------------------------------------------------------------------
# Comportamentos novos e casos-limite
# ---------------------------------------------------------------------------
def test_ids_preservados_apos_exclusao():
    rng = random.Random(1)
    pacientes = [_paciente_aleatorio(rng, f"P{i}") for i in (1, 2, 3)]
    del pacientes[0]  # exclui P1
    ids = {r.paciente.id for r in avaliar(pacientes).resultados}
    assert ids == {"P2", "P3"}


def test_um_unico_paciente_nao_e_comparavel():
    av = avaliar([Paciente("P1", 4, 16, 96, 80, 120, 80, 37.0)])
    assert not av.comparavel
    assert av.resultados[0].csi is None


def test_fila_vazia():
    av = avaliar([])
    assert av.resultados == [] and av.referencias is None


def test_ranking_denso_com_empates():
    assert ranking_denso([0.5, 0.2, 0.5, None, 0.9]) == [2, 1, 2, None, 3]


def test_pesos_somam_um():
    from opmer.nucleo.agregacao import VETOR_PESOS
    assert VETOR_PESOS.sum() == pytest.approx(1.0, abs=1e-9)


@pytest.mark.parametrize("valor,esperado", [
    (0.0, "muito crítico"), (0.19999, "muito crítico"), (0.2, "crítico"),
    (0.6, "próximo dos limites normais"), (0.8, "normal"), (1.0, "normal"),
    (1.2, "fora da escala válida"),
])
def test_categorias_estado_geral(valor, esperado):
    assert classificacao.estado_geral(valor) == esperado


def test_validacao_aceita_virgula_decimal():
    v = validar({"snc": "4", "fr": "16", "sato2": "96", "fc": "80", "pas": "120", "pad": "80", "tc": "37,5"})
    assert v["tc"] == 37.5 and v["snc"] == 4


def test_validacao_mensagens_por_campo():
    with pytest.raises(ErrosValidacao) as e:
        validar({"snc": "", "fr": "abc", "sato2": "120", "fc": "80", "pas": "120", "pad": "80", "tc": "37"})
    erros = e.value.erros
    assert set(erros) == {"snc", "fr", "sato2"}
    assert "entre 0 e 100" in erros["sato2"]


def test_agregar_matriz_identidade_de_pesos():
    m = np.tile([1.0, 0.0, 0.0], (7, 1))
    assert agregar(m)[0] == pytest.approx(1.0, abs=1e-9)


def test_topsis_paciente_pior_fica_em_primeiro():
    refs, res = aplicar_topsis([(0.9, 0.05, 0.05), (0.1, 0.8, 0.1)])
    assert res[1].ranking == 1 and res[0].ranking == 2


def test_correcao_fora_do_universo():
    """PAS > 250 e PAD > 130 agora contam como "muito alta" (no original: [0,0,0])."""
    from opmer.nucleo.pfn import fora_do_universo
    assert fora_do_universo("pas", 260) and fora_do_universo("pad", 140)
    assert not fora_do_universo("pas", 250)
    for v in (260, 280, 300):
        assert list(calcular_pfn("pas", v)) == list(calcular_pfn("pas", 250))
        assert calcular_pfn("pas", v)[1] > 0.9
    assert calcular_pfn("pad", 150)[1] > 0.9


def test_hipertensao_grave_sobe_na_fila():
    """PAS 280 deve ficar à frente do paciente normal, com risco (ν) >= ao da PAS 200.

    No original, a PAS 280 virava [0,0,0] e o paciente ia para o fim da fila.
    (P2 e P3 ficam quase empatados no Csi; a ordem exata entre eles depende
    do peso que o TOPSIS dá à incerteza η, questão metodológica à parte.)
    """
    base = dict(snc=4, fr=16, sato2=96, fc=80, pad=80, tc=37.0)
    pacientes = [Paciente("P1", pas=120, **base), Paciente("P2", pas=200, **base),
                 Paciente("P3", pas=280, **base)]
    r = {x.paciente.id: x for x in avaliar(pacientes).resultados}
    assert r["P3"].posicao < r["P1"].posicao
    assert r["P3"].nu >= r["P2"].nu
    assert abs(r["P3"].csi - r["P2"].csi) < 0.01

    antigo = _fluxo_original([(p.id, p.valores()) for p in pacientes], corrigido=False)
    assert antigo.loc["P3", "Ranking"] == antigo["Ranking"].max()  # o erro que foi corrigido


# --- Alertas absolutos ---------------------------------------------------------

def _p(**kw):
    base = dict(id="X", snc=4, fr=16, sato2=97, fc=80, pas=120, pad=80, tc=36.8)
    base.update(kw)
    return Paciente(**base)


def test_alertas_limites_news2():
    from opmer.nucleo.alertas import alertas
    assert alertas(_p()) == []
    assert [a.chave for a in alertas(_p(snc=3))] == ["snc"]
    assert alertas(_p(snc=5)) == []                       # agitado: só pelo Csi
    assert [a.chave for a in alertas(_p(fr=8))] == ["fr"]
    assert alertas(_p(fr=9)) == [] and alertas(_p(fr=24)) == []
    assert [a.chave for a in alertas(_p(fr=25))] == ["fr"]
    assert [a.chave for a in alertas(_p(sato2=91))] == ["sato2"] and alertas(_p(sato2=92)) == []
    assert [a.chave for a in alertas(_p(fc=40))] == ["fc"] and [a.chave for a in alertas(_p(fc=131))] == ["fc"]
    assert alertas(_p(fc=41)) == [] and alertas(_p(fc=130)) == []
    assert [a.chave for a in alertas(_p(pas=90))] == ["pas"] and [a.chave for a in alertas(_p(pas=220))] == ["pas"]
    assert [a.chave for a in alertas(_p(tc=35.0))] == ["tc"] and alertas(_p(tc=35.1)) == []
    assert alertas(_p(pad=30)) == []                      # diastólica não entra no NEWS2
    assert alertas(_p(sato2=84))[0].texto() == "Saturação de oxigênio muito baixa: 84 %"
    assert alertas(_p(snc=1))[0].texto() == "Nível de consciência alterado: inconsciente (não responde)"


def test_alerta_vai_para_o_inicio_da_fila():
    # P2 tem Csi melhor (só a saturação está ruim), mas tem alerta: vai primeiro.
    pacientes = [_p(id="P1", fc=125, fr=24, pas=170), _p(id="P2", sato2=84), _p(id="P3")]
    av = avaliar(pacientes)
    r = {x.paciente.id: x for x in av.resultados}
    assert r["P2"].alertas and not r["P1"].alertas
    assert r["P2"].posicao_csi > r["P1"].posicao_csi      # pelo Csi, P1 seria antes
    assert r["P2"].posicao == 1 and r["P1"].posicao == 2  # com o alerta, P2 primeiro
    assert av.resultados[0].paciente.id == "P2"


def test_posicao_com_alertas_empates():
    from opmer.nucleo.avaliacao import posicao_com_alertas
    assert posicao_com_alertas([1, 2, 2, 3, None], [False, True, True, False, True]) == [2, 1, 1, 3, None]


# --- Segurança: rótulos, faixas aceitas -----------------------------------------

@pytest.mark.parametrize("sinais", [
    dict(sato2=70), dict(sato2=91), dict(pas=60, pad=40), dict(pas=230), dict(fr=6), dict(fr=30),
    dict(fc=35), dict(fc=150), dict(tc=34.0), dict(snc=1), dict(snc=2), dict(snc=3),
])
def test_alarme_nunca_recebe_rotulo_tranquilizador(sinais):
    from opmer.nucleo.classificacao import ESTADOS_TRANQUILIZADORES, RISCOS_TRANQUILIZADORES
    assert ESTADOS_TRANQUILIZADORES == ("próximo dos limites normais", "normal")
    assert RISCOS_TRANQUILIZADORES == ("risco muito baixo", "risco baixo")
    r = avaliar([_p(**sinais), _p(id="N")]).por_id("X")
    assert r.alertas
    assert r.estado_geral not in ESTADOS_TRANQUILIZADORES
    assert r.risco not in RISCOS_TRANQUILIZADORES


def test_rotulo_trocado_nao_muda_os_numeros():
    r = avaliar([_p(sato2=70), _p(id="N")]).por_id("X")
    assert r.rotulo_trocado and r.mu >= 0.8                   # o cálculo, sozinho, diria "normal"
    assert r.estado_geral == classificacao.ESTADO_COM_ALARME
    assert r.risco == classificacao.RISCO_COM_ALARME


def test_sem_alarme_ou_ja_critico_mantem_o_rotulo():
    n = avaliar([_p(), _p(id="G", fr=24)]).por_id("X")
    assert n.estado_geral == "normal" and not n.rotulo_trocado
    assert classificacao.rotulos(0.1, 0.9, True) == ("muito crítico", "risco muito alto", False)


@pytest.mark.parametrize("chave,valor", [("fr", "60"), ("tc", "31"), ("tc", "44,5"), ("pad", "170")])
def test_valores_extremos_sao_aceitos_e_pesam_como_criticos(chave, valor):
    from opmer.nucleo.pfn import UNIVERSOS, fora_do_universo
    dados = {"snc": "4", "fr": "16", "sato2": "97", "fc": "80", "pas": "230", "pad": "80", "tc": "37"}
    v = validar({**dados, chave: valor})[chave]
    assert fora_do_universo(chave, v)
    u = UNIVERSOS[chave]
    assert list(calcular_pfn(chave, v)) == list(calcular_pfn(chave, u[0] if v < u[0] else u[-1]))
    assert calcular_pfn(chave, v)[1] > 0.7


@pytest.mark.parametrize("chave,valor", [("fr", "160"), ("tc", "3,7"), ("tc", "370"), ("pad", "800")])
def test_erros_de_digitacao_continuam_barrados(chave, valor):
    dados = {"snc": "4", "fr": "16", "sato2": "97", "fc": "80", "pas": "120", "pad": "80", "tc": "37"}
    with pytest.raises(ErrosValidacao) as e:
        validar({**dados, chave: valor})
    assert set(e.value.erros) == {chave}
