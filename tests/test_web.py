"""Testes da interface: fluxo de uso e verificações estáticas de acessibilidade
baseadas no checklist de usabilidade cognitiva (Silva et al., 2026) e na WCAG 2.2."""

from __future__ import annotations

import re
from html.parser import HTMLParser

import pytest

from opmer.web.app import criar_app

NORMAL = {"snc": "4", "fr": "16", "sato2": "96", "fc": "80", "pas": "120", "pad": "80", "tc": "37"}
GRAVE = {"snc": "2", "fr": "4", "sato2": "77", "fc": "38", "pas": "100", "pad": "55", "tc": "35"}
MEDIO = {"snc": "3", "fr": "25", "sato2": "92", "fc": "117", "pas": "176", "pad": "107", "tc": "39"}

PAGINAS = ["/", "/pacientes", "/fila", "/mapa", "/como-funciona", "/tutorial", "/autores", "/acessibilidade",
           "/avaliar", "/privacidade"]


@pytest.fixture()
def cliente():
    app = criar_app()
    app.config["TESTING"] = True
    c = app.test_client()
    c.get("/")
    with c.session_transaction() as s:
        c.csrf = s["csrf"]
    return c


def postar(c, url, dados=None, **kw):
    return c.post(url, data={**(dados or {}), "csrf": c.csrf}, **kw)


def registrar(c, dados):
    return postar(c, "/pacientes", dados)


class Estrutura(HTMLParser):
    """Coleta o que interessa para as verificações estáticas."""

    def __init__(self):
        super().__init__()
        self.ordem, self.h1, self.ids, self.ids_rep = [], 0, set(), set()
        self.inputs, self.labels_for, self.imgs, self.botoes = [], set(), [], []
        self.lang = None
        self.niveis = []
        self._botao = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag in ("header", "nav", "main", "footer") and tag not in self.ordem:
            self.ordem.append(tag)
        if re.fullmatch(r"h[1-6]", tag):
            self.niveis.append(int(tag[1]))
            self.h1 += tag == "h1"
        if "id" in a:
            (self.ids_rep if a["id"] in self.ids else self.ids).add(a["id"])
        if tag == "input" and a.get("type") not in ("hidden",):
            self.inputs.append(a)
        if tag == "label" and "for" in a:
            self.labels_for.add(a["for"])
        if tag == "img":
            self.imgs.append(a)
        if tag in ("button", "a"):
            self._botao = [tag, a, ""]
        if tag in ("video", "audio") and "autoplay" in a:
            raise AssertionError("mídia com autoplay")

    def handle_data(self, data):
        if self._botao is not None:
            self._botao[2] += data

    def handle_endtag(self, tag):
        if self._botao is not None and tag == self._botao[0]:
            self.botoes.append(self._botao)
            self._botao = None


def analisar(html: str) -> Estrutura:
    e = Estrutura()
    e.feed(html)
    return e


# ---------------------------------------------------------------------------
def test_todas_as_paginas_abrem(cliente):
    registrar(cliente, NORMAL)
    registrar(cliente, GRAVE)
    for url in PAGINAS + ["/fila/P1", "/pacientes/P1/editar", "/pacientes/P1/excluir", "/pacientes/limpar"]:
        assert cliente.get(url).status_code == 200, url


@pytest.mark.parametrize("url", PAGINAS)
def test_estrutura_previsivel_e_rotulos(cliente, url):
    registrar(cliente, NORMAL)
    registrar(cliente, GRAVE)
    html = cliente.get(url).get_data(as_text=True)
    e = analisar(html)
    assert e.lang == "pt-BR"
    assert e.ordem == ["header", "nav", "main", "footer"]          # checklist item 6
    assert e.h1 == 1
    assert all(b - a <= 1 for a, b in zip(e.niveis, e.niveis[1:])), e.niveis  # sem pular nível
    assert not e.ids_rep, e.ids_rep
    for tag, attrs, texto in e.botoes:                               # checklist item 7
        assert texto.strip() or attrs.get("aria-label"), (tag, attrs)
    for i in e.inputs:                                               # todo campo tem rótulo
        if i.get("type") in ("radio", "checkbox"):
            continue  # rotulados por <label> envolvente
        assert i.get("id") in e.labels_for, i
    for img in e.imgs:
        assert img.get("alt"), img
    assert 'href="#conteudo"' in html                                # pular para o conteúdo
    assert "<title>" in html and " — OPMER PFS-TOPSIS</title>" in html
    assert 'aria-current="page"' in html


def test_indicador_de_etapa(cliente):                                # checklist item 8
    registrar(cliente, NORMAL)
    registrar(cliente, GRAVE)
    for url, etapa in [("/pacientes", "Registrar"), ("/fila", "Ver fila"), ("/fila/P1", "Analisar")]:
        html = cliente.get(url).get_data(as_text=True)
        trecho = html.split('aria-current="step"')[1][:300]
        assert etapa in trecho, url
        assert html.count('aria-current="step"') == 1


def test_css_tem_movimento_reduzido():                              # checklist item 4
    from pathlib import Path
    css = (Path(__file__).resolve().parents[1] / "opmer/web/static/css/opmer.css").read_text()
    assert "prefers-reduced-motion: reduce" in css
    assert "@keyframes" not in css


def test_sem_modais(cliente):                                       # checklist item 1
    for url in PAGINAS:
        html = cliente.get(url).get_data(as_text=True)
        assert 'role="dialog"' not in html and "<dialog" not in html


def test_fluxo_registrar_excluir_e_fila(cliente):
    for d in (NORMAL, GRAVE, MEDIO):
        r = registrar(cliente, d)
        assert r.status_code == 302
        cliente.get("/pacientes")  # consome a mensagem de sucesso
    excluido = postar(cliente, "/pacientes/P1/excluir", follow_redirects=True).get_data(as_text=True)
    assert "Paciente P1 excluído." in excluido
    html = cliente.get("/fila").get_data(as_text=True)
    assert "P1" not in html.split("<main")[1]
    linhas = re.findall(r'<th scope="row"><a href="/fila/(P\d+)"', html)
    assert sorted(linhas) == ["P2", "P3"]
    assert "Atender primeiro" in html


def test_erros_mantem_valores_e_mostram_resumo(cliente):            # checklist item 9
    dados = {**NORMAL, "sato2": "130", "fr": "abc"}
    r = registrar(cliente, dados)
    html = r.get_data(as_text=True)
    assert r.status_code == 422
    assert 'id="resumo-erros"' in html and 'role="alert"' in html
    assert 'href="#campo-sato2"' in html and 'href="#campo-fr"' in html
    assert 'value="130"' in html and 'value="abc"' in html           # nada se perde
    assert html.count('aria-invalid="true"') == 2
    assert "<title>Erro ao registrar" in html
    assert 'data-rascunho="novo-paciente"' in html


def test_corrigir_paciente(cliente):
    registrar(cliente, NORMAL)
    r = postar(cliente, "/pacientes/P1/editar", {**NORMAL, "fr": "30"})
    assert r.status_code == 302
    assert 'value="30"' in cliente.get("/pacientes/P1/editar").get_data(as_text=True)


def test_csrf_obrigatorio(cliente):
    r = cliente.post("/pacientes", data=NORMAL)
    assert r.status_code == 400


def test_exemplo_e_csv(cliente):
    postar(cliente, "/pacientes/exemplo")
    html = cliente.get("/pacientes").get_data(as_text=True)
    assert "10 pacientes" in html
    csv = cliente.get("/fila.csv")
    assert csv.mimetype == "text/csv"
    texto = csv.get_data(as_text=True)
    assert texto.count("\n") == 11 and "Paciente_ID" in texto


def test_um_paciente_explica_que_precisa_de_dois(cliente):
    registrar(cliente, NORMAL)
    html = cliente.get("/fila").get_data(as_text=True)
    assert "pelo menos dois pacientes" in html


def test_alerta_valor_fora_do_modelo(cliente):
    registrar(cliente, NORMAL)
    registrar(cliente, {**MEDIO, "pas": "280"})
    html = cliente.get("/fila").get_data(as_text=True)
    assert "além do limite do modelo e foi avaliada como 250 mmHg" in html
    # a PAS de 280 agora pesa: o paciente fica à frente do normal
    assert html.index('href="/fila/P2"') < html.index('href="/fila/P1"')


def test_grafico_acessivel(cliente):
    registrar(cliente, NORMAL)
    registrar(cliente, GRAVE)
    html = cliente.get("/mapa").get_data(as_text=True)
    assert 'role="img"' in html and 'aria-labelledby="graf-titulo graf-desc"' in html
    assert "<desc" in html and 'id="cap-mapa"' in html                # tabela equivalente


def test_paciente_inexistente(cliente):
    assert cliente.get("/fila/P99").status_code == 404


def test_sinal_de_alarme_na_fila_detalhe_e_csv(cliente):
    # P1: agitado (nível 5), FC e PAS altas, mas abaixo dos limites de alarme → Csi baixo
    # P2: saturação de 84 % com o resto normal → Csi alto, porém com sinal de alarme
    registrar(cliente, {"snc": "5", "fr": "22", "sato2": "95", "fc": "125", "pas": "200", "pad": "110", "tc": "38"})
    registrar(cliente, {**NORMAL, "sato2": "84"})
    registrar(cliente, NORMAL)
    html = cliente.get("/fila").get_data(as_text=True)
    assert 'class="aviso aviso--alarme"' in html
    assert html.index('href="/fila/P2"') < html.index('href="/fila/P1"')
    assert "Saturação de oxigênio muito baixa: 84 %" in html
    assert "Posição pelo Csi" in html
    detalhe = cliente.get("/fila/P2").get_data(as_text=True)
    assert "Saturação de oxigênio muito baixa: 84 %" in detalhe and "#alarmes" in detalhe
    csv = cliente.get("/fila.csv").get_data(as_text=True)
    assert "Posição pelo Csi" in csv and "Sinais de alarme" in csv
    en = cliente.get("/idioma/en-GB?volta=/fila", follow_redirects=True).get_data(as_text=True)
    assert "Oxygen saturation: very low, 84 %" in en


def test_alarme_aparece_com_um_so_paciente(cliente):
    registrar(cliente, {**NORMAL, "sato2": "70"})
    principal = cliente.get("/fila").get_data(as_text=True).split("<main")[1]
    assert 'class="aviso aviso--alarme"' in principal and 'href="/fila/P1"' in principal
    assert "Saturação de oxigênio muito baixa: 70 %" in principal
    assert "pelo menos dois pacientes" in principal
    assert principal.index("aviso--alarme") < principal.index("pelo menos dois pacientes")


def test_alarme_aparece_com_pacientes_identicos(cliente):
    for _ in range(2):
        registrar(cliente, {**NORMAL, "sato2": "70"})
    principal = cliente.get("/fila").get_data(as_text=True).split("<main")[1]
    assert principal.count("Saturação de oxigênio muito baixa: 70 %") == 2


def test_um_paciente_sem_alarme_nao_mostra_aviso(cliente):
    registrar(cliente, NORMAL)
    assert "aviso--alarme" not in cliente.get("/fila").get_data(as_text=True)


def test_rotulo_com_alarme_na_fila_detalhe_e_csv(cliente):
    registrar(cliente, {**NORMAL, "sato2": "70"})
    registrar(cliente, {**NORMAL, "fr": "18"})
    for url in ("/fila", "/fila/P1", "/fila.csv"):
        assert "alterado (sinal de alarme)" in cliente.get(url).get_data(as_text=True).lower(), url
    assert "esse rótulo não é usado" in cliente.get("/fila/P1").get_data(as_text=True)
    assert "esse rótulo não é usado" not in cliente.get("/fila/P2").get_data(as_text=True)


def test_valor_extremo_entra_na_fila(cliente):
    assert registrar(cliente, {**NORMAL, "fr": "60", "tc": "31"}).status_code == 302
    html = cliente.get("/fila").get_data(as_text=True)
    assert "Frequência respiratória muito alta: 60 rpm" in html
    assert "foi avaliada como 50 rpm" in html and "foi avaliada como 32 °C" in html
