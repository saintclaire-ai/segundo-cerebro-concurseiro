# Contribuindo com o Segundo Cérebro Concurseiro

Contribuições são bem-vindas em templates de famílias cognitivas, melhorias na camada
determinística (`brain.py`), documentação e packs comunitários em `packs/`.

## Regras Obrigatórias para Pull Requests

1. **Zero material protegido por direitos autorais:** nunca envie PDFs de cursinhos, apostilas,
   questões pagas ou transcrições proprietárias (`Art. 184 §4º CP`, `Lei 9.610/98`).
2. **100% agnóstico de carreira:** nada no Core deve presumir um único concurso ou área como padrão.
3. **Python 3 stdlib pura:** `starter-kit/bin/brain.py` e `session-start.py` não aceitam
   dependências externas de `pip`.
4. **Tipografia limpa:** use tabelas Markdown GFM nativas, zero travessão em dash e zero
   caracteres Unicode box-drawing (`U+2500` a `U+257F`).
5. **Validação obrigatória antes do PR:**
   ```bash
   python starter-kit/bin/brain.py --root . --config starter-kit/bin/brain-config.example.json doctor --audit-public
   agy plugin validate --strict .
   ```
