# F1 — protocolo do conjunto real/humano

Este documento fecha a lacuna que impede o portão da F1: o benchmark atual é
todo sintético. O conjunto real precisa ser **congelado antes** de qualquer
novo treino e não pode compartilhar par, template nem documento com o teste
sintético.

## Tamanho e composição

- **150 a 250 pares** (300 a 500 registros), com **30% a 50% de origem
  real/humana**.
- Três tarefas: `workflow_intent`, `sondagem_extract`, `governance_label`.
- Incluir: paráfrases humanas, typos, unidades misturadas (cm/m), separador
  de milhar, mistura PT/EN, perguntas ambíguas, casos incompletos e negativos
  reais.
- Pelo menos **50 casos de desafio** vindos de falhas reais observadas (nunca
  usados em treino).

## Fontes e privacidade (LGPD)

1. **Histórico do app:** exportar de uma **cópia** do banco, com
   `NEXUSGEO_DB_PATH` temporário; nunca abrir `data/nexusgeoia.db` pelo
   pacote de avaliação.
2. Sanitizar: remover nomes, e-mails, telefones, documentos, endereços e
   qualquer dado pessoal; manter apenas a pergunta técnica e o contexto
   geológico.
3. Registrar consentimento/base legal no manifesto e apagar a cópia bruta
   depois da anonimização.
4. **RIGeo/ANA/ANM:** usar trechos públicos, com URL, licença e data de
   acesso; não redistribuir texto não redistribuível — no dataset, guardar
   apenas referência + trecho mínimo.
5. Documentos locais do usuário só entram com autorização explícita.

## Formato do registro (JSONL)

```json
{
  "id": "real-001",
  "tarefa": "sondagem_extract",
  "idioma": "pt",
  "entrada": "...",
  "saida_esperada": {"furo": "F-01", "de_m": 12.5, "ate_m": 18.0, "espessura_m": 5.5, "unidade": "m", "litologia": "gnaisse", "situacao": "valido", "motivo": ""},
  "metadados": {
    "origem": "historico_sanitizado",
    "familia": "real",
    "par": "real-001",
    "revisor": "humano",
    "licenca": "interno",
    "fonte_url": null
  },
  "verificador": "sondagem_extract.v1"
}
```

## Rotulagem

- **Roteamento e extração:** usar o oráculo quando a entrada permitir; quando
  não, dois humanos rotulam e um terceiro adjudica.
- **Síntese/governança:** rótulo humano obrigatório; `evidence_id` só entra
  se o trecho existir no catálogo.
- **Dupla anotação em 10–20%** dos itens; `kappa` mínimo de 0,6.
- **Abstenção explícita:** se o caso for ambíguo demais, marcar
  `metadados.abster = true` e excluir do teste cego.

## Split e congelamento

- Split por par, por template e por documento; nenhum par/documento do
  conjunto real pode aparecer no treino da v3.
- Congelar o teste **antes** de gerar dados novos; registrar SHA-256 no
  manifesto.
- Separar `desenvolvimento` e `teste_cego`; o teste cego só é aberto no
  portão.

## Critérios de aceite

- 150–250 pares, 30–50% real/humano, zero PII.
- Manifesto com hashes, origem, licença, revisor e kappa.
- Nenhuma interseção com o teste sintético congelado nem com o desafio.
- Relatório do benchmark no conjunto real com IC por bootstrap e McNemar por
  par.

## O que eu preciso de você

1. Autorizar a cópia sanitizada do histórico (e quem revisa).
2. Indicar os trechos públicos de RIGeo/ANA/ANM que podem entrar.
3. Confirmar o geólogo revisor dos ~100 casos de borda.
4. Dizer se o teste cego pode ser escrito por colegas/alunos da UFAM.
