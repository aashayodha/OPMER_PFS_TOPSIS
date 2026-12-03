"""Idiomas da interface e mapa de exemplo com 300 pacientes."""

import re

import pytest

from opmer.web.app import criar_app
from opmer.web.i18n import IDIOMAS, PADRAO, verificar


@pytest.fixture()
def cliente():
    app = criar_app()
    app.config["TESTING"] = True
    return app.test_client()


def _csrf(cliente):
    cliente.get("/")
    with cliente.session_transaction() as s:
        return s["csrf"]


def test_catalogos_completos():
    """Todo texto da interface tem tradução, com os mesmos marcadores {…}."""
    for codigo, r in verificar().items():
        assert r["faltando"] == [], (codigo, r["faltando"][:5])
        assert r["marcadores"] == [], (codigo, r["marcadores"][:5])


def test_portugues_e_o_padrao(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert '<html lang="pt-BR" dir="ltr">' in html
    assert "Triagem no pronto-atendimento por sinais vitais e nível de consciência" in html
    assert "traduzida automaticamente" not in html


@pytest.mark.parametrize("codigo", [c for c in IDIOMAS if c != PADRAO])
def test_cada_idioma_troca_a_pagina(cliente, codigo):
    r = cliente.get(f"/idioma/{codigo}?volta=/fila", follow_redirects=False)
    assert r.status_code == 302 and r.headers["Location"].endswith("/fila")
    html = cliente.get("/").get_data(as_text=True)
    idioma = IDIOMAS[codigo]
    assert f'<html lang="{codigo}" dir="{idioma.direcao}">' in html
    assert "Triagem no pronto-atendimento por sinais vitais e nível de consciência" not in html
    assert 'class="aviso aviso--traducao"' in html          # aviso de tradução automática
    assert 'lang="pt-BR" hreflang="pt-BR">Ver em português' in html


def test_arabe_da_direita_para_a_esquerda(cliente):
    cliente.get("/idioma/ar")
    html = cliente.get("/mapa").get_data(as_text=True)
    assert 'dir="rtl"' in html
    assert 'direction="ltr"' in html  # o gráfico mantém os eixos


def test_idioma_invalido_e_redirecionamento_externo(cliente):
    assert cliente.get("/idioma/xx").status_code == 404
    r = cliente.get("/idioma/en-GB?volta=//exemplo.com/")
    assert r.headers["Location"].endswith("/") and "exemplo.com" not in r.headers["Location"]


def test_separador_decimal_por_idioma(cliente):
    csrf = _csrf(cliente)
    cliente.post("/pacientes/exemplo", data={"csrf": csrf})
    pt = cliente.get("/fila").get_data(as_text=True)
    assert re.search(r'<td class="num">\d,\d{4}</td>', pt)
    cliente.get("/idioma/en-GB")
    en = cliente.get("/fila").get_data(as_text=True)
    assert re.search(r'<td class="num">\d\.\d{4}</td>', en)
    assert "Priority queue" in en


def test_erros_de_validacao_traduzidos(cliente):
    csrf = _csrf(cliente)
    cliente.get("/idioma/en-GB")
    html = cliente.post("/pacientes", data={"csrf": csrf, "fr": "16a", "sato2": "130"}).get_data(as_text=True)
    assert "Respiratory rate: enter numbers only (example: 16)." in html
    assert "Oxygen saturation: the value must be between 0 and 100 %." in html
    assert "Choose the level of neuroactivity." in html


def test_csv_no_idioma_escolhido(cliente):
    csrf = _csrf(cliente)
    cliente.post("/pacientes/exemplo", data={"csrf": csrf})
    cliente.get("/idioma/fr")
    csv = cliente.get("/fila.csv").get_data(as_text=True)
    assert csv.splitlines()[0].startswith("﻿Position;ID_Patient;Date et heure")


def test_mapa_de_exemplo_com_300_pacientes(cliente):
    html = cliente.get("/mapa").get_data(as_text=True)
    assert 'id="exemplo-simulado"' in html and 'id="exemplo-300"' not in html
    assert html.count('<g class="ponto"') == 300   # sem pacientes na sessão: só o exemplo simulado
    assert "S1 a S300" in html and 'data-id="A1"' not in html   # nenhum paciente real
    assert "dados clínicos simulados meramente ilustrativos" in html
    assert 'id="simulada-titulo"' in html and 'id="graf-titulo"' not in html
    # nenhum rótulo de texto sobre os pontos; resumo em data-* e cor pelo Csi
    assert 'class="rotulo-ponto"' not in html
    assert 'data-id="S1"' in html and 'data-mu="' in html and 'class="legenda-csi"' in html
    assert 'data-url' not in html.split('id="exemplo-simulado"')[1]   # o exemplo não tem página de paciente
    assert 'id="cap-primeiros"' in html

def test_amostra_sem_dados_identificaveis():
    from opmer.web.amostra import ARQUIVO_SIMULADA
    cabecalho = ARQUIVO_SIMULADA.read_text(encoding="utf-8").splitlines()[0]
    assert cabecalho == "snc,fr,sato2,fc,pas,pad,tc"


def test_seccao_samd(cliente):
    html = cliente.get("/como-funciona").get_data(as_text=True)
    assert 'id="samd"' in html and 'href="#samd"' in html
    assert "Classe III (alto risco)" in html and "Regra 11 da RDC nº 751/2022" in html
    assert "ferramenta didática" in html
    assert 'href="/como-funciona#samd"' in cliente.get("/").get_data(as_text=True)
    cliente.get("/idioma/en-GB")
    assert "Class III (high risk)" in cliente.get("/como-funciona").get_data(as_text=True)


def test_autores_funcao_e_trabalhos(cliente):
    html = cliente.get("/autores").get_data(as_text=True)
    assert "Head of Lean Healthcare Analytics &amp; Cultural Transformation</span> na Prevent Senior" in html
    assert "Diretor do Instituto" not in html
    assert 'id="trabalhos"' in html
    assert "https://doi.org/10.59254/sbpo-2025-212614" in html
    assert "https://euro2025leeds.uk/" in html
    cliente.get("/idioma/en-GB")
    en = cliente.get("/autores").get_data(as_text=True)
    assert "Cultural Transformation at Prevent Senior" in en and "Work presented using this model" in en


def test_aprovacao_etica_e_capes(cliente):
    html = cliente.get("/autores").get_data(as_text=True)
    assert 'id="etica"' in html and "85840625.2.0000.8114" in html and "7.344.868" in html
    assert "24 de janeiro de 2025" in html
    assert "Código de Financiamento 001" in cliente.get("/").get_data(as_text=True)   # rodapé
    cliente.get("/idioma/en-GB")
    assert "Finance Code 001" in cliente.get("/").get_data(as_text=True)


def test_escala_de_cor_do_csi():
    from opmer.web.grafico import cor_csi
    assert cor_csi(0) == "#d73027"      # vermelho: mais grave
    assert cor_csi(0.25) == "#fc8d59"   # laranja
    assert cor_csi(0.5) == "#fee090"    # amarelo
    assert cor_csi(0.75) == "#91bfdb"   # azul-claro
    assert cor_csi(1) == "#4575b4"      # azul: menos grave
    assert cor_csi(-1) == cor_csi(0) and cor_csi(2) == cor_csi(1)


def test_mapa_da_sessao_interativo(cliente):
    csrf = _csrf(cliente)
    cliente.post("/pacientes/exemplo", data={"csrf": csrf})
    html = cliente.get("/mapa").get_data(as_text=True)
    sessao = html.split('id="exemplo-simulado"')[0]
    assert 'data-mapa' in sessao and 'data-t-dica="' in sessao
    assert re.search(r'<g class="ponto" data-id="P\d+" data-pos="\d+" data-total="10"', sessao)
    assert 'data-url="/fila/P' in sessao
    assert re.search(r'fill="#[0-9a-f]{6}"', sessao)


def test_amostra_simulada_60_por_nivel():
    import csv
    from opmer.dados.gerar_simulada import FAIXAS, gerar
    from opmer.web.amostra import ARQUIVO_SIMULADA, avaliacao_simulada, resumo_por_nivel
    linhas = gerar()
    with open(ARQUIVO_SIMULADA, encoding="utf-8") as f:
        arquivo = [{k: float(v) for k, v in l.items()} for l in csv.DictReader(f)]
    assert arquivo == [{k: float(v) for k, v in l.items()} for l in linhas]  # reprodutível
    for nivel in range(1, 6):
        grupo = [l for l in linhas if l["snc"] == nivel]
        assert len(grupo) == 60
        for l in grupo:
            for chave, (lo, hi) in FAIXAS[nivel].items():
                assert lo <= l[chave] <= hi, (nivel, chave, l[chave])
            assert l["pad"] <= l["pas"] - 20
    niveis = {n.nivel: n for n in resumo_por_nivel(avaliacao_simulada())}
    assert all(niveis[n].com_alarme == 60 for n in (1, 2, 3)) and niveis[4].com_alarme == 0
    # com os alarmes, o inconsciente passa à frente do agitado
    assert niveis[1].posicao_mediana < niveis[5].posicao_mediana


def test_mapa_mostra_amostra_simulada(cliente):
    html = cliente.get("/mapa").get_data(as_text=True)
    assert 'id="exemplo-simulado"' in html and 'id="cap-niveis"' in html
    assert 'data-id="S1"' in html and "nenhum destes pacientes é real" in html


def test_desenvolvimento_colab_e_claude(cliente):
    html = cliente.get("/como-funciona").get_data(as_text=True)
    assert 'id="desenvolvimento"' in html and 'href="#desenvolvimento"' in html
    assert "https://colab.research.google.com/" in html
    assert "https://doi.org/10.1007/978-1-4842-4470-8_7" in html
    assert "Claude Code" in html and "acessibilidade" in html
    assert "https://flask.palletsprojects.com/" in html and "Streamlit" in html
