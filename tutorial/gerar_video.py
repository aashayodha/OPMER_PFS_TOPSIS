"""Gera o vídeo tutorial narrado do OPMER PFS-TOPSIS.

Uso (na raiz do projeto, macOS com Google Chrome):
    python -m tutorial.gerar_video

Saídas em tutorial/saida/:
    tutorial_opmer.mp4   vídeo 1920×1080 com narração e legendas embutidas
    tutorial_opmer.srt   legendas separadas (para ativar/desativar no player)
    tutorial_opmer.vtt   as mesmas legendas em WebVTT (formato dos navegadores)
    transcricao.md       texto completo da narração

E, para a página "Tutorial em vídeo" do aplicativo, em opmer/web/static/video/:
    tutorial_opmer.mp4, tutorial_opmer.vtt, capa.jpg e transcricao.json

Acessibilidade do vídeo (WCAG 1.2.2, 1.2.3; COGA):
    - legendas sincronizadas frase a frase, em faixa de alto contraste;
    - transcrição completa em texto;
    - nenhum movimento: cada frase é uma imagem estática, com um único
      destaque por vez (contorno amarelo), para não dividir a atenção;
    - título da etapa sempre visível no alto.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import textwrap
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .captura import ESCALA, LARGURA, Servidor, capturar
from .roteiro import CENAS, PRONUNCIA, TEXTO_CAPA, TEXTO_RESUMO

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "saida"
ESTATICO = RAIZ.parent / "opmer" / "web" / "static" / "video"
TRABALHO = Path("/private/tmp/claude-501/s/079341855288/scratchpad/video")

VOZ, VELOCIDADE = "Luciana", 158   # palavras por minuto (um pouco mais lento que o padrão)
FPS = 10
W, H = 1920, 1080
TOPO, LEGENDA = 96, 210
AREA = (40, TOPO + 24, W - 40, H - LEGENDA - 24)   # região da imagem
PAUSA_FALA, PAUSA_CENA, INICIO = 0.45, 0.9, 0.6

FONTE = "/System/Library/Fonts/Supplemental/Verdana.ttf"
FONTE_N = "/System/Library/Fonts/Supplemental/Verdana Bold.ttf"
AZUL, AZUL_ESC, FUNDO, TEXTO = (11, 79, 156), (11, 61, 120), (243, 245, 248), (27, 31, 36)
AMARELO = (255, 191, 71)


def fonte(tam, negrito=False):
    return ImageFont.truetype(FONTE_N if negrito else FONTE, tam)


# --------------------------------------------------------------------- áudio
def pronunciar(texto: str) -> str:
    for k in sorted(PRONUNCIA, key=len, reverse=True):
        texto = texto.replace(k, PRONUNCIA[k])
    return texto


def narrar(texto: str) -> tuple[np.ndarray, int]:
    fala = pronunciar(texto)
    arq = TRABALHO / "audio" / (hashlib.sha1(f"{VOZ}{VELOCIDADE}{fala}".encode()).hexdigest()[:14] + ".wav")
    arq.parent.mkdir(parents=True, exist_ok=True)
    if not arq.exists():
        subprocess.run(["say", "-v", VOZ, "-r", str(VELOCIDADE), "--file-format=WAVE",
                        "--data-format=LEI16@22050", "-o", str(arq), fala], check=True)
    with wave.open(str(arq)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16), w.getframerate()


# ------------------------------------------------------------------- quadros
def base(titulo: str) -> Image.Image:
    im = Image.new("RGB", (W, H), FUNDO)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, TOPO), fill=AZUL_ESC)
    d.text((40, TOPO // 2), titulo, font=fonte(40, True), fill="white", anchor="lm")
    d.text((W - 40, TOPO // 2), "OPMER PFS-TOPSIS", font=fonte(26), fill="white", anchor="rm")
    return im


def legenda(im: Image.Image, texto: str) -> Image.Image:
    im = im.copy()
    d = ImageDraw.Draw(im)
    d.rectangle((0, H - LEGENDA, W, H), fill=(17, 17, 17))
    f = fonte(46)
    linhas = textwrap.wrap(texto, 58)
    alt = 62
    y0 = H - LEGENDA / 2 - (len(linhas) - 1) * alt / 2
    for i, l in enumerate(linhas):
        d.text((W / 2, y0 + i * alt), l, font=f, fill="white", anchor="mm")
    return im


def quadro_capa(titulo: str) -> Image.Image:
    im = base(titulo)
    d = ImageDraw.Draw(im)
    cy = (TOPO + H - LEGENDA) / 2
    d.text((W / 2, cy - 170), TEXTO_CAPA[0].upper(), font=fonte(38, True), fill=AZUL, anchor="mm")
    d.text((W / 2, cy - 90), TEXTO_CAPA[1], font=fonte(58), fill=TEXTO, anchor="mm")
    d.text((W / 2, cy + 10), TEXTO_CAPA[2], font=fonte(96, True), fill=AZUL_ESC, anchor="mm")
    d.rounded_rectangle((W / 2 - 520, cy + 100, W / 2 + 520, cy + 108), 4, fill=AMARELO)
    d.text((W / 2, cy + 170), TEXTO_CAPA[3], font=fonte(40), fill=TEXTO, anchor="mm")
    return im


def quadro_resumo(titulo: str) -> Image.Image:
    im = base(titulo)
    d = ImageDraw.Draw(im)
    x, y = 300, TOPO + 90
    for num, txt in TEXTO_RESUMO:
        d.ellipse((x, y - 34, x + 68, y + 34), fill=AZUL)
        d.text((x + 34, y), num, font=fonte(38, True), fill="white", anchor="mm")
        d.text((x + 110, y), txt, font=fonte(48), fill=TEXTO, anchor="lm")
        y += 128
    return im


def _uniao(rects: dict, seletor: str):
    return rects[seletor] if seletor else None


def quadro_tela(titulo, png: Path, rects: dict, foco: str, destaque: str | None) -> Image.Image:
    pagina = Image.open(png).convert("RGB")
    x0, y0, x1, y1 = rects[foco]
    pad = 28
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    larg_area, alt_area = AREA[2] - AREA[0], AREA[3] - AREA[1]
    proporcao = larg_area / alt_area
    w, h = x1 - x0, y1 - y0
    w = min(max(w, 640), LARGURA)  # não ampliar demais nem passar da página
    if w / h < proporcao:   # alto demais: alarga
        w = min(h * proporcao, LARGURA)
    else:                   # largo demais: aumenta a altura
        h = w / proporcao
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x0 = min(max(cx - w / 2, 0), LARGURA - w)
    y0 = max(cy - h / 2, 0)
    x1, y1 = x0 + w, min(y0 + h, rects["__altura"])
    corte = pagina.crop(tuple(int(v * ESCALA) for v in (x0, y0, x1, y1)))
    escala = min(larg_area / corte.width, alt_area / corte.height, 1.0)
    corte = corte.resize((int(corte.width * escala), int(corte.height * escala)), Image.LANCZOS)
    im = base(titulo)
    ox = AREA[0] + (larg_area - corte.width) // 2
    oy = AREA[1] + (alt_area - corte.height) // 2
    d = ImageDraw.Draw(im)
    d.rectangle((ox - 2, oy - 2, ox + corte.width + 1, oy + corte.height + 1), outline=(190, 197, 207), width=2)
    im.paste(corte, (ox, oy))
    if destaque:
        a0, b0, a1, b1 = rects[destaque]
        f = ESCALA * escala
        r = (ox + (a0 - x0) * f - 10, oy + (b0 - y0) * f - 10, ox + (a1 - x0) * f + 10, oy + (b1 - y0) * f + 10)
        r = (max(r[0], ox - 6), max(r[1], oy - 6), min(r[2], ox + corte.width + 6), min(r[3], oy + corte.height + 6))
        d.rounded_rectangle(r, 12, outline=TEXTO, width=10)
        d.rounded_rectangle((r[0] + 3, r[1] + 3, r[2] - 3, r[3] - 3), 10, outline=AMARELO, width=6)
    return im


# ------------------------------------------------------------------ legendas
def blocos_legenda(texto: str, maximo: int = 112) -> list[str]:
    """Divide a frase em blocos de até 2 linhas, preferindo cortar em pontuação."""
    if len(texto) <= maximo:
        return [texto]
    partes, atual = [], ""
    for pedaco in texto.replace(": ", ":|").replace(". ", ".|").replace(", ", ",|").split("|"):
        if atual and len(atual) + 1 + len(pedaco) > maximo:
            partes.append(atual)
            atual = pedaco
        else:
            atual = f"{atual} {pedaco}".strip()
    partes.append(atual)
    final = []
    for p in partes:
        final.extend(textwrap.wrap(p, maximo) if len(p) > maximo else [p])
    return final


def tempo_srt(s: float) -> str:
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


# ---------------------------------------------------------------------- main
def main():
    SAIDA.mkdir(exist_ok=True)
    (TRABALHO / "telas").mkdir(parents=True, exist_ok=True)

    # 1) narração e roteiro de quadros
    segmentos = []   # (início, fim, imagem-base, texto da legenda)
    audio, taxa = [], 22050
    t = 0.0

    def silencio(seg):
        nonlocal t
        audio.append(np.zeros(int(seg * taxa), dtype=np.int16))
        t += seg

    silencio(INICIO)
    with Servidor():
        for cena in CENAS:
            for texto, tela, foco, destaque in cena["falas"]:
                if tela == "capa":
                    img = quadro_capa(cena["titulo"])
                elif tela == "resumo":
                    img = quadro_resumo(cena["titulo"])
                else:
                    png, rects = capturar(tela, [foco, destaque], TRABALHO / "telas")
                    img = quadro_tela(cena["titulo"], png, rects, foco, destaque)
                amostras, taxa = narrar(texto)
                dur = len(amostras) / taxa
                blocos = blocos_legenda(texto)
                total = sum(len(b) for b in blocos)
                ini = t
                for b in blocos:
                    fim = ini + dur * len(b) / total
                    segmentos.append((ini, fim, img, b))
                    ini = fim
                audio.append(amostras)
                t += dur
                silencio(PAUSA_FALA)
                segmentos[-1] = (*segmentos[-1][:1], t, *segmentos[-1][2:])  # legenda fica na pausa
            silencio(PAUSA_CENA - PAUSA_FALA)
            segmentos[-1] = (*segmentos[-1][:1], t, *segmentos[-1][2:])
            print(f"  cena pronta: {cena['titulo']}  ({t:.0f} s)")

    # 2) áudio
    wav = TRABALHO / "narracao.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(taxa)
        w.writeframes(np.concatenate(audio).tobytes())

    # 3) vídeo sem som
    mudo = TRABALHO / "video_mudo.mp4"
    vw = cv2.VideoWriter(str(mudo), cv2.VideoWriter_fourcc(*"avc1"), FPS, (W, H))
    quadro_atual, id_atual, n = None, None, 0
    for ini, fim, img, texto in segmentos:
        chave = (id(img), texto)
        if chave != id_atual:
            quadro_atual = cv2.cvtColor(np.array(legenda(img, texto)), cv2.COLOR_RGB2BGR)
            id_atual = chave
        while n < round(fim * FPS):
            vw.write(quadro_atual)
            n += 1
    vw.release()

    # 4) juntar áudio + vídeo (AVFoundation)
    final = SAIDA / "tutorial_opmer.mp4"
    r = subprocess.run(["swift", str(RAIZ / "juntar_audio.swift"), str(mudo), str(wav), str(final)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(r.stdout + r.stderr)

    # 5) legendas .srt e transcrição
    with open(SAIDA / "tutorial_opmer.srt", "w", encoding="utf-8") as f:
        for i, (ini, fim, _, texto) in enumerate(segmentos, 1):
            linhas = "\n".join(textwrap.wrap(texto, 58))
            f.write(f"{i}\n{tempo_srt(ini)} --> {tempo_srt(fim)}\n{linhas}\n\n")
    with open(SAIDA / "transcricao.md", "w", encoding="utf-8") as f:
        f.write("# Transcrição do vídeo tutorial — OPMER PFS-TOPSIS\n\n")
        f.write(f"Duração: {int(t // 60)} min {int(t % 60)} s. Narração em português do Brasil.\n\n")
        for cena in CENAS:
            f.write(f"## {cena['titulo']}\n\n")
            f.write(" ".join(fala[0] for fala in cena["falas"]) + "\n\n")
    with open(SAIDA / "tutorial_opmer.vtt", "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for i, (ini, fim, _, texto) in enumerate(segmentos, 1):
            linhas = "\n".join(textwrap.wrap(texto, 58))
            f.write(f"{i}\n{tempo_srt(ini).replace(',', '.')} --> {tempo_srt(fim).replace(',', '.')}\n{linhas}\n\n")

    # 6) cópia para a página do aplicativo
    ESTATICO.mkdir(parents=True, exist_ok=True)
    for nome in ("tutorial_opmer.mp4", "tutorial_opmer.vtt"):
        shutil.copyfile(SAIDA / nome, ESTATICO / nome)
    quadro_capa(CENAS[0]["titulo"]).resize((960, 540), Image.LANCZOS).save(ESTATICO / "capa.jpg", quality=85)
    transcricao = {"duracao_s": round(t), "cenas": [
        {"titulo": c["titulo"], "texto": " ".join(fala[0] for fala in c["falas"])} for c in CENAS]}
    (ESTATICO / "transcricao.json").write_text(json.dumps(transcricao, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Pronto: {final} ({t / 60:.1f} min)")


if __name__ == "__main__":
    main()
