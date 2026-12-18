# Plano em modo solo — NexusGeo IA

**Data:** 2026-12-18
**Base:** v1.0.1; evidências detalhadas até 2026-12-15 preservadas em [PLANO_ACAO_DETALHADO_2026-12-15.md](PLANO_ACAO_DETALHADO_2026-12-15.md)
**Estado:** protótipo de pesquisa utilizável; F1 aberta no piloto real; nenhuma frente nova em andamento

**Modo:** uma pessoa, tempo livre, sem prazo.

> O nome do arquivo foi mantido como 2026-12-13 para não quebrar links. Esta é a versão em modo solo, reescrita em 2026-12-18. É um roteiro de bolso, não um cronograma.

---

## 1. Como este plano funciona

- **Uma frente por vez, só quando sobrar tempo.** Não há datas, estimativas de prazo nem cobrança de sequência. O que não foi feito continua aqui sem virar dívida.
- **Adiar é um estado válido.** Nenhuma fase precisa ser concluída para a ferramenta continuar útil.
- **Implementado não é validado nem adotado.** Só entra em “validado” o que tem evidência no portão. Nenhuma frente com portão aberto recebe selo de concluída.
- **Congelado não é cancelado.** Uma frente congelada só reabre quando um uso real pedir — não por culpa nem por lista de desejos.

## 2. Foto do estado atual (2026-12-18)

A v1.0.1 está funcional e pode ser usada hoje. “F1 aberta” significa que ainda não existe avaliação real/humana que autorize afirmar generalização ou acurácia factual em campo; não significa que o app precise esperar algo para ser usado.

| Frente | Situação | Leitura honesta |
| --- | --- | --- |
| F0 — base, CI e linha de base | entregue | CI configurada, versão canônica v1.0.1, documentação e auditoria estática. |
| F1 — desempenho e números honestos | aberta | Benchmark sintético refeito: base 56%, v2 Q4 52%, oráculo 100%; o 62% antigo foi retirado. Falta só o piloto real (Passo 3) e o relatório final (Passo 4). A meta de −40% de p50 não foi atingida. |
| F2 — contrato de citação | entregue | Marcadores [E-...], classes OBSERVED/DERIVED/INFERRED e veredito calculado pelo código. |
| F3 — pipeline | entregue | 11 fontes registradas, worker assíncrono fora de st.session_state. |
| F4 — verificação de conteúdo | implementado; não fechado | Verificador determinístico e NLI local operando. A calibração 60/40 depende do piloto real. |
| F5 — mapa litoestratigráfico | entregue | WFS 2.0 do SGB, ocorrências minerais, polígonos no mapa. |
| F6 — dashboard e navegação | entregue | Tema, sidebar enxuta, st.navigation com URL por página, i18n. |
| F7 — leitura visual | entregue | Triagem de páginas visuais, OCR cruzado, selo revisar, cache por SHA-256. |
| Dossiê D0–D4 | entregue | Dez passos com fonte real; quando não executa, registra o motivo. |
| HF-0 — licenças e higiene | feito | Registro de proveniência em DECISOES_HUGGINGFACE.md. |
| HF-1 — GeoRAG-QA | linha de base; inconclusivo | Harness offline e amostra de 20 de 938 itens (F1 lexical 0,1519), sem contrato de governança na amostra. Não é benchmark final. |
| HF-2 — GeoReranker ONNX | medido; não adotado | Qualidade aprovada, custo reprovado em passagens longas (2.278–4.346 ms contra meta de 800 ms). Flag desligada por padrão. |
| Etapa 5 — otimização de geração | implementada; ganho não medido | Cache, orçamento adaptativo e prompt enxuto. Só há ganho de cache hit; o efeito ponta a ponta na latência não foi medido. |
| F8–F11 e HF-3, HF-4, HF-5 | congelados | Ideias para depois; ver §5. |

## 3. Decisões vigentes (2026-12-18)

1. **A v1.0.1 é um protótipo de pesquisa pessoal, funcional e utilizável.** O portão F1 em aberto limita apenas o que se pode afirmar sobre generalização e acurácia; não limita o uso.
2. **O portão F1 vira um piloto solo.** 20–30 perguntas reais julgadas por você já valem como teste de sanidade. Os 150–250 pares com dupla anotação e kappa ≥ 0,6 saem da condição de pronto e passam a ser uma meta opcional de publicação, só se um dia houver segundo revisor.
3. **Latência:** aceitar p50 ≈ 12,3 s e p95 ≈ 42,3 s (GPU, 10 perguntas) como linha de base medida da v1.0.1 e aposentar a meta antiga de −40%. Isso não é promessa de SLO para qualquer máquina. Reabrir otimização só se virar incômodo de uso real.
4. **Padrões mantidos:** qwen3:4b como modelo padrão; v2 selecionável; reranker desligado; sem novos modelos ou datasets nesta fase.
5. **Setup não troca o padrão (aplicado em 2026-12-18):** `setup_llm.persistir_modelo` preserva o `modelo_padrao` existente; quando o campo não existe, grava explicitamente `qwen3:4b`. `config.modelo_padrao_do_config` aplica `PRIORIDADE_MODELOS_PADRAO` sobre `modelos_instalados` antes de cair em `modelo_ollama`. O v2 continua selecionável.
6. **Status sem ambiguidade:** “implementado”, “validado” e “adotado” são colunas diferentes. Portão aberto não recebe ✅.
7. **Sem prazos e sem culpa:** o único recurso escasso é tempo livre. O plano se adapta ao tempo disponível, não o contrário.

## 4. A única próxima ação (escolher uma por sessão livre)

**Ação principal — piloto real mínimo.** Numa sessão de 30–60 minutos: abrir uma cópia do histórico, pegar 10–20 perguntas reais, remover dados pessoais (nomes, e-mails, telefones, documentos, endereços) e guardar apenas a pergunta técnica e o contexto geológico. Repetir por mais uma ou duas sessões até chegar a 20–30 perguntas. Quando fizer sentido, rodar o benchmark e anotar três aprendizados. Se não fizer sentido agora, o piloto fica adiado sem problema.

**Alternativa para um dia de 30 minutos:** listar os três maiores incômodos da ferramenta em uso real e escolher **um** para corrigir na próxima sessão.

- O protocolo completo de referência continua em [F1_CONJUNTO_REAL.md](F1_CONJUNTO_REAL.md); ele é um guia, não uma obrigação integral.
- Nesta sessão, não abrir F8/F9, não baixar modelo ou dataset novo, não iniciar outra frente.
- Depois do piloto, o Passo 4 é opcional: relatório curto com os resultados e só então decidir se a F8 faz sentido.

## 5. O que fica congelado (sem prazo, sem culpa)

- **F8 (v3 com RAFT):** bloqueada até existir o piloto real; não é obrigatória.
- **F9–F11 (petrologia, SIG avançado, FastAPI/plataforma):** ideias para depois.
- **HF-3 (GeoGPT-QA/CoT-QA), HF-4 (classificação mineral), HF-5 (GOT-OCR2_0):** congelados.
- **Otimização do reranker e da latência de geração:** só se o uso real tornar o incômodo mensurável.
- **Novos conectores, refatorações grandes e novas telas:** só com um motivo vindo do uso.

Congelado não é dívida. Reabrir exige apenas um uso real que justifique.

## 6. Manutenção mínima (quando houver tempo)

Trabalhar só em: correção de bug de uso real, documentação que ficou errada ou a ação mínima da §4.

1. Rodar o teste relevante; quando der, a suíte offline completa.
2. `ruff check .` e, se mexer em documentação, `packaging/verificar_documentacao.py`.
3. Guardar `DB_INTOCADO=True`; registrar o resultado no relatório do turno.
4. Uma linha de registro basta. Não atualizar tabela de status a cada sessão.

Se o ajuste quebrar algo, desfazer e anotar; não abrir uma frente nova para resolver.

## 7. Onde está a evidência

- [PLANO_ACAO_DETALHADO_2026-12-15.md](PLANO_ACAO_DETALHADO_2026-12-15.md) e [PDF](PLANO_ACAO_DETALHADO_2026-12-15.pdf): histórico detalhado com commits, relatórios e status até 15/12. Não atualizar.
- Relatórios recentes: [GeoRAG-QA — Trilha A](relatorios/georag_trilha_a_2026-12-15.md), [portão do reranker](relatorios/reranker_gate_2026-12-15.md), [otimização de geração](relatorios/geracao_otimizacao_2026-12-15.md).
- [DECISOES_HUGGINGFACE.md](DECISOES_HUGGINGFACE.md): licenças, proveniência e decisões sobre ativos externos.
- **Ajuste do modelo padrão (2026-12-18):** coberto por `tests/test_setup_llm.py` (grava `qwen3:4b`, preserva escolha explícita, prioridade sem escolha explícita) e `tests/test_llm_model_resolution.py`. Auditoria no app rodando, pela API do agente e pelo navegador, mostrou `Modelo Ollama = qwen3:4b` no modal de Configurações e nenhuma exceção nas quatro páginas.
- **Correção pós-teste da portátil (2026-12-18):** o teste real do pacote revelou `StreamlitPageNotFoundError: consulta.py` porque `app_pages/` não entrava no bundle. A pasta agora entra no `.spec`, no manifesto, no build/instalador, no smoke test e no autodiagnóstico; há regressão em `tests/test_packaging_offline.py`.
- **Descarga do modelo ao encerrar (2026-12-18):** `services/llm_service.descarregar_modelos_ollama` envia `keep_alive: 0` aos modelos carregados via `/api/ps`; está ligado ao botão Encerrar servidor, `--encerrar`, `_limpar_servidor` e ao monitor de inatividade.
- **Verificação em 2026-12-18:** 1.046 testes passaram, 1 pulado, 4 e2e desselecionados, 1.691 subtests; `ruff check .` limpo; auditoria estática PASS (161 módulos); verificação de documentação OK.

---

*Este plano substitui, como roteiro vigente, a versão detalhada de 2026-12-15. O documento detalhado permanece como registro histórico.*
