# Design System Canônico e Regramento de Apresentação Visual

Este documento define as normas obrigatórias e as proibições explícitas para qualquer interface visual (HTML/SPA, overrides de navegador) ou relatório estruturado (Markdown) produzido no ecossistema do **Segundo Cérebro Concurseiro**. Todo o núcleo descrito aqui é 100% agnóstico de carreira, banca, rotina e usuário.

---

## 1. Arquitetura de Informação e Carga Cognitiva

1. **Regra da Casa Canônica Única:** cada indicador, filtro ou bloco de referência tem exatamente uma casa principal. É proibido repetir a mesma faixa de KPIs em abas distintas; abas analíticas devem exibir painéis complementares (ex.: `.eta-panel` de projeções), nunca clones do cabeçalho.
2. **Cabeçalho em 3 Zonas Calmas:** todo painel HTML deve limitar o cabeçalho superior a 3 zonas em uma única faixa:
   - **Zona Esquerda:** identidade do OS + status de conexão + seletor compacto de modo;
   - **Zona Direita (Marco):** marco/meta calmo sob demanda (popover estático);
   - **Ação Utilitária:** 1 ação contextual (`Recarregar` online ou `Exportar` offline).
3. **Faixa de KPIs Puros:** no máximo 4 cards na faixa superior, cada qual com 1 métrica-âncora e 1 sublinha objetiva.
4. **Teto de Camadas por Card (4 a 5 camadas):** todo card operacional (Kanban, cronograma, radar) limita-se a:
   1. Chip da disciplina + exceções reais + micro-selo de revisão;
   2. Título em até 2 linhas (`-webkit-line-clamp: 2`);
   3. Contexto temporal + vínculo real de execução;
   4. Rodapé com método/status e 1 CTA discreto.
   - *Proibido:* embutir `<select>` múltiplos, blocos longos de notas ou múltiplos ícones de ação soltos diretamente no card.
5. **Divulgação Progressiva:** detalhes de rotina, checklists de revisão, notas extensas, edição completa e histórico vinculado residem sob demanda em Gaveta Lateral (`Side Drawer`) ou painéis colapsáveis (`<details>` / toggles).
6. **Alertas Apenas para Exceções (Fim da Fadiga de Badges):** não exibir selos verdes `OK` nem badges genéricos de prioridade em massa no quadro operacional. Destacar visualmente apenas desvios acionáveis (`PROXIMO`, `RADAR`, `Material esgotado`, `Fora do modo`, `IC < 70%`, `amostra pequena`).
7. **Proibição de Elementos Ansiogênicos:** é estritamente proibido incluir cronômetros regressivos pulsantes, relógios periódicos de 1 segundo ou animações contínuas que disputem atenção durante o estudo. Contagens de meta devem ser estáticas em dias (`Faltam Xd`).

---

## 2. Tokens Visuais, Tipografia e Acessibilidade (WCAG 2.1 AA+)

1. **Fonte Única de Tokens:** todo artefato HTML deve herdar tokens de `bin/tema_visual.py` (exportado em `starter-kit/bin/tema_visual.py`).
2. **Contraste Mínimo Obrigatório:** toda combinação texto/fundo deve atingir **>= 4,5:1** (WCAG 2.1 AA) em texto normal, inclusive em estados atenuados (`is-done`, `is-out-mode`, `dimmed` devem usar tokens de cor dedicados, nunca `opacity` que derrube o texto abaixo de `4,5:1`).
3. **Tokens Base Oficiais:**
   - **Superfícies:** `--bg: #F3F5F4`, `--bg-soft: #F7F9F8`, `--surface: #FFFFFF`, `--surface-subtle: #EFF3F1`, `--surface-done: #F7FAF8`, `--border-done: #C7D7CE`, `--surface-out-mode: #F4F6F5`, `--border-out-mode: #B8C2BD`, `--border: #D5DBD8`, `--border-strong: #BFC8C4`.
   - **Textos:** `--text: #1F2A2E` (`14,7:1`), `--text-sec: #4F5C64` (`6,89:1`), `--text-muted: #5E6B73` (`5,49:1` em `#FFF`, `4,90:1` em `#EFF3F1`, `5,25:1` em `#F7FAF8`, `5,06:1` em `#F4F6F5`).
   - **Acentos semânticos:**
     - Floresta (primário/sucesso): `--forest: #2F7D4F` / `--forest-hover: #24633E` / `--forest-soft: #EBF5EE`
     - Aço/Petróleo (informativo/radar): `--steel: #3A6EA5` / `--petrol: #1F5F8B` / `--steel-soft: #EBF2FA`
     - Mostarda (atenção/aviso): `--mustard: #D4A72C` / `--mustard-ink: #7A5D0F` / `--mustard-soft: #FDF6DE`
     - Perigo (erro/reforço): `--danger: #B42318` / `--danger-soft: #FDECEC` / `--danger-border: #F5C2C0`
4. **Paleta Agnóstica de Chips por Família Cognitiva (todos >= 5,0:1):**

| Slot / Família | Uso Padrão (`familia_cognitiva`) | Texto (`fg`) | Fundo (`bg`) | Borda (`border`) | Contraste |
|---|---|---|---|---|---:|
| `normativa` | Disciplinas normativas (leis, normas, regulamentos) | `#1F5F8B` | `#D6E6F5` | `#B7D3EC` | `5,38:1` |
| `normativa-alt` | Segunda disciplina normativa no mesmo ciclo | `#24633E` | `#D8EFDF` | `#B5DFC4` | `5,92:1` |
| `humanas` | Ciências humanas, atualidades, políticas públicas | `#3D4A52` | `#E6EAED` | `#CBD3D9` | `7,55:1` |
| `quantitativa` | Disciplinas quantitativas, cálculo, contábil, estatística | `#7A5D0F` | `#F7EDC8` | `#E8D58C` | `5,27:1` |
| `linguagens` | Linguagens, interpretação, redação, línguas | `#2B6B61` | `#DCEBE8` | `#B9D8D2` | `5,06:1` |
| `tecnica` | Disciplinas técnicas, TI, engenharia, protocolos | `#55621F` | `#E4EAD2` | `#CCD6AD` | `5,39:1` |
| `auxiliar` | Disciplinas auxiliares ou históricas fora do ciclo | `#344A63` | `#E7ECF2` | `#C5D2E0` | `7,67:1` |

*Nota:* novos pares de cores devem passar obrigatoriamente por `criar_chip_validado()` / `calcular_contraste_wcag()` em `bin/tema_visual.py` exigindo contraste `>= 4,5:1`.

5. **Faixas Oficiais de Desempenho (Trava de Domínio 70%):**
   - `< 70%` (Reforçar): `.acc-red` (`#B42318` sobre `#FDECEC` · `5,76:1`)
   - `70% a 80%` (Atenção): `.acc-yellow` (`#7A5D0F` sobre `#FDF6DE` · `5,71:1`)
   - `81% a 100%` (Domínio): `.acc-green` (`#24633E` sobre `#EBF5EE` · `6,43:1`)
6. **Tipografia e Alinhamento Numérico:**
   - `Outfit` para títulos, chips, botões, abas e KPIs;
   - `DM Sans` para corpo e tabelas (com fallback de sistema para uso offline);
   - É obrigatório aplicar `font-variant-numeric: tabular-nums` em KPIs, tabelas, percentuais, horários, durações, paginação e intervalos de Wilson.
7. **Higiene Tipográfica Obrigatória (HTML e Markdown):**
   - **Zero** travessão longo (`U+2014`): usar hífen simples (`-`), ponto médio (`·`), dois-pontos (`:`) ou parênteses.
   - **Zero** caracteres ASCII box-drawing (`U+2500..U+257F`): estruturar seções com headings Markdown, tabelas GFM nativas e regras horizontais `---`.

---

## 3. Catálogo de Padrões de Interação e Acessibilidade

| Padrão | Quando Usar | Requisitos Obrigatórios |
|---|---|---|
| **Gaveta Lateral (`Side Drawer`)** | Lançamento contextual de sessão, inspeção e edição de itens de lista/Kanban sem perder o contexto da tela (`min(520px, 100vw)` desktop / `100vw` em `< 768px`). | `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, cabeçalho e rodapé fixos, focus trap (`Tab`/`Shift+Tab`), retorno de foco ao gatilho, `dirty-form guard` (`Esc`/scrim/fechar), abas internas com `role="tablist"` + `role="tab"` + `aria-selected` + `aria-controls` + `role="tabpanel"`. |
| **Popover sob Demanda** | Metas, calendários auxiliares, filtros secundários ou detalhes de modo com até 2-3 campos curtos. | Botão gatilho com `aria-expanded` e `aria-controls`; fechamento por `Esc` e clique externo; sem deslocamento de layout. |
| **Modal Centralizado** | Exclusivamente para confirmações destrutivas/curtas (`role="alertdialog"`), criação avulsa sem item de origem ou exportação offline. | `aria-modal="true"`, `aria-labelledby`, focus trap e fechamento por `Esc`. Proibido usar modal para fluxos longos de edição recorrente. |

**Regras adicionais de interação e segurança:**
- **Sem Interativos Aninhados (WCAG 4.1.2):** é proibido aninhar `<button>` ou `<a>` dentro de contêineres com `role="button"`. Em cards clicáveis, usar `<button type="button" class="task-title-btn">` no título.
- **Segurança de Eventos:** é proibido interpolar strings arbitrárias de dados dentro de atributos `onclick="..."`. Utilizar atributos `data-*` + delegação de eventos (`addEventListener`).
- **Foco e Responsividade:** todo elemento focável deve preservar `:focus-visible` de alto contraste (`2px solid var(--forest)`). Todo grid responsivo deve usar `minmax(min(Xpx, 100%), 1fr)` para garantir zero overflow horizontal de `320px` a `1440px+`.

---

## 4. Contrato de Telemetria Visual Honesta (`RN-41`)

1. **Média Ponderada + Wilson 95%:** todo percentual agregado de acertos (KPI global, cards de disciplina, tabelas consolidadas e briefings Markdown) deve exibir **média ponderada** (`acertos / N`), tamanho da amostra (`N`) e **Intervalo de Confiança de Wilson 95%** (`[inf% a sup%]`), reutilizando `intervalo_wilson` / `avaliar_telemetria` de `bin/brain.py`. Média simples só pode aparecer como nota técnica secundária.
2. **Selo `amostra pequena` (`N < 10`):** obrigatório em qualquer disciplina, categoria ou bateria individual com `N < 10` (inclusive `N = 0`, acompanhado do contexto real da fase).
3. **Separação de Velocidade e Horas Totais:** velocidade de leitura (`unid/h`) usa contagem inclusiva `fim - inicio + 1` e exclui sessões sem paginação (`total_unidades <= 0`) apenas do denominador de velocidade, preservando 100% dos minutos nas horas acumuladas e ETAs.
4. **Transparência de Bases Incompletas:** registros de questões sem `N` (`baterias_sem_n > 0`) e horas de disciplinas auxiliares fora do ciclo devem ser explicitados visualmente, nunca escondidos nem preenchidos com pesos fictícios.
5. **Distinção de Progresso de Unidades:** `unidades_concluidas` deve bater exatamente com o radar de revisões, separando `+N em andamento` e explicitando quando o mapeamento difere do total previsto.

---

## 5. Isolamento Privado vs. Público e Compatibilidade Offline

1. **Separação de Camadas:**
   - O núcleo do Design System (tokens, componentes CSS, helpers JS, telemetria `RN-41`, acessibilidade) é **100% agnóstico** e mantido neste repositório público (`starter-kit/bin/tema_visual.py`, `starter-kit/templates/DESIGN-SYSTEM-VISUAL.md.tmpl`, `docs/05-design-system-visual.md`).
   - Âncoras pessoais (nomes próprios, compromissos fixos de agenda, histórico real, planilhas CSV) vivem estritamente na instância privada de cada estudante, via configuração/estado injetado, nunca hardcoded no CSS ou template público.
2. **Zero Dependências Pesadas e Fallback Offline:**
   - Artefatos HTML devem ser autossuficientes (HTML + CSS + JS vanilla + JSON embutido), funcionando 100% via `file://` mesmo sem Google Fonts ou servidor local.
   - Chaves de `localStorage` devem usar namespace parametrizável (`<os_slug>_v2_*`), timestamps em hora local (`formatLocalIsoNow()`), recálculo offline com janela de semana dinâmica (`getIsoWeekBounds()`) e deduplicação por ID (`mergeOfflineLogs()`).
