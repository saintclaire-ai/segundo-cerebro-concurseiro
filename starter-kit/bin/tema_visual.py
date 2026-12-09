#!/usr/bin/env python3
"""tema_visual.py: nucleo agnostico do Design System Canonico (WCAG 2.1 AA+, stdlib pura).

Implementa tokens visuais, validador deterministico de contraste WCAG 2.1 AA+,
paleta de chips por familia cognitiva (>= 5,0:1), componentes CSS acessiveis
(Gaveta Lateral, Popover, Modais, cards sem opacity degradante e grids fluidos)
e helpers JavaScript agnosticos para operacao 100% offline.

Sem dependencias externas e sem dados pessoais, carreiras ou rotinas hardcoded.
"""
from __future__ import annotations

import re

GOOGLE_FONTS_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '<link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&family=Outfit:wght@500;600;700;800&display=swap" rel="stylesheet">'
)

# Textura geometrica ultrasutil sobre fundo #F3F5F4 (nitidez maxima para leitura longa)
HEX_BG_SVG = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='41.57' height='72' viewBox='0 0 41.57 72'%3E"
    "%3Cpath d='M20.785 0 V12 L0 24 V48 L20.785 60 V72 M20.785 12 L41.57 24 V48 L20.785 60' "
    "fill='none' stroke='%231F2A2E' stroke-opacity='0.018' stroke-width='1'/%3E%3C/svg%3E"
)

_RE_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _luminancia_relativa(hex_cor: str) -> float:
    if not _RE_HEX.match(hex_cor):
        raise ValueError(f"Cor hexadecimal invalida (esperado #RRGGBB): {hex_cor!r}")
    h = hex_cor[1:]
    canais = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def calcular_contraste_wcag(fg: str, bg: str) -> float:
    """Calcula a razao de contraste WCAG 2.1 (1.0 a 21.0) entre fg e bg (#RRGGBB)."""
    l1, l2 = sorted((_luminancia_relativa(fg), _luminancia_relativa(bg)), reverse=True)
    return round((l1 + 0.05) / (l2 + 0.05), 2)


def criar_chip_validado(
    sigla: str,
    fg: str,
    bg: str,
    border: str,
    accent: str,
    contraste_min: float = 4.5,
) -> dict[str, str]:
    """Cria um chip de disciplina validando contraste WCAG >= contraste_min."""
    ratio = calcular_contraste_wcag(fg, bg)
    if ratio < contraste_min:
        raise ValueError(
            f"Chip '{sigla}' reprovado no contraste WCAG: {ratio}:1 "
            f"(minimo obrigatorio: {contraste_min}:1 para {fg} sobre {bg})"
        )
    return {
        "sigla": sigla.strip().upper(),
        "fg": fg,
        "bg": bg,
        "border": border,
        "accent": accent,
    }


# Paleta agnostica oficial por familia cognitiva (todos >= 5,0:1 WCAG AA+)
PALETA_CHIPS_FAMILIA: dict[str, dict[str, str]] = {
    "normativa": {
        "bg": "#D6E6F5",
        "fg": "#1F5F8B",
        "border": "#B7D3EC",
        "accent": "#1F5F8B",
    },
    "normativa-alt": {
        "bg": "#D8EFDF",
        "fg": "#24633E",
        "border": "#B5DFC4",
        "accent": "#24633E",
    },
    "humanas": {
        "bg": "#E6EAED",
        "fg": "#3D4A52",
        "border": "#CBD3D9",
        "accent": "#3D4A52",
    },
    "quantitativa": {
        "bg": "#F7EDC8",
        "fg": "#7A5D0F",
        "border": "#E8D58C",
        "accent": "#C4951E",
    },
    "linguagens": {
        "bg": "#DCEBE8",
        "fg": "#2B6B61",
        "border": "#B9D8D2",
        "accent": "#2B6B61",
    },
    "tecnica": {
        "bg": "#E4EAD2",
        "fg": "#55621F",
        "border": "#CCD6AD",
        "accent": "#55621F",
    },
    "auxiliar": {
        "bg": "#E7ECF2",
        "fg": "#344A63",
        "border": "#C5D2E0",
        "accent": "#3A6EA5",
    },
}


def chip_por_familia(familia_cognitiva: str, sigla: str = "DISC") -> dict[str, str]:
    """Retorna um chip WCAG AA+ compativel com a familia cognitiva informada."""
    base = PALETA_CHIPS_FAMILIA.get((familia_cognitiva or "").strip().lower(), PALETA_CHIPS_FAMILIA["humanas"])
    return {"sigla": sigla.strip().upper() or "DISC", **base}


BASE_TOKENS_CSS = """
  :root {
    --bg: #F3F5F4;
    --bg-soft: #F7F9F8;
    --surface: #FFFFFF;
    --surface-glass: rgba(255, 255, 255, 0.96);
    --surface-subtle: #EFF3F1;
    --surface-done: #F7FAF8;
    --border-done: #C7D7CE;
    --surface-out-mode: #F4F6F5;
    --border-out-mode: #B8C2BD;
    --border: #D5DBD8;
    --border-strong: #BFC8C4;
    --border-card: rgba(31, 42, 46, 0.11);
    --shadow-sm: 0 1px 4px rgba(31, 42, 46, 0.05);
    --shadow-card: 0 6px 20px rgba(31, 42, 46, 0.06);
    --shadow-lg: 0 18px 44px rgba(31, 42, 46, 0.16);
    --text: #1F2A2E;
    --text-sec: #4F5C64;
    --text-muted: #5E6B73;
    --forest: #2F7D4F;
    --forest-hover: #24633E;
    --forest-soft: #EBF5EE;
    --steel: #3A6EA5;
    --steel-soft: #EBF2FA;
    --petrol: #1F5F8B;
    --petrol-soft: #D6E6F5;
    --mustard: #D4A72C;
    --mustard-ink: #7A5D0F;
    --mustard-soft: #FDF6DE;
    --danger: #B42318;
    --danger-soft: #FDECEC;
    --danger-border: #F5C2C0;
    --radius-card: 16px;
    --radius-md: 12px;
    --radius-sm: 8px;
    --font-display: "Outfit", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --font-body: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
"""


COMPONENTES_CSS = (
    BASE_TOKENS_CSS
    + f"""
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: var(--font-body);
    background-color: var(--bg);
    background-image: url("{HEX_BG_SVG}");
    background-size: 41.57px 72px;
    color: var(--text);
    line-height: 1.5;
    min-height: 100vh;
    -webkit-font-smoothing: antialiased;
  }}

  h1, h2, h3, h4, .font-display, button, .mat-chip, .badge, .tab-btn, .kpi-val, .status-pill, .acc-pill, .meta-pill {{
    font-family: var(--font-display);
  }}

  .num-tab, .kpi-val, .data-table td, .data-table th, .task-meta, .eta-val, .meta-pill, .logged-chip, .wilson-tag {{
    font-variant-numeric: tabular-nums;
  }}

  :focus-visible {{
    outline: 2px solid var(--forest);
    outline-offset: 2px;
  }}

  /* 3 Zonas Calmas + 4 KPIs Puros */
  .top-bar {{
    background: var(--surface-glass);
    border: 1px solid var(--border-card);
    border-radius: var(--radius-card);
    box-shadow: var(--shadow-card);
    padding: 14px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
  }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
  }}
  @media (max-width: 960px) {{ .kpi-strip {{ grid-template-columns: repeat(2, 1fr); }} }}
  @media (max-width: 540px) {{ .kpi-strip {{ grid-template-columns: 1fr; }} }}

  .days-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(min(305px, 100%), 1fr));
    gap: 12px;
    align-items: start;
  }}

  /* Card operacional (4-5 camadas, sem opacity degradante e sem interativos aninhados) */
  .task-card {{
    background: var(--surface);
    border: 1px solid rgba(31, 42, 46, 0.10);
    border-left: 3.5px solid var(--card-accent, var(--forest));
    border-radius: 12px;
    padding: 11px 12px;
    box-shadow: var(--shadow-sm);
    display: flex;
    flex-direction: column;
    gap: 7px;
  }}
  .task-card.is-done {{
    background: var(--surface-done);
    border-color: var(--border-done);
  }}
  .task-card.is-done .task-title-btn {{
    color: var(--text-sec);
  }}
  .task-card.is-out-mode {{
    background: var(--surface-out-mode);
    border-color: var(--border-out-mode);
    border-style: dashed;
  }}
  .task-title-btn {{
    width: 100%;
    text-align: left;
    padding: 0;
    border: none;
    background: none;
    cursor: pointer;
    font-family: var(--font-body);
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--text);
    line-height: 1.35;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }}
  .task-title-btn:hover {{ color: var(--forest-hover); }}

  /* Gaveta Lateral (Side Drawer) */
  .side-drawer {{
    position: fixed;
    top: 0; right: 0; bottom: 0;
    width: min(520px, 100vw);
    background: var(--surface);
    border-left: 1px solid var(--border);
    box-shadow: var(--shadow-lg);
    transform: translateX(102%);
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1);
    z-index: 950;
    display: flex;
    flex-direction: column;
  }}
  .side-drawer.open {{ transform: translateX(0); }}
  @media (max-width: 768px) {{ .side-drawer {{ width: 100vw; border-left: none; }} }}

  /* Faixas Oficiais de Desempenho (Trava 70%) + Amostra Pequena */
  .acc-pill {{
    display: inline-flex;
    align-items: center;
    padding: 2px 9px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 0.77rem;
    white-space: nowrap;
  }}
  .acc-red {{ background: var(--danger-soft); color: var(--danger); border: 1px solid var(--danger-border); }}
  .acc-yellow {{ background: var(--mustard-soft); color: var(--mustard-ink); border: 1px solid #E8D58C; }}
  .acc-green {{ background: var(--forest-soft); color: var(--forest-hover); border: 1px solid #B5DFC4; }}
  .sample-badge {{
    display: inline-flex;
    align-items: center;
    padding: 1px 7px;
    border-radius: 999px;
    font-size: 0.67rem;
    font-weight: 700;
    background: var(--surface-subtle);
    color: var(--text-sec);
    border: 1px solid #CBD3D9;
    white-space: nowrap;
  }}
"""
)


# Helpers JS 100% agnosticos (sem dependencia, sem cronometro periodico, namespace parametrizavel)
JS_HELPERS_AGNOSTICOS = r"""
(function(globalScope) {
  'use strict';

  function esc(str) {
    return String(str == null ? '' : str).replace(/[&<>"']/g, function(m) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m];
    });
  }

  function formatLocalIsoNow(d) {
    const dt = d instanceof Date ? d : new Date();
    const pad = function(n) { return String(n).padStart(2, '0'); };
    return dt.getFullYear() + '-' + pad(dt.getMonth() + 1) + '-' + pad(dt.getDate()) +
      'T' + pad(dt.getHours()) + ':' + pad(dt.getMinutes()) + ':' + pad(dt.getSeconds());
  }

  function getIsoWeekBounds(isoDateStr) {
    const parts = String(isoDateStr || '').split('-').map(Number);
    const d = (parts.length === 3 && !parts.some(isNaN))
      ? new Date(parts[0], parts[1] - 1, parts[2], 12, 0, 0)
      : new Date();
    const dow = d.getDay();
    const diffToMon = dow === 0 ? -6 : (1 - dow);
    const mon = new Date(d.getFullYear(), d.getMonth(), d.getDate() + diffToMon, 12, 0, 0);
    const sun = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + 6, 12, 0, 0);
    const fmt = function(dt) {
      return dt.getFullYear() + '-' + String(dt.getMonth() + 1).padStart(2, '0') + '-' + String(dt.getDate()).padStart(2, '0');
    };
    return { start: fmt(mon), end: fmt(sun) };
  }

  function wilson95(acertos, total) {
    if (!total || total <= 0 || acertos < 0 || acertos > total) return null;
    const z = 1.96;
    const p = acertos / total;
    const z2 = z * z;
    const denom = 1 + z2 / total;
    const centro = p + z2 / (2 * total);
    const raio = z * Math.sqrt((p * (1 - p)) / total + z2 / (4 * total * total));
    return {
      inf: Math.max(0, Math.round(((centro - raio) / denom) * 1000) / 10),
      sup: Math.min(100, Math.round(((centro + raio) / denom) * 1000) / 10)
    };
  }

  function evalTelBlock(acertos, total, semN) {
    if (!total || total <= 0) {
      return {
        acertos: 0,
        total: 0,
        pct: null,
        wilson_inf: null,
        wilson_sup: null,
        amostra_pequena: true,
        status_dominio: 'nao_visto',
        baterias_sem_n: semN || 0
      };
    }
    const pct = Math.round((acertos / total) * 1000) / 10;
    const w = wilson95(acertos, total);
    return {
      acertos: acertos,
      total: total,
      pct: pct,
      wilson_inf: w ? w.inf : null,
      wilson_sup: w ? w.sup : null,
      amostra_pequena: total < 10,
      status_dominio: (total >= 30 && pct >= 70) ? 'dominado' : 'fraco',
      baterias_sem_n: semN || 0
    };
  }

  function mergeOfflineLogs(baseLogs, offlineLogs) {
    const offList = Array.isArray(offlineLogs) ? offlineLogs : [];
    const baseList = Array.isArray(baseLogs) ? baseLogs : [];
    const offById = new Map();
    offList.forEach(function(r) {
      if (!r || r.id == null) return;
      const k = String(r.id);
      if (!offById.has(k)) offById.set(k, r);
    });
    const baseIds = new Set(baseList.filter(function(r) { return r && r.id != null; }).map(function(r) { return String(r.id); }));
    const seen = new Set();
    const out = [];
    offById.forEach(function(r, k) {
      if (!baseIds.has(k) && !seen.has(k)) {
        out.push(r);
        seen.add(k);
      }
    });
    baseList.forEach(function(r) {
      if (!r || r.id == null) return;
      const k = String(r.id);
      if (seen.has(k)) return;
      out.push(offById.has(k) ? offById.get(k) : r);
      seen.add(k);
    });
    return out;
  }

  function storageKey(osSlug, suffix) {
    const clean = String(osSlug || 'os').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'os';
    return clean + '_v2_' + String(suffix || 'state');
  }

  function trapFocusInContainer(container, e, activeEl) {
    if (!container || typeof container.querySelectorAll !== 'function') return;
    const focusables = Array.from(container.querySelectorAll(
      'button:not([disabled]), [href], input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    )).filter(function(el) { return el.offsetParent !== null; });
    if (!focusables.length) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    const cur = activeEl || (typeof document !== 'undefined' ? document.activeElement : null);
    if (typeof container.contains === 'function' && !container.contains(cur)) {
      e.preventDefault();
      (e.shiftKey ? last : first).focus();
      return;
    }
    if (e.shiftKey && cur === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && cur === last) {
      e.preventDefault();
      first.focus();
    }
  }

  globalScope.OSVisualCore = {
    esc: esc,
    formatLocalIsoNow: formatLocalIsoNow,
    getIsoWeekBounds: getIsoWeekBounds,
    wilson95: wilson95,
    evalTelBlock: evalTelBlock,
    mergeOfflineLogs: mergeOfflineLogs,
    storageKey: storageKey,
    trapFocusInContainer: trapFocusInContainer
  };
})(typeof window !== 'undefined' ? window : globalThis);
"""
