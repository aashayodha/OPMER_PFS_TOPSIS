# Histórico de versões

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões seguem o
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [2.3.2] — 2026-12-25

### Corrigido
- Peso da temperatura corporal: 0,0067, como publicado no SBPO 2025
  (doi 10.59254/sbpo-2025-212614), no lugar de 0,0087. Os sete pesos agora somam exatamente 1. Na
  amostra de 300 pacientes, a mudança máxima foi de 0,0011 no Csi e de 2 posições na fila; os sinais de
  alarme não mudam.

## [2.3.1] — 2026-12-25

### Adicionado
- `LICENSE.txt`: cópia da licença MIT com o nome de arquivo exigido por revistas científicas. O conteúdo
  é igual ao de `LICENSE`. O cálculo e a interface não mudam.

## [2.3.0] — 2026-12-25

### Segurança do paciente
- Um paciente com sinal de alarme não recebe mais rótulo tranquilizador: estado geral "normal" ou
  "próximo dos limites normais" e risco "baixo" ou "muito baixo" dão lugar a um aviso. Os números
  (μ, ν, η e Csi), os pesos e a ordem da fila não mudam.
- A página da fila mostra os sinais de alarme mesmo com um só paciente ou com pacientes idênticos.
- Faixas aceitas mais largas, para que valores extremos não deixem o paciente fora da fila:
  frequência respiratória até 100 rpm, pressão diastólica até 200 mmHg e temperatura de 20 a 45 °C.
  O que passa da faixa do modelo é avaliado no limite dele, com aviso na tela.

### Adicionado
- `README.en.md`: documentação em inglês, com um exemplo de uso do cálculo em Python e um glossário
  dos nomes em português usados no código.
- Número do registro do programa no INPI (BR512026012772-6, versão 2.2.0) no rodapé, na página
  Autores, no README e no `CITATION.cff`, nos oito idiomas da interface.
- Página **Tutorial em vídeo** (menu e página inicial): vídeo narrado de cerca de 11 minutos, com
  legendas, capa, transcrição completa e link para baixar. O vídeo é servido pelo próprio
  aplicativo, sem serviços de terceiros. `tutorial/gerar_video.py` passa a gerar também as
  legendas WebVTT, a capa e a transcrição e a copiá-las para `opmer/web/static/video`.
- Tutorial em vídeo atualizado: sinais de alarme (com exemplo de alarme que muda a ordem da fila),
  troca de idioma e exemplo com 300 pacientes simulados.
- `docs/inpi`: pacote do pedido de registro no INPI da versão 2.2.0 (código-fonte em ZIP, resumos
  hash SHA-512 e SHA-256, descrição técnica e passo a passo).

## [2.2.0] — 2026-12-06

### Adicionado
- `analises/analise_artigo.py`: reproduz os resultados do artigo com a amostra simulada (posição por
  nível HAVPU, comparação com o NEWS2, sensibilidade aos pesos e exemplo de diluição de um sinal
  crítico). Rode com `python -m analises.analise_artigo`.
- `analises/arquivos_adicionais.py`: gera os Additional files 1 a 3 do artigo em
  `docs/artigo/additional_files` (parâmetros das funções de pertinência, script de análise e coorte
  simulada com o gerador), lendo os valores direto do código.

### Alterado
- A escala de nível de consciência passa a se chamar **AVPU-H** (antes HAVPU) em todas as telas, nas
  oito traduções e na documentação, como no artigo.
- A página inicial informa o significado do nome: OPMER, *Older Patient Monitoring Emergency Response*.
- Página Autores: nova biografia e nova foto de Marcos dos Santos, nas oito línguas.
- Rodapé: logotipos oficiais da UFF, do Programa de Pós-Graduação em Engenharia de Produção da UFF e
  da CAPES, numa linha de três colunas iguais, com texto alternativo, links e aviso de que não
  indicam endosso ao uso clínico.
- Os endereços de CSS, JavaScript e imagens levam a data do arquivo (`?v=`), para o navegador
  buscar a versão nova depois de cada atualização.

## [2.1.1] — 2026-12-03

### Segurança
- Limite de tentativas: o painel bloqueia a origem após 5 senhas erradas em 15 minutos, e a pesquisa
  aceita no máximo 5 respostas por hora da mesma origem (resumo irreversível do IP, só em memória).
- Em produção (`OPMER_HTTPS=1`), a aplicação não inicia sem `OPMER_CHAVE_SECRETA`.
- Senhas com acentos no painel não causam mais erro.

### Corrigido
- O rodapé dizia "uso acadêmico permitido com citação", em conflito com a licença MIT; agora informa a
  licença MIT e traz o link para o código-fonte.

## [2.1.0] — 2026-12-03

### Adicionado
- **Sinais de alarme** (regra de segurança baseada no NEWS2): pacientes com qualquer sinal de alarme
  vão para o início da fila; a posição só pelo Csi continua visível.
- **Pesquisa de satisfação anônima e voluntária** (satisfação geral + escala SUS), com convite não modal
  depois do uso.
- **Métricas de uso anônimas** (contagens por dia, sem IP nem identificador) e **painel dos autores**
  protegido por senha, com exportação em CSV.
- Página **Privacidade**.
- **Exemplo com 300 pacientes simulados** (60 por nível de consciência), meramente ilustrativo.
- Mapa de dispersão interativo (clique ou teclado), com cores seguras para daltonismo (RdYlBu).
- Oito idiomas: português (padrão), inglês, italiano, espanhol, francês, russo, árabe e chinês.
- Seções sobre classificação regulatória (SaMD), aprovação ética, apoio CAPES e ferramentas usadas
  na construção (Google Colab, Flask, Claude Code).
- Arquivos para publicação: `wsgi.py`, `Dockerfile`, guia em `docs/PUBLICAR.md`.

### Alterado
- Interface refeita em **Flask** (antes Streamlit), acessível segundo a WCAG 2.2 AA; o cálculo
  continua todo em Python, em `opmer/nucleo`.

### Removido
- Amostra de pacientes reais e o aplicativo Streamlit antigo (ficam no repositório anterior).

## [2.0.0] — 2025
- Primeira versão pública em Streamlit.
