"""Ponto de entrada WSGI para servidores de produção (gunicorn, PythonAnywhere, etc.).

    gunicorn --workers 1 --threads 8 --bind 0.0.0.0:8000 wsgi:app

Use UM processo (workers 1): os pacientes de cada sessão ficam na memória
do processo. Para atender mais pessoas ao mesmo tempo, aumente as threads.
"""

from opmer.web.app import app  # noqa: F401
