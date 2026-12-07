---
name: setup-concurseiro
description: >
  Conduz o onboarding guiado e universal para montar um Segundo Cerebro Concurseiro local-first em
  Markdown para qualquer concurso publico brasileiro (qualquer carreira, nivel medio/tecnico/superior,
  concurso unico ou multi-edital, com ou sem rotina pessoal integrada e modulos opcionais de fase).
  Use quando o estudante pedir para iniciar, configurar ou estruturar seu sistema de estudos.
---

# Setup Concurseiro (Onboarding Universal)

> **Modo de Voz (`RN-35`):** Advisor Enxuto (humano, direto, confirma cada fase, zero promessa de SaaS).

## Regras Inegociaveis (`RN-01` a `RN-07`)
1. **Entrevista antes de estrutura:** nenhuma pasta ou arquivo e criado antes da aprovacao explicita do diagnostico.
2. **Comece pequeno (`RN-03`):** cadastre no Dia 1 apenas o(s) certame(s) ativos e as 3 a 6 disciplinas estudadas nesta semana. Zero pastas vazias ou especulativas.
3. **Agnosticismo total:** nunca presuma area, carreira, nivel ou banca. Use o vocabulario real do estudante.
4. **Honestidade de lacunas (`RN-06`):** qualquer campo sem dado oficial nasce como `desconhecido` (listado em `lacunas:`) ou `*(preencher)*`.
5. **Tipografia limpa:** tabelas GFM nativas, zero travessao em dash e zero caracteres ASCII box-drawing.

## Fase 1: Entrevista em 4 Rodadas (2 a 4 perguntas por rodada)
Espelhe o entendimento em 1 a 2 linhas ao fim de cada rodada. Se o estudante responder curto/cansado, encurte preservando apenas o essencial.

1. **Rodada 1 (Objetivo e Escopo):**
   - Qual area/carreira e nivel (medio, tecnico ou superior)?
   - Foco em **Concurso Unico** ou **Multi-Edital**?
   - Somente estudos ou **Estudos + Rotina Pessoal** no mesmo OS?
   - Estagio atual (iniciante, intermediario ou avancado; pre ou pos-edital)?
2. **Rodada 2 (Certame, Banca e Fases):**
   - Qual o concurso prioritario agora, banca(s) provavel(is) e data prevista (se houver)?
   - Quais fases existem alem da prova objetiva? Ativar somente as declaradas: `discursiva`, `oral`, `taf`, `pratica`, `titulos`.
3. **Rodada 3 (Rotina Real e Ferramentas):**
   - Quantas horas liquidas reais por dia (escolher Ciclo MIT 90 min ou Sprint 50 min)?
   - Disciplina de anotacao (gosta de anotar ou prefere modelo pull-based com baixa friccao)? Quais horarios sagrados para `/abrir`, `/fechar` e `/revisar`?
   - Quais materiais e ferramentas usa hoje (PDF, videoaula, livro, lei seca; Anki, plataforma de questoes, agenda, Obsidian)?
4. **Rodada 4 (Disciplinas desta Semana, Limites e Aceitacao):**
   - Quais 3 a 6 disciplinas estuda **esta semana**? Classifique cada uma em 1 das 5 familias cognitivas (`normativa`, `quantitativa`, `linguagens`, `tecnica`, `humanas`).
   - O que **nao** entra no OS (limites de privacidade e exclusao)?
   - Quais **3 perguntas reais** o OS precisa responder em segundos no Primeiro Voo (`RN-07`)?

## Fase 2: Diagnostico (Aguardar Aprovacao Explicita)
Apresente em 1 a 2 telas escaneaveis:
- Retrato do perfil (modo Concurso Unico vs. Multi-Edital, ciclo 90m ou 50m, autonomia Advisor).
- Blueprint enxuto: colecoes ativas (`disciplinas/`, `concursos/` e, se solicitado, `pessoal/` ou `projetos/`), modulos de fase ativados e rituais.
- Lista explicita do que **nao** sera criado agora (evitando inchaço).
- As 3 perguntas do teste de aceitacao.

**Pare e aguarde aprovacao explicita antes de tocar no disco.**

## Fase 3: Construcao Ordenada (`RN-06`)
1. Criar pastas, `.gitignore` (`templates/gitignore.tmpl`) e `referencias/fontes-oficiais.yaml` (copiado de `templates/fontes-oficiais.example.yaml`, opcional).
2. Gerar `CONVENCOES.md`, `memory/SOBRE-MIM.md` (`tipo: identidade`), `memory/PRIORIDADES.md` e `memory/aprendizados.md` (`tipo: aprendizado`).
3. Instalar `bin/brain.py`, `bin/session-start.py`, `bin/brain-config.json` (schema v2.1 personalizado), `.agents/hooks.json` e `.agents/scripts/session-start-hook.py`.
4. Instanciar apenas os certames reais (`templates/concursos/` no contrato `DnaConcurso`; omitir secao Multi-Edital se Concurso Unico), as disciplinas da semana via `/skill-disciplina` e os modulos de fase marcados (`templates/fases/`).
5. Instalar rituais adaptados e gerar `AGENTS.md` da raiz **por ultimo** (somente citando comandos e arquivos existentes) + `COMO-USAR.md`.

## Fase 4: Primeiro Voo (`RN-07`)
1. Rodar `python bin/brain.py indexar` e `python bin/brain.py doctor --strict` (corrigir qualquer achado antes de concluir).
2. Responder as 3 perguntas de aceitacao citando os caminhos reais do OS.
3. Conduzir o primeiro fechamento leve e agendar revisao inicial em 1 a 2 semanas.
