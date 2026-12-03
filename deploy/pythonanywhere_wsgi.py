"""Configuração WSGI para o PythonAnywhere.

O arquivo WSGI do PythonAnywhere (/var/www/<usuario>_pythonanywhere_com_wsgi.py)
só precisa de duas linhas, que o script deploy/pythonanywhere.sh escreve:

    import sys; sys.path.insert(0, "/home/<usuario>/OPMER_PFS_TOPSIS")
    from deploy.pythonanywhere_wsgi import application

Os segredos (chave da sessão e senha do painel) ficam em ~/opmer.env, fora do
repositório, com permissão só para o dono.
"""

import os
from pathlib import Path

ARQUIVO_ENV = Path.home() / "opmer.env"

if ARQUIVO_ENV.exists():
    for linha in ARQUIVO_ENV.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip())

os.environ.setdefault("OPMER_DADOS", str(Path.home() / "opmer-dados"))
os.environ.setdefault("OPMER_HTTPS", "1")
os.environ.setdefault("OPMER_PROXY", "1")

from wsgi import app as application  # noqa: E402,F401
