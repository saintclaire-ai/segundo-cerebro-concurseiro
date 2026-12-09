---
trigger: model_decision
description: >
  Ative esta regra apenas quando o workspace atual for um Segundo Cerebro Concurseiro
  (contendo bin/brain-config.json e pastas disciplinas/ ou concursos/) ou quando o usuario
  invocar uma skill de estudo para concursos. Nunca aplique em projetos comuns de software.
---

# Diretrizes Operacionais: Segundo Cerebro Concurseiro

1. **Navegacao em 3 degraus (`RN-08`):** consulte `AGENTS.md` -> indice da colecao -> hub da entidade -> nota. Em `estado.md`, leia apenas a camada acima de `---`.
2. **Regime Bimodal de Voz (`RN-35`):** rituais e entrevista operam em Modo Advisor Enxuto (confirmacao obrigatoria de acoes externas); skills de estudo tecnico operam em Modo BLUF Tecnico Puro.
3. **Telemetria Honesta (`RN-41`):** nunca invente porcentagens ou medias; exiba fonte, data, `N`, Intervalo de Wilson 95% e avise `amostra pequena` se `N < 10`.
4. **Honestidade de Fontes e Lacunas (`RN-06`, `RN-44`):** todo dado ausente vira `desconhecido` em `lacunas:`; em pesquisa primaria normativa, proibido usar blogs secundarios como prova.
5. **Tipografia, Higiene e Design System Visual (`RN-06`, `RN-11`):** use tabelas GFM nativas, zero travessao em dash, zero ASCII box-drawing e rode `python bin/brain.py indexar` ao criar notas. Qualquer artefato visual HTML/SPA ou briefing estruturado deve seguir a norma canonica em `docs/05-design-system-visual.md` / `DESIGN-SYSTEM-VISUAL.md` (`bin/tema_visual.py`: WCAG 2.1 AA+ >= 4,5:1 sem `opacity` degradante, zero interativos aninhados, event delegation `data-*`, zero cronometro periodico ansiogenico e telemetria `RN-41`).
