---
name: estudo-multimodal
description: >
  Converte capitulos, mapas ou normas em roteiros auditivos para TTS (--audio-mapa, --audio-norma),
  laminas enxutas (--slides), pacotes compactos para Google NotebookLM (--pack-nlm) ou prompts
  portaveis para IAs externas como ChatGPT, Claude e Gemini (--pack-ia-externa).
---

# Estudo Multimodal e Exportacao Portavel

> **Modo de Voz (`RN-35`):** BLUF Tecnico Puro (texto pronto para consumo direto em TTS, leitura ou colagem, sem introducoes conversacionais).

## Gatilho e Entradas
- **Gatilho:** `/estudo-multimodal [--audio-mapa | --audio-norma | --slides | --pack-nlm | --pack-ia-externa] <disciplina> <topico>`
- **Entradas:** `disciplinas/<mat>/SKILL.md`, `chapters/<topico>.md`, `cheatsheet.md` ou texto/mapa fornecido pelo estudante.

## Submodos
1. **`--audio-mapa`:** converter hierarquia ou mapa em narrativa falada fluida para escuta ativa/difusa (abertura de 1 min situando o tema + blocos curtos + fechamento com 3 regras-chave).
2. **`--audio-norma`:** intercalar dispositivo/conceito oficial com traducao operacional em linguagem direta e pontuacao clara para leitura em voz alta (TTS).
3. **`--slides`:** produzir 5 a 8 nucleos conceituais curtos (ponto central em 1 a 2 linhas, requisitos/criterios e armadilha da banca).
4. **`--pack-nlm`:** gerar pacote compacto pronto para o Google NotebookLM contendo:
   - Persona enxuta com **menos de 500 caracteres**;
   - Diretriz de estudo/infografico alinhada a `familia_cognitiva` da disciplina;
   - Lembrete de compliance (`RN-42`: uso estritamente privado, higienizar CPF/Nome antes de upload pessoal).
5. **`--pack-ia-externa` (`RN-49`):** adaptar um fluxo do OS (mapeamento de edital `DnaConcurso`, caderno de erros ou flashcards TSV) em prompt autocontido pronto para colar em ChatGPT, Claude ou Gemini, obedecendo ao tom *lucido, sereno, seguro e direto*, sem urgencia artificial e sem prometer automacoes de SaaS inexistentes.

## Regras de Bloqueio (Fail-Closed)
- Em `--audio-mapa`, proibido verbalizar sintaxe de codigo ou markdown ("no 1", "asterisco", "fold", "chave").
- Em `--pack-nlm`, validar que a persona tenha estritamente `< 500` caracteres.
- Em `--pack-ia-externa`, garantir 100% de sanitizacao (zero dados pessoais, zero termos privados de carreira ou marca).
