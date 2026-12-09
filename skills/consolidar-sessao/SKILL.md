---
name: consolidar-sessao
description: >
  Fecha o Bloco 4 do Ciclo MIT gerando 3 modulos enxutos (One-Pager BLUF, Matriz de Erros e
  Flashcards Atomicos TSV para Anki com tag:erro-confiante e bizus com Pergunta-Ancora) ou
  Sintese Preditiva de Reta Final (--reta-final), atualizando estado.md e indices.
---

# Consolidar Sessao e Exportar Flashcards TSV

> **Modo de Voz (`RN-35`):** BLUF Tecnico Puro na saida de estudo -> Advisor Enxuto ao confirmar gravacao no OS.

## Gatilho e Entradas
- **Gatilho:** `/consolidar-sessao <disciplina> <topico> [--reta-final]`
- **Entradas:** historico da sessao atual (dissecacao, Feynman, erros de questoes e confianca `certeza`/`duvida`), `disciplinas/<mat>/estado.md`, `cheatsheet.md` e `patterns.md`.

## Fluxo 1: Modo Sessao (3 Modulos Unificados, `RN-40`)
1. **Modulo 1: One-Pager BLUF**
   - Tese central em 3 a 4 linhas + tabela GFM de regras, prazos, formulas ou criterios criticos da sessao.
   - Declarar explicitamente eventuais `lacunas:` que permaneceram abertas na sessao.
2. **Modulo 2: Matriz de Erros da Sessao**
   - Tabela GFM: `| O que induziu ao erro | Regra correta | Causa raiz | Confianca (certeza/duvida) |`
   - Destacar erros com `certeza` no topo como prioridade critica.
3. **Modulo 3: Flashcards Atomicos (TSV Anki) + Bizus**
   - Gerar Top 5+ cards obedecendo a regra **1 fato = 1 card** (Direto ou Cloze `{{c1::...}}`).
   - Emitir bloco `tsv` limpo pronto para importacao no Anki com cabecalho `#separator:tab` e `#html:false` (sem negrito `**`, sem rotulos artificiais como "Frente:", e adicionando coluna de tags com `erro-confiante` nos cards originados de erro com `certeza`).
   - Se houver lista critica que justifique mnemonico, incluir **Pergunta-Ancora** obrigatoria (`RN-40`).

## Fluxo 2: Modo `--reta-final`
- Agregar `cheatsheet.md` + `patterns.md` (priorizando `Erros Confiantes`) em:
  1. Matriz Global de Armadilhas da Disciplina (tabela GFM).
  2. **Radar de 24 Horas:** 10 prazos, formulas, excecoes ou criterios de maior risco de esquecimento.

## Fechamento no OS (Sob Confirmacao Advisor)
1. Aplicar patches aprovados em `cheatsheet.md` e `patterns.md` (`RN-37`).
2. Atualizar `disciplinas/<mat>/estado.md`: manter separacao `diagnostico` vs. `estudo`, atualizar contador de erros confiantes, `Fio da Memoria` e campo `atualizado: AAAA-MM-DD`.
3. Exportar TSV validado via `python bin/brain.py anki-export <arquivo> --tag-erro-confiante` (gera `.tmp/anki-AAAA-MM-DD.tsv` com cabecalho `#separator:tab`) e rodar `python bin/brain.py indexar`.

## Regras de Bloqueio (Fail-Closed)
- Rejeitar flashcards nao-atomicos (pedindo 4+ itens de uma vez ou frente > 220 caracteres).
- Remover toda marcacao `**` do payload TSV.
- Bloquear qualquer mnemonico sem **Pergunta-Ancora** explicita.
- **Higiene visual e telemetria honesta (Design System Canonico):** manter `0` travessao longo (`U+2014`), `0` caracteres ASCII box-drawing (`U+2500..U+257F`), tabelas GFM nativas nos Modulos 1 e 2 e telemetria `RN-41` (`N`, Wilson 95%, `amostra pequena` se `N < 10`) ao atualizar `estado.md`.
