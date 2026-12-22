"""Definição dos sinais vitais e do nível de consciência usados na triagem.

Cada sinal tem: identificador interno, nome, sigla, unidade, faixa aceita
no formulário, passo, faixa de normalidade (texto) e uma explicação curta.
Esta é a única fonte desses dados: formulários, tabelas, CSV e cálculos
leem daqui, para que nada fique inconsistente entre telas.

A faixa aceita só barra erros de digitação: é mais larga que a do modelo fuzzy,
para que um paciente em estado extremo nunca fique fora da fila. Valores além da
faixa do modelo são avaliados no limite dele, com aviso na tela (ver pfn.py).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SinalVital:
    chave: str          # nome do campo (formulário, CSV, objeto Paciente)
    nome: str           # nome por extenso
    sigla: str
    unidade: str        # unidade lida por extenso pelo leitor de tela
    unidade_curta: str  # unidade exibida
    minimo: float
    maximo: float
    passo: float
    normal: str         # faixa de referência, em linguagem simples
    o_que_e: str
    como_medir: str
    coluna_csv: str     # cabeçalho usado no arquivo CSV original

    @property
    def inteiro(self) -> bool:
        return float(self.passo).is_integer()


# Níveis da escala AVPU-H usada para a neuroatividade (SNC).
NIVEIS_SNC: dict[int, str] = {
    1: "Inconsciente (não responde)",
    2: "Responde à dor",
    3: "Responde à voz",
    4: "Alerta",
    5: "Hiperalerta (agitado)",
}

SINAIS: tuple[SinalVital, ...] = (
    SinalVital(
        "snc", "Neuroatividade", "SNC", "nível na escala AVPU-H", "AVPU-H",
        1, 5, 1, "Alerta (nível 4) ou Glasgow 15",
        "Nível de consciência e resposta a estímulos externos.",
        "Escala AVPU-H (hiperalerta, alerta, voz, dor, inconsciente) ou Glasgow.",
        "Neuroatividade (SNC)",
    ),
    SinalVital(
        "fr", "Frequência respiratória", "FR", "respirações por minuto", "rpm",
        0, 100, 1, "12 a 20 rpm",
        "Número de respirações em um minuto.",
        "Contar os movimentos do tórax por 60 segundos ou usar monitor.",
        "Frequência Respiratória (FR)",
    ),
    SinalVital(
        "sato2", "Saturação de oxigênio", "SatO₂", "por cento", "%",
        0, 100, 1, "acima de 95 %",
        "Quantidade de oxigênio transportada pelo sangue.",
        "Oxímetro de pulso no dedo ou no lóbulo da orelha.",
        "Saturação de Oxigênio (SatO2)",
    ),
    SinalVital(
        "fc", "Frequência cardíaca", "FC", "batimentos por minuto", "bpm",
        0, 300, 1, "60 a 100 bpm",
        "Número de batimentos do coração em um minuto.",
        "Palpar o pulso por um minuto ou usar monitor.",
        "Frequência Cardíaca (FC)",
    ),
    SinalVital(
        "pas", "Pressão arterial sistólica", "PAS", "milímetros de mercúrio", "mmHg",
        0, 300, 1, "110 a 130 mmHg",
        "Pressão máxima nas artérias quando o coração se contrai.",
        "Esfigmomanômetro (manguito). Afira sempre na mesma posição do "
        "paciente e com manguito do tamanho adequado ao braço: em pé ou "
        "sentado a PAS tende a ser maior do que deitado.",
        "Pressão Arterial Sistólica (PAS)",
    ),
    SinalVital(
        "pad", "Pressão arterial diastólica", "PAD", "milímetros de mercúrio", "mmHg",
        0, 200, 1, "70 a 80 mmHg",
        "Pressão nas artérias quando o coração relaxa.",
        "Esfigmomanômetro (manguito).",
        "Pressão Arterial Diastólica (PAD)",
    ),
    SinalVital(
        "tc", "Temperatura corporal", "TC", "graus Celsius", "°C",
        20.0, 45.0, 0.1, "36,0 a 38,0 °C",
        "Grau de calor do corpo.",
        "Termômetro digital ou infravermelho (axila, ouvido, testa).",
        "Temperatura Corporal (TC)",
    ),
)

SINAIS_POR_CHAVE: dict[str, SinalVital] = {s.chave: s for s in SINAIS}
