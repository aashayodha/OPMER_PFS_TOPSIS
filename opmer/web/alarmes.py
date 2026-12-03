"""Textos dos sinais de alarme (opmer/nucleo/alertas.py) no idioma da página."""

from __future__ import annotations

from markupsafe import Markup

from opmer.nucleo.alertas import Alerta
from opmer.nucleo.sinais import NIVEIS_SNC, SINAIS_POR_CHAVE

from .i18n import _, numero


def valor_sinal(chave: str, valor) -> str:
    s = SINAIS_POR_CHAVE[chave]
    return numero(valor, 0 if s.inteiro else 1)


def texto_alarme(a: Alerta) -> Markup:
    """Mensagem de um sinal de alarme no idioma da página."""
    if a.chave == "snc":
        return _(a.modelo, nivel=_(NIVEIS_SNC[int(a.valor)]).lower())
    s = SINAIS_POR_CHAVE[a.chave]
    return _(a.modelo, nome=_(s.nome), valor=valor_sinal(a.chave, a.valor), unidade=_(s.unidade_curta))


def textos_alarme(r) -> list[Markup]:
    return [texto_alarme(a) for a in r.alertas]
