"""Barra lateral modular da Fase D1.

O módulo reúne as seções determinísticas da barra lateral:

* seletor de idioma PT-BR/EN com atualização imediata (rerun);
* indicador compacto do Ollama, do modelo ativo e da origem do
  roteamento (SLM local, regra ou fallback determinístico);
* indicador de rede (Online x Cache Offline por Folha CIM) e o
  diretório de persistência resolvido;
* histórico transacional no SQLite, com migração aditiva do JSON
  legado, botão de nova conversa, marcadores de workflow/folha CIM e
  exclusão em cascata;
* encerramento limpo do servidor, das threads auxiliares e dos
  subprocessos iniciados pelo aplicativo, sem resíduos no Windows.

O ``app.py`` continua dono do layout: ele decide onde cada seção
entra e mantém o restante da barra lateral (documentos, fontes e
perfil). Aqui só vive o que a D1 isolou, com estado lido de
``st.session_state`` e persistência delegada a
``services.history_db``.

Todos os textos visíveis vêm de ``utils.i18n`` (PT-BR e EN).
"""

from __future__ import annotations

import base64
import html
import mimetypes
import os
import re
import sys
import threading
import time
from pathlib import Path

from config import DIRETORIO_DADOS, OLLAMA_MODEL, diretorio_do_projeto
from services import history_db, llm_service
from services.history_service import agora_iso, novo_session_id
from ui import tab_chat
from utils.i18n import (
    IDIOMA_PADRAO,
    NOMES_IDIOMA,
    ROTULOS_IDIOMA,
    normalizar_idioma,
    t,
    tf,
)

# ---------------------------------------------------------------------------
# Idioma
# ---------------------------------------------------------------------------


_SVG_BANDEIRA_BR = (
    '<svg width="36" height="24" viewBox="0 0 36 24" '
    'xmlns="http://www.w3.org/2000/svg" style="border-radius:3px;'
    'border:1px solid rgba(255,255,255,0.2);display:block;margin:0 auto 4px auto;">'
    '<rect width="36" height="24" rx="3" fill="#009B3A"/>'
    '<polygon points="18,3 33,12 18,21 3,12" fill="#FEDF00"/>'
    '<circle cx="18" cy="12" r="5" fill="#002776"/>'
    '<path d="M13.2,11.2 Q18,9.8 22.8,12.2" stroke="#FFFFFF" '
    'stroke-width="1.1" fill="none"/>'
    "</svg>"
)

_SVG_BANDEIRA_EN = (
    '<svg width="36" height="24" viewBox="0 0 36 24" '
    'xmlns="http://www.w3.org/2000/svg" style="border-radius:3px;'
    'border:1px solid rgba(255,255,255,0.2);display:block;margin:0 auto 4px auto;">'
    '<rect width="36" height="24" rx="3" fill="#FFFFFF"/>'
    '<rect x="15" y="0" width="6" height="24" fill="#CE1124"/>'
    '<rect x="0" y="9" width="36" height="6" fill="#CE1124"/>'
    "</svg>"
)


def renderizar_seletor_idioma():
    """Dois botões de bandeira no topo absoluto da barra lateral.

    Renderiza SVGs inline nítidos (sem emojis) acima de cada botão
    compacto (``PT-BR`` / ``EN``). O botão do idioma ativo é primário.
    """

    import streamlit as st

    idioma = st.session_state.get("idioma", IDIOMA_PADRAO)

    col_pt, col_en = st.columns(2, gap="small")

    with col_pt:
        classe_pt = "flag-svg-active" if idioma == "pt" else "flag-svg-idle"
        st.markdown(
            f'<div class="{classe_pt}">{_SVG_BANDEIRA_BR}</div>',
            unsafe_allow_html=True,
        )
        if st.button(
            ROTULOS_IDIOMA["pt"],
            key="idioma_pt",
            type="primary" if idioma == "pt" else "secondary",
            use_container_width=True,
            help=NOMES_IDIOMA["pt"],
        ):
            st.session_state["idioma"] = "pt"
            st.rerun()

    with col_en:
        classe_en = "flag-svg-active" if idioma == "en" else "flag-svg-idle"
        st.markdown(
            f'<div class="{classe_en}">{_SVG_BANDEIRA_EN}</div>',
            unsafe_allow_html=True,
        )
        if st.button(
            ROTULOS_IDIOMA["en"],
            key="idioma_en",
            type="primary" if idioma == "en" else "secondary",
            use_container_width=True,
            help=NOMES_IDIOMA["en"],
        ):
            st.session_state["idioma"] = "en"
            st.rerun()

    return idioma


# ---------------------------------------------------------------------------
# Indicadores de serviço, rede e persistência
# ---------------------------------------------------------------------------

_CHAVE_ROTEADOR = {
    "llm": "servico_roteador",
    "regra": "servico_roteador_regra",
    "heuristica": "servico_roteador_fallback",
}


def _chave_roteador(roteamento):
    """Chave i18n da origem da decisão de roteamento."""

    origem = ""

    if isinstance(roteamento, dict):
        origem = str(roteamento.get("origem") or "").strip().lower()

    return _CHAVE_ROTEADOR.get(origem, "servico_roteador_pendente")


def renderizar_indicadores_servico(
    modelo=None,
    ollama_online=False,
    roteamento=None,
):
    """Badge do Ollama, modelo ativo e origem do roteador."""

    import streamlit as st

    modelo = modelo or OLLAMA_MODEL
    online = bool(ollama_online)

    st.badge(
        tf(
            "servico_ollama_online" if online else "servico_ollama_offline",
            modelo=modelo,
        ),
        color="green" if online else "red",
        icon=(
            ":material/check_circle:" if online else ":material/error:"
        ),
        help=t("ajuda_servico_ollama"),
    )

    st.caption(
        f"🧭 {t(_chave_roteador(roteamento))}",
        help=t("ajuda_servico_roteador"),
    )


def renderizar_estado_rede(
    ollama_online=False,
    folhas_cache=0,
    fontes_externas_ativas=None,
):
    """Indicador Online x Offline (RAG local) x Cache Offline por Folha CIM."""

    import streamlit as st

    folhas = max(int(folhas_cache or 0), 0)

    if ollama_online:
        if fontes_externas_ativas is False:
            st.badge(
                t("rede_offline_rag_local"),
                color="orange",
                icon=":material/wifi_off:",
                help=t("ajuda_rede_offline_rag_local"),
            )
            return

        st.badge(
            t("rede_online"),
            color="green",
            icon=":material/wifi:",
            help=t("ajuda_rede_online"),
        )
        return

    if folhas:
        st.badge(
            t("rede_cache_folha_cim"),
            color="orange",
            icon=":material/wifi_off:",
            help=t("ajuda_rede_cache"),
        )
        st.caption(tf("rede_cache_folhas", n=folhas))
        return

    st.badge(
        t("rede_offline_sem_cache"),
        color="red",
        icon=":material/wifi_off:",
        help=t("ajuda_rede_cache"),
    )


def renderizar_diretorio_dados():
    """Diretório de persistência resolvido e de onde ele veio."""

    import streamlit as st

    if os.getenv("ASSISTENTE_DATA_DIR", "").strip():
        chave_origem = "dados_origem_env"
    elif getattr(sys, "frozen", False):
        chave_origem = "dados_origem_localappdata"
    else:
        chave_origem = "dados_origem_projeto"

    st.caption(
        tf("dados_diretorio", caminho=str(DIRETORIO_DADOS)),
        help=t("ajuda_dados_diretorio"),
    )
    st.caption(t(chave_origem))


def renderizar_indicadores(
    modelo=None,
    ollama_online=False,
    roteamento=None,
    fontes_externas_ativas=None,
):
    """Linha única discreta de status do Ollama / LOCAL_ONLY na sidebar.

    Caminhos técnicos como ``ASSISTENTE_DATA_DIR`` ficam ocultos aqui e
    são exibidos apenas no modal de configurações avançadas.
    """

    import streamlit as st

    modelo = modelo or OLLAMA_MODEL
    if ollama_online and fontes_externas_ativas is False:
        st.caption(f":material/wifi_off: {t('status_local_only')} · `{modelo}`")
    elif ollama_online:
        st.caption(
            f":green[:material/check_circle:] {t('status_ollama_online_curto')} · `{modelo}`"
        )
    else:
        st.caption(
            f":orange[:material/error:] {t('status_ollama_offline_curto')} · `{modelo}`"
        )


# ---------------------------------------------------------------------------
# Estado da conversa
# ---------------------------------------------------------------------------


def _mensagens():
    """Lista de mensagens da sessão, sempre uma lista."""

    import streamlit as st

    mensagens = st.session_state.get("mensagens")

    return mensagens if isinstance(mensagens, list) else []


def folhas_cim_da_conversa(mensagens=None):
    """Folhas CIM citadas nas respostas, em ordem estável e sem repetição."""

    mensagens = mensagens if mensagens is not None else _mensagens()
    folhas = []

    for mensagem in mensagens or ():
        if not isinstance(mensagem, dict):
            continue

        for feicao in mensagem.get("feicoes_espaciais") or ():
            if not isinstance(feicao, dict):
                continue

            folha = str(feicao.get("folha_cim") or "").strip().upper()

            if folha and folha not in folhas:
                folhas.append(folha)

    return folhas


def salvar_conversa_atual():
    """Autosave silencioso da conversa no SQLite.

    Só avisos de falha aparecem na interface: uma gravação bem-sucedida
    não polui a barra lateral a cada resposta.
    """

    import streamlit as st

    mensagens = _mensagens()

    if not mensagens:
        return False

    session_id = st.session_state.get("session_id")

    if not session_id:
        return False

    workflow = tab_chat.workflow_do_rotulo(
        st.session_state.get(tab_chat.CHAVE_WORKFLOW)
    ) or tab_chat.WORKFLOW_PADRAO
    folhas = folhas_cim_da_conversa(mensagens)

    try:
        salvo = history_db.salvar_conversa(
            session_id,
            st.session_state.get("titulo_conversa") or "",
            mensagens,
            workflow=workflow,
            folha_cim=", ".join(folhas[:8]),
        )
    except history_db.HistoricoBDError:
        st.session_state["historico_aviso"] = (
            "erro",
            t("aviso_historico_salvar_erro"),
        )
        return False

    if salvo:
        st.session_state["conversa_ativa_salva"] = True

    return salvo


def abrir_conversa(session_id):
    """Carrega uma conversa do SQLite no estado da sessão."""

    import streamlit as st

    try:
        conversa = history_db.carregar_conversa(session_id)
    except history_db.HistoricoBDError:
        conversa = None

    if conversa is None:
        st.session_state["historico_aviso"] = (
            "erro",
            t("aviso_abrir_erro"),
        )
        return

    mensagens = []

    for indice, mensagem in enumerate(conversa.get("mensagens") or ()):
        mensagem = dict(mensagem)
        mensagem["chave"] = indice
        mensagens.append(mensagem)

    st.session_state.mensagens = mensagens
    st.session_state.session_id = conversa["id"]
    st.session_state.titulo_conversa = conversa.get("titulo") or ""
    st.session_state.criado_em = conversa.get("criado_em")
    st.session_state.conversa_ativa_salva = True
    st.session_state.sequencia_resposta = len(mensagens)
    st.session_state["confirmar_apagar_tudo"] = False
    tab_chat.definir_workflow(conversa.get("workflow"))


def nova_conversa():
    """Grava a conversa atual e abre uma conversa em branco."""

    import streamlit as st

    salvar_conversa_atual()

    st.session_state.session_id = novo_session_id()
    st.session_state.criado_em = agora_iso()
    st.session_state.titulo_conversa = ""
    st.session_state.mensagens = []
    st.session_state.conversa_ativa_salva = False
    st.session_state.sequencia_resposta = 0
    st.session_state["confirmar_apagar_tudo"] = False
    tab_chat.definir_workflow(tab_chat.WORKFLOW_PADRAO)


def iniciar_renomear_conversa(session_id, titulo_atual=""):
    """Abre o campo inline de edição do título da conversa."""

    import streamlit as st

    st.session_state["historico_renomeando_id"] = session_id
    st.session_state["historico_renomear_texto"] = _texto_curto(titulo_atual)


def cancelar_renomear_conversa():
    """Fecha o campo inline de edição sem alterar o título."""

    import streamlit as st

    st.session_state.pop("historico_renomeando_id", None)
    st.session_state.pop("historico_renomear_texto", None)


def renomear_conversa(session_id, novo_titulo=None):
    """Persiste o novo título da conversa no SQLite WAL."""

    import streamlit as st

    titulo = _texto_curto(
        novo_titulo
        if novo_titulo is not None
        else st.session_state.get("historico_renomear_texto")
    )

    if not titulo:
        st.session_state["historico_aviso"] = (
            "erro",
            t("aviso_conversa_renomear_vazio"),
        )
        return False

    try:
        atualizado = history_db.renomear_conversa(session_id, titulo)
    except history_db.HistoricoBDError:
        st.session_state["historico_aviso"] = (
            "erro",
            t("aviso_conversa_renomear_erro"),
        )
        return False

    if atualizado:
        if session_id == st.session_state.get("session_id"):
            st.session_state.titulo_conversa = titulo[:120]

        st.session_state["historico_aviso"] = (
            "sucesso",
            t("aviso_conversa_renomeada"),
        )

    cancelar_renomear_conversa()
    return bool(atualizado)


def excluir_conversa(session_id):
    """Exclui uma conversa; se for a ativa, volta ao estado vazio."""

    import streamlit as st

    try:
        excluida = history_db.excluir_conversa(session_id)
    except history_db.HistoricoBDError:
        st.session_state["historico_aviso"] = (
            "erro",
            t("aviso_historico_excluir_erro"),
        )
        return

    if session_id == st.session_state.get("session_id"):
        st.session_state.session_id = novo_session_id()
        st.session_state.criado_em = agora_iso()
        st.session_state.titulo_conversa = ""
        st.session_state.mensagens = []
        st.session_state.conversa_ativa_salva = False
        st.session_state.sequencia_resposta = 0

    if excluida:
        st.session_state["historico_aviso"] = (
            "sucesso",
            t("aviso_conversa_excluida"),
        )


def apagar_todo_historico():
    """Apaga todas as conversas do SQLite e reinicia a sessão."""

    import streamlit as st

    try:
        apagadas = history_db.excluir_todas_conversas()
    except history_db.HistoricoBDError:
        st.session_state["historico_aviso"] = (
            "erro",
            t("aviso_historico_excluir_erro"),
        )
        st.session_state["confirmar_apagar_tudo"] = False
        return

    st.session_state.mensagens = []
    st.session_state.titulo_conversa = ""
    st.session_state.conversa_ativa_salva = False
    st.session_state.sequencia_resposta = 0
    st.session_state.session_id = novo_session_id()
    st.session_state.criado_em = agora_iso()
    st.session_state["confirmar_apagar_tudo"] = False
    tab_chat.definir_workflow(tab_chat.WORKFLOW_PADRAO)

    if apagadas:
        st.session_state["historico_aviso"] = (
            "sucesso",
            tf("aviso_historico_apagado", n=apagadas),
        )
    else:
        st.session_state["historico_aviso"] = (
            "sucesso",
            t("aviso_sem_conversas"),
        )


def cancelar_apagar_tudo():
    """Desarma a confirmação de exclusão total."""

    import streamlit as st

    st.session_state["confirmar_apagar_tudo"] = False


def _texto_curto(valor):
    """Texto em uma linha, para títulos e datas do histórico."""

    return " ".join(str(valor or "").split())


def _rotulo_conversa(conversa):
    """Rótulo do item do histórico: ícone (ou data) e título curto."""

    import streamlit as st

    titulo = _texto_curto(conversa.get("titulo")) or t("nova_conversa")

    if st.session_state.get("session_id") == conversa["id"]:
        return f":material/chat: {titulo}"

    return f":material/forum: {titulo}"


def _marcador_conversa(conversa):
    """Linha compacta com o workflow e a contagem de folhas CIM."""

    partes = []
    workflow = conversa.get("workflow")

    if workflow:
        partes.append(tab_chat.rotulo_workflow(workflow))

    folha_bruta = _texto_curto(conversa.get("folha_cim"))
    if folha_bruta:
        folhas = [f.strip() for f in folha_bruta.split(",") if f.strip()]
        if len(folhas) > 1:
            partes.append(f"{len(folhas)} folhas")
        else:
            partes.append(tf("historico_folha_marcador", folha=folhas[0]))

    return " · ".join(partes)


def _exibir_aviso_historico():
    """Mostra e descarta o aviso pendente das ações do histórico."""

    import streamlit as st

    aviso = st.session_state.pop("historico_aviso", None)

    if not aviso:
        return

    tipo_aviso, mensagem_aviso = aviso

    if tipo_aviso == "sucesso":
        st.success(mensagem_aviso, icon=":material/check_circle:")
    else:
        st.error(mensagem_aviso, icon=":material/error:")


def renderizar_historico():
    """Lista o histórico SQLite dentro de um expander recolhível.

    Devolve a quantidade de conversas listadas. O botão ``+ Nova Conversa``
    fica apenas na área principal do chat, e a exclusão em lote usa um
    ``st.popover`` de confirmação em dois cliques.
    """

    import streamlit as st

    with st.expander(t("sidebar_historico_titulo"), expanded=True):
        try:
            conversas = history_db.listar_conversas()
        except history_db.HistoricoBDError:
            conversas = []
            st.error(t("historico_sqlite_erro"))

        if not conversas:
            st.caption(t("historico_vazio"))
            _exibir_aviso_historico()
            return 0

        st.caption(tf("historico_contagem", n=len(conversas)))

        with st.container(key="historico_lista"):
            for conversa in conversas:
                session_id = conversa["id"]
                ativa = st.session_state.get("session_id") == session_id
                folha_completa = _texto_curto(conversa.get("folha_cim"))
                ajuda_base = (
                    t("historico_aberta")
                    if ativa
                    else tf(
                        "historico_abrir",
                        data=_texto_curto(conversa.get("atualizado_em")),
                    )
                )
                ajuda_btn = (
                    f"{ajuda_base} | CIM: {folha_completa}"
                    if folha_completa
                    else ajuda_base
                )

                with st.container(key=f"historico_item_{session_id}"):
                    col_titulo, col_edit, col_del = st.columns(
                        [0.72, 0.14, 0.14],
                        gap="small",
                        vertical_alignment="center",
                    )

                    with col_titulo:
                        st.button(
                            _rotulo_conversa(conversa),
                            key=f"abrir_{session_id}",
                            use_container_width=True,
                            type="primary" if ativa else "secondary",
                            disabled=ativa,
                            help=ajuda_btn,
                            on_click=abrir_conversa,
                            args=(session_id,),
                        )

                        marcador = _marcador_conversa(conversa)

                        if marcador:
                            st.caption(marcador)

                with col_edit:
                    st.button(
                        "",
                        key=f"historico_renomear_{session_id}",
                        icon=":material/edit:",
                        type="tertiary",
                        help=tf(
                            "historico_renomear",
                            titulo=conversa.get("titulo") or "",
                        ),
                        on_click=iniciar_renomear_conversa,
                        args=(session_id, conversa.get("titulo") or ""),
                    )

                with col_del:
                    st.button(
                        "",
                        key=f"historico_excluir_{session_id}",
                        icon=":material/delete:",
                        type="tertiary",
                        help=tf(
                            "historico_excluir",
                            titulo=conversa.get("titulo") or "",
                        ),
                        on_click=excluir_conversa,
                        args=(session_id,),
                    )

                if st.session_state.get("historico_renomeando_id") == session_id:
                    st.text_input(
                        t("historico_renomear_rotulo"),
                        key="historico_renomear_texto",
                        label_visibility="collapsed",
                        placeholder=t("historico_renomear_placeholder"),
                    )
                    col_salvar, col_cancelar = st.columns(2, gap="small")
                    with col_salvar:
                        st.button(
                            t("historico_renomear_salvar"),
                            key=f"historico_renomear_salvar_{session_id}",
                            type="primary",
                            width="stretch",
                            on_click=renomear_conversa,
                            args=(session_id,),
                        )
                    with col_cancelar:
                        st.button(
                            t("botao_cancelar"),
                            key=f"historico_renomear_cancelar_{session_id}",
                            width="stretch",
                            on_click=cancelar_renomear_conversa,
                        )

        mensagens = _mensagens()

        if not st.session_state.get("conversa_ativa_salva") and mensagens:
            st.caption(t("historico_nao_salva"))

        with st.popover(
            t("popover_apagar_tudo_btn"),
            use_container_width=True,
            disabled=not conversas,
        ):
            st.warning(t("popover_confirmar_exclusao"))
            if st.button(
                t("botao_apagar_confirmado"),
                key="apagar_todo_historico_confirmado",
                type="primary",
                use_container_width=True,
                help=t("ajuda_apagar_confirmado"),
                on_click=apagar_todo_historico,
            ):
                st.rerun()

        _exibir_aviso_historico()

        return len(conversas)


# ---------------------------------------------------------------------------
# Encerramento limpo
# ---------------------------------------------------------------------------


def _aguardar_threads(limite=1.0):
    """Aguarda por pouco tempo threads auxiliares não-daemon."""

    atual = threading.current_thread()
    principal = threading.main_thread()
    prazo = time.monotonic() + max(float(limite), 0.0)

    for thread in threading.enumerate():
        if thread in (atual, principal) or thread.daemon:
            continue

        restante = prazo - time.monotonic()

        if restante <= 0:
            break

        try:
            thread.join(min(restante, 0.25))
        except RuntimeError:
            continue


def encerrar_servidor():
    """Finaliza servidor, threads auxiliares e subprocessos filhos.

    A ordem é deliberada: primeiro os processos iniciados pelo próprio
    aplicativo (por exemplo, o serviço do Ollama), depois o runtime do
    Streamlit, depois uma curta espera pelas threads auxiliares. Um
    ``threading.Timer`` daemon garante a saída do processo caso a API
    interna do Streamlit mude — nunca deixa um processo residual no
    Windows.

    Devolve um dicionário com o que foi feito, útil para testes e log.
    """

    # Devolve primeiro a VRAM/RAM do modelo Ollama (keep_alive=0). Se o
    # serviço foi iniciado por este processo, ele é encerrado em seguida.
    try:
        llm_service.descarregar_modelos_ollama()
    except Exception:  # noqa: BLE001 - encerramento nunca levanta
        pass

    processos = 0

    try:
        processos = llm_service.encerrar_processos_iniciados()
    except Exception:  # noqa: BLE001 - encerramento nunca levanta
        processos = 0

    parou = False

    try:
        from streamlit.runtime import Runtime

        Runtime.instance().stop()
        parou = True
    except Exception:  # noqa: BLE001 - API interna indisponível
        parou = False

    _aguardar_threads(1.0 if parou else 0.2)

    def _sair_a_forca():
        """Sai do processo do servidor depois de desenhar o aviso."""

        os._exit(0)

    segundos = 5.0 if parou else 0.5
    timer = threading.Timer(segundos, _sair_a_forca)
    timer.daemon = True
    timer.start()

    return {"parou": parou, "processos": processos}


def renderizar_botao_encerramento():
    """Botão discreto de encerramento no fim da barra lateral."""

    import streamlit as st

    if st.button(
        t("encerrar_servidor"),
        key="encerrar_servidor",
        width="stretch",
        help=t("ajuda_encerrar_servidor"),
    ):
        encerrar_servidor()
        st.info(t("aviso_encerrando_servidor"))
        st.stop()


# ---------------------------------------------------------------------------
# Manual oficial ilustrado offline-ready (PT-BR / EN)
# ---------------------------------------------------------------------------

_PADRAO_IMAGEM_MARKDOWN = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_PADRAO_DATA_IMAGE_MD = re.compile(
    r"!\[([^\]]*)\]\((data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=]+)\)"
)
_MIMES_IMAGEM = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
}


def caminho_manual_usuario(idioma=None, raiz=None):
    """Resolve o arquivo Markdown do manual conforme o idioma ativo."""

    codigo = normalizar_idioma(idioma)
    nome_arquivo = "USER_GUIDE.md" if codigo == "en" else "MANUAL_USUARIO.md"

    if raiz is not None:
        return Path(raiz).resolve() / "docs" / nome_arquivo

    candidatos = [
        Path(diretorio_do_projeto()).resolve() / "docs" / nome_arquivo,
        Path(__file__).resolve().parent.parent / "docs" / nome_arquivo,
    ]

    for candidato in candidatos:
        if candidato.is_file():
            return candidato

    return candidatos[0]


def resolver_imagens_markdown_base64(conteudo_md, diretorio_base):
    """Converte referências locais de imagens Markdown em data URIs Base64."""

    if not conteudo_md:
        return ""

    base = Path(diretorio_base).resolve()

    def _substituir(match):
        alt = match.group(1)
        destino_bruto = match.group(2).strip()
        caminho_rel = destino_bruto.split()[0].strip("<>\"'")

        if not caminho_rel or caminho_rel.startswith(("http://", "https://", "data:", "#")):
            return match.group(0)

        try:
            arquivo = (base / caminho_rel).resolve()
            if not arquivo.is_relative_to(base) or not arquivo.is_file():
                return match.group(0)
            dados = arquivo.read_bytes()
        except OSError:
            return match.group(0)

        ext = arquivo.suffix.lower()
        mime = _MIMES_IMAGEM.get(ext) or mimetypes.guess_type(str(arquivo))[0] or "image/png"
        b64 = base64.b64encode(dados).decode("ascii")
        return f"![{alt}](data:{mime};base64,{b64})"

    return _PADRAO_IMAGEM_MARKDOWN.sub(_substituir, conteudo_md)


def markdown_base64_para_html_imgs(conteudo_md):
    """Converte imagens data URI em tags ``<img>`` para exibição segura no Streamlit."""

    if not conteudo_md:
        return ""

    def _substituir(match):
        alt = html.escape(match.group(1), quote=True)
        uri = match.group(2)
        return (
            f'<img src="{uri}" alt="{alt}" '
            'style="max-width:100%;height:auto;border-radius:8px;'
            'border:1px solid #262C36;margin:0.5rem 0;display:block;" />'
        )

    return _PADRAO_DATA_IMAGE_MD.sub(_substituir, conteudo_md)


def carregar_manual_ilustrado(idioma=None, raiz=None):
    """Carrega o manual oficial com imagens embutidas em Base64 para modo offline."""

    caminho = caminho_manual_usuario(idioma=idioma, raiz=raiz)

    if not caminho.is_file():
        return {
            "ok": False,
            "caminho": str(caminho),
            "nome_arquivo": caminho.name,
            "conteudo_bruto": "",
            "conteudo_markdown": "",
            "conteudo_exibicao": "",
        }

    conteudo_bruto = caminho.read_text(encoding="utf-8")
    conteudo_markdown = resolver_imagens_markdown_base64(
        conteudo_bruto,
        caminho.parent,
    )
    conteudo_exibicao = markdown_base64_para_html_imgs(conteudo_markdown)

    return {
        "ok": True,
        "caminho": str(caminho),
        "nome_arquivo": caminho.name,
        "conteudo_bruto": conteudo_bruto,
        "conteudo_markdown": conteudo_markdown,
        "conteudo_exibicao": conteudo_exibicao,
    }
