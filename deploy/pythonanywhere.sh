#!/usr/bin/env bash
# Instala ou atualiza o OPMER PFS-TOPSIS no PythonAnywhere.
# Rode num console Bash do PythonAnywhere, DEPOIS de criar o aplicativo web
# (aba Web > Add a new web app > Manual configuration):
#
#   bash ~/OPMER_PFS_TOPSIS/deploy/pythonanywhere.sh
#
# Na primeira vez, pede a senha do painel dos autores (não aparece na tela).
set -euo pipefail

USUARIO="$(whoami)"
PASTA="$HOME/OPMER_PFS_TOPSIS"
VENV="$HOME/.virtualenvs/opmer"
PYTHON="${OPMER_PYTHON:-python3.12}"
ENV="$HOME/opmer.env"
WSGI="/var/www/${USUARIO}_pythonanywhere_com_wsgi.py"

echo "==> Atualizando o código"
git -C "$PASTA" pull --ff-only

echo "==> Ambiente virtual e dependências (pode levar 1 a 2 minutos)"
[ -d "$VENV" ] || "$PYTHON" -m venv "$VENV"
"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install --quiet -r "$PASTA/requirements.txt"

echo "==> Pasta dos dados (métricas e pesquisa)"
mkdir -p "$HOME/opmer-dados"

echo "==> Segredos em $ENV"
umask 077
touch "$ENV"
if ! grep -q '^OPMER_CHAVE_SECRETA=' "$ENV"; then
  echo "OPMER_CHAVE_SECRETA=$("$VENV/bin/python" -c 'import secrets; print(secrets.token_hex(32))')" >> "$ENV"
  echo "    chave secreta gerada (não é exibida)"
fi
if ! grep -q '^OPMER_PAINEL_SENHA=' "$ENV"; then
  while true; do
    read -r -s -p "    Escolha a senha do painel dos autores (mínimo 10 caracteres): " SENHA; echo
    read -r -s -p "    Repita a senha: " SENHA2; echo
    if [ "${#SENHA}" -ge 10 ] && [ "$SENHA" = "$SENHA2" ]; then break; fi
    echo "    As senhas não conferem ou têm menos de 10 caracteres. Tente de novo."
  done
  echo "OPMER_PAINEL_SENHA=$SENHA" >> "$ENV"
  unset SENHA SENHA2
  echo "    senha do painel guardada"
fi
chmod 600 "$ENV"

if [ -f "$WSGI" ]; then
  echo "==> Arquivo WSGI e recarga do site"
  cat > "$WSGI" <<PY
import sys
sys.path.insert(0, "$PASTA")
from deploy.pythonanywhere_wsgi import application  # noqa: F401
PY
  touch "$WSGI"   # tocar o arquivo WSGI recarrega o site
  echo
  echo "Pronto: https://${USUARIO}.pythonanywhere.com"
else
  echo
  echo "ATENÇÃO: $WSGI não existe. Crie o aplicativo web (aba Web > Add a new web app >"
  echo "Manual configuration > Python 3.12) e rode este script de novo."
fi
