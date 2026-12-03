"""Configuração comum dos testes: métricas e pesquisa gravam numa pasta temporária."""

import os
import tempfile

os.environ["OPMER_DADOS"] = tempfile.mkdtemp(prefix="opmer-testes-")
