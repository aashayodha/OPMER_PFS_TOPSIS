"""Idiomas da interface.

- Português do Brasil é o idioma padrão e a referência: cada texto da
  interface é escrito em português e usado como chave de tradução.
- As traduções ficam em opmer/web/traducoes/<código>.json
  ({"texto em português": "tradução"}). Foram geradas automaticamente
  (tradução por máquina) e devem ser revisadas por falantes nativos; a
  interface avisa isso ao leitor.
- Texto sem tradução aparece em português (nunca some da tela).

Uso nos templates:   {{ _("Texto com {nome}", nome=valor) }}
Uso em Python:        from .i18n import _ ;  _("Texto")
Para marcar sem traduzir na hora (constantes): N_("Texto").

Verificar o que falta:   python3 -m opmer.web.i18n
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from markupsafe import Markup

PASTA = Path(__file__).resolve().parent / "traducoes"
PADRAO = "pt-BR"


@dataclass(frozen=True)
class Idioma:
    codigo: str        # atributo lang (BCP 47)
    nome: str          # nome no próprio idioma
    direcao: str       # ltr ou rtl
    decimal: str       # separador decimal


IDIOMAS: dict[str, Idioma] = {i.codigo: i for i in (
    Idioma("pt-BR", "Português (Brasil)", "ltr", ","),
    Idioma("en-GB", "English (UK)", "ltr", "."),
    Idioma("it", "Italiano", "ltr", ","),
    Idioma("es", "Español", "ltr", ","),
    Idioma("fr", "Français", "ltr", ","),
    Idioma("ru", "Русский", "ltr", ","),
    Idioma("ar", "العربية", "rtl", "."),
    Idioma("zh-Hans", "简体中文", "ltr", "."),
)}


def normalizar(texto: str) -> str:
    return " ".join(str(texto).split())


@lru_cache(maxsize=None)
def catalogo(codigo: str) -> dict[str, str]:
    if codigo == PADRAO:
        return {}
    arq = PASTA / f"{codigo}.json"
    if not arq.exists():
        return {}
    return {normalizar(k): v for k, v in json.loads(arq.read_text(encoding="utf-8")).items()}


def idioma_atual() -> Idioma:
    try:
        from flask import g, has_request_context
        if has_request_context():
            return IDIOMAS.get(getattr(g, "idioma", PADRAO), IDIOMAS[PADRAO])
    except Exception:
        pass
    return IDIOMAS[PADRAO]


def traduzir(texto: str, codigo: str, **kw) -> Markup:
    chave = normalizar(texto)
    t = catalogo(codigo).get(chave, chave)
    return Markup(t).format(**kw) if kw else Markup(t)


def _(texto: str, **kw) -> Markup:
    """Traduz para o idioma da requisição atual."""
    return traduzir(texto, idioma_atual().codigo, **kw)


def N_(texto: str) -> str:
    """Só marca o texto para tradução (é traduzido depois, ao exibir)."""
    return texto


def numero(valor, casas: int = 4) -> str:
    """Formata número com o separador decimal do idioma atual."""
    if valor is None:
        return "—"
    if isinstance(valor, int) or float(valor).is_integer() and casas == 0:
        return f"{int(valor)}"
    return f"{float(valor):.{casas}f}".replace(".", idioma_atual().decimal)


# ------------------------------------------------------------- verificação
_RE_CHAMADA = re.compile(r"""\bN?_\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')""", re.S)


def textos_da_interface() -> set[str]:
    """Todos os textos traduzíveis: chamadas _()/N_() + dados do núcleo."""
    from opmer.nucleo import classificacao
    from opmer.nucleo.sinais import NIVEIS_SNC, SINAIS

    raiz = Path(__file__).resolve().parent
    textos: set[str] = set()
    for arq in [*raiz.glob("templates/*.html"), *raiz.glob("*.py")]:
        if arq.name == "i18n.py":
            continue
        for a, b in _RE_CHAMADA.findall(arq.read_text(encoding="utf-8")):
            s = a or b
            if arq.suffix == ".py":
                s = s.encode().decode("unicode_escape").encode("latin-1").decode("utf-8")
            textos.add(normalizar(s))
    for s in SINAIS:
        textos.update(normalizar(x) for x in (s.nome, s.sigla, s.unidade, s.normal, s.o_que_e, s.como_medir, s.coluna_csv, s.unidade_curta))
        textos.add(normalizar(s.nome.lower()))
    textos.update(NIVEIS_SNC.values())
    from opmer.nucleo import alertas, paciente
    for modulo in (paciente, alertas):
        textos.update(v for k, v in vars(modulo).items() if k.startswith("MSG_"))
    textos.update((*classificacao.CATEGORIAS_POSITIVO, *classificacao.CATEGORIAS_NEGATIVO,
                   *classificacao.CATEGORIAS_NEUTRO, classificacao.FORA_DA_ESCALA,
                   classificacao.ESTADO_COM_ALARME, classificacao.RISCO_COM_ALARME))
    return {t for t in textos if t}


def marcadores(texto: str) -> set[str]:
    return set(re.findall(r"\{(\w+)\}", texto))


def verificar() -> dict[str, dict[str, list[str]]]:
    textos = textos_da_interface()
    relatorio = {}
    for codigo in IDIOMAS:
        if codigo == PADRAO:
            continue
        cat = catalogo(codigo)
        relatorio[codigo] = {
            "faltando": sorted(t for t in textos if t not in cat),
            "sobrando": sorted(t for t in cat if t not in textos),
            "marcadores": sorted(t for t in textos if t in cat and marcadores(t) != marcadores(cat[t])),
        }
    return relatorio


if __name__ == "__main__":
    catalogo.cache_clear()
    if sys.argv[1:] == ["--textos"]:
        print(json.dumps(sorted(textos_da_interface()), ensure_ascii=False, indent=1))
        sys.exit()
    for codigo, r in verificar().items():
        print(f"{codigo}: {len(r['faltando'])} faltando, {len(r['sobrando'])} sobrando, "
              f"{len(r['marcadores'])} com marcadores diferentes")
