"""Teste com o leitor de tela VoiceOver (macOS), comandado por AppleScript.

Pré-requisito (só o usuário pode ligar):
    Utilitário VoiceOver › Geral › "Permitir que o VoiceOver seja controlado
    com AppleScript".

Uso (na raiz do projeto):
    python3 -m tests.leitor_tela.voiceover [cenario ...]

O script sobe o app numa porta local (8766), abre cada cenário no Safari,
liga o VoiceOver e percorre a página item a item (VO-→), gravando o que o
VoiceOver fala. Em alguns cenários ele também aciona um botão (VO-espaço) e
grava o que é anunciado depois. O resultado vai para
tests/leitor_tela/resultados/voiceover_<data>.md.

Como o macOS não deixa o script digitar sem outra permissão (Acessibilidade),
os valores do formulário são preenchidos pelo servidor de teste antes; o
envio, a validação e a resposta são os reais.
"""

from __future__ import annotations

import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from werkzeug.serving import make_server

from opmer.nucleo.paciente import Paciente, validar
from opmer.web import app as modulo_app

PORTA = 8766
BASE = f"http://127.0.0.1:{PORTA}"
PASTA = Path(__file__).resolve().parent / "resultados"

P1 = dict(snc=4, fr=16, sato2=97, fc=78, pas=120, pad=80, tc="36,8")
P2 = dict(snc=5, fr=28, sato2=95, fc=130, pas=180, pad=110, tc="39,5")
P3 = dict(snc=2, fr=8, sato2=85, fc=45, pas=80, pad=45, tc="34,5")
ERRO = dict(fr="16a", sato2="130", fc="78", pas="120", pad="80", tc="")

# cenario: (descrição, pacientes, url, preencher, rótulo do botão a acionar)
CENARIOS = {
    "inicio": ("Tela inicial", [], "/", None, None),
    "formulario": ("Formulário vazio", [], "/pacientes", None, None),
    "erro": ("Envio com erros de digitação", [P1], "/pacientes", ERRO, "Salvar paciente"),
    "salvar": ("Envio correto (P2)", [P1], "/pacientes", P2, "Salvar paciente"),
    "fila": ("Fila de prioridade", [P1, P2, P3], "/fila", None, None),
    "detalhe": ("Detalhe do P3", [P1, P2, P3], "/fila/P3", None, None),
    "mapa": ("Mapa de dispersão", [P1, P2, P3], "/mapa", None, None),
    "excluir": ("Confirmação de exclusão", [P1, P2, P3], "/pacientes/P2/excluir", None, None),
}


# ------------------------------------------------------------ servidor
def _app():
    app = modulo_app.criar_app()
    preencher: dict[str, dict] = {}

    @app.get("/__vo/<cenario>")
    def preparar(cenario):
        from flask import redirect, session
        _, pacientes, url, valores, _ = CENARIOS[cenario]
        dados = modulo_app.armazenamento.obter(session["id"])
        dados.pacientes.clear()
        dados.contador = 0
        for v in pacientes:
            dados.pacientes.append(Paciente(dados.proximo_id(), **validar({k: str(x) for k, x in v.items()})))
        if valores:
            preencher[session["id"]] = valores
        return redirect(url)

    @app.after_request
    def injetar_valores(resp):
        from flask import request, session
        valores = preencher.pop(session.get("id"), None) if request.method == "GET" and request.path == "/pacientes" else None
        if valores:
            html = resp.get_data(as_text=True)
            for k, v in valores.items():
                if k == "snc":
                    html = re.sub(rf'(name="snc" value="{v}")', r"\1 checked", html, count=1)
                else:
                    html = re.sub(rf'(id="campo-{k}" name="{k}"[^>]*?value=")(")', rf"\g<1>{v}\2", html, flags=re.S)
            resp.set_data(html)
        return resp

    return app


class Servidor:
    def __enter__(self):
        self.srv = make_server("127.0.0.1", PORTA, _app(), threaded=True)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.srv.shutdown()


# ------------------------------------------------------------ VoiceOver
def vo(comando: str, timeout=15) -> str:
    r = subprocess.run(["osascript", "-e", f'tell application "VoiceOver" to {comando}'],
                       capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout.strip()


def frase() -> str:
    try:
        return vo("content of last phrase")
    except RuntimeError:
        return ""


def ligar_voiceover():
    if subprocess.run(["pgrep", "-x", "VoiceOver"], capture_output=True).returncode:
        subprocess.Popen(["/System/Library/CoreServices/VoiceOver.app/Contents/MacOS/VoiceOverStarter"])
        time.sleep(4)
    vo("output \"Teste do OPMER iniciado\"")


def desligar_voiceover():
    try:
        vo("quit")
    except Exception:
        pass


def abrir(url: str):
    subprocess.run(["open", "-a", "Safari", url], check=True)
    time.sleep(4)


def percorrer(maximo=160) -> list[str]:
    """Leva o cursor do VoiceOver ao início da página e lê item a item."""
    vo("tell vo cursor to move to first item")
    time.sleep(0.6)
    falas, repetidas = [frase()], 0
    for _ in range(maximo):
        vo("tell vo cursor to move right")
        time.sleep(0.45)
        f = frase()
        if f == falas[-1]:
            repetidas += 1
            if repetidas >= 2:
                break
            continue
        repetidas = 0
        falas.append(f)
    return falas


def acionar(rotulo: str, maximo=160) -> list[str]:
    """Anda até o item cujo texto contém `rotulo`, aciona (VO-espaço) e grava o anúncio."""
    vo("tell vo cursor to move to first item")
    for _ in range(maximo):
        if rotulo.lower() in frase().lower():
            break
        vo("tell vo cursor to move right")
        time.sleep(0.35)
    else:
        return [f"(não encontrei o item “{rotulo}”)"]
    antes = frase()
    vo("tell vo cursor to perform action")
    time.sleep(4)
    return [f"[acionado] {antes}", f"[depois] {frase()}", f"[cursor] {vo('get text under cursor of vo cursor')}"]


# ------------------------------------------------------------ main
def main(nomes: list[str]):
    PASTA.mkdir(parents=True, exist_ok=True)
    nomes = nomes or list(CENARIOS)
    saida = PASTA / f"voiceover_{datetime.now():%Y%m%d_%H%M}.md"
    linhas = [f"# Teste com VoiceOver — {datetime.now():%d/%m/%Y %H:%M}\n",
              "Safari + VoiceOver comandado por AppleScript. Cada linha é uma fala do VoiceOver "
              "ao avançar um item (VO-→).\n"]
    with Servidor():
        ligar_voiceover()
        try:
            for nome in nomes:
                desc, _, _, _, botao = CENARIOS[nome]
                print("→", desc, flush=True)
                abrir(f"{BASE}/__vo/{nome}")
                linhas.append(f"\n## {desc} (`{nome}`)\n")
                linhas += [f"{i:3d}. {f}" for i, f in enumerate(percorrer(), 1)]
                if botao:
                    linhas.append("\n**Interação:**\n")
                    linhas += [f"- {f}" for f in acionar(botao)]
                    linhas.append("\n**Página após o envio:**\n")
                    linhas += [f"{i:3d}. {f}" for i, f in enumerate(percorrer(), 1)]
        finally:
            desligar_voiceover()
    saida.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("Resultado:", saida)


if __name__ == "__main__":
    main(sys.argv[1:])
