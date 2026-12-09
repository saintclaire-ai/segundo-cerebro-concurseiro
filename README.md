# Segundo Cérebro Concurseiro

Sistema operacional Markdown **local-first**, agnóstico de carreira e de banca, projetado para
**qualquer concurso público brasileiro** (Administrativo, Tribunais, Policial, Saúde,
Educação/Magistério, TI/Dados, Engenharia, Bancário, Militar, Diplomacia, Controle, Jurídico e
carreiras administrativas/técnicas em níveis Médio, Técnico ou Superior), em **Concurso Único**
ou **Multi-Edital**, com módulos opcionais de fase (`discursiva`, `oral`, `taf`, `pratica`,
`titulos`).

## Distribuição Dupla

1. **Plugin Nativo do Google Antigravity (`agy`):**
   ```bash
   agy plugin install https://github.com/saintclaire-ai/segundo-cerebro-concurseiro
   ```
   Instala as 8 skills (`/setup-concurseiro` + 7 skills de estudo ativo), os 3 subagentes
   especializados (`examinador-socratico`, `curador-deterministico`, `estrategista-edital`), a
   regra condicionada e o hook `SessionStart` seguro (silencioso fora do workspace do OS).
2. **Starter Kit Markdown/Obsidian (`starter-kit/`):**
   Clone o repositório e copie `starter-kit/` para uma pasta local para usar manualmente, no
   Obsidian ou em outras IAs (Claude Code, Gemini CLI, ChatGPT).

## Os 3 Níveis de Adoção

| Nível | Para quem é | O que usa |
| :--- | :--- | :--- |
| **Nível 1 · Manual / Obsidian** | Quem prefere simplicidade máxima sem CLI | `starter-kit/templates/` + Obsidian + qualquer chat de IA |
| **Nível 2 · Plugin Nativo Agy** | Quem quer onboarding guiado, skills e subagentes | `agy plugin install ...` + `/setup-concurseiro` |
| **Nível 3 · Python Stdlib + MCPs** | Quem quer automação determinística e dados reais | `starter-kit/bin/brain.py` (Python 3 stdlib) + CSV/JSON + MCPs opcionais |

Veja o passo a passo completo em [docs/01-guia-adocao-3-niveis.md](docs/01-guia-adocao-3-niveis.md).

## O que vem incluído

- **Onboarding universal (`/setup-concurseiro`):** entrevista de 4 rodadas antes de criar pastas;
  suporta Concurso Único ou Multi-Edital, rotina pessoal integrada e 5 módulos opcionais de fase.
- **5 Famílias Cognitivas (`book-to-skill`):** `normativa`, `quantitativa`, `linguagens`,
  `tecnica` e `humanas`.
- **7 Skills de Estudo Ativo:** `skill-disciplina`, `raio-x-banca` (`DnaConcurso` por pontos +
  Wilson 95%), `dissecar-aula` (`Fio da Memória` + `--primaria` com `status: bloqueado`),
  `feynman-socratico` (2 turnos e 3 degraus + `PEDIR_PORQUE`), `auditar-questoes` (erro confiante,
  validação cega e correção discursiva), `consolidar-sessao` (flashcards TSV Anki) e
  `estudo-multimodal`.
- **Tríade de Subagentes (`agents/`):** `examinador-socratico` (*read-only*),
  `curador-deterministico` e `estrategista-edital` (*read-only*).
- **Camada Determinística (`starter-kit/bin/brain.py` + `tema_visual.py`, Python 3 stdlib pura):** 24 checagens no
  `doctor`, `indexar`, `nota`, `arquivar`, `refatorar-links`, `anki-export`, `cobertura-edital`
  (com `--semanal`), `simular-edital`, `importar-telemetria` (CSV/JSON), `bench` e núcleo visual
  agnóstico WCAG 2.1 AA+ (`tema_visual.py` com validador de contraste e helpers JS offline).

## Documentação e Exemplos Neutros

- [Guia de Adoção em 3 Níveis](docs/01-guia-adocao-3-niveis.md)
- [Método de Estudo Ativo e Protocolos](docs/02-metodo-estudo-ativo.md)
- [Compliance Legal, Privacidade e Fontes Oficiais](docs/03-compliance-e-privacidade.md)
- [Portabilidade para Obsidian, Claude Code, Gemini CLI e ChatGPT](docs/04-portabilidade-outras-ias.md)
- [Design System Canônico e Apresentação Visual (WCAG 2.1 AA+)](docs/05-design-system-visual.md)
- [Exemplos Neutros de Perfis Diversos](starter-kit/exemplos-neutros/)
- [Packs Comunitários Abertos (Zero Copyright)](packs/README.md)

## Créditos Open-Source

Este projeto consolida padrões abertos e metodologias inspiradas em cinco linhagens:

- **`os-builder` (edição agy):** arquitetura de Segundo Cérebro local-first, roteadores em 3
  degraus, estado compilado separado do timeline, rituais pull-based e camada determinística `brain.py`.
- **`virgiliojr94/book-to-skill` (Virgílio Jr.):** arquitetura modular de Skills cognitivas por
  disciplina (`SKILL.md`, `cheatsheet.md`, `patterns.md`, `glossary.md`, `chapters/`).
- **Ecossistema N.A.G. (Gilson Nogueira):** ciclo ultradiano de 90 min, multimodalidade VARK,
  engenharia reversa de bancas e governança de compliance legal para estudos.
- **`vlfcandido/aprovaos` (Vinicius Candido, licença MIT):** contrato `DnaConcurso` (pesos por
  pontos e lacunas declaradas), protocolo de fontes primárias oficiais (`status: bloqueado`),
  validação cega independente de questões, estatística honesta (Intervalo de Wilson 95%,
  confiança `certeza`/`duvida`), `Fio da Memória`, tutor discursivo em 3 degraus com
  `PEDIR_PORQUE`, gamificação sem culpa e crivo quantitativo anti-inchaço.
- **`teng-lin/notebooklm-py` (Teng Lin):** referência técnica opcional para automação CLI no Nível 3.

## Licença

Distribuído sob licença **MIT**. Consulte [LICENSE](LICENSE).
