# Compliance Legal, Privacidade e Fontes Oficiais

## 1. Materiais de Terceiros (Uso Estritamente Privado)
- PDFs de cursinhos, apostilas, videoaulas e bancos pagos são protegidos por direitos autorais
  (`Art. 184 §4º CP` e `Art. 46 II Lei 9.610/98`).
- **Nunca versionar no Git:** o `.gitignore` bloqueia por padrão `*.pdf`, `*.mp4`, `*.mp3`,
  `*.mkv`, `*.srt`, `*.apkg`, `*.docx`, `*.xlsx` e `*.csv`. Guarde materiais em pasta local
  externa e referencie apenas em texto puro.
- **Tarjamento PII:** antes de subir qualquer PDF pessoal em ferramenta privada na nuvem (como
  NotebookLM), remova CPF, nome completo e marcas d'água pessoais.

## 2. Governança Ética de Portais Oficiais (`fontes-oficiais.yaml`)
- **Respeito a `robots.txt` e Termos de Uso:** fontes com cláusula anti-automação (ex.: FGV
  Conhecimento) ficam marcadas como `status: vetada` e usam exclusivamente consulta manual.
- **Hierarquia normativa primária:** Planalto compilado (Rota A, requer `Mozilla/5.0` no
  User-Agent; atenção a `cp1252`, UTF-16 BOM em exceções e ponto de milhar em artigos `>= 1.000`)
  -> Câmara LEGIN (Rota B, fallback `.pdf`/`.doc` em HTTP 504) -> LexML/Senado (Rota C, desafio
  JS real: usar manualmente no navegador, nunca tentar contornar). Súmulas: STF (`Mozilla/5.0`,
  índices `?base=30` e `?base=26`) e STJ (`VerbetesSTJ.pdf`).
- **Proibição de fontes secundárias como prova:** blogs e sites de notícias nunca entram em
  `## Fontes` (apenas em `## Bibliografia`). Se todas as rotas oficiais falharem, registrar
  `status: bloqueado` com `lacunas:` detalhadas.

## 3. Auditoria Pública Anti-Vazamento
Antes de publicar qualquer fork ou pack comunitário, rode:
```bash
python starter-kit/bin/brain.py --root . --config starter-kit/bin/brain-config.example.json doctor --audit-public
```
Você pode passar uma blocklist local privada fora do Git com `--blocklist .tmp/private-audit-blocklist.json`.
