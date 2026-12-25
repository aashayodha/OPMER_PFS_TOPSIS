# OPMER PFS-TOPSIS

**Português** · [English](README.en.md)

**Triagem no pronto-atendimento por sinais vitais e nível de consciência**

[![Testes](https://github.com/aashayodha/OPMER_PFS_TOPSIS/actions/workflows/testes.yml/badge.svg)](https://github.com/aashayodha/OPMER_PFS_TOPSIS/actions/workflows/testes.yml)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![WCAG 2.2 AA](https://img.shields.io/badge/WCAG-2.2%20AA-green.svg)

Software como dispositivo médico (**SaMD**) **didático** que ordena os pacientes do
pronto-atendimento do mais grave ao menos grave, a partir dos **sinais vitais e do nível de
consciência** (escala AVPU-H; frequência respiratória, saturação de oxigênio, frequência cardíaca,
pressão arterial sistólica e diastólica e temperatura), pelo método híbrido **PFS-TOPSIS**
(números fuzzy de imagem + TOPSIS), com uma **regra de segurança** baseada no NEWS2.

> ⚠️ **Ferramenta didática, para ensino e pesquisa.** Não foi notificada nem registrada na Anvisa
> e não deve ser usada para decidir o atendimento de pacientes reais. Não substitui o julgamento
> clínico.

## Funcionalidades

- Registro, correção e exclusão de pacientes, com validação clara de cada campo.
- **Fila de prioridade** pelo coeficiente de proximidade (Csi), com análise detalhada de cada paciente.
- **Sinais de alarme** (valores com pontuação máxima no NEWS2) levam o paciente ao início da fila.
- **Mapa de dispersão interativo** (mouse e teclado), com cores seguras para daltonismo.
- Exemplo com **300 pacientes simulados** (60 por nível de consciência), meramente ilustrativo.
- Exportação da fila em CSV.
- **Oito idiomas:** português (padrão), inglês, italiano, espanhol, francês, russo, árabe (RTL) e chinês.
- **Acessível:** WCAG 2.2 AA, sem janelas modais, funciona sem JavaScript, testada com leitores de tela.
- **Métricas de uso e pesquisa de satisfação anônimas** (escala SUS), com painel para os autores.

## Como funciona o cálculo

| Etapa | O que faz | Código |
|---|---|---|
| 1 | Cada sinal vira um número fuzzy de imagem (μ, ν, η) | `opmer/nucleo/pfn.py` |
| 2 | Pesos MPSI-MARA e agregação ponderada | `opmer/nucleo/agregacao.py` |
| 3 | Soluções ideais (SIP e SIN), distâncias D+ e D− | `opmer/nucleo/topsis.py` |
| 4 | Coeficiente Csi = D− / (D+ + D−) e ordenação | `opmer/nucleo/topsis.py` |
| + | Sinais de alarme (NEWS2) | `opmer/nucleo/alertas.py` |

A explicação completa está na página **Como funciona** do próprio aplicativo.

## Executar no seu computador

Requisitos: Python 3.10 ou mais recente.

```bash
git clone https://github.com/aashayodha/OPMER_PFS_TOPSIS.git
cd OPMER_PFS_TOPSIS
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m opmer                        # abre em http://127.0.0.1:8000
```

Testes (inclui a equivalência com o algoritmo original, acessibilidade, contraste e traduções):

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Publicar na web

Veja o guia passo a passo em [`docs/PUBLICAR.md`](docs/PUBLICAR.md) (PythonAnywhere gratuito ou
Docker). As configurações ficam em variáveis de ambiente; o modelo está em [`.env.exemplo`](.env.exemplo).

## Métricas de uso e pesquisa de satisfação

- **Métricas:** só contagens por dia (visitas, páginas, idioma e ações). Nada de IP, navegador,
  horário exato, identificador ou serviço de terceiros; "Do Not Track" e "Global Privacy Control"
  são respeitados.
- **Pesquisa:** anônima, voluntária e com todas as perguntas opcionais — satisfação geral e as dez
  afirmações da *System Usability Scale* (SUS). Um convite discreto, não modal, aparece depois que a
  pessoa usa a ferramenta; o link "Avaliar a ferramenta" fica sempre no menu.
- **Painel dos autores:** `/painel`, protegido pela senha `OPMER_PAINEL_SENHA`, com download em CSV.

Detalhes na página **Privacidade** do aplicativo e em `opmer/web/metricas.py`.

## Estrutura do projeto

```
opmer/
├── nucleo/        Toda a lógica, em Python puro (sem depender da interface)
├── dados/         Amostra simulada de 300 pacientes e o script que a gera
└── web/           Interface Flask: rotas, páginas, estilo, traduções, métricas e pesquisa
tests/             Testes automatizados (pytest) e roteiro de teste com leitores de tela
tutorial/          Scripts que geram o vídeo tutorial narrado
docs/              Guia de publicação
wsgi.py            Ponto de entrada para servidores de produção
Dockerfile         Imagem para publicação com Docker
```

## Ética e financiamento

O teste da ferramenta foi aprovado pelo Comitê de Ética em Pesquisa (CAAE 85840625.2.0000.8114;
parecer nº 7.344.868, de 24 de janeiro de 2025). O presente trabalho foi realizado com apoio da
Coordenação de Aperfeiçoamento de Pessoal de Nível Superior – Brasil (CAPES) – Código de
Financiamento 001.

## Como o software foi construído

O modelo PFS-TOPSIS foi desenvolvido em Python no **Google Colaboratory**. A aplicação web foi
criada com o **Claude Code** (Anthropic), com interface em **Flask** e **Jinja** (substituindo a
versão anterior em Streamlit), e o **Claude** foi usado como apoio na revisão do código e nos testes
de acessibilidade. Os autores revisaram o código, os textos e os resultados.

## Como citar

> Silva, A. S. da, Santos, M. dos, & Gomes, C. F. S. (2026). *OPMER PFS-TOPSIS: triagem no
> pronto-atendimento por sinais vitais e nível de consciência* (versão 2.3.2) [software].
> https://github.com/aashayodha/OPMER_PFS_TOPSIS

Os metadados de citação estão em [`CITATION.cff`](CITATION.cff) (o GitHub mostra o botão
"Cite this repository").

## Contribuir

Leia [`CONTRIBUTING.md`](CONTRIBUTING.md) e o [Código de conduta](CODE_OF_CONDUCT.md). Para relatar
falhas de segurança, veja [`SECURITY.md`](SECURITY.md). O histórico de versões está em
[`CHANGELOG.md`](CHANGELOG.md).

## Licença

[MIT](LICENSE) © 2025-2026 Antonio Sergio da Silva, Marcos dos Santos e Carlos Francisco Simões Gomes.

Programa de computador registrado no INPI sob o nº BR512026012772-6 (versão 2.2.0), com certificado de
22/12/2026. O registro não equivale a autorização da Anvisa para uso clínico.
