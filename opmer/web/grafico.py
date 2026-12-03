"""Gráfico de dispersão D+ × D- em SVG, gerado em Python puro.

Acessibilidade:
- o SVG tem <title> e <desc> com o resumo do gráfico;
- a cor de cada ponto segue o Csi (vermelho = mais grave, azul = menos
  grave), mas a informação nunca depende só da cor (WCAG 1.4.1): a posição
  no mapa, o resumo de cada ponto e a tabela abaixo trazem os mesmos dados;
- cada ponto leva, em atributos data-*, o resumo do paciente (ID, posição,
  Csi e número fuzzy agregado). O script opmer.js usa esses dados para
  mostrar o mini resumo ao clicar ou ao navegar pelo teclado;
- linhas de referência têm legenda escrita e padrão de traço diferente;
- a página sempre mostra, logo abaixo, a tabela com os mesmos dados.
"""

from __future__ import annotations

from markupsafe import Markup, escape

from opmer.nucleo.avaliacao import Avaliacao

from .alarmes import textos_alarme
from .i18n import _, numero

# Escala de cor do Csi: 0 (mais grave) vermelho → laranja → amarelo → azul-claro → azul (1).
# Paleta RdYlBu (ColorBrewer, Brewer 2002), escolhida por continuar distinguível nos três
# tipos de daltonismo: na simulação de Machado et al. (2009), a menor diferença entre duas
# paradas é ΔE2000 ≥ 12, e o vermelho (mais grave) nunca se confunde com o lado azul.
# A paleta anterior (com verde) confundia vermelho e verde na deuteranopia (ΔE 8).
ESCALA_CSI: list[tuple[float, tuple[int, int, int]]] = [
    (0.00, (0xD7, 0x30, 0x27)),  # vermelho
    (0.25, (0xFC, 0x8D, 0x59)),  # laranja
    (0.50, (0xFE, 0xE0, 0x90)),  # amarelo
    (0.75, (0x91, 0xBF, 0xDB)),  # azul-claro
    (1.00, (0x45, 0x75, 0xB4)),  # azul
]


def cor_csi(csi: float) -> str:
    """Cor do ponto para um Csi entre 0 e 1, por interpolação linear entre as paradas."""
    c = min(max(csi, 0.0), 1.0)
    for (p0, c0), (p1, c1) in zip(ESCALA_CSI, ESCALA_CSI[1:]):
        if c <= p1:
            t = (c - p0) / (p1 - p0)
            r, g, b = (round(a + (b_ - a) * t) for a, b_ in zip(c0, c1))
            return f"#{r:02x}{g:02x}{b:02x}"
    r, g, b = ESCALA_CSI[-1][1]
    return f"#{r:02x}{g:02x}{b:02x}"


def legenda_csi(com_alarme: bool = False) -> Markup:
    """Legenda da escala de cor e das formas (HTML, abaixo do gráfico)."""
    formas = ""
    if com_alarme:
        formas = (f'<span class="legenda-csi__forma"><span aria-hidden="true">● </span>{_("círculo: sem sinal de alarme")}</span>'
                  f'<span class="legenda-csi__forma"><span aria-hidden="true">◆ </span>{_("losango: com sinal de alarme")}</span>')
    return Markup(
        '<div class="legenda-csi" dir="ltr">'
        f'<span class="legenda-csi__titulo">{_("Cor do ponto, pelo Csi:")}</span> '
        f'<span class="legenda-csi__ponta">{_("0 · mais grave")}</span>'
        '<span class="legenda-csi__barra" aria-hidden="true"></span>'
        f'<span class="legenda-csi__ponta">{_("1 · menos grave")}</span>'
        f'{formas}</div>'
    )


def _forma(x: float, y: float, raio: float, cor: str, alarme: bool) -> str:
    """Círculo para os pacientes sem alarme; losango (maior) para os com alarme."""
    if not alarme:
        return f'<circle class="forma" cx="{x:.1f}" cy="{y:.1f}" r="{raio}" fill="{cor}"/>'
    r = raio * 1.45
    return (f'<path class="forma" d="M{x:.1f},{y - r:.1f} L{x + r:.1f},{y:.1f} L{x:.1f},{y + r:.1f} '
            f'L{x - r:.1f},{y:.1f} Z" fill="{cor}"/>')

LARGURA, ALTURA = 720, 500
MARGEM_ESQ, MARGEM_DIR, MARGEM_SUP, MARGEM_INF = 84, 24, 24, 76


def _passo_redondo(maximo: float, divisoes: int = 6) -> float:
    """Passo "redondo" (1, 2, 2,5 ou 5 × 10^n) para as marcas dos eixos."""
    import math
    bruto = maximo / divisoes
    potencia = 10 ** math.floor(math.log10(bruto))
    for fator in (1, 2, 2.5, 5, 10):
        if fator * potencia >= bruto:
            return fator * potencia
    return 10 * potencia


def _fmt(v: float, casas: int = 2) -> str:
    return numero(v, casas)


def grafico_dispersao(av: Avaliacao, prefixo: str = "graf", pequeno: bool = False,
                      url_paciente=None) -> Markup:
    """SVG do mapa, seguido da legenda de cores.

    `pequeno`: pontos menores e semitransparentes, para que pontos sobrepostos
    continuem visíveis; `url_paciente`: função id → endereço da análise do
    paciente (só para os pacientes da sessão; a amostra não tem página)."""
    pontos = [r for r in av.resultados if r.csi is not None]
    if len(pontos) < 2:
        return Markup("")

    passo_x = _passo_redondo(max(r.d_mais for r in pontos) * 1.08 or 1.0)
    passo_y = _passo_redondo(max(r.d_menos for r in pontos) * 1.08 or 1.0)
    n_x = int(-(-max(r.d_mais for r in pontos) * 1.08 // passo_x)) or 1
    n_y = int(-(-max(r.d_menos for r in pontos) * 1.08 // passo_y)) or 1
    max_x, max_y = passo_x * n_x, passo_y * n_y
    larg = LARGURA - MARGEM_ESQ - MARGEM_DIR
    alt = ALTURA - MARGEM_SUP - MARGEM_INF

    def px(x: float) -> float:
        return MARGEM_ESQ + x / max_x * larg

    def py(y: float) -> float:
        return MARGEM_SUP + alt - y / max_y * alt

    partes: list[str] = []
    primeiro = pontos[0]
    desc = _(
        "Gráfico de dispersão com {n} pacientes. Eixo horizontal: distância até a Solução Ideal Positiva (D+). Eixo vertical: distância até a Solução Ideal Negativa (D-). Pontos à direita e embaixo estão mais perto da pior situação. Primeiro da fila: {id}, com D+ {dmais} e D- {dmenos}. Os valores de todos os pacientes estão na tabela após o gráfico.",
        n=len(pontos), id=primeiro.paciente.id, dmais=_fmt(primeiro.d_mais, 3),
        dmenos=_fmt(primeiro.d_menos, 3))
    partes.append(
        f'<svg class="grafico{" grafico--denso" if pequeno else ""}" viewBox="0 0 {LARGURA} {ALTURA}" '
        f'role="img" aria-labelledby="{prefixo}-titulo {prefixo}-desc" focusable="false" direction="ltr">'
        f'<title id="{prefixo}-titulo">{_("Mapa de dispersão dos pacientes")}</title>'
        f'<desc id="{prefixo}-desc">{desc}</desc>'
    )

    # Grade e marcas dos eixos, em valores redondos
    for i in range(n_x + 1):
        vx = passo_x * i
        partes.append(f'<line class="grade" x1="{px(vx):.1f}" y1="{MARGEM_SUP}" x2="{px(vx):.1f}" y2="{MARGEM_SUP + alt}"/>')
        partes.append(f'<text class="marca" x="{px(vx):.1f}" y="{MARGEM_SUP + alt + 22}" text-anchor="middle">{_fmt(vx, 2)}</text>')
    for i in range(n_y + 1):
        vy = passo_y * i
        partes.append(f'<line class="grade" x1="{MARGEM_ESQ}" y1="{py(vy):.1f}" x2="{MARGEM_ESQ + larg}" y2="{py(vy):.1f}"/>')
        partes.append(f'<text class="marca" x="{MARGEM_ESQ - 10}" y="{py(vy) + 5:.1f}" text-anchor="end">{_fmt(vy, 2)}</text>')

    # Eixos
    partes.append(f'<line class="eixo" x1="{MARGEM_ESQ}" y1="{MARGEM_SUP + alt}" x2="{MARGEM_ESQ + larg}" y2="{MARGEM_SUP + alt}"/>')
    partes.append(f'<line class="eixo" x1="{MARGEM_ESQ}" y1="{MARGEM_SUP}" x2="{MARGEM_ESQ}" y2="{MARGEM_SUP + alt}"/>')
    partes.append(f'<text class="rotulo-eixo" x="{MARGEM_ESQ + larg / 2}" y="{ALTURA - 18}" text-anchor="middle">{_("Distância até a melhor situação (D+) →")}</text>')
    partes.append(
        f'<text class="rotulo-eixo" transform="translate(22 {MARGEM_SUP + alt / 2}) rotate(-90)" '
        f'text-anchor="middle">{_("Distância até a pior situação (D−) →")}</text>'
    )

    # Linhas de quadrante (ponto médio dos dados), como no original
    xs = [r.d_mais for r in pontos]
    ys = [r.d_menos for r in pontos]
    x_meio, y_meio = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    partes.append(f'<line class="quadrante" x1="{px(x_meio):.1f}" y1="{MARGEM_SUP}" x2="{px(x_meio):.1f}" y2="{MARGEM_SUP + alt}"/>')
    partes.append(f'<line class="quadrante" x1="{MARGEM_ESQ}" y1="{py(y_meio):.1f}" x2="{MARGEM_ESQ + larg}" y2="{py(y_meio):.1f}"/>')

    # Nomes das regiões dos cantos (o sentido não depende só da posição)
    partes.append(f'<text class="regiao" x="{MARGEM_ESQ + 10}" y="{MARGEM_SUP + 18}">'
                  f'{_("↖ mais perto da melhor situação")}</text>')
    partes.append(f'<text class="regiao" x="{MARGEM_ESQ + larg - 10}" y="{MARGEM_SUP + alt - 10}" '
                  f'text-anchor="end">{_("mais perto da pior situação ↘")}</text>')

    # Pontos: cor pelo Csi; o resumo de cada paciente vai em atributos data-*
    raio = 5 if pequeno else 8
    total = len(pontos)
    for r in sorted(pontos, key=lambda r: -(r.posicao or 0)):  # o 1º da fila fica por cima
        x, y = px(r.d_mais), py(r.d_menos)
        pid = r.paciente.id
        dica = _("{id}: {pos}º na fila", id=pid, pos=r.posicao)
        alarme = "; ".join(str(t) for t in textos_alarme(r))
        if alarme:
            dica = Markup("{}. {} {}").format(dica, _("Sinal de alarme:"), alarme)
        dados = {
            "id": pid, "pos": r.posicao, "total": total,
            "csi": _fmt(r.csi, 4), "mu": _fmt(r.mu, 3), "nu": _fmt(r.nu, 3), "eta": _fmt(r.eta, 3),
            "dmais": _fmt(r.d_mais, 3), "dmenos": _fmt(r.d_menos, 3),
            "cx": f"{x:.1f}", "cy": f"{y:.1f}", "r": raio * (1.45 if alarme else 1),
        }
        if alarme:
            dados["alarme"] = alarme
        if url_paciente:
            dados["url"] = url_paciente(pid)
        atributos = " ".join(f'data-{k}="{escape(v)}"' for k, v in dados.items())
        partes.append(
            f'<g class="ponto" {atributos}><title>{dica}, Csi {_fmt(r.csi, 4)}</title>'
            f'{_forma(x, y, raio, cor_csi(r.csi), bool(alarme))}</g>'
        )

    partes.append("</svg>")
    return Markup("".join(partes)) + legenda_csi(any(r.alertas for r in pontos))
