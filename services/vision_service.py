"""Leitura visual de figuras e tabelas (F7, qwen3-vl).

O OCR do :mod:`services.document_parser` transforma a página em texto, mas
perde a estrutura de tabelas e ignora figuras. Esta camada pede ao modelo
de visão local (``qwen3-vl:4b``) que leia a página renderizada e devolva
tabelas, figuras e uma transcrição; o texto do OCR e a transcrição são
comparados para marcar ``revisar`` quando divergem.

Decisões de segurança:

- o modelo é local e opcional (``NEXUSGEO_VISAO=0`` desliga);
- a análise é sob demanda e cacheada por SHA-256 do arquivo + modelo;
- qualquer falha devolve ``ok=False`` com motivo, nunca tabela inventada;
- ``revisar`` é sempre explicado em ``motivos`` (confiança baixa, linha
  desalinhada, OCR divergente ou JSON inválido).
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from config import DATA_DIR, OLLAMA_HOST, OLLAMA_KEEP_ALIVE_AUXILIAR

MODELO_PADRAO = "qwen3-vl:4b"
MAXIMO_PAGINAS = 3
DPI_PAGINA = 110
LARGURA_MAXIMA_PX = 1600
LIMITE_TEXTO_OCR = 4000
CONFIANCA_MINIMA = 0.6
SOBREPOSICAO_MINIMA_OCR = 0.5

EXTENSOES_VISAO = (".pdf", ".png", ".jpg", ".jpeg", ".webp")

# Triagem automática de páginas (F7): evita gastar o VLM em páginas só de
# texto ou com desenhos decorativos. Limiares em fração da área da página.
AREA_MINIMA_IMAGEM = 0.02
LADO_MINIMO_IMAGEM = 32.0
AREA_MINIMA_DESENHO = 0.03
AREA_MAXIMA_FUNDO = 0.92
AREA_MINIMA_AGRUPAMENTO = 0.10
MINIMO_DESENHOS_AGRUPADOS = 6

_CACHE = DATA_DIR / "cache_visao"

_PROMPT = (
    "Responda SOMENTE com o JSON final, sem qualquer explicação.\n"
    "Leia a imagem da página e devolva um objeto JSON com:\n"
    '{"tabelas": [{"titulo": "...", "colunas": ["..."], "linhas": [["..."]]}],'
    ' "figuras": [{"titulo": "...", "descricao": "..."}],'
    ' "texto": "transcrição curta do texto visível",'
    ' "confianca": 0.0}\n'
    "Regras:\n"
    "- Copie os valores da tabela exatamente como aparecem, sem inferir.\n"
    "- Se não houver tabela ou figura, use lista vazia.\n"
    "- confianca é sua certeza na leitura (0 a 1).\n"
    "- Responda no idioma do documento quando precisar escrever descrições.\n"
)


def visao_ativa():
    """Indica se a leitura visual está ligada (default ligada)."""

    valor = str(os.environ.get("NEXUSGEO_VISAO", "1")).strip().lower()

    return valor not in {"0", "false", "nao", "não", "no", "off"}


def modelo_visao():
    """Modelo de visão configurado."""

    return os.environ.get("NEXUSGEO_VISAO_MODELO", MODELO_PADRAO).strip()


def _texto_normalizado(texto):
    decomposto = unicodedata.normalize("NFD", str(texto or ""))
    sem_acento = "".join(
        caractere
        for caractere in decomposto
        if unicodedata.category(caractere) != "Mn"
    )

    return " ".join(sem_acento.lower().split())


def _tokens(texto):
    return [
        token
        for token in re.findall(r"[a-z0-9]{3,}", _texto_normalizado(texto))
    ]


def sobreposicao_ocr(texto_visao, texto_ocr):
    """Fração dos tokens da transcrição visual que aparecem no OCR."""

    tokens_visao = set(_tokens(texto_visao))
    tokens_ocr = set(_tokens(texto_ocr))

    if not tokens_visao or not tokens_ocr:
        return None

    return len(tokens_visao & tokens_ocr) / len(tokens_visao)


def _json_do_texto(texto):
    """Último objeto JSON válido do texto (o modelo às vezes pensa antes)."""

    bruto = str(texto or "")
    fim = bruto.rfind("}")

    while fim != -1:
        inicio = bruto.rfind("{", 0, fim)

        while inicio != -1:
            try:
                return json.loads(bruto[inicio:fim + 1])
            except ValueError:
                inicio = bruto.rfind("{", 0, inicio)

        fim = bruto.rfind("}", 0, fim)

    return None


def _resposta_da_chat(resposta):
    """(content, thinking) do retorno do cliente Ollama."""

    mensagem = (
        resposta.get("message")
        if isinstance(resposta, dict)
        else getattr(resposta, "message", None)
    ) or {}

    if isinstance(mensagem, dict):
        return str(mensagem.get("content") or ""), str(mensagem.get("thinking") or "")

    return (
        str(getattr(mensagem, "content", "") or ""),
        str(getattr(mensagem, "thinking", "") or ""),
    )


def _chat(png_bytes, idioma=None):
    """Chamada de visão (ponto de injeção em teste)."""

    from ollama import Client

    cliente = Client(host=OLLAMA_HOST, timeout=300)
    mensagem = {
        "role": "user",
        "content": _PROMPT,
        "images": [base64.b64encode(png_bytes).decode("ascii")],
    }

    resposta = cliente.chat(
        model=modelo_visao(),
        messages=[mensagem],
        format="json",
        think=False,
        keep_alive=OLLAMA_KEEP_ALIVE_AUXILIAR,
        # O qwen3-vl gasta boa parte do orçamento no raciocínio interno antes
        # de emitir o JSON; com 1500 o objeto saía truncado.
        options={"temperature": 0, "num_predict": 3000},
    )

    return _resposta_da_chat(resposta)


def _normalizar_tabela(bruta):
    """Colunas e linhas com o mesmo número de células."""

    if not isinstance(bruta, dict):
        return None

    colunas = [str(item).strip() for item in (bruta.get("colunas") or [])]
    linhas = []

    for linha in bruta.get("linhas") or []:
        if not isinstance(linha, (list, tuple)):
            continue

        linhas.append([str(celula).strip() for celula in linha])

    if not colunas and not linhas:
        return None

    return {
        "titulo": str(bruta.get("titulo") or "").strip(),
        "colunas": colunas,
        "linhas": linhas,
    }


def _avaliar_tabela(tabela):
    """Motivos de revisão específicos de uma tabela."""

    motivos = []
    colunas = tabela.get("colunas") or []
    linhas = tabela.get("linhas") or []
    largura = len(colunas)

    if largura and any(len(linha) != largura for linha in linhas):
        motivos.append("linha_desalinhada")

    celulas = [celula for linha in linhas for celula in linha]

    if celulas:
        vazias = sum(1 for celula in celulas if not celula)

        if vazias / len(celulas) > 0.3:
            motivos.append("celulas_vazias")

    return motivos


def descrever_pagina(png_bytes, texto_ocr="", idioma=None):
    """Lê uma página renderizada e devolve tabelas, figuras e o selo revisar."""

    try:
        conteudo, pensamento = _chat(png_bytes, idioma=idioma)
    except Exception as erro:  # noqa: BLE001 - modelo local pode estar fora
        return {
            "ok": False,
            "erro": str(erro)[:240],
            "tabelas": [],
            "figuras": [],
            "texto": "",
            "confianca": None,
            "revisar": True,
            "motivos": ["modelo_indisponivel"],
        }

    dados = _json_do_texto(conteudo) or _json_do_texto(pensamento)
    motivos = []

    if not isinstance(dados, dict):
        return {
            "ok": False,
            "erro": "resposta sem JSON",
            "tabelas": [],
            "figuras": [],
            "texto": "",
            "confianca": None,
            "revisar": True,
            "motivos": ["json_invalido"],
        }

    tabelas = [
        tabela
        for tabela in (
            _normalizar_tabela(item) for item in (dados.get("tabelas") or [])
        )
        if tabela
    ]
    figuras = [
        {
            "titulo": str(figura.get("titulo") or "").strip(),
            "descricao": str(figura.get("descricao") or "").strip(),
        }
        for figura in (dados.get("figuras") or [])
        if isinstance(figura, dict)
        and (figura.get("titulo") or figura.get("descricao"))
    ]
    texto_visao = str(dados.get("texto") or "").strip()

    try:
        confianca = float(dados.get("confianca"))
    except (TypeError, ValueError):
        confianca = None

    if confianca is None:
        motivos.append("confianca_ausente")
    elif confianca < CONFIANCA_MINIMA:
        motivos.append("confianca_baixa")

    for tabela in tabelas:
        motivos.extend(_avaliar_tabela(tabela))

    cobertura = sobreposicao_ocr(texto_visao, texto_ocr[:LIMITE_TEXTO_OCR])

    if cobertura is not None and cobertura < SOBREPOSICAO_MINIMA_OCR:
        motivos.append("ocr_divergente")

    return {
        "ok": True,
        "erro": None,
        "tabelas": tabelas,
        "figuras": figuras,
        "texto": texto_visao[:LIMITE_TEXTO_OCR],
        "confianca": confianca,
        "sobreposicao_ocr": (
            round(cobertura, 3) if cobertura is not None else None
        ),
        "revisar": bool(motivos),
        "motivos": motivos,
    }


def _importar_fitz():
    try:
        import fitz
    except ImportError:  # pragma: no cover - ambiente sem PyMuPDF
        return None

    return fitz


def _renderizar_pagina(documento, numero, dpi=DPI_PAGINA):
    """PNG da página, com largura limitada para não estourar o payload."""

    pagina = documento[numero]
    zoom = dpi / 72
    pixmap = pagina.get_pixmap(matrix=_matriz(zoom))

    if pixmap.width > LARGURA_MAXIMA_PX:
        fator = LARGURA_MAXIMA_PX / pixmap.width
        pixmap = pagina.get_pixmap(matrix=_matriz(zoom * fator))

    return pixmap.tobytes("png")


def _matriz(zoom):
    fitz = _importar_fitz()

    return fitz.Matrix(zoom, zoom)


def _area_do_retangulo(rect):
    try:
        return max(0.0, float(rect.width)) * max(0.0, float(rect.height))
    except AttributeError:
        largura = max(0.0, float(rect[2]) - float(rect[0]))
        altura = max(0.0, float(rect[3]) - float(rect[1]))
        return largura * altura


def _rect_para_tupla(rect):
    return (
        float(rect[0]),
        float(rect[1]),
        float(rect[2]),
        float(rect[3]),
    )


def _pagina_tem_conteudo_visual(pagina):
    """Heurística de triagem: imagem grande ou desenho vetorial relevante.

    Ignora ruído comum de páginas de texto (logos pequenos, linhas finas,
    molduras e fundos de página inteira) e aceita:
    - imagem com área e lado mínimos;
    - desenho vetorial grande (como no teste de tabela/figura);
    - agrupamento de barras/formas pequenas cobrindo uma região relevante.
    """

    largura = float(getattr(pagina.rect, "width", 0.0) or 0.0)
    altura = float(getattr(pagina.rect, "height", 0.0) or 0.0)
    area_pagina = max(1.0, largura * altura)

    try:
        imagens = pagina.get_image_info(xrefs=True) or []
    except Exception:  # pragma: no cover - versões antigas do PyMuPDF
        imagens = []

    for imagem in imagens:
        bbox = imagem.get("bbox")
        if not bbox:
            continue
        largura_img = max(0.0, float(bbox[2]) - float(bbox[0]))
        altura_img = max(0.0, float(bbox[3]) - float(bbox[1]))
        area = largura_img * altura_img / area_pagina
        if (
            area >= AREA_MINIMA_IMAGEM
            and largura_img >= LADO_MINIMO_IMAGEM
            and altura_img >= LADO_MINIMO_IMAGEM
        ):
            return True

    try:
        desenhos = pagina.get_drawings() or []
    except Exception:  # pragma: no cover - página sem vetor
        desenhos = []

    pequenos = []
    tem_curva_ou_preenchimento = False

    for desenho in desenhos:
        rect = desenho.get("rect")
        if rect is None:
            continue
        largura_d = max(0.0, float(rect.width))
        altura_d = max(0.0, float(rect.height))
        area_rel = largura_d * altura_d / area_pagina

        if area_rel >= AREA_MAXIMA_FUNDO:
            continue
        if min(largura_d, altura_d) <= 1.5:
            continue

        itens = desenho.get("items") or []
        preenchido = desenho.get("fill") is not None
        tem_curva = any(
            isinstance(item, (list, tuple)) and item and item[0] in {"c", "qu"}
            for item in itens
        )

        if tem_curva or preenchido:
            tem_curva_ou_preenchimento = True

        if area_rel >= AREA_MINIMA_DESENHO:
            return True

        pequenos.append(_rect_para_tupla(rect))

    if (
        tem_curva_ou_preenchimento
        and len(pequenos) >= MINIMO_DESENHOS_AGRUPADOS
    ):
        x0 = min(rect[0] for rect in pequenos)
        y0 = min(rect[1] for rect in pequenos)
        x1 = max(rect[2] for rect in pequenos)
        y1 = max(rect[3] for rect in pequenos)
        area_agrupada = max(0.0, x1 - x0) * max(0.0, y1 - y0) / area_pagina
        if area_agrupada >= AREA_MINIMA_AGRUPAMENTO:
            return True

    return False


def _paginas_com_imagem(documento, limite):
    """Páginas com conteúdo visual relevante, até o limite."""

    escolhidas = []

    for numero in range(documento.page_count):
        pagina = documento[numero]

        if _pagina_tem_conteudo_visual(pagina):
            escolhidas.append(numero)

        if len(escolhidas) >= limite:
            break

    return escolhidas


def _assinatura(caminho):
    digest = hashlib.sha256()

    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1 << 20), b""):
            digest.update(bloco)

    return digest.hexdigest()


def _caminho_cache(caminho):
    _CACHE.mkdir(parents=True, exist_ok=True)

    return _CACHE / f"{_assinatura(caminho)[:32]}.json"


def carregar_analise(caminho):
    """Análise visual cacheada do arquivo, se existir e casar o modelo."""

    caminho = Path(caminho)
    cache = _caminho_cache(caminho)

    if not cache.exists():
        return None

    try:
        dados = json.loads(cache.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None

    if dados.get("modelo") != modelo_visao():
        return None

    dados["cache"] = True

    return dados


def analisar_documento(
    caminho,
    max_paginas=MAXIMO_PAGINAS,
    forcar=False,
    idioma=None,
):
    """Lê as páginas com imagem e devolve tabelas, figuras e o selo revisar."""

    caminho = Path(caminho)

    if not visao_ativa():
        return {
            "ok": False,
            "erro": "leitura visual desligada (NEXUSGEO_VISAO=0)",
            "arquivo": str(caminho),
            "tabelas": [],
            "figuras": [],
            "paginas": [],
            "revisar": False,
            "motivos": [],
        }

    if caminho.suffix.lower() not in EXTENSOES_VISAO:
        return {
            "ok": False,
            "erro": "formato sem suporte à leitura visual",
            "arquivo": str(caminho),
            "tabelas": [],
            "figuras": [],
            "paginas": [],
            "revisar": False,
            "motivos": [],
        }

    if not forcar:
        cacheado = carregar_analise(caminho)

        if cacheado:
            return cacheado

    if caminho.suffix.lower() != ".pdf":
        return _analisar_imagem(caminho, idioma=idioma)

    fitz = _importar_fitz()

    if fitz is None:
        return {
            "ok": False,
            "erro": "PyMuPDF indisponível para renderizar o PDF",
            "arquivo": str(caminho),
            "tabelas": [],
            "figuras": [],
            "paginas": [],
            "revisar": False,
            "motivos": [],
        }

    paginas = []

    with fitz.open(caminho) as documento:
        numeros = _paginas_com_imagem(documento, max(1, int(max_paginas)))

        for numero in numeros:
            png = _renderizar_pagina(documento, numero)
            texto_pagina = documento[numero].get_text("text") or ""
            analise = descrever_pagina(png, texto_pagina, idioma=idioma)
            analise["pagina"] = numero + 1
            paginas.append(analise)

        total = documento.page_count

    resultado = _consolidar(caminho, paginas, total)
    _gravar_cache(caminho, resultado)

    return resultado


def _analisar_imagem(caminho, idioma=None):
    """Analisa um arquivo de imagem avulso."""

    from PIL import Image

    with Image.open(caminho) as imagem:
        if imagem.width > LARGURA_MAXIMA_PX:
            fator = LARGURA_MAXIMA_PX / imagem.width
            imagem = imagem.resize(
                (LARGURA_MAXIMA_PX, int(imagem.height * fator))
            )

        buffer = io.BytesIO()
        imagem.convert("RGB").save(buffer, format="PNG")

    analise = descrever_pagina(buffer.getvalue(), "", idioma=idioma)
    analise["pagina"] = 1
    resultado = _consolidar(caminho, [analise], 1)
    _gravar_cache(caminho, resultado)

    return resultado


def _consolidar(caminho, paginas, total_paginas):
    tabelas = []
    figuras = []
    motivos = []

    for analise in paginas:
        for tabela in analise.get("tabelas") or []:
            tabelas.append({**tabela, "pagina": analise.get("pagina")})

        for figura in analise.get("figuras") or []:
            figuras.append({**figura, "pagina": analise.get("pagina")})

        for motivo in analise.get("motivos") or []:
            if motivo not in motivos:
                motivos.append(motivo)

    return {
        "ok": True,
        "erro": None,
        "arquivo": str(caminho),
        "modelo": modelo_visao(),
        "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_paginas": total_paginas,
        "paginas": paginas,
        "tabelas": tabelas,
        "figuras": figuras,
        "revisar": bool(motivos),
        "motivos": motivos,
        "cache": False,
    }


def _gravar_cache(caminho, resultado):
    destino = _caminho_cache(caminho)
    temporario = destino.with_suffix(".tmp")

    try:
        temporario.write_text(
            json.dumps(resultado, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporario.replace(destino)
    except OSError:
        temporario.unlink(missing_ok=True)
