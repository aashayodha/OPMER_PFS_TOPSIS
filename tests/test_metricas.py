"""Métricas de uso e pesquisa de satisfação: anônimas, opcionais e com painel protegido."""

from __future__ import annotations

import sqlite3

import pytest

from opmer.web.app import criar_app
from opmer.web.metricas import Metricas, Resposta, classificar_sus, pontuacao_sus

NORMAL = {"snc": "4", "fr": "16", "sato2": "96", "fc": "80", "pas": "120", "pad": "80", "tc": "37"}


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("OPMER_DADOS", str(tmp_path))
    monkeypatch.setenv("OPMER_PAINEL_SENHA", "senha-de-teste")
    a = criar_app()
    a.config["TESTING"] = True
    return a


@pytest.fixture()
def cliente(app):
    c = app.test_client()
    c.get("/")
    with c.session_transaction() as s:
        c.csrf = s["csrf"]
    return c


def banco(app):
    return sqlite3.connect(app.extensions["metricas"].arquivo)


def test_pontuacao_sus():
    assert pontuacao_sus([5, 1] * 5) == 100
    assert pontuacao_sus([1, 5] * 5) == 0
    assert pontuacao_sus([3] * 10) == 50
    assert pontuacao_sus([5, 1, 5, 1, None, 1, 5, 1, 5, 1]) is None   # incompleto: sem escore
    assert classificar_sus(90) == "excelente" and classificar_sus(68) == "razoável (OK)"


def test_conta_visitas_paginas_e_acoes_sem_dados_pessoais(app, cliente):
    cliente.get("/fila")
    cliente.get("/mapa")
    cliente.post("/pacientes", data={**NORMAL, "csrf": cliente.csrf})
    cliente.get("/fila.csv")
    with banco(app) as c:
        linhas = c.execute("SELECT tipo, chave, n FROM uso").fetchall()
        colunas = [d[1] for d in c.execute("PRAGMA table_info(uso)")]
    assert colunas == ["dia", "tipo", "chave", "n"]                    # nada de IP ou sessão
    uso = {(t, k): n for t, k, n in linhas}
    assert uso[("visita", "sessao")] == 1                              # uma visita por sessão e dia
    assert uso[("idioma", "pt-BR")] == 1
    assert uso[("pagina", "inicio")] == 1 and uso[("pagina", "mapa")] == 1
    assert uso[("acao", "paciente_registrado")] == 1 and uso[("acao", "csv_baixado")] == 1
    assert not any(k.startswith("static") for _, k, _ in linhas)


def test_do_not_track_nao_conta(app):
    c = app.test_client()
    c.get("/", headers={"DNT": "1"})
    c.get("/mapa", headers={"Sec-GPC": "1"})
    with banco(app) as b:
        assert b.execute("SELECT COUNT(*) FROM uso").fetchone()[0] == 0


def test_pesquisa_anonima_e_opcional(app, cliente):
    html = cliente.get("/avaliar").get_data(as_text=True)
    assert "anônima e voluntária" in html and 'name="sus10"' in html
    assert "<legend>" in html and 'type="email"' not in html and 'name="nome"' not in html
    # enviar vazio não grava nada
    r = cliente.post("/avaliar", data={"csrf": cliente.csrf}, follow_redirects=True)
    assert "Nenhuma pergunta foi respondida" in r.get_data(as_text=True)
    dados = {"csrf": cliente.csrf, "perfil": "medico", "satisfacao": "5", "comentario": "  Muito   útil  ",
             **{f"sus{i}": ("5" if i % 2 else "1") for i in range(1, 11)}}
    r = cliente.post("/avaliar", data=dados)
    assert "Obrigado pela sua avaliação" in r.get_data(as_text=True)
    with banco(app) as c:
        linha = c.execute("SELECT dia, perfil, satisfacao, sus, comentario FROM respostas").fetchone()
        colunas = [d[1] for d in c.execute("PRAGMA table_info(respostas)")]
    assert linha[1:] == ("medico", 5, 100.0, "Muito útil")
    assert len(linha[0]) == 10                                         # só a data, sem horário
    assert not {"ip", "sessao", "hora", "navegador"} & set(colunas)
    # a mesma sessão não responde duas vezes
    r = cliente.post("/avaliar", data=dados, follow_redirects=True)
    assert "já respondeu" in r.get_data(as_text=True)
    with banco(app) as c:
        assert c.execute("SELECT COUNT(*) FROM respostas").fetchone()[0] == 1


def test_valores_invalidos_sao_ignorados(app, cliente):
    cliente.post("/avaliar", data={"csrf": cliente.csrf, "perfil": "hacker", "satisfacao": "9", "sus1": "abc",
                                   "sus2": "2"})
    with banco(app) as c:
        assert c.execute("SELECT perfil, satisfacao, sus1, sus2, sus FROM respostas").fetchone() == (None, None, None, 2, None)


def test_convite_aparece_depois_do_uso_e_pode_ser_dispensado(cliente):
    assert "convite-pesquisa" not in cliente.get("/").get_data(as_text=True)
    cliente.post("/pacientes", data={**NORMAL, "csrf": cliente.csrf})
    html = cliente.get("/fila").get_data(as_text=True)
    assert 'class="convite-pesquisa"' in html and 'role="dialog"' not in html   # não é modal
    cliente.post("/avaliar/depois", data={"csrf": cliente.csrf, "volta": "/fila"})
    assert "convite-pesquisa" not in cliente.get("/fila").get_data(as_text=True)
    assert 'href="/avaliar"' in cliente.get("/fila").get_data(as_text=True)     # continua no menu e no rodapé


def test_painel_protegido_por_senha(app, cliente):
    assert "Senha do painel" in cliente.get("/painel").get_data(as_text=True)
    assert cliente.get("/painel/respostas.csv").status_code == 404
    assert cliente.post("/painel", data={"csrf": cliente.csrf, "senha": "errada"}).status_code == 403
    cliente.post("/painel", data={"csrf": cliente.csrf, "senha": "senha-de-teste"})
    html = cliente.get("/painel").get_data(as_text=True)
    assert "Métricas de uso" in html and "Escore SUS médio" in html
    csv = cliente.get("/painel/uso.csv")
    assert csv.mimetype == "text/csv" and "dia;tipo;chave;n" in csv.get_data(as_text=True)


def test_painel_desligado_sem_senha(tmp_path, monkeypatch):
    monkeypatch.setenv("OPMER_DADOS", str(tmp_path))
    monkeypatch.delenv("OPMER_PAINEL_SENHA", raising=False)
    assert criar_app().test_client().get("/painel").status_code == 404


def test_resumo_agrega(tmp_path):
    m = Metricas(tmp_path)
    m.salvar_resposta(Resposta("medico", 4, [5, 1] * 5, ""), "pt-BR")
    m.salvar_resposta(Resposta(None, 2, [3] * 10, "ok"), "en-GB")
    r = m.resumo()
    assert r["n_respostas"] == 2 and r["sus_medio"] == 75 and r["satisfacao_media"] == 3
    assert r["acoes"]["pesquisa_respondida"] == 2


def test_painel_bloqueia_apos_5_senhas_erradas(app, cliente):
    for _ in range(5):
        assert cliente.post("/painel", data={"csrf": cliente.csrf, "senha": "errada"}).status_code == 403
    r = cliente.post("/painel", data={"csrf": cliente.csrf, "senha": "senha-de-teste"})
    assert r.status_code == 429 and "Muitas tentativas" in r.get_data(as_text=True)
    # outra origem continua podendo entrar
    r = cliente.post("/painel", data={"csrf": cliente.csrf, "senha": "senha-de-teste"},
                     environ_base={"REMOTE_ADDR": "10.0.0.2"})
    assert r.status_code == 302


def test_senha_com_acento_nao_quebra(app, cliente):
    assert cliente.post("/painel", data={"csrf": cliente.csrf, "senha": "çã€"}).status_code == 403


def test_pesquisa_limita_respostas_por_origem(app):
    for i in range(6):
        c = app.test_client()          # cada cliente é uma sessão nova, mesma origem
        c.get("/")
        with c.session_transaction() as s:
            csrf = s["csrf"]
        r = c.post("/avaliar", data={"csrf": csrf, "satisfacao": "4"})
        assert r.status_code == (200 if i < 5 else 429)
    with banco(app) as b:
        assert b.execute("SELECT COUNT(*) FROM respostas").fetchone()[0] == 5


def test_producao_exige_chave_secreta(tmp_path, monkeypatch):
    monkeypatch.setenv("OPMER_DADOS", str(tmp_path))
    monkeypatch.setenv("OPMER_HTTPS", "1")
    monkeypatch.delenv("OPMER_CHAVE_SECRETA", raising=False)
    with pytest.raises(RuntimeError, match="OPMER_CHAVE_SECRETA"):
        criar_app()
    monkeypatch.setenv("OPMER_CHAVE_SECRETA", "x" * 64)
    assert criar_app().config["SESSION_COOKIE_SECURE"] is True


def test_rodape_coerente_com_a_licenca_mit(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert "licença MIT" in html and "Uso acadêmico permitido" not in html
    assert 'href="https://github.com/aashayodha/OPMER_PFS_TOPSIS"' in html
