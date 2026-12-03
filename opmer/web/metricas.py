"""Métricas de uso e pesquisa de satisfação — anônimas, por desenho.

O que é gravado (num arquivo SQLite, na pasta indicada por OPMER_DADOS):
- contagens por DIA: visitas (uma por sessão de navegador por dia), páginas
  vistas, idioma escolhido e ações (paciente registrado, exemplo carregado,
  CSV baixado, pesquisa respondida);
- as respostas da pesquisa de satisfação, com a data (sem horário).

O que NUNCA é gravado: endereço IP, navegador, sistema, horário exato,
identificador da sessão, sinais vitais digitados ou qualquer dado que
permita identificar a pessoa. Não há cookies de rastreamento nem serviços
de terceiros. Quem envia "Do Not Track" ou "Global Privacy Control" não é
contado.

Configuração (variáveis de ambiente):
    OPMER_DADOS     pasta do banco (padrão: ./instancia)
    OPMER_METRICAS  "0" desliga a contagem de uso (a pesquisa continua)
"""

from __future__ import annotations

import csv
import io
import os
import sqlite3
import threading
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

from .i18n import N_

RAIZ = Path(__file__).resolve().parents[2]

# ----------------------------------------------------------------- pesquisa
# System Usability Scale (SUS), Brooke (1996): itens ímpares positivos, pares negativos.
ITENS_SUS = (
    N_("Eu acho que gostaria de usar esta ferramenta com frequência."),
    N_("Eu achei a ferramenta desnecessariamente complexa."),
    N_("Eu achei a ferramenta fácil de usar."),
    N_("Eu acho que precisaria da ajuda de uma pessoa com conhecimentos técnicos para usar a ferramenta."),
    N_("Eu achei que as diversas funções da ferramenta estão bem integradas."),
    N_("Eu achei que havia muita inconsistência na ferramenta."),
    N_("Eu imagino que a maioria das pessoas aprenderia a usar esta ferramenta rapidamente."),
    N_("Eu achei a ferramenta muito complicada de usar."),
    N_("Eu me senti muito confiante ao usar a ferramenta."),
    N_("Eu precisei aprender muitas coisas antes de conseguir usar a ferramenta."),
)
ESCALA_CONCORDANCIA = (N_("Discordo totalmente"), N_("Discordo"), N_("Nem concordo nem discordo"),
                       N_("Concordo"), N_("Concordo totalmente"))
ESCALA_SATISFACAO = (N_("Muito insatisfeito(a)"), N_("Insatisfeito(a)"), N_("Nem satisfeito(a) nem insatisfeito(a)"),
                     N_("Satisfeito(a)"), N_("Muito satisfeito(a)"))
PERFIS = {
    "estudante": N_("Estudante da área da saúde"),
    "medico": N_("Médico(a)"),
    "enfermagem": N_("Profissional de enfermagem"),
    "saude": N_("Outro profissional da saúde"),
    "pesquisa": N_("Pesquisador(a) ou docente"),
    "outro": N_("Outro"),
}
LIMITE_COMENTARIO = 1000
REFERENCIA_SUS = ("Brooke, J. (1996). SUS: a 'quick and dirty' usability scale. In P. W. Jordan et al. (Eds.), "
                  "Usability Evaluation in Industry (pp. 189–194). Taylor & Francis.")

# Ações contadas (chave interna → descrição no painel)
ACOES = {
    "paciente_registrado": "Pacientes registrados",
    "exemplo_carregado": "Exemplos de 10 pacientes carregados",
    "csv_baixado": "Filas baixadas em CSV",
    "pesquisa_respondida": "Pesquisas respondidas",
}


def pontuacao_sus(itens: list[int | None]) -> float | None:
    """Escore SUS de 0 a 100; só com os 10 itens respondidos."""
    if len(itens) != 10 or any(v is None for v in itens):
        return None
    soma = sum((v - 1) if i % 2 == 0 else (5 - v) for i, v in enumerate(itens))
    return soma * 2.5


def classificar_sus(escore: float) -> str:
    """Faixas de Bangor, Kortum & Miller (2009)."""
    if escore >= 85:
        return "excelente"
    if escore >= 72:
        return "boa"
    if escore >= 52:
        return "razoável (OK)"
    return "pobre"


# ------------------------------------------------------------------- banco
_ESQUEMA = """
CREATE TABLE IF NOT EXISTS uso (
    dia   TEXT NOT NULL,
    tipo  TEXT NOT NULL,   -- visita | pagina | idioma | acao
    chave TEXT NOT NULL,
    n     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (dia, tipo, chave)
);
CREATE TABLE IF NOT EXISTS respostas (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    dia         TEXT NOT NULL,
    idioma      TEXT,
    perfil      TEXT,
    satisfacao  INTEGER,
    sus1 INTEGER, sus2 INTEGER, sus3 INTEGER, sus4 INTEGER, sus5 INTEGER,
    sus6 INTEGER, sus7 INTEGER, sus8 INTEGER, sus9 INTEGER, sus10 INTEGER,
    sus         REAL,
    comentario  TEXT
);
"""


@dataclass
class Resposta:
    perfil: str | None
    satisfacao: int | None
    itens: list[int | None]
    comentario: str


class Metricas:
    def __init__(self, pasta: str | Path | None = None, contar_uso: bool | None = None) -> None:
        pasta = Path(pasta or os.environ.get("OPMER_DADOS") or RAIZ / "instancia")
        pasta.mkdir(parents=True, exist_ok=True)
        self.arquivo = pasta / "opmer.sqlite3"
        self.contar_uso = (os.environ.get("OPMER_METRICAS", "1") != "0") if contar_uso is None else contar_uso
        self._trava = threading.Lock()
        with self._conectar() as c:
            c.executescript(_ESQUEMA)

    def _conectar(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.arquivo, timeout=10)
        c.row_factory = sqlite3.Row
        return c

    # ----------------------------------------------------------- contagem
    def contar(self, tipo: str, chave: str, dia: date | None = None) -> None:
        if not self.contar_uso:
            return
        dia = (dia or date.today()).isoformat()
        with self._trava, self._conectar() as c:
            c.execute("INSERT INTO uso (dia, tipo, chave, n) VALUES (?, ?, ?, 1) "
                      "ON CONFLICT(dia, tipo, chave) DO UPDATE SET n = n + 1", (dia, tipo, chave))

    # ----------------------------------------------------------- pesquisa
    def salvar_resposta(self, r: Resposta, idioma: str, dia: date | None = None) -> None:
        dia = (dia or date.today()).isoformat()
        with self._trava, self._conectar() as c:
            c.execute(
                "INSERT INTO respostas (dia, idioma, perfil, satisfacao, sus1, sus2, sus3, sus4, sus5, "
                "sus6, sus7, sus8, sus9, sus10, sus, comentario) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (dia, idioma, r.perfil, r.satisfacao, *r.itens, pontuacao_sus(r.itens),
                 r.comentario[:LIMITE_COMENTARIO] or None))
        self.contar("acao", "pesquisa_respondida")

    # ------------------------------------------------------------- leitura
    def resumo(self, dias: int = 30) -> dict:
        inicio = (date.today() - timedelta(days=dias - 1)).isoformat()
        with self._conectar() as c:
            def soma(tipo, desde=None):
                sql = "SELECT chave, SUM(n) AS n FROM uso WHERE tipo = ?" + (" AND dia >= ?" if desde else "")
                sql += " GROUP BY chave ORDER BY n DESC, chave"
                return [(l["chave"], l["n"]) for l in c.execute(sql, (tipo, desde) if desde else (tipo,))]

            por_dia = [(l["dia"], l["n"]) for l in c.execute(
                "SELECT dia, SUM(n) AS n FROM uso WHERE tipo = 'visita' AND dia >= ? GROUP BY dia ORDER BY dia DESC",
                (inicio,))]
            respostas = [dict(l) for l in c.execute("SELECT * FROM respostas ORDER BY id DESC")]

        escores = [r["sus"] for r in respostas if r["sus"] is not None]
        satisf = [r["satisfacao"] for r in respostas if r["satisfacao"]]
        itens = [mean(v) if (v := [r[f"sus{i}"] for r in respostas if r[f"sus{i}"]]) else None
                 for i in range(1, 11)]
        perfis: dict[str, int] = {}
        for r in respostas:
            perfis[r["perfil"] or "nao_informado"] = perfis.get(r["perfil"] or "nao_informado", 0) + 1
        visitas_total = sum(n for _, n in soma("visita"))
        return {
            "dias": dias,
            "visitas_total": visitas_total,
            "visitas_periodo": sum(n for _, n in por_dia),
            "visitas_por_dia": por_dia,
            "paginas": soma("pagina"),
            "idiomas": soma("idioma"),
            "acoes": dict(soma("acao")),
            "respostas": respostas,
            "n_respostas": len(respostas),
            "sus_medio": mean(escores) if escores else None,
            "sus_n": len(escores),
            "sus_classe": classificar_sus(mean(escores)) if escores else None,
            "satisfacao_media": mean(satisf) if satisf else None,
            "satisfacao_n": len(satisf),
            "satisfacao_dist": [satisf.count(v) for v in range(1, 6)],
            "itens_sus": itens,
            "perfis": sorted(perfis.items(), key=lambda x: -x[1]),
        }

    def csv_respostas(self) -> str:
        with self._conectar() as c:
            linhas = list(c.execute("SELECT * FROM respostas ORDER BY id"))
            colunas = [d[0] for d in c.execute("SELECT * FROM respostas LIMIT 0").description]
        saida = io.StringIO()
        w = csv.writer(saida, delimiter=";")
        w.writerow(colunas)
        w.writerows([tuple(l) for l in linhas])
        return "﻿" + saida.getvalue()

    def csv_uso(self) -> str:
        with self._conectar() as c:
            linhas = list(c.execute("SELECT dia, tipo, chave, n FROM uso ORDER BY dia, tipo, chave"))
        saida = io.StringIO()
        w = csv.writer(saida, delimiter=";")
        w.writerow(["dia", "tipo", "chave", "n"])
        w.writerows([tuple(l) for l in linhas])
        return "﻿" + saida.getvalue()
