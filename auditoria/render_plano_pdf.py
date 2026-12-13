"""Renderiza o plano de acao (Markdown) em PDF A4, offline.

Markdown -> HTML estilizado -> Chrome headless (--print-to-pdf) -> rodape com
numeracao de paginas via PyMuPDF.
"""

from __future__ import annotations

import html as _html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGEM = RAIZ / "auditoria" / "PLANO_ACAO_ATUALIZADO_2026-12-13.md"
HTML_SAIDA = RAIZ / "build" / "plano_acao.html"
PDF_SAIDA = RAIZ / "auditoria" / "PLANO_ACAO_ATUALIZADO_2026-12-13.pdf"
PDF_BASE = RAIZ / "build" / "plano_acao_base.pdf"
PDF_FINAL = RAIZ / "build" / "plano_acao_final.pdf"
PDF_BASE = RAIZ / "build" / "plano_acao_base.pdf"
PDF_FINAL = RAIZ / "build" / "plano_acao_final.pdf"

CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

CSS = """
@page { size: A4; margin: 17mm 15mm 18mm 15mm; }
* { box-sizing: border-box; }
body {
  font-family: "Segoe UI", "Calibri", Arial, sans-serif;
  font-size: 10pt; line-height: 1.45; color: #1B2430; margin: 0;
}
.capa { border-left: 5px solid #00A3C4; padding: 4px 0 4px 14px; margin-bottom: 18px; }
.capa h1 { font-size: 21pt; margin: 0 0 2px 0; color: #0B3D5C; letter-spacing: -0.2px; }
.capa .sub { font-size: 10.5pt; color: #4A5A6A; margin: 0 0 10px 0; }
.capa table { width: 100%; border-collapse: collapse; font-size: 8.8pt; margin: 0; }
.capa td { border: none; padding: 2px 8px 2px 0; vertical-align: top; }
.capa td.rot { color: #6B7A88; width: 62px; font-weight: 600; }
h1 { font-size: 19pt; color: #0B3D5C; margin: 0 0 10px 0; }
h2 {
  font-size: 13.5pt; color: #0B3D5C; margin: 20px 0 8px 0;
  padding-bottom: 3px; border-bottom: 1.2px solid #CFE3EC;
  page-break-after: avoid;
}
h3 { font-size: 11pt; color: #14496B; margin: 14px 0 5px 0; page-break-after: avoid; }
p { margin: 0 0 7px 0; text-align: justify; }
ul, ol { margin: 0 0 8px 0; padding-left: 18px; }
li { margin: 0 0 3px 0; }
li > ul, li > ol { margin-top: 3px; }
code {
  font-family: "Cascadia Mono", Consolas, monospace; font-size: 8.6pt;
  background: #EFF3F6; border: 0.5px solid #DCE4EA; border-radius: 3px;
  padding: 0 3px; color: #123;
}
pre { background: #F4F7F9; border: 0.6px solid #DCE4EA; border-radius: 4px;
      padding: 8px; overflow: hidden; page-break-inside: avoid; }
pre code { border: none; background: none; }
table { width: 100%; border-collapse: collapse; margin: 4px 0 11px 0; font-size: 8.7pt; }
thead { display: table-header-group; }
th {
  background: #E8F1F6; color: #0B3D5C; text-align: left;
  border: 0.6px solid #C7D8E2; padding: 4px 6px; font-weight: 600;
}
td { border: 0.6px solid #D5E1E8; padding: 4px 6px; vertical-align: top; }
tr { page-break-inside: avoid; }
tbody tr:nth-child(even) { background: #FAFCFD; }
blockquote {
  margin: 6px 0 9px 0; padding: 5px 10px; border-left: 3px solid #B9D4E2;
  background: #F6FAFC; color: #34495A;
}
hr { border: none; border-top: 0.7px solid #DCE4EA; margin: 12px 0; }
a { color: #0B6E8F; text-decoration: none; }
strong { color: #0E1A26; }
.selo {
  display: inline-block; font-size: 6.6pt; font-weight: 700; letter-spacing: 0.4px;
  padding: 1px 4px; margin-right: 4px; border-radius: 3px; vertical-align: 1px;
  border: 0.7px solid; white-space: nowrap;
}
.selo-ok { color: #1A7F37; border-color: #9BD3A9; background: #EAF7EE; }
.selo-parcial { color: #8A6100; border-color: #E4CE8B; background: #FCF6E4; }
.selo-pend { color: #5B6B78; border-color: #CBD6DE; background: #F2F5F7; }
"""

CRASE = "\x60"


def _selos(texto):
    """Troca emoji de status por selos HTML legiveis no papel."""

    mapa = {
        "\u2705": ("selo-ok", "OK"),
        "\U0001F7E2": ("selo-ok", "ATIVO"),
        "\U0001F7E1": ("selo-parcial", "ABERTA"),
        "\u2B1C": ("selo-pend", "PENDENTE"),
        "\u23F8": ("selo-pend", "PAUSADO"),
    }
    for emoji, (classe, rotulo) in mapa.items():
        texto = texto.replace(emoji, '<span class="selo ' + classe + '">' + rotulo + "</span>")
    return texto


def inline(texto):
    """Formata negrito, italico, codigo e links de uma linha."""

    saida = _selos(_html.escape(texto))
    saida = re.sub(r"\x60([^\x60]+)\x60", r"<code>\1</code>", saida)
    saida = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", saida)
    saida = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", saida)

    def _link(match):
        rotulo, url = match.group(1), match.group(2)
        if url.startswith(("http://", "https://")):
            return '<a href="' + url + '">' + rotulo + "</a>"
        return rotulo

    saida = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, saida)
    return saida


def _linha_tabela(linha):
    return linha.strip().startswith("|")


def _separador_tabela(linha):
    return bool(re.fullmatch(r"\|?[\s:|-]+\|?", linha.strip())) and "-" in linha


def _celulas(linha):
    bruto = linha.strip()
    if bruto.startswith("|"):
        bruto = bruto[1:]
    if bruto.endswith("|"):
        bruto = bruto[:-1]
    return [celula.strip() for celula in bruto.split("|")]


def _lista(itens):
    """Monta ul/ol com no maximo dois niveis (recuo de 2 espacos)."""

    partes = []
    pilha = []

    for recuo, texto, numerado in itens:
        nivel = 1 if recuo >= 2 else 0
        tag = "ol" if numerado else "ul"

        while len(pilha) > nivel + 1:
            partes.append("</li></" + pilha.pop() + ">")

        if len(pilha) == nivel + 1:
            partes.append("</li>")
            if pilha[-1] != tag:
                partes.append("</" + pilha.pop() + "><" + tag + ">")
                pilha.append(tag)
        else:
            partes.append("<" + tag + ">")
            pilha.append(tag)

        partes.append("<li>" + inline(texto))

    while pilha:
        partes.append("</li></" + pilha.pop() + ">")

    return "".join(partes)


def converter(markdown):
    """Devolve (capa, corpo) em HTML a partir do Markdown."""

    linhas = markdown.splitlines()
    corpo = []
    i = 0
    capa_titulo = "Plano de acao"
    capa_meta = []

    while i < len(linhas):
        linha = linhas[i]
        limpa = linha.strip()

        if not limpa:
            i += 1
            continue

        if limpa in ("---", "***", "___"):
            corpo.append("<hr>")
            i += 1
            continue

        if limpa.startswith(CRASE * 3):
            i += 1
            bloco = []
            while i < len(linhas) and not linhas[i].strip().startswith(CRASE * 3):
                bloco.append(_html.escape(linhas[i]))
                i += 1
            i += 1
            corpo.append("<pre><code>" + "\n".join(bloco) + "</code></pre>")
            continue

        titulo = re.match(r"^(#{1,6})\s+(.*)$", linha)
        if titulo:
            nivel = len(titulo.group(1))
            texto = inline(titulo.group(2).strip())
            if nivel == 1:
                capa_titulo = re.sub(r"<[^>]+>", "", texto)
            else:
                corpo.append("<h" + str(nivel) + ">" + texto + "</h" + str(nivel) + ">")
            i += 1
            continue

        if (
            _linha_tabela(linha)
            and i + 1 < len(linhas)
            and _separador_tabela(linhas[i + 1])
        ):
            cabecalho = _celulas(linha)
            i += 2
            linhas_corpo = []
            while i < len(linhas) and _linha_tabela(linhas[i]):
                linhas_corpo.append(_celulas(linhas[i]))
                i += 1
            partes = ["<table><thead><tr>"]
            partes += ["<th>" + inline(c) + "</th>" for c in cabecalho]
            partes.append("</tr></thead><tbody>")
            for celulas in linhas_corpo:
                partes.append(
                    "<tr>"
                    + "".join("<td>" + inline(c) + "</td>" for c in celulas)
                    + "</tr>"
                )
            partes.append("</tbody></table>")
            corpo.append("".join(partes))
            continue

        if re.match(r"^[-*]\s+", linha) or re.match(r"^\d+\.\s+", linha):
            itens = []
            while i < len(linhas):
                atual = linhas[i]
                if not atual.strip():
                    i += 1
                    if i < len(linhas) and (
                        re.match(r"^\s+[-*]\s+", linhas[i])
                        or re.match(r"^\s+\d+\.\s+", linhas[i])
                    ):
                        continue
                    break
                ordem = re.match(r"^(\s*)(\d+)\.\s+(.*)$", atual)
                marca = re.match(r"^(\s*)[-*]\s+(.*)$", atual)
                if ordem:
                    itens.append((len(ordem.group(1)), ordem.group(3), True))
                elif marca:
                    itens.append((len(marca.group(1)), marca.group(2), False))
                else:
                    break
                i += 1
            corpo.append(_lista(itens))
            continue

        if limpa.startswith(">"):
            citacao = []
            while i < len(linhas) and linhas[i].strip().startswith(">"):
                citacao.append(linhas[i].strip().lstrip(">").strip())
                i += 1
            corpo.append("<blockquote>" + inline(" ".join(citacao)) + "</blockquote>")
            continue

        if re.match(r"^\*\*(Data|Base|Estado|Versao|Versão|Autoria):\*\*", limpa):
            chave, _, valor = limpa.partition(":**")
            capa_meta.append(
                (chave.strip("*: "), re.sub(r"\s{2}$", "", valor.strip(" :")))
            )
            i += 1
            continue

        paragrafo = [limpa]
        i += 1
        while i < len(linhas):
            proxima = linhas[i]
            if not proxima.strip():
                break
            if re.match(
                r"^(#{1,6})\s|^[-*]\s|^\d+\.\s|^\||^>|^" + CRASE * 3 + r"|^---$",
                proxima.strip(),
            ):
                break
            paragrafo.append(proxima.strip())
            i += 1
        corpo.append("<p>" + inline(" ".join(paragrafo)) + "</p>")

    meta_html = "".join(
        '<tr><td class="rot">' + _html.escape(rot) + "</td><td>" + inline(valor) + "</td></tr>"
        for rot, valor in capa_meta
    )
    capa = (
        '<div class="capa">'
        "<h1>" + _html.escape(capa_titulo) + "</h1>"
        '<p class="sub">NexusGeo IA v1.0.0 - planejamento de fases F0 a F11 e MVP D0-D4</p>'
        "<table>" + meta_html + "</table>"
        "</div>"
    )
    return capa, "\n".join(corpo)


def montar_html(capa, corpo):
    return (
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
        "<title>NexusGeo IA - Plano de acao atualizado</title>"
        "<style>" + CSS + "</style></head><body>" + capa + corpo + "</body></html>"
    )


def imprimir(html_path, pdf_path):
    navegador = CHROME if CHROME.exists() else EDGE
    if not navegador.exists():
        raise SystemExit("Chrome/Edge nao encontrado para imprimir o PDF.")

    with tempfile.TemporaryDirectory() as perfil:
        comando = [
            str(navegador),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--user-data-dir=" + perfil,
            "--no-pdf-header-footer",
            "--print-to-pdf=" + str(pdf_path),
            html_path.as_uri(),
        ]
        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=180,
        )

    if not pdf_path.exists():
        raise SystemExit(
            "Falha ao gerar PDF: " + (resultado.stderr or resultado.stdout)[:800]
        )


def numerar_paginas(origem, destino):
    import fitz

    documento = fitz.open(origem)
    total = documento.page_count
    rodape = "NexusGeo IA — Plano de ação atualizado — 2026-12-13"

    for numero, pagina in enumerate(documento, start=1):
        largura, altura = pagina.rect.width, pagina.rect.height
        y = altura - 26
        pagina.draw_line(
            fitz.Point(42, y - 8),
            fitz.Point(largura - 42, y - 8),
            color=(0.82, 0.86, 0.89),
            width=0.6,
        )
        pagina.insert_text(
            fitz.Point(42, y + 2),
            rodape,
            fontsize=7.2,
            fontname="helv",
            color=(0.42, 0.47, 0.52),
        )
        rotulo = "Página " + str(numero) + " de " + str(total)
        largura_rotulo = fitz.get_text_length(rotulo, fontname="helv", fontsize=7.2)
        pagina.insert_text(
            fitz.Point(largura - 42 - largura_rotulo, y + 2),
            rotulo,
            fontsize=7.2,
            fontname="helv",
            color=(0.42, 0.47, 0.52),
        )

    # Grava sempre um arquivo novo: o save incremental falha quando o
    # destino está aberto em um visualizador (Windows: Permission denied).
    documento.save(destino, garbage=3, deflate=True)
    documento.close()

    return total


def main():
    markdown = ORIGEM.read_text(encoding="utf-8")
    capa, corpo = converter(markdown)
    HTML_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    HTML_SAIDA.write_text(montar_html(capa, corpo), encoding="utf-8")
    imprimir(HTML_SAIDA, PDF_BASE)
    total = numerar_paginas(PDF_BASE, PDF_FINAL)

    destino = PDF_SAIDA

    try:
        shutil.copyfile(PDF_FINAL, destino)
    except PermissionError:
        # Visualizador aberto sobre o destino: entrega ao lado, sem falhar.
        destino = PDF_SAIDA.with_name(PDF_SAIDA.stem + "-novo.pdf")
        shutil.copyfile(PDF_FINAL, destino)
        print("AVISO: PDF de destino em uso; gravado em", destino)

    print("HTML:", HTML_SAIDA)
    print("PDF:", destino, destino.stat().st_size, "bytes")
    print("Paginas:", total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
