# Como contribuir

Obrigado pelo interesse! Sugestões, correções e revisões de tradução são bem-vindas.

## Antes de começar
- Abra uma *issue* descrevendo o problema ou a ideia.
- **Nunca** inclua dados reais de pacientes em *issues*, *commits*, testes ou exemplos.

## Ambiente de desenvolvimento
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m opmer --porta 8000       # http://127.0.0.1:8000
python -m pytest                   # todos os testes
python -m opmer.web.i18n           # textos sem tradução em cada idioma
```

## Regras do projeto
1. **Toda a lógica de cálculo fica em `opmer/nucleo`, em Python puro**, sem depender da interface.
   A interface (`opmer/web`) só exibe resultados.
2. **Acessibilidade não é opcional.** Cada página nova ou alterada deve: ter um único `h1` e níveis de
   título sem saltos; funcionar só pelo teclado; ter rótulo visível em todo campo; manter contraste AA;
   não usar janelas modais; e passar nos testes de `tests/test_web.py` e `tests/test_contraste.py`.
3. **Textos da interface em português**, dentro de `_()`. Depois, rode `python -m opmer.web.i18n`
   e acrescente as traduções em `opmer/web/traducoes/<idioma>.json` (os testes exigem 0 faltando).
4. **Privacidade:** nenhuma coleta pode gravar IP, horário exato, identificador de sessão ou dado
   que identifique a pessoa. Mudanças em `opmer/web/metricas.py` precisam atualizar a página
   Privacidade.
5. Escreva testes para o que mudar e mantenha `python -m pytest` passando.
6. Mensagens de *commit* curtas, no imperativo (ex.: "Corrige o cálculo do Csi com empate").

## Pull requests
Preencha o modelo de *pull request*. A integração contínua (GitHub Actions) roda os testes em
Python 3.10, 3.12 e 3.13.
