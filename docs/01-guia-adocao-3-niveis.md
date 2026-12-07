# Guia de Adoção em 3 Níveis

Escolha o nível compatível com o seu momento. A estrutura das pastas é a mesma nos três níveis,
então você pode começar no Nível 1 e evoluir depois sem migrar notas.

## Nível 1 · Manual / Obsidian (Zero CLI)
1. Copie `starter-kit/templates/` para uma pasta local no computador.
2. Abra a pasta no **Obsidian** (ou editor Markdown de sua preferência).
3. Cadastre apenas **1 concurso prioritário** e as **3 a 5 disciplinas desta semana** usando os
   modelos da família cognitiva correspondente (`normativa`, `quantitativa`, `linguagens`,
   `tecnica` ou `humanas`).
4. Use as skills em `skills/` como prompts de referência em qualquer chat de IA.

## Nível 2 · Plugin Nativo do Antigravity (Recomendado)
1. Instale o plugin em um comando:
   ```bash
   agy plugin install https://github.com/segundo-cerebro-concurseiro/segundo-cerebro-concurseiro
   ```
   *(Alternativa isolada por pasta: clone o repositório em `.agents/plugins/segundo-cerebro-concurseiro/`.)*
2. Abra a pasta vazia do seu futuro OS e rode `/setup-concurseiro`.
3. Responda às 4 rodadas da entrevista, aprove o diagnóstico e conclua o Primeiro Voo.
4. O plugin mantém regras condicionadas (`trigger: model_decision`) e hook auto-silenciado fora
   do workspace do OS, não interferindo em outros projetos.

## Nível 3 · Camada Determinística Python Stdlib + MCPs Opcionais
1. Garanta **Python 3** instalado (zero `pip install`; tudo roda em biblioteca padrão).
2. Comandos diários e semanais:
   - `python bin/brain.py doctor` (24 checagens estruturais e epistemológicas)
   - `python bin/brain.py indexar` (atualiza todos os blocos `AUTO`)
   - `python bin/brain.py anki-export <arquivo> --tag-erro-confiante` (gera `.tsv` para Anki)
   - `python bin/brain.py cobertura-edital --semanal` (ponderação por pontos + Wilson 95% + Fio da Memória)
   - `python bin/brain.py importar-telemetria export.csv` (contrato agnóstico CSV/JSON)
3. Opcionalmente, conecte plugins de agenda/arquivos, busca web subordinada a `fontes-oficiais.yaml`,
   MCP local de questões ou AnkiConnect local (`127.0.0.1:8765`), sempre sob fallback manual (`RN-27`).
