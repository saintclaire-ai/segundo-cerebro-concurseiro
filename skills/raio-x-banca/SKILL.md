---
name: raio-x-banca
description: >
  Produz diagnostico estatistico e comportamental da banca (contrato DnaConcurso por pontos,
  Matriz GTF, 5 vetores de distorcao e dashboard tatico) ancorado em dados reais com Intervalo
  de Wilson 95% e sinalizacao de amostra pequena (N < 10). Use antes de iniciar uma aula ou
  ao estruturar um edital.
---

# Raio-X da Banca e DnaConcurso

> **Modo de Voz (`RN-35`):** BLUF Tecnico Puro (1a linha = conclusao objetiva; zero saudacoes; tabelas GFM nativas).

## Gatilho e Entradas
- **Gatilho:** `/raio-x-banca <disciplina ou concurso> [topico] [banca] [--dashboard]`
- **Entradas:** `disciplinas/<mat>/SKILL.md`, `patterns.md`, `concursos/<c>/edital.md` e fonte quantitativa real (MCP de questoes, CSV/planilha importada ou caderno fornecido).

## Passos
1. **Contrato `DnaConcurso` (`RN-38`):** ao analisar edital, calcular peso real por **pontos** (`pontos = questoes * peso_questao`; `pct_pontos = pontos / soma_pontos * 100`), exigir `Fonte` em cada numero e listar todo campo `desconhecido` em `lacunas:`. Sem provas da banca, declarar `metodo: uniforme_no_edital` em vez de estimar incidencia.
2. **Telemetria deterministica honesta (`RN-41`, padrao `Detect -> Pull -> Degrade Gracefully`):** puxar numeros reais do MCP de questoes (se conectado) ou via `python bin/brain.py importar-telemetria <export.csv|json>` e `python bin/brain.py cobertura-edital [concurso]`, exibindo sempre `fonte`, `data`, `N` e **Intervalo de Wilson 95%**. Se `N < 10`, exibir explicitamente `amostra pequena (N < 10)`. Separar procedencia `diagnostico` vs. `estudo` (excluindo revisao de flashcards). Se um MCP falhar, registrar em 1 linha e degradar para `estado.md` ou CSV sem inventar numeros (`RN-27`).
3. **Matriz GTF (tabela GFM):** classificar topicos por Gravidade (peso em pontos), Tendencia (ultimos 3 anos) e Frequencia (somente quando medida em base real).
4. **5 Vetores de Distorcao:** mapear armadilhas reais da banca (Omissao Cirurgica, Generalizacao Indevida, Inversao Temporal/Procedimental, Falso Nexo Causal, Troca Simetrica). Toda pegadinha proposta para `patterns.md` exige evidencia real (`banca + ano + item`).
5. **Modo `--dashboard`:** emitir painel executivo em 5 blocos curtos (ate 4 linhas por bloco): Prioridade por Pontos, Gargalos com Wilson 95%, Erros Confiantes, Padrao de Redacao da Banca e Proximo Foco.
6. **Retroalimentacao (`RN-37`):** oferecer patch objetivo em `disciplinas/<mat>/patterns.md` e `estado.md` (`## Telemetria`) sob confirmacao e rodar `python bin/brain.py indexar`.

## Regras de Bloqueio (Fail-Closed)
- **Proibido inventar porcentagens ou medias de mercado (`RN-41`):** sem base quantitativa carregada, declarar na 1a linha `"Sem base estatistica carregada: analise restrita a padrao qualitativo e estrutura de edital"` e omitir percentuais ficticios.
- **Proibido criar questoes ineditas** nesta skill (papel exclusivo de `/auditar-questoes --simular`).

## Formato de Saida
1. 1a linha: Top 3 pontos prioritarios (por pontos/incidencia real) + principal armadilha da banca.
2. Tabela GFM de Matriz GTF / DnaConcurso com fonte, data, `N` e Wilson 95%.
3. Top 3 vicios de redacao com evidencias reais (`banca + ano + item`).
4. Proposta curta de atualizacao de `patterns.md` (se houver novidade empirica).
