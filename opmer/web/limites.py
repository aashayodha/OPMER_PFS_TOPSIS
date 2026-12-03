"""Limite de tentativas, para evitar abuso do painel e da pesquisa.

- Conta as tentativas recentes de cada origem numa janela de tempo.
- A origem é um resumo (hash) do endereço IP misturado a um valor aleatório
  sorteado ao iniciar o servidor: o IP nunca é gravado nem guardado em
  claro, e o resumo some da memória quando a janela expira ou o servidor
  reinicia. Nada disso entra nas métricas.
"""

from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections import deque

_SAL = secrets.token_bytes(16)


def origem(endereco: str | None) -> str:
    return hashlib.sha256(_SAL + (endereco or "").encode()).hexdigest()[:24]


class LimiteTentativas:
    def __init__(self, maximo: int, janela_segundos: int) -> None:
        self.maximo = maximo
        self.janela = janela_segundos
        self._registros: dict[str, deque[float]] = {}
        self._trava = threading.Lock()

    def _limpar(self, agora: float) -> None:
        for chave in [k for k, v in self._registros.items() if not v or agora - v[-1] > self.janela]:
            del self._registros[chave]

    def bloqueado(self, chave: str) -> bool:
        agora = time.monotonic()
        with self._trava:
            fila = self._registros.get(chave)
            if not fila:
                return False
            while fila and agora - fila[0] > self.janela:
                fila.popleft()
            return len(fila) >= self.maximo

    def registrar(self, chave: str) -> None:
        agora = time.monotonic()
        with self._trava:
            self._limpar(agora)
            self._registros.setdefault(chave, deque()).append(agora)

    def zerar(self, chave: str) -> None:
        with self._trava:
            self._registros.pop(chave, None)
