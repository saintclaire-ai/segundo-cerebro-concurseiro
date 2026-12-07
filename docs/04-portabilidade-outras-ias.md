# Portabilidade para Obsidian, Claude Code, Gemini CLI e ChatGPT

Este repositório segue o padrão aberto **Agent Skills** (`skills/<nome>/SKILL.md`) e Markdown
GFM puro, sem aprisionamento a um único fornecedor.

## 1. Obsidian
- Aponte o Obsidian diretamente para a pasta local do seu OS (não é necessário MCP).
- O `.gitignore` ignora `.obsidian/workspace.json`, mantendo seu layout local fora do histórico.
- Wikilinks `[[slug]]` funcionam nativamente no grafo visual porque todo hub de entidade possui
  nome único (`RN-13`).

## 2. Claude Code e Gemini CLI
- Em `bin/brain-config.json`, basta ajustar `"roteador_nome": "CLAUDE.md"` ou `"GEMINI.md"` (ou
  manter `"AGENTS.md"` conforme sua ferramenta).
- As 8 skills em `skills/<nome>/SKILL.md` podem ser apontadas ou copiadas diretamente para a
  pasta de skills da sua CLI.

## 3. ChatGPT, Claude Web, Gemini Web e NotebookLM
- **Uso direto no navegador:** cole o conteúdo de uma skill (ex.: `skills/auditar-questoes/SKILL.md`
  ou `skills/consolidar-sessao/SKILL.md`) junto com o texto da sua aula/questão.
- **NotebookLM:** use `/estudo-multimodal --pack-nlm` para gerar uma persona enxuta (`< 500`
  caracteres) e manter toda a memória longitudinal no seu OS Markdown local.
