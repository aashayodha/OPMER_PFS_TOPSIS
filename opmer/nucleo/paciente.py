"""Registro de paciente e validação dos valores digitados."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .sinais import NIVEIS_SNC, SINAIS, SinalVital


@dataclass
class Paciente:
    id: str
    snc: int
    fr: float
    sato2: float
    fc: float
    pas: float
    pad: float
    tc: float
    registrado_em: datetime = field(default_factory=lambda: datetime.now().replace(microsecond=0))

    def valores(self) -> dict[str, float]:
        return {s.chave: getattr(self, s.chave) for s in SINAIS}


# Valores típicos de um adulto saudável: usados como exemplo nas mensagens
# e como valor inicial do formulário (os mesmos do app original).
EXEMPLOS: dict[str, float] = {
    "snc": 4, "fr": 16, "sato2": 96, "fc": 80, "pas": 120, "pad": 80, "tc": 37.0,
}


class ErrosValidacao(Exception):
    """Erros por campo, prontos para exibir no formulário.

    `erros` traz a mensagem pronta em português; `detalhes` traz, para cada
    campo, o modelo da mensagem e os valores, para a interface traduzir.
    """

    def __init__(self, erros: dict[str, str], detalhes: dict[str, tuple[str, dict]] | None = None):
        super().__init__("; ".join(erros.values()))
        self.erros = erros
        self.detalhes = detalhes or {}


# Modelos das mensagens de erro (português = chave de tradução).
MSG_ESCOLHA_SNC = "Escolha o nível de neuroatividade."
MSG_INFORME = "Informe a {nome}."
MSG_SO_NUMEROS = "{nome}: digite apenas números (exemplo: {exemplo})."
MSG_FAIXA = "{nome}: o valor deve estar entre {minimo} e {maximo} {unidade}."
MSG_NIVEL_SNC = "Escolha um dos cinco níveis de neuroatividade."


def _formatar(sinal: SinalVital, valor: float) -> str:
    texto = f"{valor:g}" if sinal.inteiro else f"{valor:.1f}"
    return texto.replace(".", ",")


def validar(dados: dict[str, str]) -> dict[str, float]:
    """Converte e valida os campos do formulário.

    Aceita vírgula ou ponto como separador decimal. Devolve os valores
    numéricos ou levanta ErrosValidacao com uma mensagem clara por campo,
    dizendo o que corrigir (WCAG 3.3.1 e 3.3.3).
    """
    valores: dict[str, float] = {}
    detalhes: dict[str, tuple[str, dict]] = {}
    for s in SINAIS:
        bruto = (dados.get(s.chave) or "").strip().replace(",", ".")
        if bruto == "":
            detalhes[s.chave] = (MSG_ESCOLHA_SNC, {}) if s.chave == "snc" else (MSG_INFORME, {})
            continue
        try:
            numero = float(bruto)
        except ValueError:
            detalhes[s.chave] = (MSG_SO_NUMEROS, {"exemplo": EXEMPLOS[s.chave]})
            continue
        if not s.minimo <= numero <= s.maximo:
            detalhes[s.chave] = (MSG_FAIXA, {"minimo": s.minimo, "maximo": s.maximo})
            continue
        if s.chave == "snc" and int(numero) not in NIVEIS_SNC:
            detalhes[s.chave] = (MSG_NIVEL_SNC, {})
            continue
        valores[s.chave] = int(numero) if s.inteiro else round(numero, 1)
    if detalhes:
        erros = {}
        for chave, (modelo, kw) in detalhes.items():
            s = next(x for x in SINAIS if x.chave == chave)
            nome = s.nome.lower() if modelo == MSG_INFORME else s.nome
            erros[chave] = modelo.format(nome=nome, unidade=s.unidade_curta,
                                         **{k: _formatar(s, v) for k, v in kw.items()})
        raise ErrosValidacao(erros, detalhes)
    return valores
