"""Gera os Additional files 1 a 3 do artigo em docs/artigo/additional_files.

1. Additional_file_1.xlsx: parâmetros das funções de pertinência (centro e
   dispersão de cada termo linguístico), lidos de opmer/nucleo/pfn.py.
2. Additional_file_2.py: cópia do script analises/analise_artigo.py.
3. Additional_file_3.zip: a coorte simulada de 300 pacientes (CSV com
   cabeçalho em inglês) e o gerador opmer/dados/gerar_simulada.py.

Tudo é lido do código, para que os arquivos não divirjam do que o OPMER calcula.

Uso (na raiz do repositório, com requirements-dev.txt instalado):

    python -m analises.arquivos_adicionais
"""

from __future__ import annotations

import csv
import io
import shutil
import zipfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from opmer.dados import gerar_simulada
from opmer.nucleo.agregacao import PESOS
from opmer.nucleo.pfn import (
    LIMIAR_CRITICO, ORDEM_SINAIS, REFORCO_NEGATIVO, TERMOS, TERMOS_NEGATIVOS, TERMOS_NEUTROS,
    TERMOS_POSITIVOS, UNIVERSOS,
)

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "docs" / "artigo" / "additional_files"

SINAL = {  # chave interna → (nome em inglês, unidade, cabeçalho do CSV)
    "snc": ("Level of consciousness (AVPU-H)", "level 1–5", "AVPU_H"),
    "fr": ("Respiratory rate", "breaths/min", "RR_breaths_min"),
    "sato2": ("Peripheral oxygen saturation", "%", "SpO2_pct"),
    "fc": ("Heart rate", "beats/min", "HR_beats_min"),
    "pas": ("Systolic blood pressure", "mmHg", "SBP_mmHg"),
    "pad": ("Diastolic blood pressure", "mmHg", "DBP_mmHg"),
    "tc": ("Body temperature", "°C", "T_degC"),
}
TERMO = {
    "Muito Baixa": "very low", "Baixa": "low", "Normal": "normal", "Alta": "high", "Muito Alta": "very high",
    "Inconsciente": "1 unresponsive", "Responde a Dor": "2 responds to pain", "Responde a Voz": "3 responds to voice",
    "Alerta": "4 alert", "Hiperalerta": "5 hyperalert",
}


def grupo(termo: str) -> str:
    if termo in TERMOS_POSITIVOS:
        return "positive (μ)"
    if termo in TERMOS_NEGATIVOS:
        return "negative (ν)"
    assert termo in TERMOS_NEUTROS
    return "neutral (η)"


def arquivo_1(destino: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Membership functions"
    ws.append(["Additional file 1. Gaussian membership function parameters of OPMER: "
               "m_k(x) = exp(−(x − c_k)² / (2 s_k²))"])
    ws.append([])
    cab = ["Sign", "Unit", "Universe (min)", "Universe (max)", "Universe step", "Linguistic term",
           "Centre c_k", "Spread s_k", "Contributes to", "Aggregation weight"]
    ws.append(cab)
    for chave in ORDEM_SINAIS:
        nome, unidade, _ = SINAL[chave]
        u = UNIVERSOS[chave]
        passo = round(float(u[1] - u[0]), 3)
        for termo, (centro, dispersao) in TERMOS[chave].items():
            ws.append([nome, unidade, round(float(u[0]), 3), round(float(u[-1]), 3), passo, TERMO[termo],
                       centro, dispersao, grupo(termo), PESOS[chave]])
    ws.append([])
    notas = [
        "Raw degrees: μ′, ν′ and η′ are the largest membership among the positive, negative and neutral terms.",
        f"If any negative term has membership above {LIMIAR_CRITICO}, ν′ is increased by {REFORCO_NEGATIVO} (capped at 1).",
        "The three degrees are then divided by their sum, so that μ + ν + η = 1.",
        "Values outside the universe are evaluated at the nearest bound.",
        "Memberships are computed on the discrete universe and linearly interpolated at x.",
        "Source: opmer/nucleo/pfn.py and opmer/nucleo/agregacao.py, OPMER version 2.1.1.",
    ]
    for n in notas:
        ws.append([n])
    ws["A1"].font = Font(bold=True)
    for c in ws[3]:
        c.font = Font(bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, larg in zip("ABCDEFGHIJ", (32, 12, 10, 10, 10, 22, 11, 11, 16, 12)):
        ws.column_dimensions[col].width = larg
    ws.freeze_panes = "A4"
    wb.save(destino)


def arquivo_3(destino: Path) -> None:
    linhas = gerar_simulada.gerar()
    with open(gerar_simulada.SAIDA, encoding="utf-8") as f:
        no_repositorio = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    assert no_repositorio == [{k: float(v) for k, v in r.items()} for r in linhas], \
        "o CSV do repositório não é o que o gerador produz"

    texto = io.StringIO()
    w = csv.writer(texto, lineterminator="\n")
    w.writerow(["patient_id"] + [SINAL[c][2] for c in gerar_simulada.COLUNAS])
    for i, r in enumerate(linhas, 1):
        w.writerow([f"S{i}"] + [r[c] for c in gerar_simulada.COLUNAS])

    leia = (
        "Additional file 3. Simulated cohort of 300 patients (OPMER version 2.1.1)\n\n"
        "simulated_cohort_300.csv: 300 fictitious patients, 60 at each AVPU-H level. No patient is real.\n"
        "Columns: patient_id; AVPU_H (1 unresponsive, 2 responds to pain, 3 responds to voice, 4 alert,\n"
        "5 hyperalert); RR_breaths_min; SpO2_pct; HR_beats_min; SBP_mmHg; DBP_mmHg; T_degC.\n\n"
        "gerar_simulada.py: the generator (Python, fixed seed 2026). Each sign is drawn from a uniform\n"
        "distribution within the range set for each AVPU-H level (FAIXAS in the script); DBP is kept at\n"
        "least 20 mmHg below SBP. Running it again produces exactly the same cohort. In the OPMER\n"
        "repository it writes opmer/dados/amostra_simulada_300.csv with the internal column names\n"
        "snc, fr, sato2, fc, pas, pad, tc (same order as above, without patient_id).\n"
    )
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("simulated_cohort_300.csv", texto.getvalue())
        z.write(Path(gerar_simulada.__file__), "gerar_simulada.py")
        z.writestr("README.txt", leia)


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    arquivo_1(SAIDA / "Additional_file_1.xlsx")
    shutil.copyfile(RAIZ / "analises" / "analise_artigo.py", SAIDA / "Additional_file_2.py")
    arquivo_3(SAIDA / "Additional_file_3.zip")
    for p in sorted(SAIDA.iterdir()):
        print(p.relative_to(RAIZ))


if __name__ == "__main__":
    main()
