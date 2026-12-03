# Segurança

## Como relatar uma vulnerabilidade
Não abra uma *issue* pública. Use o recurso **"Report a vulnerability"** (aba *Security* do
repositório no GitHub) ou fale diretamente com os mantenedores. Responderemos assim que possível.

## Medidas já adotadas
- Política de segurança de conteúdo (CSP) restrita: só scripts e estilos do próprio site.
- Proteção contra CSRF em todos os formulários.
- Cookie de sessão `HttpOnly`, `SameSite=Lax` e, em produção, `Secure` (`OPMER_HTTPS=1`).
- Painel dos autores protegido por senha (`OPMER_PAINEL_SENHA`), comparada em tempo constante;
  sem senha configurada, o painel fica desligado.
- Limite de tentativas: 5 senhas erradas em 15 minutos bloqueiam a origem no painel; a pesquisa
  aceita no máximo 5 respostas por hora da mesma origem (resumo irreversível do IP, só em memória).
- Em produção (`OPMER_HTTPS=1`), a aplicação não inicia sem `OPMER_CHAVE_SECRETA`.
- Os sinais vitais digitados ficam só na memória do servidor e expiram em 12 horas.
- Métricas e pesquisa anônimas: sem IP, horário exato ou identificador (veja `opmer/web/metricas.py`).

## Segredos
Nunca versione o arquivo `.env`. Use `.env.exemplo` como modelo e cadastre os valores no painel
do servidor de hospedagem.
