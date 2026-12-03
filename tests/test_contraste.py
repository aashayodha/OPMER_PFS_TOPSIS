"""Confere a razão de contraste dos pares de cores do CSS (WCAG 1.4.3 e 1.4.11)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

CSS = (Path(__file__).resolve().parents[1] / "opmer/web/static/css/opmer.css").read_text(encoding="utf-8")


def _variaveis(bloco: str) -> dict[str, str]:
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", bloco))


CLARO = _variaveis(CSS.split("html.tamanho-grande")[0])
ESCURO = {**CLARO, **_variaveis(re.search(r"html\.contraste \{(.*?)\}", CSS, re.S).group(1))}


def luminancia(hex_cor: str) -> float:
    canais = [int(hex_cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contraste(a: str, b: str) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


TEXTO = [  # (cor do texto, cor do fundo) — exigem 4,5:1
    ("texto", "fundo"), ("texto", "superficie"), ("texto-suave", "fundo"),
    ("texto-suave", "superficie"), ("link", "fundo"), ("link", "superficie"),
    ("link-visitado", "fundo"), ("primaria", "info-fundo"),
    ("sucesso-texto", "sucesso-fundo"), ("erro-texto", "erro-fundo"), ("erro-texto", "fundo"),
    ("atencao-texto", "atencao-fundo"), ("info-texto", "info-fundo"),
    ("topo-texto", "topo-fundo"), ("texto", "info-fundo"),
]
NAO_TEXTO = [("borda", "fundo"), ("primaria", "fundo"), ("grafico-ponto", "fundo")]  # 3:1


@pytest.mark.parametrize("tema", ["claro", "alto contraste"])
@pytest.mark.parametrize("par", TEXTO)
def test_contraste_texto(tema, par):
    cores = CLARO if tema == "claro" else ESCURO
    valor = contraste(cores[par[0]], cores[par[1]])
    assert valor >= 4.5, f"{tema}: {par} = {valor:.2f}:1"


@pytest.mark.parametrize("par", NAO_TEXTO)
def test_contraste_componentes(par):
    assert contraste(CLARO[par[0]], CLARO[par[1]]) >= 3.0


def test_botao_principal_texto_branco():
    assert contraste("#ffffff", CLARO["primaria"]) >= 4.5
    assert contraste("#ffffff", CLARO["primaria-escura"]) >= 4.5
    assert contraste("#ffffff", CLARO["erro-texto"]) >= 4.5
