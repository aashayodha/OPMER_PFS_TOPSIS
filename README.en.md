# OPMER PFS-TOPSIS

[Português](README.md) · **English**

**Emergency triage by vital signs and level of consciousness**

[![Tests](https://github.com/aashayodha/OPMER_PFS_TOPSIS/actions/workflows/testes.yml/badge.svg)](https://github.com/aashayodha/OPMER_PFS_TOPSIS/actions/workflows/testes.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![WCAG 2.2 AA](https://img.shields.io/badge/WCAG-2.2%20AA-green.svg)

OPMER (*Older Patient Monitoring Emergency Response*) is open-source web software that ranks a group
of emergency patients from most to least urgent. It uses seven routine signs: level of consciousness
(AVPU-H scale), respiratory rate, oxygen saturation, heart rate, systolic and diastolic blood
pressure, and temperature. The ranking combines picture fuzzy sets with TOPSIS (**PFS-TOPSIS**) and
adds a **safety rule** based on NEWS2.

> ⚠️ **Teaching tool, for education and research.** It has not been notified to or registered with
> Anvisa, the Brazilian health regulator, and must not be used to make decisions about real patients.
> It does not replace clinical judgement.

**Try it online:** <https://ansesi.pythonanywhere.com> (choose the language at the top of the page).

## Features

- Add, correct and delete patients, with clear validation of every field.
- **Priority queue** by closeness coefficient (Csi, ξ), with a detailed analysis of each patient.
- **Warning signs** (values that score the maximum in NEWS2) move the patient to the front of the queue.
  Such a patient never receives a reassuring label.
- **Interactive scatter map** (mouse and keyboard) with colour-blind-safe colours.
- Example with **300 simulated patients** (60 per level of consciousness), for illustration only.
- CSV export of the queue.
- **Eight languages:** Portuguese (default), English, Italian, Spanish, French, Russian, Arabic (RTL)
  and Chinese. The translations were produced automatically from Portuguese.
- **Accessible:** designed for WCAG 2.2 AA, no modal windows, works without JavaScript, tested with
  screen readers.
- **Anonymous usage metrics and satisfaction survey** (SUS), with a dashboard for the authors.

## How the calculation works

| Step | What it does | Code |
|---|---|---|
| 1 | Turns each sign into a picture fuzzy number (μ, ν, η) | `opmer/nucleo/pfn.py` |
| 2 | Combines the signs with the MPSI-MARA weights | `opmer/nucleo/agregacao.py` |
| 3 | Finds the ideal solutions (PIS and NIS) and the distances D+ and D− | `opmer/nucleo/topsis.py` |
| 4 | Computes Csi = D− / (D+ + D−) and ranks the patients | `opmer/nucleo/topsis.py` |
| + | Applies the warning signs (NEWS2) | `opmer/nucleo/alertas.py` |

A **lower** Csi means a **more urgent** patient. The ranking is relative to the current group, so it
changes when a patient is added, corrected or removed. The **How it works** page of the application
gives the full explanation.

## Run it on your computer

Requirement: Python 3.10 or later.

```bash
git clone https://github.com/aashayodha/OPMER_PFS_TOPSIS.git
cd OPMER_PFS_TOPSIS
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m opmer                        # opens at http://127.0.0.1:8000
```

## Use the calculation in Python

The core does not depend on the web interface:

```python
from opmer.nucleo.avaliacao import avaliar
from opmer.nucleo.paciente import Paciente

# id, AVPU-H, RR, SpO2, HR, SBP, DBP, temperature
group = [
    Paciente("A", 4, 16, 84,  80, 120, 75, 36.8),
    Paciente("B", 5, 24, 95, 118, 165, 95, 37.5),
    Paciente("C", 4, 16, 98,  76, 118, 74, 36.7),
    Paciente("D", 3, 20, 94,  96, 140, 85, 37.2),
]
for r in avaliar(group).resultados:
    print(r.posicao, r.paciente.id, f"{r.csi:.3f}", r.posicao_csi, bool(r.alertas))
```

Output (final rank, patient, Csi, rank by Csi alone, warning sign):

```
1 D 0.244 2 True
2 A 0.993 3 True
3 B 0.000 1 False
4 C 0.997 4 False
```

### Glossary of Portuguese names in the code

| Name | Meaning |
|---|---|
| `nucleo` | core (calculation) |
| `Paciente`, `avaliar`, `resultados` | patient, evaluate, results |
| `snc` | level of consciousness, AVPU-H: 1 unresponsive, 2 responds to pain, 3 responds to voice, 4 alert, 5 hyperalert |
| `fr`, `sato2`, `fc` | respiratory rate, oxygen saturation, heart rate |
| `pas`, `pad`, `tc` | systolic pressure, diastolic pressure, body temperature |
| `posicao`, `posicao_csi` | final rank, rank by Csi alone |
| `alertas` | warning signs |
| `estado_geral`, `risco`, `incerteza` | overall state, risk of deterioration, uncertainty |

## Tests and reproducibility

The tests cover the equivalence with the original algorithm, accessibility, contrast and translations:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

To reproduce the simulation results (queue position by level of consciousness, comparison with NEWS2
and sensitivity to the weights):

```bash
python -m analises.analise_artigo
```

## Publish it on the web

See the step-by-step guide in [`docs/PUBLICAR.md`](docs/PUBLICAR.md) (in Portuguese; free PythonAnywhere
account or Docker). Settings are environment variables; the template is [`.env.exemplo`](.env.exemplo).

## Privacy

- **Metrics:** daily counts only (visits, pages, language and actions). No IP address, browser, exact
  time, identifier or third-party service. "Do Not Track" and "Global Privacy Control" are respected.
- **Survey:** anonymous and voluntary, with every question optional.
- **Vital signs:** kept only in the server's memory during the session; never written to disk.

## Project structure

```
opmer/
├── nucleo/        All the calculation, in plain Python (independent of the interface)
├── dados/         Simulated sample of 300 patients and the script that generates it
└── web/           Flask interface: routes, pages, style, translations, metrics and survey
analises/          Scripts that reproduce the article's results
tests/             Automated tests (pytest) and a screen-reader test script
tutorial/          Scripts that generate the narrated video tutorial
docs/              Publishing guide and supporting documents
wsgi.py            Entry point for production servers
Dockerfile         Image for publishing with Docker
```

## Ethics and funding

The testing of the tool was approved by the Research Ethics Committee (CAAE 85840625.2.0000.8114;
opinion no. 7.344.868, 24 January 2025). This study was financed in part by the Coordenação de
Aperfeiçoamento de Pessoal de Nível Superior – Brasil (CAPES) – Finance Code 001.

## How the software was built

The PFS-TOPSIS model was developed in Python on **Google Colaboratory**. The web application was
created with **Claude Code** (Anthropic), using **Flask** and **Jinja** in place of the earlier Streamlit
version. **Claude** supported code review and accessibility testing. The authors reviewed the code,
the texts and the results.

## How to cite

> Silva, A. S. da, Santos, M. dos, & Gomes, C. F. S. (2026). *OPMER PFS-TOPSIS: triagem no
> pronto-atendimento por sinais vitais e nível de consciência* (version 2.3.0) [software].
> https://github.com/aashayodha/OPMER_PFS_TOPSIS

Citation metadata are in [`CITATION.cff`](CITATION.cff) (GitHub shows a "Cite this repository" button).

## Contributing

Questions and suggestions are welcome in English or Portuguese as
[issues](https://github.com/aashayodha/OPMER_PFS_TOPSIS/issues). See also
[`CONTRIBUTING.md`](CONTRIBUTING.md), the [code of conduct](CODE_OF_CONDUCT.md),
[`SECURITY.md`](SECURITY.md) and the [`CHANGELOG.md`](CHANGELOG.md) (in Portuguese).

## License

[MIT](LICENSE) © 2025-2026 Antonio Sergio da Silva, Marcos dos Santos and Carlos Francisco Simões Gomes.

Version 2.2.0 is registered as a computer program with INPI, the Brazilian industrial property office
(no. BR512026012772-6, certificate of 22 December 2026). This registration is not an Anvisa
authorisation for clinical use.
