---
name: skill-disciplina
description: >
  Cria ou atualiza a estrutura modular book-to-skill de uma disciplina em disciplinas/<slug>/
  adaptada a sua familia cognitiva (normativa, quantitativa, linguagens, tecnica ou humanas),
  evitando duplicacao entre editais e garantindo integridade no brain.py doctor.
---

# Skill Disciplina (`book-to-skill`)

> **Modo de Voz (`RN-35`):** Advisor Enxuto na confirmacao -> BLUF Tecnico no resumo da entrega.

## Gatilho e Entradas
- **Gatilho:** `/skill-disciplina <disciplina> [familia_cognitiva]`
- **Entradas:** nome da disciplina, `familia_cognitiva` obrigatoria (`normativa`, `quantitativa`, `linguagens`, `tecnica` ou `humanas`), banca(s) foco, eixos/topicos do edital (se fornecidos) e opcionalmente vinculo multi-edital (`equivalencia` 1.0 ou `subconjunto` 0.5).

## Passos
1. **Evitar duplicacao (`RN-38`):** verificar se `disciplinas/<slug>/` ja existe. Se ja existir, atualizar em vez de criar pasta paralela para outro concurso.
2. **Validar familia cognitiva (`RN-36`):** se `familia_cognitiva` nao foi informada nem e inequivoca, perguntar antes de criar. Nunca exigir artigos de lei ou sumulas fora de `normativa`.
3. **Instanciar arquivos a partir de `templates/disciplinas/`:**
   - `AGENTS.md` (roteador local)
   - `<slug>.md` (hub com `<!-- AUTO:conteudo -->`)
   - `estado.md` (2 camadas + `## Telemetria` com Wilson 95% e `Fio da Memoria`)
   - `SKILL.md` e `cheatsheet.md` da familia escolhida (`templates/disciplinas/familias/<familia>-*.md.tmpl`)
   - `patterns.md` (5 vetores de distorcao + erros confiantes) e `glossary.md`
   - Pasta `chapters/` (criada apenas quando houver capitulo real a salvar; suporta `status: ativo | bloqueado | revogado` e `editais: []`)
4. **Atualizar indice e validar:** garantir link em `disciplinas/disciplinas.md`, rodar `python bin/brain.py indexar` e `python bin/brain.py doctor --fail-on skill_disciplina_incompleta,entidade_fora_do_indice_canonico,sem_elo_com_hub`.

## Regras de Bloqueio (Fail-Closed)
- Nunca inventar topicos de edital: usar `*(preencher)*` se o programa nao foi fornecido.
- Todo arquivo criado dentro de `disciplinas/<slug>/` (exceto `AGENTS.md` e o proprio hub) deve conter `relacionados: [[<slug>]]`.
- Quando um topico for reaproveitado de outro edital com cobertura incompleta, registrar explicitamente `relacao: subconjunto` (peso `0.5`) em `concursos/<c>/edital.md`.

## Saida
- Lista curta dos arquivos criados ou atualizados com caminhos relativos + resultado do `brain.py doctor`.
