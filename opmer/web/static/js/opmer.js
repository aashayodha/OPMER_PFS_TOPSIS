/* Melhorias progressivas. Sem este script tudo continua funcionando;
   ele apenas acrescenta:
   1. o painel de preferências de leitura;
   2. o rascunho do formulário (WCAG 3.3.7 — não perder o que foi digitado);
   3. o foco no resumo de erros após um envio com problemas;
   4. o mapa de dispersão interativo (mini resumo de cada paciente). */
(function () {
  "use strict";

  /* 1. Preferências de leitura --------------------------------------------- */
  var CHAVE_PREFS = "opmer-preferencias";

  // Textos no idioma da página (vêm do HTML, em data-t-*).
  function texto(nome, padrao) {
    return document.body.getAttribute("data-t-" + nome) || padrao;
  }

  function lerPrefs() {
    try { return JSON.parse(localStorage.getItem(CHAVE_PREFS) || "{}"); }
    catch (e) { return {}; }
  }

  function aplicarPrefs(p) {
    var html = document.documentElement;
    html.classList.remove("tamanho-grande", "tamanho-maior");
    if (p.tamanho && p.tamanho !== "normal") html.classList.add("tamanho-" + p.tamanho);
    html.classList.toggle("contraste", !!p.contraste);
    html.classList.toggle("espacamento", !!p.espacamento);
  }

  var painel = document.getElementById("preferencias");
  if (painel) {
    var prefs = lerPrefs();
    painel.hidden = false;
    var tamanho = painel.querySelector('input[name="tamanho"][value="' + (prefs.tamanho || "normal") + '"]');
    if (tamanho) tamanho.checked = true;
    painel.querySelector('input[name="contraste"]').checked = !!prefs.contraste;
    painel.querySelector('input[name="espacamento"]').checked = !!prefs.espacamento;

    painel.addEventListener("change", function () {
      var nova = {
        tamanho: (painel.querySelector('input[name="tamanho"]:checked') || {}).value || "normal",
        contraste: painel.querySelector('input[name="contraste"]').checked,
        espacamento: painel.querySelector('input[name="espacamento"]').checked
      };
      try { localStorage.setItem(CHAVE_PREFS, JSON.stringify(nova)); } catch (e) {}
      aplicarPrefs(nova);
    });
  }

  /* 2. Rascunho do formulário ---------------------------------------------- */
  /* Usa sessionStorage: some ao fechar a aba (dados clínicos não ficam no computador). */
  var limpar = document.body.getAttribute("data-limpar-rascunho");
  if (limpar) {
    try { sessionStorage.removeItem("opmer-rascunho-" + limpar); } catch (e) {}
  }

  var status = document.querySelector(".avisos");

  function anunciar(texto, botao) {
    if (!status) return;
    var p = document.createElement("p");
    p.className = "aviso aviso--info";
    p.textContent = texto + " ";
    if (botao) p.appendChild(botao);
    status.appendChild(p);
  }

  document.querySelectorAll("form[data-rascunho]").forEach(function (form) {
    var chave = "opmer-rascunho-" + form.getAttribute("data-rascunho");
    var campos = form.querySelectorAll("input[type=text], input[type=radio]");

    function salvar() {
      var dados = {};
      campos.forEach(function (c) {
        if (c.type === "radio") { if (c.checked) dados[c.name] = c.value; }
        else if (c.value.trim() !== "") dados[c.name] = c.value;
      });
      try { sessionStorage.setItem(chave, JSON.stringify(dados)); } catch (e) {}
    }

    // Só restaura se o servidor devolveu o formulário vazio (sem valores e sem erros).
    var vazio = Array.prototype.every.call(campos, function (c) {
      return c.type === "radio" ? !c.checked : c.value.trim() === "";
    });
    var salvo = null;
    try { salvo = JSON.parse(sessionStorage.getItem(chave) || "null"); } catch (e) {}
    if (vazio && salvo && Object.keys(salvo).length) {
      campos.forEach(function (c) {
        if (!(c.name in salvo)) return;
        if (c.type === "radio") c.checked = (c.value === salvo[c.name]);
        else c.value = salvo[c.name];
      });
      var descartar = document.createElement("button");
      descartar.type = "button";
      descartar.className = "botao botao--secundario";
      descartar.textContent = texto("descartar", "Descartar rascunho");
      descartar.addEventListener("click", function () {
        form.reset();
        campos.forEach(function (c) { if (c.type === "radio") c.checked = false; else c.value = ""; });
        try { sessionStorage.removeItem(chave); } catch (e) {}
        descartar.parentNode.textContent = texto("descartado", "Rascunho descartado.");
      });
      anunciar(texto("restaurado", "Restauramos os valores que você tinha digitado e ainda não salvou."), descartar);
    }

    form.addEventListener("input", salvar);
    form.addEventListener("change", salvar);
  });

  /* 3. Foco no resumo de erros --------------------------------------------- */
  var resumo = document.getElementById("resumo-erros");
  if (resumo) resumo.focus();

  /* 4. Mapa de dispersão interativo ---------------------------------------- */
  /* Clicar em um ponto (ou chegar a ele pelo teclado) mostra um mini resumo do
     paciente: código, posição na fila, Csi e número fuzzy agregado (μ, ν, η).
     O resumo não é modal: não bloqueia a página, não prende o foco e fecha com
     Esc, com o botão × ou com um clique fora. Teclado: Tab chega ao mapa;
     as setas passam de um paciente a outro, na ordem da fila; Home e End vão
     ao primeiro e ao último. Sem script, o mapa continua com a dica de cada
     ponto e a tabela com os mesmos dados. */
  var SVGNS = "http://www.w3.org/2000/svg";

  document.querySelectorAll("figure[data-mapa]").forEach(function (figura) {
    var svg = figura.querySelector("svg.grafico");
    if (!svg) return;
    var pontos = Array.prototype.slice.call(svg.querySelectorAll("g.ponto"));
    if (!pontos.length) return;
    function t(nome, padrao) { return figura.getAttribute("data-t-" + nome) || padrao; }

    // Ordem da fila (empates mantêm a ordem do código).
    pontos.sort(function (a, b) {
      return (+a.getAttribute("data-pos") - +b.getAttribute("data-pos")) ||
             a.getAttribute("data-id").localeCompare(b.getAttribute("data-id"), undefined, { numeric: true });
    });

    // O SVG deixa de ser uma imagem única e passa a ser um grupo de botões.
    svg.setAttribute("role", "group");
    pontos.forEach(function (g, i) {
      g.setAttribute("role", "button");
      g.setAttribute("tabindex", i === 0 ? "0" : "-1");
      var titulo = g.querySelector("title");
      g.setAttribute("aria-label", titulo ? titulo.textContent : g.getAttribute("data-id"));
    });

    // Dica de uso, logo abaixo da legenda de cores.
    var dica = document.createElement("p");
    dica.className = "dica-mapa";
    dica.textContent = t("dica", "");
    var legenda = figura.querySelector(".legenda-csi");
    (legenda || svg).insertAdjacentElement("afterend", dica);

    // Cartão do resumo (um por mapa).
    var cartao = document.createElement("div");
    cartao.className = "resumo-ponto";
    cartao.hidden = true;
    cartao.setAttribute("aria-live", "polite");
    figura.appendChild(cartao);

    var anel = document.createElementNS(SVGNS, "circle");
    anel.setAttribute("class", "anel");
    var ativo = null;

    function item(dl, rotulo, valor, numerico) {
      var dt = document.createElement("dt"); dt.textContent = rotulo;
      var dd = document.createElement("dd"); dd.textContent = valor;
      if (numerico) dd.dir = "ltr";  // μ · ν · η sempre nessa ordem, também em árabe
      dl.appendChild(dt); dl.appendChild(dd);
    }

    function posicionar(g) {
      var c = g.querySelector(".forma").getBoundingClientRect();
      var f = figura.getBoundingClientRect();
      var w = cartao.offsetWidth, h = cartao.offsetHeight, folga = 12;
      var esquerda = c.right - f.left + folga;
      if (esquerda + w > f.width) esquerda = c.left - f.left - w - folga;
      esquerda = Math.max(0, Math.min(esquerda, f.width - w));
      var topo = c.top - f.top - 8;
      topo = Math.max(0, Math.min(topo, f.height - h));
      cartao.style.left = esquerda + "px";
      cartao.style.top = topo + "px";
    }

    function marcar(g, peloTeclado) {
      anel.setAttribute("cx", g.getAttribute("data-cx"));
      anel.setAttribute("cy", g.getAttribute("data-cy"));
      anel.setAttribute("r", (+g.getAttribute("data-r") + 5).toString());
      anel.setAttribute("class", peloTeclado ? "anel anel--foco" : "anel");
      svg.appendChild(anel);  // por último: fica por cima dos outros pontos
    }

    function abrir(g, peloTeclado) {
      ativo = g;
      pontos.forEach(function (p) { p.setAttribute("tabindex", p === g ? "0" : "-1"); });
      cartao.textContent = "";

      var h = document.createElement("h3");
      var cor = document.createElement("span");
      cor.className = "resumo-ponto__cor";
      cor.style.background = g.querySelector(".forma").getAttribute("fill");
      cor.setAttribute("aria-hidden", "true");
      h.appendChild(cor);
      h.appendChild(document.createTextNode(t("paciente", "Paciente") + " " + g.getAttribute("data-id")));
      cartao.appendChild(h);

      var dl = document.createElement("dl");
      item(dl, t("posicao", "Posição na fila"),
           t("de", "{pos}º de {total}").replace("{pos}", g.getAttribute("data-pos"))
                                       .replace("{total}", g.getAttribute("data-total")));
      item(dl, "Csi (ξ)", g.getAttribute("data-csi"), true);
      item(dl, t("pfn", "PFN (μ, ν, η)"),
           g.getAttribute("data-mu") + " · " + g.getAttribute("data-nu") + " · " + g.getAttribute("data-eta"), true);
      cartao.appendChild(dl);

      if (g.getAttribute("data-alarme")) {
        var al = document.createElement("p");
        al.className = "alarme";
        al.textContent = "◆ " + t("alarme", "Sinal de alarme:") + " " + g.getAttribute("data-alarme");
        cartao.appendChild(al);
      }

      if (g.getAttribute("data-url")) {
        var p = document.createElement("p");
        var a = document.createElement("a");
        a.href = g.getAttribute("data-url");
        a.textContent = t("detalhes", "Ver análise completa");
        p.appendChild(a);
        cartao.appendChild(p);
      }

      var fechar = document.createElement("button");
      fechar.type = "button";
      fechar.className = "resumo-ponto__fechar";
      fechar.setAttribute("aria-label", t("fechar", "Fechar resumo"));
      fechar.textContent = "×";
      fechar.addEventListener("click", function () { fecharCartao(true); });
      cartao.appendChild(fechar);

      cartao.hidden = false;
      posicionar(g);
      marcar(g, peloTeclado);
    }

    function fecharCartao(devolverFoco) {
      if (cartao.hidden) return;
      cartao.hidden = true;
      if (anel.parentNode) anel.parentNode.removeChild(anel);
      if (devolverFoco && ativo) ativo.focus();
    }

    svg.addEventListener("click", function (ev) {
      var g = ev.target.closest && ev.target.closest("g.ponto");
      if (!g) { fecharCartao(false); return; }
      g.focus({ preventScroll: true });
      abrir(g, false);
    });

    svg.addEventListener("keydown", function (ev) {
      var g = ev.target.closest && ev.target.closest("g.ponto");
      if (!g) return;
      var i = pontos.indexOf(g), alvo = null;
      switch (ev.key) {
        case "ArrowRight": case "ArrowDown": alvo = pontos[Math.min(i + 1, pontos.length - 1)]; break;
        case "ArrowLeft": case "ArrowUp": alvo = pontos[Math.max(i - 1, 0)]; break;
        case "Home": alvo = pontos[0]; break;
        case "End": alvo = pontos[pontos.length - 1]; break;
        case "Enter": case " ": abrir(g, true); ev.preventDefault(); return;
        case "Escape": fecharCartao(true); ev.preventDefault(); return;
        default: return;
      }
      ev.preventDefault();
      alvo.focus();
      abrir(alvo, true);
    });

    // Esc também fecha quando o foco está dentro do cartão; clique fora fecha.
    cartao.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") { fecharCartao(true); ev.preventDefault(); }
    });
    document.addEventListener("click", function (ev) {
      if (!figura.contains(ev.target)) fecharCartao(false);
    });
    window.addEventListener("resize", function () { if (!cartao.hidden && ativo) posicionar(ativo); });
  });
})();
