# Como publicar a ferramenta na web

A ferramenta é uma aplicação Flask comum. Ela precisa de:

- **um processo Python** (os pacientes de cada sessão ficam na memória do processo);
- **uma pasta gravável e permanente** para o arquivo SQLite com as métricas e as respostas da
  pesquisa (variável `OPMER_DADOS`);
- **HTTPS** (todas as opções abaixo já oferecem).

| Opção | Custo | Dados (métricas e pesquisa) | Indicada para |
|---|---|---|---|
| **PythonAnywhere** (recomendada) | gratuito ou US$ 5/mês | ficam guardados no disco da conta | começar sem custo e sem Docker |
| Render, Railway ou Fly.io (Docker) | a partir de ~US$ 5–7/mês com disco | exige um disco permanente pago | quem já usa Docker |
| Servidor próprio da universidade | — | disco do servidor | uso institucional |

> No plano gratuito do Render, o disco é apagado a cada reinício: as métricas e a pesquisa se perdem.

---

## Opção 1 — PythonAnywhere (recomendada)

### Caminho rápido (com o script)

1. Crie a conta e, na aba **Web**, clique em *Add a new web app* → *Next* → *Manual configuration*
   → *Python 3.12*.
2. Abra um console **Bash** e rode:
   ```bash
   git clone https://github.com/aashayodha/OPMER_PFS_TOPSIS.git
   bash OPMER_PFS_TOPSIS/deploy/pythonanywhere.sh
   ```
   O script instala tudo, gera a chave secreta, pede a senha do painel (sem mostrá-la) e escreve o
   arquivo WSGI. Os segredos ficam em `~/opmer.env`, fora do repositório.
3. Na aba **Web**: em *Virtualenv* informe `/home/SEU_USUARIO/.virtualenvs/opmer`; em *Static files*
   acrescente a URL `/static/` → `/home/SEU_USUARIO/OPMER_PFS_TOPSIS/opmer/web/static/`; ative
   *Force HTTPS*; clique em **Reload**.

Para atualizar depois de um novo commit, basta rodar o script de novo.

### Caminho manual

1. Crie uma conta em <https://www.pythonanywhere.com> (o plano gratuito serve para começar).
   O endereço será `https://SEU_USUARIO.pythonanywhere.com`.
2. Abra um console **Bash** (aba *Consoles*) e rode:
   ```bash
   git clone https://github.com/aashayodha/OPMER_PFS_TOPSIS.git
   cd OPMER_PFS_TOPSIS
   python3.12 -m venv ~/.venvs/opmer
   source ~/.venvs/opmer/bin/activate
   pip install -r requirements.txt
   mkdir -p ~/opmer-dados
   python -c "import secrets; print(secrets.token_hex(32))"   # copie: será a chave secreta
   ```
3. Na aba **Web**, clique em *Add a new web app* → *Manual configuration* → *Python 3.12*.
4. Em **Virtualenv**, informe `/home/SEU_USUARIO/.venvs/opmer`.
5. Em **Static files**, acrescente: URL `/static/` → pasta
   `/home/SEU_USUARIO/OPMER_PFS_TOPSIS/opmer/web/static/`.
6. Clique no link do **WSGI configuration file** e substitua todo o conteúdo por:
   ```python
   import os, sys
   PASTA = "/home/SEU_USUARIO/OPMER_PFS_TOPSIS"
   sys.path.insert(0, PASTA)
   os.environ["OPMER_CHAVE_SECRETA"] = "COLE_AQUI_A_CHAVE_GERADA"
   os.environ["OPMER_PAINEL_SENHA"] = "ESCOLHA_UMA_SENHA_FORTE"
   os.environ["OPMER_DADOS"] = "/home/SEU_USUARIO/opmer-dados"
   os.environ["OPMER_HTTPS"] = "1"
   os.environ["OPMER_PROXY"] = "1"
   from wsgi import app as application
   ```
7. Ative **Force HTTPS** e clique em **Reload**. Pronto: a ferramenta está no ar.

**Atualizar depois de um novo commit:** no console, `cd OPMER_PFS_TOPSIS && git pull`, e depois
**Reload** na aba Web.

**Atenção ao plano gratuito:** é preciso entrar no painel do PythonAnywhere e clicar em
*"Run until 1 month from today"* pelo menos uma vez por mês, senão o site é desligado (o PythonAnywhere também manda um e-mail de aviso antes).

---

## Opção 2 — Docker (Render, Railway, Fly.io ou servidor próprio)

O `Dockerfile` já está pronto. Configure no serviço:

- **Variáveis de ambiente:** `OPMER_CHAVE_SECRETA`, `OPMER_PAINEL_SENHA`, `OPMER_HTTPS=1`
  (as demais já vêm do Dockerfile);
- **Disco permanente** montado em `/dados`;
- **Atenção:** com `OPMER_HTTPS=1`, a aplicação não inicia sem `OPMER_CHAVE_SECRETA`;
- **Uma única instância** (não use escalonamento horizontal: os pacientes ficam na memória).

Para testar localmente:
```bash
docker build -t opmer .
docker run -p 8000:8000 -v opmer-dados:/dados \
  -e OPMER_CHAVE_SECRETA=troque -e OPMER_PAINEL_SENHA=troque opmer
```

---

## Depois de publicar

- **Painel dos autores:** `https://SEU_ENDERECO/painel` (senha = `OPMER_PAINEL_SENHA`).
  Mostra visitas por dia, páginas vistas, idiomas, ações, os resultados da pesquisa (satisfação
  geral e escore SUS) e os comentários, com download em CSV.
- **Cópia de segurança:** baixe periodicamente os CSV pelo painel, ou copie o arquivo
  `opmer.sqlite3` da pasta `OPMER_DADOS`.
- **Ética em pesquisa:** a pesquisa é anônima e de opinião; a Resolução CNS nº 510/2016 (art. 1º,
  parágrafo único, I) dispensa de registro no sistema CEP/Conep a pesquisa de opinião pública com
  participantes não identificados. Se os resultados forem usados em artigo ou tese, confirme com o
  CEP se o protocolo aprovado (CAAE 85840625.2.0000.8114) já cobre essa coleta ou se é preciso
  uma emenda.
