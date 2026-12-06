"""Aplicação web (Flask). Só cuida de telas e formulários; todo cálculo
está em opmer/nucleo.

Executar:  python -m opmer   (ou: flask --app opmer.web.app run)
"""

from __future__ import annotations

import csv
import hmac
import io
import json
import os
import secrets
from datetime import date, datetime
from pathlib import Path

from flask import (Flask, Response, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.middleware.proxy_fix import ProxyFix

from opmer.nucleo.alertas import LIMITES
from opmer.nucleo.agregacao import DOI_PESOS, PESOS, REFERENCIA_PESOS
from opmer.nucleo.avaliacao import avaliar
from opmer.nucleo.paciente import EXEMPLOS, ErrosValidacao, Paciente, validar
from opmer.nucleo.pfn import UNIVERSOS, fora_do_universo
from opmer.nucleo.sinais import NIVEIS_SNC, SINAIS, SINAIS_POR_CHAVE

from .alarmes import textos_alarme, valor_sinal
from .amostra import avaliacao_simulada, quadrantes, resumo_por_nivel
from .armazenamento import Armazenamento
from .grafico import grafico_dispersao
from .limites import LimiteTentativas, origem
from .i18n import IDIOMAS, N_, PADRAO, _, idioma_atual, numero
from .metricas import (ACOES, ESCALA_CONCORDANCIA, ESCALA_SATISFACAO, ITENS_SUS, LIMITE_COMENTARIO,
                       PERFIS, REFERENCIA_SUS, Metricas, Resposta)

RAIZ = Path(__file__).resolve().parents[2]
ARQUIVO_EXEMPLO = RAIZ / "arquivo_dados.csv"

# Menu principal: a mesma ordem em todas as páginas (WCAG 3.2.3).
MENU = (
    ("inicio", N_("Início")),
    ("pacientes", N_("Pacientes")),
    ("fila", N_("Fila de prioridade")),
    ("mapa", N_("Mapa de dispersão")),
    ("metodo", N_("Como funciona")),
    ("tutorial", N_("Tutorial em vídeo")),
    ("autores", N_("Autores")),
    ("acessibilidade", N_("Acessibilidade")),
    ("avaliar", N_("Avaliar a ferramenta")),
)

# Páginas cujas visualizações entram nas métricas de uso (nada de arquivos estáticos ou do painel).
PAGINAS_CONTADAS = {"inicio", "pacientes", "fila", "detalhe", "mapa", "metodo", "tutorial", "autores",
                    "acessibilidade", "avaliar", "privacidade"}

# Etapas da triagem, exibidas como indicador de progresso.
ETAPAS = (
    ("pacientes", N_("Registrar sinais vitais")),
    ("fila", N_("Ver fila de prioridade")),
    ("detalhe", N_("Analisar um paciente")),
)

armazenamento = Armazenamento()


numero_br = numero  # nome antigo: formata com o separador decimal do idioma atual


def criar_app() -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("OPMER_CHAVE_SECRETA") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # Em produção (HTTPS), o cookie de sessão só trafega cifrado.
        SESSION_COOKIE_SECURE=os.environ.get("OPMER_HTTPS") == "1",
    )
    if os.environ.get("OPMER_HTTPS") == "1" and not os.environ.get("OPMER_CHAVE_SECRETA"):
        # Sem chave fixa, cada reinício do servidor invalida todas as sessões abertas.
        raise RuntimeError("Em produção (OPMER_HTTPS=1), defina OPMER_CHAVE_SECRETA. Veja .env.exemplo.")
    if os.environ.get("OPMER_PROXY") == "1":  # atrás de um proxy reverso (PythonAnywhere, Render...)
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    metricas = Metricas()
    app.extensions["metricas"] = metricas
    senha_painel = os.environ.get("OPMER_PAINEL_SENHA", "")
    # Painel: 5 senhas erradas em 15 minutos bloqueiam a origem por esse tempo.
    limite_painel = LimiteTentativas(maximo=5, janela_segundos=15 * 60)
    # Pesquisa: no máximo 5 respostas por hora vindas da mesma origem.
    limite_pesquisa = LimiteTentativas(maximo=5, janela_segundos=60 * 60)
    app.jinja_env.filters["br"] = numero
    app.jinja_env.globals.update(
        MENU=MENU, ETAPAS=ETAPAS, SINAIS=SINAIS, NIVEIS_SNC=NIVEIS_SNC,
        valor_sinal=valor_sinal, textos_alarme=textos_alarme, LIMITES_ALARME=LIMITES, ano=datetime.now().year,
        _=_, IDIOMAS=IDIOMAS, PADRAO=PADRAO, idioma_atual=idioma_atual,
    )

    # ------------------------------------------------------------------ sessão
    @app.before_request
    def carregar_sessao():
        if "id" not in session:
            session["id"] = secrets.token_urlsafe(16)
            session["csrf"] = secrets.token_urlsafe(16)
        g.dados = armazenamento.obter(session["id"])
        g.idioma = session.get("idioma", PADRAO) if session.get("idioma") in IDIOMAS else PADRAO
        if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
            abort(400, _("O formulário expirou. Volte, recarregue a página e tente de novo."))
        # Uma visita por sessão de navegador por dia (sem IP nem identificador gravado).
        hoje = date.today().isoformat()
        if (request.endpoint in PAGINAS_CONTADAS and session.get("visita") != hoje
                and not _nao_rastrear()):
            session["visita"] = hoje
            metricas.contar("visita", "sessao")
            metricas.contar("idioma", g.idioma)

    @app.context_processor
    def contexto():
        convite = (session.get("usou") and not session.get("pesquisa_ok")
                   and not session.get("pesquisa_depois") and request.endpoint != "avaliar")
        return {"csrf": session.get("csrf", ""), "total_pacientes": len(g.dados.pacientes),
                "convite_pesquisa": convite}

    def contar_acao(chave: str) -> None:
        session["usou"] = True
        if not _nao_rastrear():
            metricas.contar("acao", chave)

    @app.after_request
    def cabecalhos_seguranca(resp: Response) -> Response:
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self'; "
            "script-src 'self'; frame-ancestors 'none'; form-action 'self'"
        )
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "same-origin"
        if (request.method == "GET" and resp.status_code == 200 and resp.mimetype == "text/html"
                and request.endpoint in PAGINAS_CONTADAS and not _nao_rastrear()):
            metricas.contar("pagina", request.endpoint)
        return resp

    # ----------------------------------------------------------------- idioma
    @app.get("/idioma/<codigo>")
    def trocar_idioma(codigo):
        if codigo not in IDIOMAS:
            abort(404)
        session["idioma"] = codigo
        volta = request.args.get("volta", "/")
        if not volta.startswith("/") or volta.startswith("//"):
            volta = "/"
        return redirect(volta)

    # ----------------------------------------------------------------- páginas
    @app.get("/")
    def inicio():
        return render_template("inicio.html", pagina="inicio")

    @app.get("/pacientes")
    def pacientes():
        return render_template("pacientes.html", pagina="pacientes", etapa="pacientes",
                               valores={}, erros={})

    @app.post("/pacientes")
    def registrar():
        try:
            valores = validar(request.form)
        except ErrosValidacao as e:
            return render_template("pacientes.html", pagina="pacientes", etapa="pacientes",
                                   valores=request.form, erros=_erros_traduzidos(e)), 422
        p = Paciente(g.dados.proximo_id(), **valores)
        g.dados.pacientes.append(p)
        flash(_("Paciente {id} registrado.", id=p.id), "sucesso")
        contar_acao("paciente_registrado")
        session["limpar_rascunho"] = "novo-paciente"
        return redirect(url_for("pacientes") + "#lista-pacientes")

    @app.route("/pacientes/<pid>/editar", methods=["GET", "POST"])
    def editar(pid):
        p = g.dados.buscar(pid) or abort(404)
        if request.method == "GET":
            return render_template("editar.html", pagina="pacientes", etapa="pacientes",
                                   paciente=p, valores={k: valor_sinal(k, v) for k, v in p.valores().items()},
                                   erros={})
        try:
            valores = validar(request.form)
        except ErrosValidacao as e:
            return render_template("editar.html", pagina="pacientes", etapa="pacientes",
                                   paciente=p, valores=request.form, erros=_erros_traduzidos(e)), 422
        for k, v in valores.items():
            setattr(p, k, v)
        flash(_("Paciente {id} atualizado.", id=p.id), "sucesso")
        return redirect(url_for("pacientes") + "#lista-pacientes")

    @app.route("/pacientes/<pid>/excluir", methods=["GET", "POST"])
    def excluir(pid):
        p = g.dados.buscar(pid) or abort(404)
        if request.method == "GET":
            return render_template(
                "confirmar.html", pagina="pacientes",
                titulo=_("Excluir o paciente {id}?", id=p.id),
                texto=_("Os sinais vitais do paciente {id} serão apagados e ele sairá da fila. Esta ação não pode ser desfeita.", id=p.id),
                acao=url_for("excluir", pid=pid), botao=_("Sim, excluir {id}", id=p.id),
                voltar=url_for("pacientes") + "#lista-pacientes")
        g.dados.pacientes.remove(p)
        flash(_("Paciente {id} excluído.", id=p.id), "sucesso")
        return redirect(url_for("pacientes") + "#lista-pacientes")

    @app.route("/pacientes/limpar", methods=["GET", "POST"])
    def limpar():
        if request.method == "GET":
            return render_template(
                "confirmar.html", pagina="pacientes",
                titulo=_("Apagar todos os pacientes?"),
                texto=_("Os {n} pacientes registrados nesta sessão serão apagados. Esta ação não pode ser desfeita.", n=len(g.dados.pacientes)),
                acao=url_for("limpar"), botao=_("Sim, apagar todos"),
                voltar=url_for("pacientes"))
        g.dados.pacientes.clear()
        g.dados.contador = 0
        flash(_("Todos os pacientes foram apagados."), "sucesso")
        return redirect(url_for("pacientes"))

    @app.post("/pacientes/exemplo")
    def carregar_exemplo():
        if g.dados.pacientes:
            flash(_("Os dados de exemplo só podem ser carregados com a lista vazia."), "erro")
            return redirect(url_for("pacientes"))
        with open(ARQUIVO_EXEMPLO, encoding="utf-8") as f:
            for linha in csv.DictReader(f, delimiter=";"):
                valores = validar({s.chave: linha[s.coluna_csv] for s in SINAIS})
                g.dados.pacientes.append(Paciente(g.dados.proximo_id(), **valores))
        flash(_("{n} pacientes de exemplo carregados.", n=len(g.dados.pacientes)), "sucesso")
        contar_acao("exemplo_carregado")
        return redirect(url_for("pacientes") + "#lista-pacientes")

    @app.get("/fila")
    def fila():
        av = avaliar(g.dados.pacientes)
        if av.resultados:
            session["usou"] = True
        return render_template("fila.html", pagina="fila", etapa="fila", av=av,
                               alertas=_alertas_modelo(g.dados.pacientes))

    @app.get("/fila/<pid>")
    def detalhe(pid):
        av = avaliar(g.dados.pacientes)
        r = av.por_id(pid) or abort(404)
        i = av.resultados.index(r)
        anterior = av.resultados[i - 1] if i > 0 else None
        seguinte = av.resultados[i + 1] if i + 1 < len(av.resultados) else None
        return render_template("detalhe.html", pagina="fila", etapa="detalhe", av=av, r=r,
                               anterior=anterior, seguinte=seguinte,
                               alertas=_alertas_modelo([r.paciente]))

    @app.get("/mapa")
    def mapa():
        av = avaliar(g.dados.pacientes)
        simulada = avaliacao_simulada()
        niveis = resumo_por_nivel(simulada)
        return render_template("mapa.html", pagina="mapa", av=av, grafico=grafico_dispersao(
                                   av, url_paciente=lambda pid: url_for("detalhe", pid=pid)),
                               simulada=simulada, quad=quadrantes(simulada), niveis=niveis,
                               por_nivel={n.nivel: n for n in niveis},
                               grafico_simulada=grafico_dispersao(simulada, prefixo="simulada", pequeno=True))

    @app.get("/como-funciona")
    def metodo():
        return render_template("metodo.html", pagina="metodo", pesos=PESOS,
                               referencia_pesos=REFERENCIA_PESOS, doi_pesos=DOI_PESOS)

    @app.get("/tutorial")
    def tutorial():
        # O vídeo, as legendas e a transcrição são gerados por tutorial/gerar_video.py
        pasta = Path(app.static_folder) / "video"
        transcricao = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))
        tamanho_mb = (pasta / "tutorial_opmer.mp4").stat().st_size / 1_000_000
        return render_template("tutorial.html", pagina="tutorial", transcricao=transcricao,
                               minutos=round(transcricao["duracao_s"] / 60), tamanho_mb=tamanho_mb)

    @app.get("/autores")
    def autores():
        return render_template("autores.html", pagina="autores")

    @app.get("/acessibilidade")
    def acessibilidade():
        return render_template("acessibilidade.html", pagina="acessibilidade")

    @app.get("/privacidade")
    def privacidade():
        return render_template("privacidade.html", pagina="privacidade")

    # -------------------------------------------------------- pesquisa anônima
    @app.route("/avaliar", methods=["GET", "POST"], endpoint="avaliar")
    def avaliar_ferramenta():
        if request.method == "GET":
            return render_template("avaliar.html", pagina="avaliar", itens=ITENS_SUS,
                                   escala=ESCALA_CONCORDANCIA, escala_satisfacao=ESCALA_SATISFACAO,
                                   perfis=PERFIS, limite=LIMITE_COMENTARIO, referencia_sus=REFERENCIA_SUS,
                                   ja_respondeu=session.get("pesquisa_ok"))
        if session.get("pesquisa_ok"):
            flash(_("Você já respondeu à pesquisa nesta sessão. Obrigado!"), "info")
            return redirect(url_for("inicio"))
        quem = origem(request.remote_addr)
        if limite_pesquisa.bloqueado(quem):
            abort(429)
        resposta = _ler_resposta(request.form)
        if resposta.satisfacao is None and resposta.perfil is None and not resposta.comentario \
                and all(v is None for v in resposta.itens):
            flash(_("Nenhuma pergunta foi respondida, então nada foi enviado. Se quiser, responda pelo menos uma."), "erro")
            return redirect(url_for("avaliar"))
        metricas.salvar_resposta(resposta, g.idioma)
        limite_pesquisa.registrar(quem)
        session["pesquisa_ok"] = True
        return render_template("obrigado.html", pagina="avaliar")

    @app.post("/avaliar/depois")
    def pesquisa_depois():
        session["pesquisa_depois"] = True
        volta = request.form.get("volta", "/")
        return redirect(volta if volta.startswith("/") and not volta.startswith("//") else "/")

    # --------------------------------------------------------- painel (autores)
    def exigir_painel():
        if not senha_painel:
            abort(404)  # painel desligado: sem OPMER_PAINEL_SENHA
        g.idioma = PADRAO  # o painel é só em português
        return session.get("painel") is True

    @app.route("/painel", methods=["GET", "POST"])
    def painel():
        autorizado = exigir_painel()
        if request.method == "POST":
            quem = origem(request.remote_addr)
            if limite_painel.bloqueado(quem):
                abort(429)
            if hmac.compare_digest(request.form.get("senha", "").encode(), senha_painel.encode()):
                limite_painel.zerar(quem)
                session["painel"] = True
                return redirect(url_for("painel"))
            limite_painel.registrar(quem)
            return render_template("painel_entrar.html", pagina=None, erro=True), 403
        if not autorizado:
            return render_template("painel_entrar.html", pagina=None, erro=False)
        return render_template("painel.html", pagina=None, r=metricas.resumo(30), ACOES=ACOES,
                               PERFIS=PERFIS, ITENS_SUS=ITENS_SUS, ESCALA_SATISFACAO=ESCALA_SATISFACAO)

    @app.post("/painel/sair")
    def painel_sair():
        exigir_painel()
        session.pop("painel", None)
        return redirect(url_for("inicio"))

    @app.get("/painel/<nome>.csv")
    def painel_csv(nome):
        if not exigir_painel():
            abort(404)
        if nome not in ("respostas", "uso"):
            abort(404)
        dados = metricas.csv_respostas() if nome == "respostas" else metricas.csv_uso()
        return Response(dados, mimetype="text/csv", headers={
            "Content-Disposition": f'attachment; filename="opmer_{nome}_{date.today():%Y%m%d}.csv"'})

    # ----------------------------------------------------------------- arquivos
    @app.get("/fila.csv")
    def exportar_fila():
        av = avaliar(g.dados.pacientes)
        saida = io.StringIO()
        w = csv.writer(saida, delimiter=";")
        w.writerow([_("Posição"), _("Paciente_ID"), _("Data e Hora"), *[_(s.coluna_csv) for s in SINAIS],
                    _("Positivo (μ)"), _("Negativo (ν)"), _("Neutro (η)"), "D+", "D-", "Csi",
                    _("Estado geral"), _("Risco"), _("Incerteza"),
                    _("Posição pelo Csi"), _("Sinais de alarme")])
        for r in av.resultados:
            p = r.paciente
            w.writerow([r.posicao or "", p.id, p.registrado_em.isoformat(sep=" "),
                        *[valor_sinal(s.chave, getattr(p, s.chave)) for s in SINAIS],
                        numero_br(r.mu), numero_br(r.nu), numero_br(r.eta),
                        numero_br(r.d_mais), numero_br(r.d_menos), numero_br(r.csi),
                        _(r.estado_geral), _(r.risco), _(r.incerteza),
                        r.posicao_csi or "", " | ".join(str(t) for t in textos_alarme(r))])
        contar_acao("csv_baixado")
        nome = f"fila_opmer_{datetime.now():%Y%m%d_%H%M}.csv"
        return Response("﻿" + saida.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{nome}"'})

    # ------------------------------------------------------------------ erros
    @app.errorhandler(404)
    def nao_encontrado(e):
        return render_template("erro.html", pagina=None, titulo=_("Página não encontrada"),
                               texto=_("O endereço não existe ou o paciente foi excluído.")), 404

    @app.errorhandler(429)
    def muitas_tentativas(e):
        return render_template("erro.html", pagina=None, titulo=_("Muitas tentativas"),
                               texto=_("Recebemos muitas tentativas seguidas deste endereço. Espere alguns minutos e tente de novo.")), 429

    @app.errorhandler(400)
    def requisicao_invalida(e):
        return render_template("erro.html", pagina=None, titulo=_("Não foi possível concluir"),
                               texto=e.description), 400

    @app.get("/sw.js")  # alguns navegadores pedem; evita 404 ruidoso no log
    def _sem_service_worker():
        return Response("", mimetype="application/javascript")

    # Recupera a marca para limpar o rascunho local após salvar com sucesso
    @app.context_processor
    def rascunho():
        return {"limpar_rascunho": session.pop("limpar_rascunho", None)}

    # Endereços de arquivos estáticos levam a data do arquivo (?v=...), para o navegador
    # buscar a versão nova depois de cada atualização em vez de usar a cópia guardada
    @app.url_defaults
    def _versao_estatica(endpoint, valores):
        if endpoint == "static" and "filename" in valores and "v" not in valores:
            try:
                valores["v"] = int((Path(app.static_folder) / valores["filename"]).stat().st_mtime)
            except OSError:
                pass

    return app


def _nao_rastrear() -> bool:
    """Respeita "Do Not Track" e "Global Privacy Control": não conta nada."""
    return request.headers.get("DNT") == "1" or request.headers.get("Sec-GPC") == "1"


def _ler_resposta(form) -> Resposta:
    """Lê a pesquisa; toda pergunta é opcional e valores inválidos são ignorados."""
    def nota(nome):
        v = form.get(nome, "")
        return int(v) if v in {"1", "2", "3", "4", "5"} else None
    perfil = form.get("perfil")
    return Resposta(
        perfil=perfil if perfil in PERFIS else None,
        satisfacao=nota("satisfacao"),
        itens=[nota(f"sus{i}") for i in range(1, 11)],
        comentario=" ".join(form.get("comentario", "").split())[:LIMITE_COMENTARIO],
    )


def _erros_traduzidos(e: ErrosValidacao) -> dict[str, str]:
    """Mensagens de validação no idioma atual."""
    erros = {}
    for chave, (modelo, kw) in e.detalhes.items():
        s = SINAIS_POR_CHAVE[chave]
        nome = _(s.nome.lower()) if "Informe" in modelo else _(s.nome)
        erros[chave] = _(modelo, nome=nome, unidade=_(s.unidade_curta),
                         **{k: valor_sinal(chave, v) for k, v in kw.items()})
    return erros


def _alertas_modelo(pacientes: list[Paciente]) -> list[str]:
    """Notas sobre valores fora da faixa do modelo fuzzy (avaliados no limite)."""
    alertas = []
    for p in pacientes:
        for s in SINAIS:
            v = getattr(p, s.chave)
            if fora_do_universo(s.chave, v):
                u = UNIVERSOS[s.chave]
                limite = u[0] if v < u[0] else u[-1]
                alertas.append(_(
                    "{id}: {sinal} de {valor} {unidade} está além do limite do modelo e foi avaliada como {limite} {unidade}.",
                    id=p.id, sinal=_(s.nome.lower()), valor=valor_sinal(s.chave, v),
                    unidade=_(s.unidade_curta), limite=numero(limite, 0)))
    return alertas


app = criar_app()
