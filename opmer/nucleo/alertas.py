"""Alertas absolutos: sinais de alarme que não dependem da comparação entre pacientes.

O Csi do PFS-TOPSIS é relativo ao grupo e combina os sinais por média
ponderada: um único sinal muito grave pode ficar diluído pelos outros
(por exemplo, saturação de 84 % com os demais sinais normais). Por isso a
fila usa uma regra de segurança, independente do Csi:

    um paciente com pelo menos um sinal de alarme vai para o início da fila;
    entre os pacientes com alarme, e entre os sem alarme, vale a ordem do Csi.

Os limites são os valores que recebem, sozinhos, a pontuação máxima (3) no
NEWS2 (Royal College of Physicians, National Early Warning Score 2, 2017).
A pressão diastólica não entra no NEWS2 e não gera alerta. O nível 5 da
escala AVPU-H (hiperalerta/agitado) não equivale à "confusão nova" do NEWS2 e
também não gera alerta sozinho: continua avaliado pelo Csi.

Os limites são de referência para uso didático e podem ser ajustados em
LIMITES, abaixo.
"""

from __future__ import annotations

from dataclasses import dataclass

from .paciente import Paciente
from .sinais import NIVEIS_SNC, SINAIS

# chave do sinal → (alarme se ≤ este valor, alarme se ≥ este valor); None = sem limite
LIMITES: dict[str, tuple[float | None, float | None]] = {
    "fr": (8, 25),       # respirações por minuto
    "sato2": (91, None), # %
    "fc": (40, 131),     # batimentos por minuto
    "pas": (90, 220),    # mmHg
    "tc": (35.0, None),  # °C
}

# Níveis AVPU-H que geram alerta: 1 inconsciente, 2 responde à dor, 3 responde à voz.
NIVEIS_SNC_ALERTA = (1, 2, 3)

# Modelos das mensagens (traduzidos pela interface; aqui ficam em português).
MSG_CONSCIENCIA = "Nível de consciência alterado: {nivel}"
MSG_BAIXO = "{nome} muito baixa: {valor} {unidade}"
MSG_ALTO = "{nome} muito alta: {valor} {unidade}"

REFERENCIA_ALERTAS = (
    "Royal College of Physicians. National Early Warning Score (NEWS) 2: "
    "Standardising the assessment of acute-illness severity in the NHS. "
    "Updated report of a working party. London: RCP, 2017."
)


@dataclass(frozen=True)
class Alerta:
    chave: str        # sinal que disparou o alerta
    modelo: str       # MSG_CONSCIENCIA, MSG_BAIXO ou MSG_ALTO
    valor: float

    def texto(self) -> str:
        """Mensagem em português (a interface traduz a partir de `modelo`)."""
        if self.chave == "snc":
            return self.modelo.format(nivel=NIVEIS_SNC[int(self.valor)].lower())
        s = next(s for s in SINAIS if s.chave == self.chave)
        return self.modelo.format(nome=s.nome, valor=_num(self.valor), unidade=s.unidade_curta)


def _num(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else str(v).replace(".", ",")


def alertas(p: Paciente) -> list[Alerta]:
    """Lista de sinais de alarme do paciente, na ordem dos sinais do formulário."""
    lista: list[Alerta] = []
    if p.snc in NIVEIS_SNC_ALERTA:
        lista.append(Alerta("snc", MSG_CONSCIENCIA, p.snc))
    for s in SINAIS:
        if s.chave not in LIMITES:
            continue
        baixo, alto = LIMITES[s.chave]
        v = getattr(p, s.chave)
        if baixo is not None and v <= baixo:
            lista.append(Alerta(s.chave, MSG_BAIXO, v))
        elif alto is not None and v >= alto:
            lista.append(Alerta(s.chave, MSG_ALTO, v))
    return lista
