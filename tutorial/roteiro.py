"""Roteiro do vídeo tutorial.

Cada cena tem um título (mostrado no alto do vídeo) e uma lista de falas.
Cada fala tem:
  - texto: o que aparece na legenda (grafia correta);
  - tela: o que aparece na imagem (ver captura.py);
  - foco: seletor CSS da região da página mostrada;
  - destaque: seletor CSS do elemento contornado em amarelo (opcional).
A pronúncia de siglas é ajustada em PRONUNCIA, só para a voz.

Pacientes de demonstração (valores reais calculados pelo núcleo):
  P1 normal         SNC 4, FR 16, SatO2 97, FC 78,  PA 120/80,  TC 36,8
  P2 acima do normal SNC 5, FR 28, SatO2 95, FC 130, PA 180/110, TC 39,5
  P3 abaixo do normal SNC 2, FR 8,  SatO2 85, FC 45,  PA 80/45,   TC 34,5
Resultado: 1º P2 (Csi 0,15), 2º P3 (Csi 0,20), 3º P1 (Csi 1,00).
P2 e P3 têm sinais de alarme (NEWS2); a ordem entre eles segue o Csi.

Grupo ALARME (só para a cena dos sinais de alarme):
  P1 normal; P2 só com SatO2 91 % (sinal de alarme); P3 moderadamente alterado, sem alarme.
Pelo Csi, P2 ficaria em 3º (Csi 1,00); o sinal de alarme o leva ao 1º lugar.
"""

P1 = dict(snc=4, fr=16, sato2=97, fc=78, pas=120, pad=80, tc="36,8")
P2 = dict(snc=5, fr=28, sato2=95, fc=130, pas=180, pad=110, tc="39,5")
P3 = dict(snc=2, fr=8, sato2=85, fc=45, pas=80, pad=45, tc="34,5")
SAT91 = dict(snc=4, fr=16, sato2=91, fc=80, pas=122, pad=78, tc="36,9")
MODERADO = dict(snc=4, fr=22, sato2=94, fc=118, pas=104, pad=66, tc="38,6")
ERRO = dict(snc=4, fr="16a", sato2=130, fc=78, pas=120, pad=80, tc="")

# Ajustes de pronúncia (só para a voz Luciana).
PRONUNCIA = {
    "OPMER PFS-TOPSIS": "Ópmer, pê éfe ésse tópsis",
    "AVPU-H": "agá, á, vê, pê, u",
    "Csi": "cê ésse í",
    "CSV": "cê ésse vê",
    "SatO₂": "saturação",
    "P1": "pê um", "P2": "pê dois", "P3": "pê três",
    "36,8": "trinta e seis vírgula oito",
    "39,5": "trinta e nove e meio",
    "34,5": "trinta e quatro e meio",
    "0,15": "zero vírgula quinze",
    "0,20": "zero vírgula vinte",
    "0,57": "zero vírgula cinquenta e sete",
    "0,88": "zero vírgula oitenta e oito",
    "1,00": "um",
    "NEWS2": "níus dois",
    "91 por cento": "noventa e um por cento",
    "120 por 80": "cento e vinte por oitenta",
    "180 por 110": "cento e oitenta por cento e dez",
    "80 por 45": "oitenta por quarenta e cinco",
    "°C": " graus",
    "mmHg": "milímetros de mercúrio",
}

# Estados da sessão usados nas capturas
VAZIO = []
UM = [P1]
TRES = [P1, P2, P3]
ALARME = [P1, SAT91, MODERADO]


def tela(url, pacientes=TRES, **extra):
    return dict(url=url, pacientes=pacientes, **extra)


CENAS = [
    {
        "titulo": "Tutorial: triagem no pronto-atendimento com OPMER PFS-TOPSIS",
        "falas": [
            ("Olá! Neste vídeo você vai aprender, passo a passo, a usar a ferramenta OPMER PFS-TOPSIS.",
             "capa", None, None),
            ("Ela ajuda a organizar a fila do pronto atendimento, mostrando quem precisa ser atendido primeiro, a partir dos sinais vitais e do nível de consciência.",
             "capa", None, None),
            ("Vamos usar três pacientes de exemplo: um com sinais normais, um com sinais acima do normal e um com sinais abaixo do normal.",
             "capa", None, None),
            ("Lembre-se: a ferramenta é um apoio à decisão. Ela não substitui o seu julgamento clínico.",
             "capa", None, None),
        ],
    },
    {
        "titulo": "Passo 1 · Conhecer a tela",
        "falas": [
            ("Esta é a tela inicial. O menu fica sempre no mesmo lugar, no alto de todas as páginas.",
             tela("/", VAZIO), ".topo, .menu, main h1", ".menu ul"),
            ("Em Preferências de leitura, você pode aumentar o texto, ativar o alto contraste ou deixar o texto mais espaçado.",
             tela("/", VAZIO, prefs=True), ".topo, .menu", "#preferencias"),
            ("Em Idioma, você escolhe uma das oito línguas da ferramenta, entre elas inglês, espanhol, francês, árabe e chinês.",
             tela("/", VAZIO, idiomas=True), ".topo, .menu", None),
            ("A tela inicial resume o uso em três passos: registrar os sinais vitais, ver a fila de prioridade e analisar cada paciente.",
             tela("/", VAZIO), ".passos", ".passos"),
        ],
    },
    {
        "titulo": "Passo 2 · O formulário de sinais vitais",
        "falas": [
            ("Para começar, clique em Pacientes, no menu.",
             tela("/pacientes", VAZIO), ".topo, .menu, .etapas", '.menu a[href="/pacientes"]'),
            ("Logo abaixo do menu, um indicador mostra em que etapa da triagem você está.",
             tela("/pacientes", VAZIO), ".menu, .etapas, main h1", ".etapas"),
            ("Não é preciso digitar o nome do paciente. Cada um recebe um código automático, como P1, P2 e P3. Isso protege a identidade da pessoa.",
             tela("/pacientes", VAZIO), "main h1, #novo, #novo + p", "#novo + p"),
            ("O formulário é dividido por partes do corpo: consciência, respiração, circulação e temperatura.",
             tela("/pacientes", VAZIO), ".grupo:nth-of-type(1), .grupo:nth-of-type(2)", None),
            ("Em consciência, escolha o nível na escala AVPU-H: de 1, inconsciente, até 5, hiperalerta. O normal é o nível 4, alerta.",
             tela("/pacientes", VAZIO), ".grupo:nth-of-type(1)", "#campo-snc .opcoes"),
            ("Nos outros campos, digite o valor medido. Abaixo de cada nome aparecem a unidade, a faixa normal e os valores aceitos.",
             tela("/pacientes", VAZIO), ".grupo:nth-of-type(2)", "#ajuda-fr"),
            ("Nos decimais, você pode usar vírgula ou ponto, por exemplo: 36,8 °C.",
             tela("/pacientes", VAZIO), ".grupo:nth-of-type(4)", "#campo-tc"),
        ],
    },
    {
        "titulo": "Passo 3 · Paciente com sinais normais",
        "falas": [
            ("Vamos registrar o primeiro paciente, com sinais normais.",
             tela("/pacientes", VAZIO, preencher=P1), ".grupo:nth-of-type(1), .grupo:nth-of-type(2)", "#campo-snc .opcao:nth-of-type(4)"),
            ("Ele está alerta, respira 16 vezes por minuto e tem saturação de 97 por cento.",
             tela("/pacientes", VAZIO, preencher=P1), ".grupo:nth-of-type(1), .grupo:nth-of-type(2)", ".grupo:nth-of-type(2)"),
            ("A frequência cardíaca é 78, a pressão é 120 por 80 e a temperatura é 36,8 °C.",
             tela("/pacientes", VAZIO, preencher=P1), ".grupo:nth-of-type(3), .grupo:nth-of-type(4)", ".grupo:nth-of-type(3)"),
            ("Confira os valores e clique em Salvar paciente.",
             tela("/pacientes", VAZIO, preencher=P1), ".grupo:nth-of-type(4), .form-sinais .acoes", ".form-sinais .acoes button"),
            ("Pronto: aparece a mensagem de confirmação, e o paciente P1 entra na lista de pacientes registrados.",
             tela("/pacientes", UM, aviso="Paciente P1 registrado."), ".avisos, .etapas", ".avisos"),
            ("A lista fica mais abaixo, na mesma página.",
             tela("/pacientes", UM), "#lista-pacientes", "#lista-pacientes table"),
        ],
    },
    {
        "titulo": "Passo 4 · Paciente com sinais acima do normal",
        "falas": [
            ("Agora, um paciente com sinais acima do normal.",
             tela("/pacientes", UM, preencher=P2), ".grupo:nth-of-type(1), .grupo:nth-of-type(2)", "#campo-snc .opcao:nth-of-type(5)"),
            ("Ele está agitado, hiperalerta, nível 5. Respira 28 vezes por minuto e a saturação está em 95 por cento.",
             tela("/pacientes", UM, preencher=P2), ".grupo:nth-of-type(1), .grupo:nth-of-type(2)", ".grupo:nth-of-type(2)"),
            ("O coração bate 130 vezes por minuto, a pressão está em 180 por 110 e ele tem febre de 39,5 °C.",
             tela("/pacientes", UM, preencher=P2), ".grupo:nth-of-type(3), .grupo:nth-of-type(4)", ".grupo:nth-of-type(3), .grupo:nth-of-type(4)"),
            ("Salvamos, e ele se torna o paciente P2.",
             tela("/pacientes", [P1, P2], aviso="Paciente P2 registrado."), ".avisos, .etapas", ".avisos"),
        ],
    },
    {
        "titulo": "Passo 5 · Paciente com sinais abaixo do normal",
        "falas": [
            ("O terceiro paciente tem sinais abaixo do normal.",
             tela("/pacientes", [P1, P2], preencher=P3), ".grupo:nth-of-type(1), .grupo:nth-of-type(2)", "#campo-snc .opcao:nth-of-type(2)"),
            ("Ele só responde à dor, nível 2. Respira apenas 8 vezes por minuto e a saturação caiu para 85 por cento.",
             tela("/pacientes", [P1, P2], preencher=P3), ".grupo:nth-of-type(1), .grupo:nth-of-type(2)", ".grupo:nth-of-type(2)"),
            ("O coração bate 45 vezes por minuto, a pressão está em 80 por 45 e a temperatura é de 34,5 °C: hipotermia.",
             tela("/pacientes", [P1, P2], preencher=P3), ".grupo:nth-of-type(3), .grupo:nth-of-type(4)", ".grupo:nth-of-type(3), .grupo:nth-of-type(4)"),
            ("Salvamos: este é o paciente P3. Agora temos três pacientes na lista.",
             tela("/pacientes", TRES), "#lista-pacientes", "#lista-pacientes tbody"),
        ],
    },
    {
        "titulo": "Passo 6 · Erros de digitação, correção e exclusão",
        "falas": [
            ("E se você digitar algo errado? A ferramenta não salva e mostra, no topo, uma caixa com cada problema.",
             tela("/pacientes", TRES, erro=ERRO), ".etapas, #novo, .resumo-erros", ".resumo-erros"),
            ("Cada item é um link que leva direto ao campo. O campo com erro fica marcado e explica o que corrigir.",
             tela("/pacientes", TRES, erro=ERRO), ".grupo:nth-of-type(2)", ".campo--erro"),
            ("E o que você já tinha digitado não se perde.",
             tela("/pacientes", TRES, erro=ERRO), ".grupo:nth-of-type(3), .grupo:nth-of-type(4)", ".grupo:nth-of-type(3)"),
            ("Para corrigir um paciente já salvo, use o link Corrigir, na lista. Para apagar, use Excluir.",
             tela("/pacientes", TRES), "#lista-pacientes", "#lista-pacientes tbody tr:first-child .acoes-linha"),
            ("Antes de excluir, a ferramenta sempre pede confirmação, em uma página própria.",
             tela("/pacientes/P2/excluir", TRES), ".menu, main", "main form"),
        ],
    },
    {
        "titulo": "Passo 7 · A fila de prioridade",
        "falas": [
            ("Agora vem a parte mais importante: clique em Fila de prioridade.",
             tela("/fila", TRES), ".menu, .etapas, main h1, .lead", '.menu a[href="/fila"]'),
            ("A primeira frase já diz quem atender primeiro. Neste exemplo, o paciente P2.",
             tela("/fila", TRES), ".etapas, main h1, .lead", ".lead"),
            ("A tabela mostra a ordem de atendimento. A posição 1 é a mais urgente e aparece com um contorno.",
             tela("/fila", TRES), ".lead, table.fila", "table.fila tbody tr:first-child"),
            ("A coluna Estado geral mostra o quanto os sinais vitais estão perto do normal. Vai de zero a um: perto de um é normal, perto de zero é muito crítico.",
             tela("/fila", TRES), "table.fila", "table.fila thead th:nth-child(4)"),
            ("Risco de piora mostra a tendência de o quadro se agravar. Quanto maior o número, pior.",
             tela("/fila", TRES), "table.fila", "table.fila thead th:nth-child(5)"),
            ("Incerteza mostra o quanto os sinais estão alterados sem chegar ao extremo, ou seja, o quanto o quadro ainda pode mudar.",
             tela("/fila", TRES), "table.fila", "table.fila thead th:nth-child(6)"),
            ("A última coluna, o Csi, resume tudo em um número de zero a um. Quanto menor o Csi, mais perto da pior situação do grupo, e mais cedo o paciente deve ser atendido.",
             tela("/fila", TRES), "table.fila", "table.fila thead th:nth-child(7)"),
        ],
    },
    {
        "titulo": "Passo 8 · Sinais de alarme",
        "falas": [
            ("Acima da tabela, um aviso em destaque mostra os sinais de alarme: valores que recebem a pontuação máxima no escore NEWS2.",
             tela("/fila", TRES), ".lead, .aviso--alarme", ".aviso--alarme"),
            ("A coluna Sinal de alarme diz o que está fora do limite. O P2 está com a respiração muito rápida. O P3 tem cinco sinais de alarme.",
             tela("/fila", TRES), "table.fila", "table.fila tbody tr > :nth-child(3)"),
            ("Por que isso importa? Veja este outro grupo. O novo P2 só tem uma alteração: a saturação está em 91 por cento.",
             tela("/fila", ALARME), ".lead, table.fila", "table.fila tbody tr:nth-child(1)"),
            ("Pelo cálculo, os outros sinais normais diluem essa alteração, e ele ficaria em último, com Csi de 1,00. Veja a coluna Posição pelo Csi.",
             tela("/fila", ALARME), "table.fila", "table.fila tbody tr:nth-child(1) > :nth-child(8)"),
            ("O sinal de alarme leva esse paciente para o início da fila, mesmo com o Csi maior. Entre pacientes com alarme, vale a ordem do Csi.",
             tela("/fila", ALARME), ".aviso--alarme, table.fila", "table.fila tbody tr:nth-child(1) > :nth-child(1)"),
        ],
    },
    {
        "titulo": "Passo 9 · Como interpretar os três pacientes",
        "falas": [
            ("O paciente P2, com sinais acima do normal, ficou em primeiro: tem sinal de alarme, Csi de 0,15 e estado geral muito crítico.",
             tela("/fila", TRES), "table.fila", "table.fila tbody tr:nth-child(1)"),
            ("O P3, com sinais abaixo do normal, ficou em segundo, com Csi de 0,20. Também tem sinais de alarme, está muito crítico e tem o maior risco de piora do grupo: 0,57.",
             tela("/fila", TRES), "table.fila", "table.fila tbody tr:nth-child(2)"),
            ("Quando dois pacientes estão muito críticos e com Csi tão próximos, os dois precisam de atendimento rápido. Use a fila como apoio e decida, com o seu olhar clínico, quem entra primeiro.",
             tela("/fila", TRES), "table.fila", "table.fila tbody tr:nth-child(-n+2)"),
            ("O P1, com sinais normais e sem alarme, ficou em terceiro, com Csi igual a um. Ele é a melhor situação do grupo e pode aguardar, sempre com reavaliação.",
             tela("/fila", TRES), "table.fila", "table.fila tbody tr:nth-child(3)"),
        ],
    },
    {
        "titulo": "Passo 10 · Analisar um paciente: sinais abaixo do normal",
        "falas": [
            ("Para entender um resultado, clique no código do paciente. Vamos abrir o P3, com sinais abaixo do normal.",
             tela("/fila/P3", TRES), ".etapas, main h1, .resumo", "main h1"),
            ("O resumo explica o resultado em palavras: estado geral muito crítico, risco moderado de piora e pouca incerteza.",
             tela("/fila/P3", TRES), ".resumo", ".resumo"),
            ("Na tabela, cada sinal vital aparece com o valor medido, a faixa normal e três números.",
             tela("/fila/P3", TRES), "#sinais, .tabela-rolavel table", ".tabela-rolavel table"),
            ("O primeiro diz o quanto aquele sinal está normal. O segundo, o quanto está crítico. O terceiro, o quanto está alterado, mas sem chegar ao extremo.",
             tela("/fila/P3", TRES), "#sinais, .tabela-rolavel table", ".tabela-rolavel thead th:nth-child(n+4)"),
            ("No P3, a consciência que só responde à dor recebeu o grau crítico máximo, igual a um. A respiração lenta também puxou para o lado crítico.",
             tela("/fila/P3", TRES), "#sinais, .tabela-rolavel table", ".tabela-rolavel tbody tr:nth-child(-n+2)"),
            ("Já a saturação de 85 por cento, a frequência cardíaca e a pressão baixas aparecem com o terceiro número alto: estão alteradas, e o quadro pode mudar.",
             tela("/fila/P3", TRES), "#sinais, .tabela-rolavel table", ".tabela-rolavel tbody tr:nth-child(n+3):nth-child(-n+6)"),
            ("No fim da página, você pode ir para o paciente anterior ou o próximo da fila.",
             tela("/fila/P3", TRES), ".tabela-rolavel table, .paginacao", ".paginacao"),
        ],
    },
    {
        "titulo": "Passo 11 · Analisar um paciente: sinais acima do normal",
        "falas": [
            ("Agora o P2, com sinais acima do normal.",
             tela("/fila/P2", TRES), ".etapas, main h1, .resumo", "main h1"),
            ("A pressão de 180 por 110 teve grau crítico alto, perto de 0,88.",
             tela("/fila/P2", TRES), "#sinais, .tabela-rolavel table", ".tabela-rolavel tbody tr:nth-child(5), .tabela-rolavel tbody tr:nth-child(6)"),
            ("A respiração de 28 por minuto também pesou para o lado crítico.",
             tela("/fila/P2", TRES), "#sinais, .tabela-rolavel table", ".tabela-rolavel tbody tr:nth-child(2)"),
            ("Já a agitação, a frequência cardíaca alta e a febre aparecem com incerteza alta: estão alteradas, e o quadro pode mudar rápido.",
             tela("/fila/P2", TRES), "#sinais, .tabela-rolavel table", ".tabela-rolavel tbody tr:nth-child(1), .tabela-rolavel tbody tr:nth-child(4), .tabela-rolavel tbody tr:nth-child(7)"),
            ("Por isso o resumo diz: estado geral muito crítico, risco moderado e incerteza moderada.",
             tela("/fila/P2", TRES), ".resumo", ".resumo"),
        ],
    },
    {
        "titulo": "Passo 12 · Analisar um paciente: sinais normais",
        "falas": [
            ("E o P1, com sinais normais.",
             tela("/fila/P1", TRES), ".etapas, main h1, .resumo", "main h1"),
            ("Consciência, respiração, frequência cardíaca e temperatura têm o primeiro número alto, perto de um: estão dentro do normal.",
             tela("/fila/P1", TRES), "#sinais, .tabela-rolavel table", ".tabela-rolavel tbody tr:nth-child(1), .tabela-rolavel tbody tr:nth-child(2), .tabela-rolavel tbody tr:nth-child(4), .tabela-rolavel tbody tr:nth-child(7)"),
            ("O resultado geral é estado normal, risco muito baixo e muito pouca incerteza.",
             tela("/fila/P1", TRES), ".resumo", ".resumo > div:nth-child(-n+3)"),
        ],
    },
    {
        "titulo": "Passo 13 · A fila muda quando o grupo muda",
        "falas": [
            ("Um ponto importante: a fila compara os pacientes entre si.",
             tela("/fila", TRES), ".lead, table.fila", "table.fila"),
            ("Sempre que você registra, corrige ou exclui um paciente, a fila inteira é recalculada na hora.",
             tela("/fila", TRES), ".lead, table.fila", "table.fila"),
            ("Por isso, um paciente pode mudar de posição quando chega alguém mais grave. Atualize os sinais vitais sempre que reavaliar o paciente.",
             tela("/fila", TRES), ".lead, table.fila", ".lead"),
            ("Com um paciente só, não há com quem comparar: a ferramenta pede pelo menos dois.",
             tela("/fila", UM), ".etapas, main h1, main .aviso", "main .aviso"),
        ],
    },
    {
        "titulo": "Passo 14 · Mapa, planilha e outros recursos",
        "falas": [
            ("No menu, Mapa de dispersão mostra os pacientes em um gráfico.",
             tela("/mapa", TRES), "main h1, .figura", '.menu a[href="/mapa"], .figura svg'),
            ("Quanto mais à direita e mais para baixo, mais perto da pior situação. Cada ponto mostra o código do paciente e a posição na fila.",
             tela("/mapa", TRES), ".figura", ".figura svg"),
            ("Logo abaixo do gráfico, uma tabela traz os mesmos números, para quem prefere ler ou usa leitor de tela.",
             tela("/mapa", TRES), ".figura figcaption, #cap-mapa, .tabela-rolavel", ".tabela-rolavel"),
            ("Na mesma página, um exemplo com 300 pacientes simulados, 60 em cada nível de consciência, mostra como o método se comporta com muitos pacientes. Nenhum deles é real.",
             tela("/mapa", TRES), "#t-simulado, #figura-simulada", None),
            ("Na fila, o botão Baixar a fila em CSV gera uma planilha para registro ou auditoria.",
             tela("/fila", TRES), "table.fila, main > .acoes", "main > .acoes .botao:first-child"),
            ("Se algum valor passar do limite do modelo, como uma pressão sistólica acima de 250, a ferramenta avisa e usa o valor do limite no cálculo.",
             tela("/fila", [P1, dict(P2, pas=280)]), ".lead, main .aviso--info", "main .aviso--info"),
            ("A página Como funciona explica o método, os pesos de cada sinal e as referências científicas.",
             tela("/como-funciona", TRES), "main h1, .lead, .sumario", '.menu a[href="/como-funciona"], .sumario'),
        ],
    },
    {
        "titulo": "Resumo",
        "falas": [
            ("Recapitulando: registre os sinais vitais, confira a fila de prioridade e abra cada paciente para entender o resultado.",
             "resumo", None, None),
            ("Sinal de alarme vem primeiro; depois, Csi menor quer dizer atendimento mais urgente. Csi parecidos pedem o seu julgamento clínico.",
             "resumo", None, None),
            ("A ferramenta organiza a informação, mas a decisão final é sempre da equipe de saúde. Bom trabalho!",
             "resumo", None, None),
        ],
    },
]

TEXTO_CAPA = [
    "Tutorial",
    "Triagem por sinais vitais e nível de consciência com",
    "OPMER PFS-TOPSIS",
    "Para médicos e enfermeiros de pronto atendimento",
]

TEXTO_RESUMO = [
    ("1", "Registre os sinais vitais e o nível de consciência."),
    ("2", "Veja a fila: a posição 1 é a mais urgente."),
    ("3", "Sinal de alarme ou Csi menor = mais urgente."),
    ("4", "Csi próximos: decida com o seu olhar clínico."),
    ("5", "Atualize os sinais a cada reavaliação."),
]
