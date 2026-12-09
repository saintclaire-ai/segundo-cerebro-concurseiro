---
name: dissecar-aula
description: >
  Executa fichamento ativo de alta densidade (Pareto 80/20, analogia operacional, matriz de
  confusao GFM e estrutura adaptada a familia cognitiva) com Fio da Memoria, modos --profundo,
  --mapa, --relatorio e --primaria (hierarquia oficial e status: bloqueado quando fontes falham).
---

# Dissecar Aula e Pesquisa Primaria

> **Modo de Voz (`RN-35`):** BLUF Tecnico Puro (direto no tema e Pareto 80/20; zero saudacoes ou metalinguagem; tabelas GFM nativas).

## Gatilho e Entradas
- **Gatilho:** `/dissecar-aula <disciplina> <topico> [--profundo | --mapa | --relatorio | --primaria]`
- **Entradas:** `disciplinas/<mat>/SKILL.md` (`familia_cognitiva`), `estado.md`, `glossary.md` e fonte real do topico (trecho/aula do aluno, capitulo existente ou fonte primaria oficial).

## Passos
1. **Fio da Memoria (a) (`RN-47`):** antes de abrir a teoria, checar `estado.md` e `chapters/` por ate **1 topico correlato ja estudado** (excluindo `equivalencia` direta). Se existir historico, abrir com 1 linha citando o topico anterior, data e placar real. Sem historico, omitir silenciosamente.
2. **Filtro Pareto 80/20:** abrir com 3 a 5 pontos de maior peso de cobranca e diferenciacao.
3. **Estrutura pela `familia_cognitiva` (`RN-36`):**
   - `normativa`: Dispositivo · Regra Geral · Requisitos Cumulativos · Excecoes/Vedacoes · Prazos/Quoruns · Jurisprudencia.
   - `quantitativa`: Formula e Dominio de Validade · Algoritmo Passo a Passo · Caso Limite · Erros de Unidade/Sinal.
   - `linguagens`: Regra · Excecao de Prova · Valor Semantico/Conectivos · Matriz de Reescrita.
   - `tecnica`: Norma/Protocolo (com versao) · Arquitetura/Sintaxe · Fluxo de Diagnostico · Trade-offs.
   - `humanas`: Eixo Cronologico · Teoria vs. Autor · Indicadores Datados (fonte + ano) · Repertorio.
4. **Analogia + Matriz de Confusao GFM:** explicar o conceito com analogia operacional concreta e tabela GFM contrastando conceitos que a banca troca entre si.
5. **Submodos:**
   - `--primaria` (`RN-44`, `RN-45`): consultar fontes primarias oficiais respeitando `referencias/fontes-oficiais.yaml` (em `normativa`: Rota A Planalto compilado -> Rota B Camara LEGIN -> Rota C LexML manual; STF/STJ para sumulas; veto a fontes com proibicao contratual como FGV). Ao usar busca web sob demanda (ex.: `tavily_search`/`tavily_extract`), filtrar exclusivamente pelos dominios oficiais ativos em `fontes-oficiais.yaml`, mantendo fallback manual sempre disponivel. Ancorar afirmacoes com `[F-n]` + secao `## Fontes` com trecho literal e registrar o que nao foi confirmado em `lacunas:` (garantindo **exclusao mutua**: nunca citar como `[F-n]` o que consta em `lacunas:`).
   - `--profundo`: decompor em primeiros principios contrastando correntes ou excecoes-limite.
   - `--mapa`: emitir exclusivamente bloco Markmap YAML ou Mermaid valido, sem texto fora do bloco.
   - `--relatorio`: gerar documento Markdown estruturado com tabelas GFM e quiz retratil `<details>` de 2 questoes.
6. **Persistencia seletiva (`RN-24`):** se o material tiver valor de reuso, oferecer gravar em `disciplinas/<mat>/chapters/` via `python bin/brain.py nota --tipo capitulo` (atualizando `vigencia_verificada:` se normativa).

## Regras de Bloqueio (Fail-Closed)
- **Proibido usar fontes secundarias em `## Fontes` (`RN-44`):** blogs, sites de noticias ou resumos nao provam texto normativo (doutrina entra somente em `## Bibliografia`).
- **`status: bloqueado`:** em `--primaria`, se todas as rotas oficiais falharem ou estiverem bloqueadas (ex.: desafio JS no LexML ou HTTP 504 sem fallback), emitir nota com `status: bloqueado`, corpo vazio e `lacunas:` detalhadas. Nunca preencher com chute plausivel.
- Sem fonte fornecida para norma local ou especificacao tecnica ausente no OS, parar e pedir a fonte antes de redigir.
- **Higiene visual e telemetria honesta (Design System Canonico):** manter `0` travessao longo (`U+2014`), `0` caracteres ASCII box-drawing (`U+2500..U+257F`), tabelas GFM nativas, divulgacao progressiva via `<details>` no modo `--relatorio`, e sinalizacao `RN-41` (`N`, Wilson 95%, `amostra pequena` se `N < 10`) quando exibir metricas.
