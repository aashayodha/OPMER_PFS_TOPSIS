"""Os números do artigo continuam reproduzíveis a partir do código."""

import pytest

pytest.importorskip("scipy")

from analises.analise_artigo import EXEMPLO, news2, sensibilidade_pesos  # noqa: E402
from opmer.nucleo.avaliacao import avaliar  # noqa: E402
from opmer.web.amostra import avaliacao_simulada  # noqa: E402


def test_news2_paciente_normal_e_grave():
    hipoxemico, _, normal, responde_voz = EXEMPLO
    assert news2(normal) == 0
    assert news2(hipoxemico) == 3          # só a SatO2 84 %
    assert news2(responde_voz) >= 3        # nível de consciência alterado


def test_exemplo_diluicao_e_alarme():
    por_id = {r.paciente.id: r for r in avaliar(EXEMPLO).resultados}
    assert por_id["A"].posicao_csi == 3 and por_id["A"].posicao == 2
    assert por_id["B"].posicao_csi == 1 and por_id["B"].posicao == 3


def test_sensibilidade_aos_pesos_estavel():
    s = sensibilidade_pesos(avaliacao_simulada().resultados, sorteios=100)
    assert s["tau_mediano"] > 0.9
