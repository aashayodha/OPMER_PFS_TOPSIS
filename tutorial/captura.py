"""Captura as telas do app para o vídeo, com o Google Chrome em modo headless.

Sobe a aplicação real numa porta local e acrescenta, só aqui, uma rota
/__demo que monta o estado de cada cena (pacientes, formulário preenchido,
erro, mensagem) e devolve o HTML da página pedida, com um script que mede a
posição dos elementos indicados no roteiro.
"""

from __future__ import annotations

import hashlib
import html as _html
import json
import re
import subprocess
import threading
from pathlib import Path
from urllib.parse import quote

from werkzeug.serving import make_server

from opmer.nucleo.paciente import Paciente, validar
from opmer.web import app as modulo_app

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
LARGURA, ALTURA, ESCALA = 1280, 4200, 2
PORTA = 8765

_estados: dict[str, dict] = {}


def _app():
    app = modulo_app.criar_app()

    @app.get("/__demo/<chave>")
    def demo(chave):
        from flask import Response
        cfg = _estados[chave]
        cliente = app.test_client()
        cliente.get("/")
        with cliente.session_transaction() as s:
            sid, csrf = s["id"], s["csrf"]
        dados = modulo_app.armazenamento.obter(sid)
        dados.pacientes.clear()
        dados.contador = 0
        for v in cfg["pacientes"]:
            valores = validar({k: str(x) for k, x in v.items()})
            dados.pacientes.append(Paciente(dados.proximo_id(), **valores))
            dados.pacientes[-1].registrado_em = dados.pacientes[-1].registrado_em.replace(hour=9, minute=10 + len(dados.pacientes) * 3)

        if cfg.get("erro"):
            html = cliente.post("/pacientes", data={**{k: str(x) for k, x in cfg["erro"].items()}, "csrf": csrf}).get_data(as_text=True)
        else:
            html = cliente.get(cfg["url"]).get_data(as_text=True)

        if cfg.get("preencher"):
            for k, v in cfg["preencher"].items():
                if k == "snc":
                    html = html.replace(f'name="snc" value="{v}"\n                   ', f'name="snc" value="{v}" checked\n                   ')
                else:
                    html = re.sub(rf'(id="campo-{k}" name="{k}"[^>]*?value=")(")', rf"\g<1>{v}\2", html, flags=re.S)
        if cfg.get("aviso"):
            html = html.replace('<div class="avisos" role="status">',
                                f'<div class="avisos" role="status"><p class="aviso aviso--sucesso">{cfg["aviso"]}</p>', 1)
        if cfg.get("idiomas"):
            html = html.replace('<details class="prefs idiomas">', '<details class="prefs idiomas" open>')
        if cfg.get("prefs"):
            html = html.replace('<details class="prefs" id="preferencias" hidden>', '<details class="prefs" id="preferencias" open>')
        # Sem o script do app (evita foco/rascunho) e com o medidor de posições
        html = re.sub(r'<script src="[^"]*opmer\.js"[^>]*></script>', "", html)
        seletores = json.dumps(cfg["seletores"])
        medidor = f"""<script>
        (function () {{
          var prefs = document.getElementById('preferencias');
          prefs && (prefs.hidden = {'false' if cfg.get('prefs') else 'true'});
          var out = {{}};
          {seletores}.forEach(function (sel) {{
            var r = null;
            document.querySelectorAll(sel).forEach(function (el) {{
              var b = el.getBoundingClientRect();
              if (!b.width && !b.height) return;
              var c = [b.left + scrollX, b.top + scrollY, b.right + scrollX, b.bottom + scrollY];
              r = r ? [Math.min(r[0], c[0]), Math.min(r[1], c[1]), Math.max(r[2], c[2]), Math.max(r[3], c[3])] : c;
            }});
            out[sel] = r;
          }});
          out.__altura = document.documentElement.scrollHeight;
          var pre = document.createElement('pre'); pre.id = '__rects'; pre.hidden = true;
          pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
        }})();
        </script>"""
        html = html.replace("</body>", medidor + "</body>")
        resp = Response(html, mimetype="text/html")
        return resp

    def sem_csp_no_demo(resp):
        from flask import request
        if request.path.startswith("/__demo"):
            resp.headers.pop("Content-Security-Policy", None)
        return resp

    # after_request roda em ordem inversa: inserir no início = rodar por último
    app.after_request_funcs.setdefault(None, []).insert(0, sem_csp_no_demo)

    return app


class Servidor:
    def __enter__(self):
        self.srv = make_server("127.0.0.1", PORTA, _app())
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.srv.shutdown()


def _chrome(args: list[str], url: str, timeout=60) -> subprocess.CompletedProcess:
    base = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
            "--no-default-browser-check", f"--window-size={LARGURA},{ALTURA}",
            f"--force-device-scale-factor={ESCALA}", "--virtual-time-budget=3000",
            "--user-data-dir=/private/tmp/claude-501/s/079341855288/scratchpad/chrome-perfil"]
    return subprocess.run(base + args + [url], capture_output=True, text=True, timeout=timeout)


def capturar(tela: dict, seletores: list[str], pasta: Path) -> tuple[Path, dict]:
    """Devolve (imagem PNG da página inteira, posições dos seletores em pixels CSS)."""
    cfg = {**tela, "seletores": sorted(set(s for s in seletores if s))}
    chave = hashlib.sha1(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:12]
    png, js = pasta / f"{chave}.png", pasta / f"{chave}.json"
    if png.exists() and js.exists():
        return png, json.loads(js.read_text())
    _estados[chave] = cfg
    url = f"http://127.0.0.1:{PORTA}/__demo/{quote(chave)}"
    dom = _chrome(["--dump-dom"], url).stdout
    m = re.search(r'<pre id="__rects" hidden="">(.*?)</pre>', dom, re.S)
    if not m:
        raise RuntimeError(f"Sem medidas para {tela['url']}: {dom[:300]}")
    rects = json.loads(_html.unescape(m.group(1)))
    faltando = [s for s in cfg["seletores"] if not rects.get(s)]
    if faltando:
        raise RuntimeError(f"Seletores não encontrados em {tela['url']}: {faltando}")
    _chrome([f"--screenshot={png}"], url)
    js.write_text(json.dumps(rects))
    return png, rects
