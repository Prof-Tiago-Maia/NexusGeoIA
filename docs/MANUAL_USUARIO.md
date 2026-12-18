# Guia & Tutorial — NexusGeo IA v1.0.1

**Português (PT-BR)** | [English](USER_GUIDE.md)

Bem-vindo ao **NexusGeo IA v1.0.1**. Este guia foi escrito para quem está abrindo a ferramenta pela primeira vez: primeiro você faz uma consulta; depois aprende a ler os selos de governança, usar as outras páginas e exportar um parecer. Em vez de começar pela teoria, siga os **seis passos básicos** e consulte as seções de referência quando precisar.

> **Objetivo:** sair da tela inicial e obter a primeira resposta auditável em poucos minutos.
> **Tempo estimado:** 3 a 5 minutos para os seis passos básicos.
> **Regra de ouro:** resposta sem selo de governança verificado não é conclusão — é um rascunho para revisão.

## Legenda de cores: os campos da tela

As cores abaixo são uma **legenda deste guia**. Elas não mudam o comportamento do aplicativo: servem para você localizar cada tipo de campo.

| Cor | Campo | Exemplos na tela |
| --- | --- | --- |
| :blue-background[**AZUL · Navegação**] | As quatro páginas no topo. | `Consulta` · `Dossiê` · `Mapa` · `Dados` |
| :green-background[**VERDE · Motor**] | Estado do Ollama, configurações e ajuda. | `Ollama · qwen3:4b` · `Configurações` · `Guia` |
| :orange-background[**LARANJA · Fontes**] | Atalhos de fontes, ajustes e acervo local. | `Mineral` · `Hidro` · `Artigos` · `Completo` · `Ajustar · N fontes` · `Acervo` |
| :violet-background[**VIOLETA · Análise**] | O que a resposta deve priorizar. | `Modo de análise` · `Fluxo de trabalho` |
| :yellow-background[**AMARELO · Entrada**] | Onde você digita ou escolhe um alvo. | `Digite sua pergunta...` · `Latitude` · `Longitude` · `Folha CIM` |
| :gray-background[**CINZA · Resultado**] | Leitura e conferência da resposta. | `Fontes ativas` · `Governança epistêmica` · `Rastreabilidade & Governança` |

> **Vermelho** aparece apenas como alerta: por exemplo, `Ollama offline`, `HOLD` ou `FAIL`. Não é um campo de entrada.

## Seu roteiro em seis passos

1. **Passo 1 — Confira o motor Ollama.**
2. **Passo 2 — Escolha as fontes** (e, se quiser, envie seus documentos para o `Acervo`).
3. **Passo 3 — Defina o `Modo de análise` e o `Fluxo de trabalho`.**
4. **Passo 4 — Faça a pergunta.**
5. **Passo 5 — Leia a resposta e a governança.**
6. **Passo 6 — Gere o parecer técnico.**

### Mapa da tela Consulta

![Tela inicial da Consulta com os campos principais numerados e coloridos](images/pt-br/01_workstation_home_guia.png)

**Na imagem anotada:** :blue[**1**] navegação · :green[**2**] motor, idioma, `Configurações` e `Guia` · :orange[**3**] presets e `Ajustar` · :violet[**4**] `Modo de análise` e `Fluxo de trabalho` · :yellow[**5**] caixa de pergunta · :gray[**6**] `Rastreabilidade & Governança`.

---

## Passo 1 — Confira o motor Ollama

Olhe o **canto inferior esquerdo da barra lateral**. O indicador mostra o estado do Ollama:

- :green[**ponto verde + Ollama · qwen3:4b**] → o motor local está respondendo e o modelo ativo é o `qwen3:4b`.
- :red[**ponto vermelho + Ollama offline**] → o motor não respondeu. Abra o Ollama e confirme que ele está em execução; se o problema continuar, use o atalho **Gerenciar Modelo Local** do instalador ou execute `setup_llm.py` no ambiente de desenvolvimento.

O botão :green-background[**Configurações**] abre o modal **Motor & System Prompt**:

![Modal Motor & System Prompt da v1.0.1 em PT-BR](images/pt-br/03_modal_motor_prompt.png)

1. **Modelo Ollama** — seletor dos modelos instalados. O padrão oficial é `qwen3:4b`.
2. **Limite de artigos do RIGeo** — de `3` a `10` resultados, controla a profundidade da busca bibliográfica.
3. **Comunidade do SGB** — filtra o acervo RIGeo por comunidade geocientífica.
4. **Refinar termos de busca com o Ollama** — quando ligado, expande sinônimos antes de consultar as fontes.
5. **Editar system prompt** — edite o texto para a sessão atual, **Salvar como padrão** ou **Restaurar original**. Use `Ver prompt ativo` para conferir o texto em vigor.
6. **Encerrar servidor / Sair** — encerra o servidor local e descarrega o modelo do Ollama para liberar memória.

Ainda na barra lateral, os dois botões de bandeira trocam a interface entre **PT-BR** e **EN**. O botão :green-background[**Guia**] abre este texto em uma janela modal, com as imagens embutidas — funciona sem internet.

> **Dica:** se você não alterou nada, deixe o `Modelo Ollama` em `qwen3:4b` e o system prompt no padrão. O caminho do prompt fica visível na parte inferior do modal (`ASSISTENTE_DATA_DIR`).

---

## Passo 2 — Escolha as fontes

No rodapé da página **Consulta**, a primeira linha contém os atalhos laranja (:orange-background[**Mineral**], :orange-background[**Hidro**], :orange-background[**Artigos**] e :orange-background[**Completo**]) e o botão :orange-background[**Ajustar · N fontes**]. O número em `N fontes` é o total de fontes ativas.

| Atalho | O que ele liga |
| --- | --- |
| :orange-background[**Mineral**] | Base local, SGB/RIGeo, GeoSGB (ocorrências), ANM/SIGMINE e Macrostrat. |
| :orange-background[**Hidro**] | Base local, SGB/RIGeo, ANA/HidroWeb e SIAGAS/RIMAS. |
| :orange-background[**Artigos**] | Base local, SGB/RIGeo, OpenAlex e busca na web. |
| :orange-background[**Completo**] | Todas as fontes públicas e internacionais disponíveis, além da base local. |

Use :orange-background[**Ajustar · N fontes**] para **ligar ou desligar fonte por fonte**. O popover agrupa os conectores em Geologia, Mineral, Hídricos e Literatura. Quando `Serviços internacionais` estiver marcado, aparece também o campo para escolher as regiões.

### Use seus próprios documentos

No bloco :orange-background[**Acervo**], da barra lateral, você envia arquivos `.pdf`, `.md` ou `.txt` para a base local. Páginas escaneadas e pranchas A0/A1 passam por OCR automático. Depois do upload, mantenha a fonte :orange-background[**Base local**] ligada para que a pergunta recupere esses trechos.

- **Poucos documentos e foco regional?** Experimente `Mineral` ou `Hidro`.
- **Quer amplitude máxima?** Use `Completo` — a resposta tende a ficar mais longa.
- **Quer só seus arquivos e nenhuma fonte externa?** Desligue tudo em `Ajustar` e deixe apenas `Base local`: o app passa a operar em modo `LOCAL_ONLY`.

---

## Passo 3 — Escolha o modo de análise e o fluxo

Na segunda linha do rodapé, os dois seletores de cor violeta dizem **como** a resposta deve ser construída:

- :violet-background[**Modo de análise**] — é o perfil geocientífico. A opção inicial é **Geociências Geral (Padrão)**. As demais são: Geologia Regional & Mapeamento Geológico, Exploração Mineral & Geoquímica, Hidrogeologia & Recursos Hídricos, Geotecnia & Geologia de Engenharia, Sensoriamento Remoto & Geofísica, Licenciamento & Risco Ambiental e Personalizado. Trocar o perfil muda as prioridades do prompt, não as regras de governança.
- :violet-background[**Fluxo de trabalho**] — é o objetivo da tarefa: **Consulta Direta**, **Triagem de Área / Viabilidade Mineral**, **Hidrogeologia** ou **Sondagem & Litologia**. Escolha, por exemplo, `Sondagem & Litologia` quando a pergunta envolver furos e intervalos De–Até.

Os dois seletores ficam **acima da caixa de pergunta** e valem para o próximo envio. Se mudar de ideia, altere-os antes de enviar; o conteúdo da pergunta não muda.

---

## Passo 4 — Faça a pergunta

A caixa :yellow-background[**Digite sua pergunta...**] fica na terceira linha do rodapé. Escreva em português ou inglês e pressione **Enter** (ou clique na seta). O aplicativo responde no idioma selecionado.

Uma boa pergunta informa **onde**, **o que** e **para quê**:

- **onde:** município, UF, coordenada ou folha CIM (ex.: `SA.20-Z-D-III`);
- **o que:** litologia, aquífero, ocorrência mineral, processo minerário ou intervalo de sondagem;
- **para quê:** resumir, comparar, listar fontes ou gerar um parecer.

Se preferir, clique em **Usar esta pergunta** em um dos quatro cartões de exemplo. O cartão **Gerar dossiê** leva diretamente à página **Dossiê**.

> **Enquanto a resposta é gerada:** acompanhe o progresso na tela e use **Cancelar** se precisar interromper. O trabalho roda em segundo plano, então a interface continua respondendo.

---

## Passo 5 — Leia a resposta e a governança

![Página Consulta com síntese ancorada em evidências e painel Rastreabilidade & Governança em PT-BR](images/pt-br/04_consulta_governanca.png)

Acima do texto aparecem **selos coloridos** e um **motivo objetivo**. Eles são a parte mais importante da resposta:

- :green[**PASS**] — o contrato foi cumprido: as afirmações `OBSERVED` têm marcador `[E-...]` válido e não houve divergência factual ou semântica.
- :orange[**HOLD**] — a resposta pede revisão humana. Leia o motivo (por exemplo, afirmação sem evidência, divergência factual ou contradição NLI) antes de usar a conclusão.
- :red[**FAIL**] — houve violação bloqueante ou falha de execução; não use a resposta como parecer.

Na coluna :gray-background[**Rastreabilidade & Governança**] você encontra as proporções dos estados epistêmicos, a lista ranqueada de evidências `[E-...]` e o botão :gray-background[**Exportar Governança (.json)**]. Clique em um marcador `[E-...]` para ver o trecho e a fonte que o sustentam. O botão `Critérios de classificação` mostra a explicação dos estados.

### Os três estados epistêmicos

| Selo | O que significa |
| --- | --- |
| :green[**OBSERVED**] | Fato ancorado em um marcador `[E-...]` válido e aprovado na verificação numérica/código e na implicação semântica (NLI). |
| :blue[**DERIVED**] | Valor calculado pelo código a partir de registros observados: espessura `Até - De`, centroide CIM, contagens por raio. |
| :orange[**INFERRED**] | Interpretação ou hipótese do modelo sem vínculo factual direto com uma evidência. |

> **Não pule esta etapa.** Um selo `HOLD` não é erro de tela: é um aviso para conferir a fonte ou reformular a pergunta com mais contexto, área ou substância.

---

## Passo 6 — Gere o parecer técnico

Depois de qualquer resposta na página **Consulta**, expanda :gray-background[**Exportar Parecer Técnico**]. Você pode baixar:

- **Word (.docx)** — relatório institucional com cabeçalho, análise, referências no padrão ABNT NBR 6023 e hash de rastreabilidade;
- **Markdown (.md)** — a mesma estrutura em texto leve.

O perfil analítico usado na resposta é preservado no parecer. A exportação é gerada sob demanda e não procura a resposta novamente.

---

## Guia por página

### Dossiê — um alvo, dez passos

![Página Dossiê de Área e barra lateral com Base de Documentos em PT-BR](images/pt-br/02_sidebar_fontes_docs.png)

1. Abra :blue-background[**Dossiê**] no topo.
2. Escolha a forma de entrada: :yellow-background[**Coordenada**] ou :yellow-background[**Folha CIM**].
3. Se for coordenada, preencha :yellow-background[**Latitude**], :yellow-background[**Longitude**] e :yellow-background[**Raio (km)**]. O :yellow-background[**Município (opcional)**] e a :yellow-background[**UF**] refinam filtros complementares. Se for folha CIM, informe o código (ex.: `SA.20-Z-D-III`).
4. Clique em **Gerar dossiê** e acompanhe o painel **Plano · 10 passos**.
5. Leia as **6 seções** e confira as lacunas: um passo sem insumo aparece como `nao_executado` com o motivo, e não como zero registros.
6. Baixe o pacote em **Markdown (.md)**, **GeoJSON (.geojson)** e **JSONL (.jsonl)**.

O teto operacional é de uma folha `1:250.000`. Para ver os dez passos — da resolução geodésica/CIM à síntese e ao inventário de lacunas —, passe o olho na lista numérica à direita do formulário.

### Mapa — do texto ao SIG

![Página Mapa exibindo polígono da folha CIM, pontos por camada e exportação vetorial em PT-BR](images/pt-br/05_mapa_espacial.png)

- **Formatos aceitos:** graus decimais (`-3.1190, -60.0217`), GMS (`03°07'08"S 60°01'18"W`) e códigos CIM de `1:1.000.000` até `1:25.000` (`SA.20`, `SA.20-Z-D`, `SA.20-Z-D-III`).
- **Pacote CIM:** a página calcula hierarquia, centroide e limites da folha e permite gravar/consultar pacotes espaciais offline no SQLite local.
- **Exportação:** filtre as camadas no mapa, confira a prévia tabular e baixe **CSV (QGIS)**, **XLSX** ou **GeoJSON (QGIS)**. Todos os arquivos saem sanitizados contra fórmulas.

### Dados — tabelas, figuras e sondagem

![Página Dados com Tabelas & Exportação, Leitura Visual multimodal e Sondagem De-Até em PT-BR](images/pt-br/06_dados_sondagem_export.png)

A página **Dados** tem duas sub-abas: **Tabelas** e **Sondagem**.

1. Em **Tabelas**, abra `Extração & Exploração de Dados` para inspecionar tabelas extraídas de PDFs, Markdown e respostas. Filtre por texto ou faixa numérica e baixe em **CSV (QGIS)**, **CSV Excel PT-BR** ou **XLSX**.
2. Abra `Figuras e tabelas (leitura visual)` para acionar, sob demanda, o modelo `qwen3-vl:4b` em páginas com figuras ou tabelas complexas. A triagem é automática; o resultado fica em cache e é comparado ao OCR. Quando a confiança é baixa, a sobreposição lexical é menor que `0,5` ou as colunas estão desalinhadas, o item recebe o selo :orange[**revisar**].
3. Em **Sondagem**, cole a grade CSV/TSV com intervalos **De–Até** (metros ou centímetros) e clique em **Analisar grade**. O validador converte `cm -> m`, calcula espessuras e separa **Intervalos válidos**, **Linhas inválidas**, **Sobreposições** e **Lacunas** por furo. Baixe em **CSV sanitizado** ou **XLSX sanitizado**.

---

## Os campos, um por um

| Campo | Onde fica | Para que serve |
| --- | --- | --- |
| :blue-background[**Consulta**] | Topo | Chat técnico multi-fonte, ponto de partida do trabalho. |
| :blue-background[**Dossiê**] | Topo | Compilação determinística de um alvo em 10 passos. |
| :blue-background[**Mapa**] | Topo | Feições espaciais, folhas CIM e exportação SIG. |
| :blue-background[**Dados**] | Topo | Tabelas, leitura visual e validação de sondagem. |
| :orange-background[**Extração & Exploração de Dados**] | Dados > Tabelas | Inserir e explorar tabelas extraídas da sessão. |
| :orange-background[**Acervo**] | Barra lateral | Enviar `.pdf`, `.md` ou `.txt` para a base local. |
| :orange-background[**Ajustar · N fontes**] | Rodapé | Ligar/desligar cada conector e escolher regiões internacionais. |
| :violet-background[**Modo de análise**] | Rodapé | Perfil geocientífico que orienta o system prompt. |
| :violet-background[**Fluxo de trabalho**] | Rodapé | Objetivo da tarefa: direta, triagem, hidro, sondagem. |
| :yellow-background[**Digite sua pergunta...**] | Rodapé | Caixa de envio da pergunta. |
| :yellow-background[**Persistência**] | Configurações | Mostra o caminho de dados e a origem, por exemplo `origem: ASSISTENTE_DATA_DIR`. |
| :gray-background[**Fontes ativas**] | Cartão superior | Quantas fontes estão ligadas neste momento. |
| :gray-background[**Alvos / Folhas CIM**] | Cartão superior | Quantos alvos espaciais já foram detectados na sessão. |
| :gray-background[**Governança epistêmica**] | Cartão superior | Proporção de `OBSERVED` e `INFERRED` da última resposta. |
| :gray-background[**Rastreabilidade & Governança**] | Coluna direita | Evidências `[E-...]`, proporções e exportação da governança. |
| :gray-background[**Exportar Parecer Técnico**] | Abaixo da resposta | Gera o parecer em `.docx` ou `.md`. |
| :orange-background[**revisar**] | Leitura visual | Selo de alerta da extração visual; exige conferência no OCR. |

---

## Guia de bolso: problemas comuns

| Sintoma | O que fazer |
| --- | --- |
| `Ollama offline` no rodapé | Abra o Ollama e confirme que está em execução. Use **Gerenciar Modelo Local** do instalador ou `setup_llm.py` se o modelo não estiver registrado. |
| Resposta com :orange[**HOLD**] | Leia o motivo objetivo, clique nos marcadores `[E-...]` e confira as fontes. Reformule com mais área, substância ou contexto e tente de novo. |
| Meus PDFs não aparecem na resposta | Envie-os no `Acervo` e verifique se a fonte **Base local (PDF/MD/TXT)** está marcada em `Ajustar`. |
| A resposta ficou longa demais | Troque o `Fluxo de trabalho` para **Consulta Direta** e selecione um preset mais focado (`Mineral` ou `Hidro`). |
| Item marcado como :orange[**revisar**] | A leitura visual diverge do OCR ou tem baixa confiança: abra a página no PDF original e confira a tabela ou figura. |
| Quero trabalhar sem internet | Em `Ajustar`, desligue as fontes externas e deixe apenas `Base local`. O modo passa a ser `LOCAL_ONLY`. |
| O mapa está vazio | A consulta ainda não gerou coordenadas ou folha CIM. Use o **Dossiê** ou informe uma coordenada na pergunta. |
| O modelo ainda ocupa memória | Use **Encerrar servidor / Sair** em Configurações. O Ollama descarrega o modelo com `keep_alive=0`. |

---

## Privacidade, histórico e encerramento

- **Seus dados ficam na máquina.** Sessões, evidências e pacotes CIM vivem em `data/nexusgeoia.db` (SQLite WAL). Documentos privados não são enviados a provedores externos; os conectores públicos só são acionados quando estão ligados.
- **Histórico:** o bloco `Histórico de Conversas` da barra lateral guarda as sessões no SQLite. Você pode reabrir uma conversa, renomear um título ou usar **Apagar Todo o Histórico** (com confirmação). **Nova conversa** limpa a tela atual, mas preserva o acervo indexado.
- **Encerramento limpo:** ao usar **Encerrar servidor / Sair**, `encerrar.bat` ou fechar o launcher, o modelo carregado no Ollama é descarregado (`keep_alive=0`) para liberar VRAM/RAM. O serviço `ollama.exe` pode continuar ativo para outros usos.

## Próximo passo

Faça uma pergunta curta com o preset `Mineral`, o modo **Geociências Geral (Padrão)** e o fluxo **Consulta Direta**. Depois, abra a aba `Dossiê` e experimente o mesmo alvo com coordenada e raio. Para o detalhamento técnico, consulte a [Metodologia Técnica](METODOLOGIA.md) e as [Referências Científicas](REFERENCIAS.md). Para começar de novo por outro caminho, este guia está sempre no botão `Guia` da barra lateral.
