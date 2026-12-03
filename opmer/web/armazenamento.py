"""Guarda os pacientes de cada sessão de navegador, apenas na memória do servidor.

Nada é gravado em disco: ao reiniciar o servidor, ou após 12 horas sem uso,
os dados da sessão somem. É o mesmo comportamento do app Streamlit original,
mas os dados agora sobrevivem a recarregar a página (WCAG 3.3.7).
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from opmer.nucleo.paciente import Paciente

VALIDADE_SEGUNDOS = 12 * 60 * 60


@dataclass
class DadosSessao:
    pacientes: list[Paciente] = field(default_factory=list)
    contador: int = 0
    ultimo_acesso: float = field(default_factory=time.time)

    def proximo_id(self) -> str:
        self.contador += 1
        return f"P{self.contador}"

    def buscar(self, paciente_id: str) -> Paciente | None:
        return next((p for p in self.pacientes if p.id == paciente_id), None)


class Armazenamento:
    def __init__(self) -> None:
        self._sessoes: dict[str, DadosSessao] = {}
        self._trava = threading.Lock()

    def obter(self, sessao_id: str) -> DadosSessao:
        agora = time.time()
        with self._trava:
            vencidas = [k for k, v in self._sessoes.items()
                        if agora - v.ultimo_acesso > VALIDADE_SEGUNDOS]
            for k in vencidas:
                del self._sessoes[k]
            dados = self._sessoes.setdefault(sessao_id, DadosSessao())
            dados.ultimo_acesso = agora
            return dados
