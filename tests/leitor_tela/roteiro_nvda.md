# Roteiro de teste com NVDA — OPMER PFS-TOPSIS

O NVDA só roda no Windows. Este roteiro é para uma pessoa testar à mão,
de preferência alguém que use leitor de tela no dia a dia. Os 8 cenários
são os mesmos do teste automático com VoiceOver (`voiceover.py`).

## Preparação

- Windows 10 ou 11, **NVDA 2024 ou mais recente**, voz em português do Brasil.
- Navegador: **Firefox** (principal) e **Chrome** (repetir os cenários 3, 5 e 6).
- No computador do teste, subir o app:
  `python -m opmer --porta 8020` e abrir `http://localhost:8020`.
- Os cenários usam os pacientes do vídeo tutorial, registrados à mão pelo próprio formulário:
  P1 (SNC 4, FR 16, SatO₂ 97, FC 78, PA 120/80, TC 36,8), P2 (cenário 4) e
  P3 (SNC 2, FR 8, SatO₂ 85, FC 45, PA 80/45, TC 34,5). Registre P1 antes do cenário 3
  e P3 depois do cenário 4. (O botão “Carregar 10 pacientes de exemplo”, em Pacientes,
  serve para testes livres, mas muda os códigos e a ordem da fila.)
- Ligar o **Visualizador de fala** do NVDA (menu NVDA › Ferramentas) para copiar o que foi falado.
- Atalhos úteis (modo de navegação): `H` próximo título, `1`–`3` título por nível,
  `D` próximo marco (landmark), `F` próximo campo, `T` próxima tabela,
  `Ctrl+Alt+setas` navegar pela tabela, `NVDA+F7` lista de elementos,
  `Tab` próximo elemento interativo, `NVDA+espaço` alterna modo foco/navegação.

Para cada passo, anote **OK** ou **Falha** e copie a fala quando ela for diferente da esperada.

---

## 1. Tela inicial (`/`)

| Ação | Esperado |
|---|---|
| Carregar a página | Título da aba “Início — OPMER PFS-TOPSIS”; idioma lido em português. |
| `Tab` uma vez | Aparece e é lido o link “Ir para o conteúdo principal”. `Enter` leva ao título H1. |
| `NVDA+F7` › Marcos | banner, navegação “Menu principal”, navegação “Etapas da triagem”, principal, informações de conteúdo (rodapé). |
| `NVDA+F7` › Títulos | H1 “Triagem no pronto-atendimento por sinais vitais e nível de consciência”, depois H2 das seções (“Como usar, em 3 passos”…). Sem saltos de nível. |
| No menu, item da página atual | “Início, página atual” (aria-current="page"). |
| Preferências de leitura | Botão/sumário “Preferências de leitura”, recolhido/expandido. Grupos “Tamanho do texto” (rádios Normal/Grande/Maior) e “Visual” (caixas Alto contraste, Espaçamento ampliado). |

## 2. Formulário vazio (`/pacientes`)

| Ação | Esperado |
|---|---|
| Indicador de etapas | Lista com 3 itens; o atual lido como “etapa atual” (aria-current="step"). |
| `F` até o primeiro campo | Grupo “Consciência”, grupo “Neuroatividade (SNC)”, descrição “Escala AVPU-H. Normal: Alerta.”, rádio “1 — Inconsciente (não responde), 1 de 5”. |
| Setas dentro do grupo de rádios | Muda a opção e lê cada uma; nenhuma vem marcada. |
| `Tab` até “Frequência respiratória (FR)” | “Grupo Respiração, Frequência respiratória (FR), editar, Em respirações por minuto. Normal: 12 a 20 rpm. Aceito: 0 a 50.” A unidade “rpm” **não** é lida de novo (aria-hidden). |
| Repetir nos demais campos | Cada campo tem rótulo, unidade, faixa normal e faixa aceita; temperatura no grupo “Temperatura”. |
| Botão final | “Salvar paciente, botão”. |

## 3. Envio com erros

Preencher: deixar SNC em branco, FR `16a`, SatO₂ `130`, FC `78`, PAS `120`, PAD `80`, TC vazio. Acionar “Salvar paciente”.

| Ação | Esperado |
|---|---|
| Logo após o envio | O foco vai para a caixa de erros e o NVDA lê, **sem o usuário mover nada**: “Corrija 4 campos para salvar” e a lista de erros (role="alert"). |
| `Tab` dentro da caixa | Cada erro é um link; `Enter` leva o foco ao campo correspondente. |
| No campo FR | “Frequência respiratória (FR), editar, inválido, … Erro: …mensagem…”. Valor `16a` continua no campo. |
| No grupo SNC | A mensagem de erro do grupo é lida junto com a descrição. |
| Valores já digitados | FC, PAS e PAD continuam preenchidos (nada se perde). |

## 4. Envio correto

Preencher P2: SNC 5, FR 28, SatO₂ 95, FC 130, PAS 180, PAD 110, TC 39,5 (com vírgula). Salvar.

| Ação | Esperado |
|---|---|
| Após salvar | Mensagem “Paciente P2 registrado.” anunciada automaticamente (região role="status"), sem roubar o foco. |
| `T` até a lista | Tabela de pacientes registrados com cabeçalhos de coluna; links “Corrigir P2” e “Excluir P2” (o código é lido, mesmo não aparecendo na tela). |
| Menu | “Pacientes (2 registrados)”. Legenda da tabela: “2 pacientes, em ordem de registro”. |

## 5. Fila de prioridade (`/fila`, com 3 pacientes)

| Ação | Esperado |
|---|---|
| Primeiro parágrafo | “Atender primeiro: P2 — estado geral muito crítico, risco moderado.” |
| `T` | Tabela “Ordem de atendimento de 3 pacientes: a posição 1 é a mais urgente”, 6 colunas, 4 linhas. |
| `Ctrl+Alt+↓` e `Ctrl+Alt+→` | Ao mudar de célula o NVDA lê o cabeçalho da coluna (“Risco de piora ν”) e da linha (o código do paciente). |
| Link do paciente | “P2, ver detalhes, link”. |
| Coluna Csi | Abreviatura com título “Coeficiente de proximidade relativa”. |
| Botões | “Baixar a fila em CSV” e “Ver mapa de dispersão”. |
| Recolhíveis | “Como ler esta fila” e “Pontos de referência deste grupo (SIP e SIN)”, lidos como recolhidos; ao expandir, o conteúdo é lido. |

## 6. Detalhe do paciente (`/fila/P3`)

| Ação | Esperado |
|---|---|
| H1 | “Paciente P3 — 2º na fila de 3”. Link “Corrigir os sinais de P3”. |
| Resumo | Lista de definições: estado geral, risco, incerteza, cada um com explicação em palavras. |
| `T` | Tabela “Valor de cada sinal e seu número fuzzy (μ normal, ν crítico, η incerto)”; cabeçalhos de linha = nome do sinal. |
| Letras gregas | Verificar como o NVDA lê μ, ν e η (“mi”, “ni”, “eta”). Se ler errado ou pular, anotar. |
| Navegação no fim | Marco “Outros pacientes da fila” com links anterior/próximo. |

## 7. Mapa de dispersão (`/mapa`)

| Ação | Esperado |
|---|---|
| Gráfico | Lido como **uma** imagem (role="img") com título e descrição; o NVDA não entra em cada traço do SVG. |
| Legenda da figura | Explica os eixos (D+ horizontal, D− vertical). |
| Tabela alternativa | “Dados do mapa, na ordem da fila”, com Posição, Paciente, D+, D− e Csi. Todos os pontos do gráfico estão na tabela. |

## 8. Confirmação de exclusão (`/pacientes/P2/excluir`)

| Ação | Esperado |
|---|---|
| Carregar | Página própria (sem janela modal). H1 “Excluir o paciente P2?” e texto explicando que não pode ser desfeito. |
| `Tab` | “Sim, excluir P2, botão”, depois “Não, voltar, link”. |
| Acionar “Não, voltar” | Volta à lista sem apagar nada. |
| Acionar “Sim, excluir P2” | Mensagem de confirmação anunciada; a fila é recalculada. |

---

## Verificações gerais (em todas as páginas)

- [ ] O foco nunca some nem fica preso; `Shift+Tab` volta na ordem esperada.
- [ ] O contorno de foco aparece em todos os elementos (para quem testa olhando a tela).
- [ ] Com o **Alto contraste** do Windows ligado, botões e campos continuam visíveis.
- [ ] Com zoom de 200 % no navegador, nada é cortado e não há rolagem horizontal (exceto as tabelas, que rolam dentro de uma região com nome).
- [ ] Nenhuma animação ou mudança automática de página.

## Registro do resultado

| Cenário | Firefox + NVDA | Chrome + NVDA | Observações |
|---|---|---|---|
| 1. Tela inicial | | | |
| 2. Formulário vazio | | | |
| 3. Envio com erros | | | |
| 4. Envio correto | | | |
| 5. Fila | | | |
| 6. Detalhe | | | |
| 7. Mapa | | | |
| 8. Exclusão | | | |

Versão do NVDA: ______  Navegadores: ______  Data: ______  Testador(a): ______
