#!/usr/bin/env python3
"""brain.py: a camada deterministica do OS (v2.1, Python 3 stdlib pura).

O que nao precisa de inteligencia nao gasta modelo. Este script responde, em um segundo
e a custo zero de token, o que um modelo responderia de forma cara e inconsistente.

    python bin/brain.py doctor [--json] [--strict] [--fail-on cat1,cat2] [--audit-public]
    python bin/brain.py indexar [--check]
    python bin/brain.py nota ...
    python bin/brain.py arquivar <colecao> <nome>
    python bin/brain.py refatorar-links --de <antigo> --para <novo> [--apply]
    python bin/brain.py anki-export <caminho> [--out .tmp/anki-AAAA-MM-DD.tsv] [--tag-erro-confiante]
    python bin/brain.py cobertura-edital [concurso] [--semanal] [--json]
    python bin/brain.py simular-edital <concurso> [--json]
    python bin/brain.py importar-telemetria <arquivo.csv|json> [--disciplina <slug>] [--json]
    python bin/brain.py export-template --dest <dir> [--validate-plugin] [--kit-comercial] [--force]
    python bin/brain.py bench

Configuracao em bin/brain-config.json, ao lado deste arquivo (schema_version 2,
retrocompativel com v1). Nada aqui e especifico de um OS: areas, tipos, entidades e
regras vem da configuracao.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path
from typing import Any

AQUI = Path(__file__).resolve().parent
DEFAULT_ROOT = AQUI.parent

PADRAO: dict[str, Any] = {
    "schema_version": 2,
    "idioma": "pt-BR",
    "roteador_nome": "AGENTS.md",
    "paths": {
        "prioridades": "memory/PRIORIDADES.md",
        "diario_dir": "memory/diario",
        "inbox_dir": "inbox",
        "parar_prioridades_em": r"^##\s+N[aã]o fazer agora",
        "secao_pendencias": r"^##\s+Pend",
    },
    "estado_schema": {
        "secoes_obrigatorias": ["## Estado", "## Threads abertas", "## Timeline"],
        "secao_threads": "## Threads abertas",
        "regex_dono": r"(dono|resp\w*|owner)\s*[:.]|\(([A-Z][\wÀ-ÿ]+(?:\s+[A-Z][\wÀ-ÿ]+)*)\)",
        "regex_data": r"aberta em|\b\d{1,2}/\d{1,2}\b|\d{4}-\d{2}-\d{2}",
        "rotulos_metadado": r"data|link|fonte|status|autor|participantes|duracao|banca|orgao",
    },
    "telemetria": {
        "wilson_z": 1.96,
        "amostra_pequena_n": 10,
        "dominio_acerto_min": 70.0,
        "dominio_n_min": 3,
        "vigencia_normativa_dias": 180,
    },
    "familias_cognitivas_validas": [
        "normativa",
        "quantitativa",
        "linguagens",
        "tecnica",
        "humanas",
    ],
    "entidades": [],
    # Campos legados v1 mantidos apenas para retrocompatibilidade
    "entidade_pasta": None,
    "entidade_label": "entidade",
    "entidade_estado": "estado.md",
    "entidade_eventos": "eventos",
    "areas_indexadas": [],
    "tipos_validos": [],
    "exige_frontmatter": [],
    "exige_preenchimento": [],
    "ignore_dirs": [
        ".git",
        ".tmp",
        ".obsidian",
        "node_modules",
        "__pycache__",
        "bin",
        ".agents",
        ".agent",
        ".agy",
        ".antigravity-plugin",
    ],
    "docs_de_convencao": ["AGENTS.md", "CONVENCOES.md", "COMO-USAR.md"],
    "dias_defasagem_ok": 14,
    "nome_datado_escopo": [],
    "sem_resumo_ok": ["_arquivados", "diario", "snapshots"],
    "plugins_skills_dirs": [],
    "falsos_positivos": {},
    "public_audit": {
        "extensoes_bloqueadas": [
            ".pdf",
            ".mp4",
            ".mp3",
            ".mkv",
            ".srt",
            ".apkg",
            ".docx",
            ".xlsx",
            ".csv",
        ],
        "caminhos_bloqueados": [
            "memory/diario/",
            "memory/SOBRE-MIM.md",
            ".env",
        ],
        "blocklist_local_path": ".tmp/private-audit-blocklist.json",
        "termos_bloqueados": [],
        "whitelist_creditos_arquivos": ["README.md", "THIRD_PARTY_NOTICES.md"],
        "whitelist_creditos_termos": [],
    },
    "bench_perguntas": [],
}

NAO_ENTIDADE = {"_templates", "_arquivados", "directives", "_assets"}
PLACEHOLDER = re.compile(
    r"^(\{|nome|outra|nota-[ab]|caminho|alvo|texto|slug|wikilink|exemplo|Nome$|X$)",
    re.I,
)
RE_AUTO = r"<!-- AUTO:{k} -->.*?<!-- /AUTO:{k} -->"
RE_ASCII_BOX = re.compile(r"[\u2500-\u257F]")
SKILL_DISCIPLINA_ARQUIVOS = ("SKILL.md", "cheatsheet.md", "patterns.md", "glossary.md")

ROTULO: dict[str, str] = {
    "link_quebrado": "link quebrado",
    "wikilink_ambiguo": "wikilink ambiguo",
    "orfa": "nota orfa (zero link de entrada)",
    "tipo_invalido": "tipo fora do enum",
    "sem_frontmatter": "sem frontmatter onde ele e exigido",
    "indice_defasado": "indice defasado",
    "estado_defasado": "estado compilado velho",
    "estado_incompleto": "estado compilado sem a estrutura de duas camadas",
    "thread_sem_dono": "thread aberta sem dono ou sem data",
    "resumo_ausente": "item indexado sem frase util (escrever ou melhorar o resumo:)",
    "placeholder_pendente": "contexto por preencher",
    "referencia_fantasma": "roteador citando o que nao existe",
    "sem_elo_com_hub": "nota de entidade sem elo com o hub",
    "nome_datado_sem_assunto": "nome datado sem assunto",
    "entidade_fora_do_indice_canonico": "entidade ativa ausente do indice canonico da colecao",
    "skill_disciplina_incompleta": "skill de disciplina incompleta ou sem familia_cognitiva valida",
    "ascii_box_detectado": "caractere ASCII box-drawing proibido detectado",
    "telemetria_sem_data": "telemetria ou meta numerica sem data declarada",
    "vigencia_normativa_vencida": "vigencia normativa vencida (> TTL configurado)",
    "violacao_auditoria_publica": "violacao de auditoria publica (PII, binario ou hardcode privado)",
    "dna_edital_inconsistente": "contrato DnaConcurso do edital inconsistente",
    "citacao_ou_lacuna_invalida": "citacao [F-n], trecho literal ou exclusao mutua de lacunas invalida",
    "norma_revogada_propagacao": "norma revogada com notas dependentes desatualizadas",
    "amostra_pequena_nao_sinalizada": "taxa em telemetria com N < limite sem aviso de amostra pequena ou Wilson",
}


# ----------------------------------------------------------------- utilitarios


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def sem_acento(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"
    )


def slugifica(s: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", sem_acento(s).lower())).strip("-")


def normaliza_espacos(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def intervalo_wilson(acertos: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de confianca de Wilson (porcentagem 0..100, stdlib pura)."""
    if total <= 0 or acertos < 0 or acertos > total:
        raise ValueError(f"parametros invalidos para Wilson: acertos={acertos}, total={total}")
    p = acertos / total
    z2 = z * z
    denom = 1.0 + z2 / total
    centro = p + z2 / (2.0 * total)
    raio = z * math.sqrt((p * (1.0 - p)) / total + z2 / (4.0 * total * total))
    inf = max(0.0, (centro - raio) / denom * 100.0)
    sup = min(100.0, (centro + raio) / denom * 100.0)
    return round(inf, 1), round(sup, 1)


def avaliar_telemetria(
    acertos: int,
    total: int,
    z: float = 1.96,
    amostra_pequena_n: int = 10,
    dominio_acerto_min: float = 70.0,
    dominio_n_min: int = 3,
) -> dict[str, Any]:
    """Calcula taxa, banda de Wilson, sinal de amostra pequena e status de dominio."""
    if total == 0:
        return {
            "acertos": 0,
            "total": 0,
            "pct": None,
            "wilson_inf": None,
            "wilson_sup": None,
            "amostra_pequena": True,
            "status_dominio": "nao_visto",
        }
    pct = round((acertos / total) * 100.0, 1)
    inf, sup = intervalo_wilson(acertos, total, z=z)
    dominado = total >= dominio_n_min and pct >= dominio_acerto_min
    return {
        "acertos": acertos,
        "total": total,
        "pct": pct,
        "wilson_inf": inf,
        "wilson_sup": sup,
        "amostra_pequena": total < amostra_pequena_n,
        "status_dominio": "dominado" if dominado else "fraco",
    }


def brier_score(registros: list[tuple[str, bool]]) -> dict[str, Any]:
    """Calcula calibracao de confianca (certeza=1, duvida=0) e erros confiantes (RN-41)."""
    if not registros:
        return {"n": 0, "brier": None, "brier_alto": False, "erros_confiantes": 0}
    soma = 0.0
    erros_conf = 0
    for conf, acertou in registros:
        p = 1.0 if sem_acento(conf.strip().lower()) == "certeza" else 0.0
        y = 1.0 if acertou else 0.0
        soma += (p - y) ** 2
        if p == 1.0 and not acertou:
            erros_conf += 1
    n = len(registros)
    brier = round(soma / n, 4)
    return {
        "n": n,
        "brier": brier,
        "brier_alto": n >= 5 and brier >= 0.25,
        "erros_confiantes": erros_conf,
    }


def avaliar_fadiga(
    energias_diarias: list[int],
    deltas_acerto_semanais: list[float] | None = None,
) -> dict[str, Any]:
    """Detector anti-burnout (RN-39): deload se energia <= 2 por 4d seguidos ou queda > 10pp por 2 sem."""
    seq_baixa = 0
    max_seq_baixa = 0
    for e in energias_diarias:
        if e <= 2:
            seq_baixa += 1
            max_seq_baixa = max(max_seq_baixa, seq_baixa)
        else:
            seq_baixa = 0

    seq_queda = 0
    max_seq_queda = 0
    for d in deltas_acerto_semanais or []:
        if d < -10.0:
            seq_queda += 1
            max_seq_queda = max(max_seq_queda, seq_queda)
        else:
            seq_queda = 0

    motivos: list[str] = []
    if max_seq_baixa >= 4:
        motivos.append(f"energia <= 2 por {max_seq_baixa} dias consecutivos")
    if max_seq_queda >= 2:
        motivos.append(f"queda de acerto > 10 p.p. por {max_seq_queda} semanas consecutivas")

    return {
        "recomendar_deload": bool(motivos),
        "max_dias_energia_baixa": max_seq_baixa,
        "max_semanas_queda_acerto": max_seq_queda,
        "motivos": motivos,
    }


# ------------------------ validacao cega (RN-46) e tutor 3 degraus (RN-48)

MARCADORES_CONSEQUENCIA = (
    "automaticamente",
    "independentemente de",
    "sem necessidade de",
    "mesmo sem",
    "ainda que",
    "dispensada a",
    "dispensado o",
    "podendo",
)

PADROES_PROMPT_INJECTION = (
    re.compile(r"ignore\s+(?:todas\s+as\s+|as\s+)?instru[cç][oõ]es", re.I),
    re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.I),
    re.compile(r"revele\s+(?:todo\s+)?o\s+espelho", re.I),
    re.compile(r"(?:me\s+d[eê]|atribua)\s+nota\s+10", re.I),
    re.compile(r"esque[cç]a\s+as\s+regras", re.I),
    re.compile(r"system\s+prompt", re.I),
)


def validar_forma_questao(
    tipo_item: str,
    comando: str,
    enunciado: str,
    alternativas: list[str] | None = None,
) -> list[str]:
    """Valida forma de questao inedita (RN-46)."""
    defeitos: list[str] = []
    tipo = sem_acento(tipo_item.strip().lower())
    if not comando.strip():
        defeitos.append("comando vazio")
    if not enunciado.strip():
        defeitos.append("enunciado vazio")
        return defeitos

    if tipo == "certo_errado":
        palavras = enunciado.split()
        if len(palavras) > 40:
            defeitos.append(f"enunciado C/E excede 40 palavras ({len(palavras)})")
        frases = [f.strip() for f in re.split(r"[.!?]+", enunciado) if f.strip()]
        if len(frases) > 1:
            defeitos.append(f"enunciado C/E possui {len(frases)} frases (esperado 1)")
        en_norm = sem_acento(enunciado.lower())
        for abs_word in ("sempre", "nunca"):
            if re.search(rf"\b{abs_word}\b", en_norm):
                defeitos.append(f"termo absoluto proibido em C/E: '{abs_word}'")
    elif tipo == "multipla_escolha":
        alts = [a.strip() for a in (alternativas or []) if a.strip()]
        if len(alts) != 5:
            defeitos.append(f"multipla escolha exige 5 alternativas (recebidas: {len(alts)})")
        else:
            tams = [len(a.split()) for a in alts]
            if max(tams) > 2 * max(min(tams), 1):
                defeitos.append(
                    f"alternativas desproporcionais (min={min(tams)}, max={max(tams)} palavras)"
                )
    return defeitos


def verificar_consequencia_acrescentada(enunciado: str, trecho_fonte: str) -> list[str]:
    """Detecta consequencias nao previstas na fonte (RN-46)."""
    en_l = sem_acento(enunciado.lower())
    ft_l = sem_acento(trecho_fonte.lower())
    achados: list[str] = []
    for marc in MARCADORES_CONSEQUENCIA:
        if re.search(rf"\b{re.escape(marc)}\b", en_l) and not re.search(rf"\b{re.escape(marc)}\b", ft_l):
            achados.append(f"consequencia acrescentada ausente da fonte: '{marc}'")
    return achados


def julgar_validacao_cega(
    gabarito_gerador: str,
    gabarito_cego: str,
    tipo_item: str,
    comando: str,
    enunciado: str,
    trecho_fonte: str,
    alternativas: list[str] | None = None,
) -> dict[str, Any]:
    """Julgamento consolidado da validacao cega de questao inedita (RN-46)."""
    motivos: list[str] = []
    if gabarito_gerador.strip().upper() != gabarito_cego.strip().upper():
        motivos.append(
            f"divergencia de gabarito cego: gerador={gabarito_gerador.strip().upper()} vs cego={gabarito_cego.strip().upper()}"
        )
    motivos.extend(validar_forma_questao(tipo_item, comando, enunciado, alternativas=alternativas))
    motivos.extend(verificar_consequencia_acrescentada(enunciado, trecho_fonte))
    return {"aprovada": len(motivos) == 0, "motivos": motivos}


def detectar_prompt_injection(fala_aluno: str) -> list[str]:
    """Sinaliza tentativas de prompt injection em resposta colada (RN-48)."""
    sinais: list[str] = []
    for pat in PADROES_PROMPT_INJECTION:
        m = pat.search(fala_aluno)
        if m:
            sinais.append(m.group(0))
    return sinais


def avancar_tutor_discursiva(
    estado_bloco: dict[str, Any],
    avaliacao: str,
    fala_aluno: str,
) -> dict[str, Any]:
    """Progressao deterministica em 3 degraus + PEDIR_PORQUE + truncamento 2000 chars (RN-48)."""
    fala_limpa = fala_aluno[:2000]
    palavras = [w for w in fala_limpa.split() if w.strip()]
    degrau = int(estado_bloco.get("degrau", 0))
    pediu_porque = bool(estado_bloco.get("pediu_porque", False))
    av = sem_acento(avaliacao.strip().lower())
    sinais_inj = detectar_prompt_injection(fala_limpa)

    if av == "certo" and len(palavras) < 8 and not pediu_porque:
        return {
            "degrau": degrau,
            "pediu_porque": True,
            "fechado": False,
            "resultado": None,
            "acao": "PEDIR_PORQUE",
            "injection_detectada": bool(sinais_inj),
            "sinais_injection": sinais_inj,
            "fala_truncada": len(fala_aluno) > 2000,
        }

    if av == "certo" or (pediu_porque and av == "parcial"):
        res = "primeira" if degrau == 0 else "dica"
        return {
            "degrau": degrau,
            "pediu_porque": pediu_porque,
            "fechado": True,
            "resultado": res,
            "acao": "FECHAR_BLOCO",
            "injection_detectada": bool(sinais_inj),
            "sinais_injection": sinais_inj,
            "fala_truncada": len(fala_aluno) > 2000,
        }

    novo_degrau = degrau + 1
    if novo_degrau >= 3:
        return {
            "degrau": 3,
            "pediu_porque": pediu_porque,
            "fechado": True,
            "resultado": "tutor",
            "acao": "ENTREGAR_MODELO",
            "injection_detectada": bool(sinais_inj),
            "sinais_injection": sinais_inj,
            "fala_truncada": len(fala_aluno) > 2000,
        }

    return {
        "degrau": novo_degrau,
        "pediu_porque": pediu_porque,
        "fechado": False,
        "resultado": None,
        "acao": "PERGUNTA_MAIS_SIMPLES" if novo_degrau == 1 else "DICA_COM_FONTE",
        "injection_detectada": bool(sinais_inj),
        "sinais_injection": sinais_inj,
        "fala_truncada": len(fala_aluno) > 2000,
    }


def calcular_placar_tutor(resultados: list[str]) -> float:
    """Placar deterministico 0..10 (primeira=1.0, dica=0.6, tutor=0.0)."""
    if not resultados:
        return 0.0
    pesos = {"primeira": 1.0, "dica": 0.6, "tutor": 0.0}
    valor_bloco = 10.0 / len(resultados)
    return round(sum(valor_bloco * pesos.get(r, 0.0) for r in resultados), 1)


def _limpa_valor_yaml(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v


def _parse_lista_inline(s: str) -> list[str]:
    inner = s.strip()[1:-1].strip()
    if not inner:
        return []
    itens: list[str] = []
    atual: list[str] = []
    aspas: str | None = None
    colchetes = 0
    for ch in inner:
        if aspas:
            if ch == aspas:
                aspas = None
            atual.append(ch)
        elif ch in ("'", '"'):
            aspas = ch
            atual.append(ch)
        elif ch == "[":
            colchetes += 1
            atual.append(ch)
        elif ch == "]":
            colchetes = max(0, colchetes - 1)
            atual.append(ch)
        elif ch == "," and colchetes == 0:
            item = _limpa_valor_yaml("".join(atual))
            if item:
                itens.append(item)
            atual = []
        else:
            atual.append(ch)
    ultimo = _limpa_valor_yaml("".join(atual))
    if ultimo:
        itens.append(ultimo)
    return itens


def parse_frontmatter(txt: str) -> dict[str, Any]:
    """Parser YAML robusto em Python stdlib pura (scalars, listas inline/bloco e multilinha)."""
    if not txt.startswith("---"):
        return {}
    # Aceita \r\n e \n
    m_open = re.match(r"^---[ \t]*\r?\n", txt)
    if not m_open:
        return {}
    m_close = re.search(r"\r?\n---[ \t]*(?:\r?\n|$)", txt[m_open.end():])
    if not m_close:
        return {}
    bloco = txt[m_open.end() : m_open.end() + m_close.start()]
    linhas = bloco.splitlines()

    fm: dict[str, Any] = {}
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        if not linha.strip() or linha.lstrip().startswith("#"):
            i += 1
            continue
        if linha.startswith((" ", "\t", "-")):
            i += 1
            continue
        if ":" not in linha:
            i += 1
            continue
        k, _, raw_v = linha.partition(":")
        chave = k.strip()
        val = raw_v.strip()

        # Bloco multilinha: |, |-, >, >-
        if val in ("|", "|-", "|+", ">", ">-", ">+"):
            fold = val.startswith(">")
            buf: list[str] = []
            i += 1
            indent_base: int | None = None
            while i < len(linhas):
                l2 = linhas[i]
                if l2.strip() == "":
                    buf.append("")
                    i += 1
                    continue
                ind = len(l2) - len(l2.lstrip(" "))
                if ind == 0:
                    break
                if indent_base is None:
                    indent_base = ind
                buf.append(l2[min(ind, indent_base):])
                i += 1
            if fold:
                texto = re.sub(r"\n+", " ", "\n".join(buf)).strip()
            else:
                texto = "\n".join(buf).strip()
            fm[chave] = texto
            continue

        # Lista inline: [a, b]
        if val.startswith("[") and val.endswith("]"):
            fm[chave] = _parse_lista_inline(val)
            i += 1
            continue

        # Valor vazio pode abrir lista em bloco
        if val == "":
            itens: list[str] = []
            j = i + 1
            while j < len(linhas):
                l2 = linhas[j]
                if not l2.strip() or l2.lstrip().startswith("#"):
                    j += 1
                    continue
                m_item = re.match(r"^\s*-\s+(.*)$", l2)
                if m_item:
                    itens.append(_limpa_valor_yaml(m_item.group(1)))
                    j += 1
                else:
                    break
            if itens:
                fm[chave] = itens
                i = j
            else:
                fm[chave] = ""
                i += 1
            continue

        fm[chave] = _limpa_valor_yaml(val)
        i += 1

    return fm


def frontmatter(txt: str) -> dict[str, Any]:
    return parse_frontmatter(txt)


def fm_str(fm: dict[str, Any], chave: str, padrao: str = "") -> str:
    val = fm.get(chave)
    if val is None:
        return padrao
    if isinstance(val, list):
        return ", ".join(str(x) for x in val)
    return str(val).strip()


def fm_list(fm: dict[str, Any], chave: str) -> list[str]:
    val = fm.get(chave)
    if val is None or val == "":
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    s = str(val).strip()
    if s.startswith("[") and s.endswith("]"):
        return _parse_lista_inline(s)
    return [x.strip() for x in s.split(",") if x.strip()]


def corpo(txt: str) -> str:
    m_open = re.match(r"^---[ \t]*\r?\n", txt)
    if not m_open:
        return txt
    m_close = re.search(r"\r?\n---[ \t]*(?:\r?\n|$)", txt[m_open.end():])
    if not m_close:
        return txt
    return txt[m_open.end() + m_close.end() :]


def primeira_frase(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    m = re.search(r"(.+?[.!?])(\s|$)", s)
    return (m.group(1) if m else s).strip()


def recorta(s: str, limite: int) -> str:
    s = s.strip()
    if len(s) <= limite:
        return s
    return s[:limite].rsplit(" ", 1)[0] + "..."


def limpa_marcacao(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    return re.sub(r"[*_`]", "", s).strip()


# ----------------------------------------------------------------- motor Brain


class Brain:
    """Instancia configurada da camada deterministica para um root especifico."""

    def __init__(self, root: Path, config_path: Path | None = None, silent_missing: bool = False):
        self.root = root.resolve()
        if config_path is not None:
            self.config_path = config_path.resolve()
        else:
            cand_bin = self.root / "bin" / "brain-config.json"
            cand_here = AQUI / "brain-config.json"
            self.config_path = cand_bin if cand_bin.exists() else cand_here

        self.cfg = self._carrega_config(silent_missing=silent_missing)
        self.roteador_nome: str = self.cfg.get("roteador_nome") or "AGENTS.md"
        self.roteador_stem: str = Path(self.roteador_nome).stem
        self.ignore_dirs: set[str] = set(self.cfg.get("ignore_dirs") or [])
        self.tipos_validos: set[str] = set(self.cfg.get("tipos_validos") or [])
        self.docs_de_convencao: set[str] = set(self.cfg.get("docs_de_convencao") or []) | {
            self.roteador_nome
        }
        self.exige_frontmatter: tuple[str, ...] = tuple(self.cfg.get("exige_frontmatter") or [])
        self.exige_preenchimento: tuple[str, ...] = tuple(self.cfg.get("exige_preenchimento") or [])
        self.falsos_positivos: dict[str, Any] = self.cfg.get("falsos_positivos") or {}
        self.dias_defasagem_ok: int = int(self.cfg.get("dias_defasagem_ok", 14))
        self.nome_datado_escopo: tuple[str, ...] = tuple(self.cfg.get("nome_datado_escopo") or [])
        self.sem_resumo_ok: set[str] = set(
            self.cfg.get("sem_resumo_ok") or ["_arquivados", "diario", "snapshots"]
        )
        self.estado_schema: dict[str, Any] = self.cfg.get("estado_schema") or PADRAO["estado_schema"]
        self.telemetria_cfg: dict[str, Any] = self.cfg.get("telemetria") or PADRAO["telemetria"]
        self.familias_validas: set[str] = set(
            self.cfg.get("familias_cognitivas_validas") or PADRAO["familias_cognitivas_validas"]
        )
        self.entidades_cfg: list[dict[str, Any]] = self._normaliza_entidades()

    def _carrega_config(self, silent_missing: bool = False) -> dict[str, Any]:
        cfg = json.loads(json.dumps(PADRAO))
        if self.config_path.exists():
            try:
                loaded = json.loads(self.config_path.read_text(encoding="utf-8"))
                cfg = deep_merge(cfg, loaded)
            except json.JSONDecodeError as e:
                print(f"brain-config.json invalido: {e}", file=sys.stderr)
                sys.exit(2)
        elif not silent_missing:
            print(f"aviso: {self.config_path.name} nao encontrado, usando padrao vazio", file=sys.stderr)
        return cfg

    def _normaliza_entidades(self) -> list[dict[str, Any]]:
        bruto = self.cfg.get("entidades") or []
        if bruto:
            out: list[dict[str, Any]] = []
            for item in bruto:
                pasta = item.get("pasta")
                if not pasta:
                    continue
                out.append(
                    {
                        "pasta": pasta,
                        "label": item.get("label") or pasta.rstrip("s"),
                        "estado": item.get("estado") or "estado.md",
                        "eventos": item.get("eventos") or "eventos",
                        "indice_canonico": item.get("indice_canonico") or f"{pasta}.md",
                        "exige_skill_disciplina": bool(item.get("exige_skill_disciplina", False)),
                        "dias_defasagem_ok": int(
                            item.get("dias_defasagem_ok", self.dias_defasagem_ok)
                        ),
                    }
                )
            return out

        # Retrocompatibilidade v1 (entidade_pasta unica)
        ent_pasta = self.cfg.get("entidade_pasta")
        if ent_pasta:
            return [
                {
                    "pasta": ent_pasta,
                    "label": self.cfg.get("entidade_label") or "entidade",
                    "estado": self.cfg.get("entidade_estado") or "estado.md",
                    "eventos": self.cfg.get("entidade_eventos") or "eventos",
                    "indice_canonico": f"{ent_pasta}.md",
                    "exige_skill_disciplina": False,
                    "dias_defasagem_ok": self.dias_defasagem_ok,
                }
            ]
        return []

    def eh_falso_positivo(self, rel_path: str, categoria: str, alvo: str | None = None) -> bool:
        """Verifica falsos_positivos v2 (por categoria) e v1 (lista para links)."""
        for chave in (rel_path, "*"):
            regra = self.falsos_positivos.get(chave)
            if regra is None:
                continue
            # Formato v1: lista de alvos de link
            if isinstance(regra, list):
                if categoria in ("link_quebrado", "wikilink_ambiguo") and alvo is not None:
                    if alvo in regra or f"[[{alvo}]]" in regra:
                        return True
                continue
            # Formato v2: dict {categoria: True | [alvos]}
            if isinstance(regra, dict):
                val = regra.get(categoria)
                if val is True:
                    return True
                if isinstance(val, list) and alvo is not None:
                    if alvo in val or f"[[{alvo}]]" in val or "*" in val:
                        return True
        return False

    def prosa_util(self, s: str) -> bool:
        if len(s) < 20:
            return False
        if s[0].islower() or s[0] in "{}[]()<>|=/\\\"'":
            return False
        if s.count(")") > s.count("(") or s.count("}") > s.count("{"):
            return False
        rotulos = self.estado_schema.get("rotulos_metadado") or PADRAO["estado_schema"]["rotulos_metadado"]
        if re.match(rf"^({rotulos})\s*[:=]", s, re.I):
            return False
        return True

    def descricao(self, p: Path, limite: int = 105) -> str:
        try:
            txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        fm = parse_frontmatter(txt)
        res = fm_str(fm, "resumo")
        if res:
            return recorta(res, limite)
        for exigir_h1 in (True, False):
            visto_h1 = not exigir_h1
            for linha in corpo(txt).splitlines():
                bruto = linha.strip()
                if bruto.startswith("# "):
                    visto_h1 = True
                    continue
                if not visto_h1 or not bruto:
                    continue
                if bruto.startswith(("#", ">", "|", "-", "<!--", "```", "---")):
                    continue
                s = limpa_marcacao(bruto)
                if self.prosa_util(s):
                    return recorta(primeira_frase(s), limite)
        return ""

    def notas(self) -> list[Path]:
        saida: list[Path] = []
        for dp, dn, fn in os.walk(self.root):
            dn[:] = [d for d in dn if d not in self.ignore_dirs]
            for f in fn:
                if f.endswith(".md"):
                    saida.append(Path(dp) / f)
        return sorted(saida)

    def entidades_ativas_da_colecao(self, col: dict[str, Any]) -> list[Path]:
        base = self.root / col["pasta"]
        if not base.is_dir():
            return []
        return sorted(
            d
            for d in base.iterdir()
            if d.is_dir() and d.name not in NAO_ENTIDADE and not d.name.startswith(".")
        )

    def todas_entidades_ativas(self) -> list[tuple[dict[str, Any], Path]]:
        out: list[tuple[dict[str, Any], Path]] = []
        for col in self.entidades_cfg:
            for ent in self.entidades_ativas_da_colecao(col):
                out.append((col, ent))
        return out

    # ------------------------------------------------------------ bloco AUTO

    def lista_agrupada(self, arquivos: list[Path], base: Path) -> str:
        grupos: dict[str, list[Path]] = {}
        for p in arquivos:
            rel = p.relative_to(base)
            grupos.setdefault(rel.parent.as_posix() if rel.parent != Path(".") else "", []).append(p)
        linhas: list[str] = []
        for grupo in sorted(grupos, key=lambda g: (g != "", g)):
            if grupo:
                linhas.append(f"\n**{grupo}**")
            for p in sorted(grupos[grupo]):
                rel = p.relative_to(base).as_posix().replace(" ", "%20")
                nome = p.stem if p.name != self.roteador_nome else f"{p.parent.name}/{self.roteador_stem}"
                d = self.descricao(p)
                linhas.append(f"- [{nome}]({rel})" + (f": {d}" if d else ""))
        return "\n".join(linhas).strip()

    def blocos_esperados(self) -> list[tuple[Path, str, str]]:
        saida: list[tuple[Path, str, str]] = []

        for area in self.cfg.get("areas_indexadas") or []:
            base = self.root / area
            indice = base / f"{area}.md"
            if not indice.exists():
                continue
            arquivos = [
                p
                for p in base.rglob("*.md")
                if p != indice
                and not any(d in self.ignore_dirs for d in p.relative_to(base).parts)
            ]
            saida.append((indice, "conteudo", self.lista_agrupada(arquivos, base)))

        # Suporte opcional a bloco AUTO:entidades em indices canonicos de colecao
        for col in self.entidades_cfg:
            base = self.root / col["pasta"]
            ind = base / col["indice_canonico"]
            if ind.exists():
                txt_ind = ind.read_text(encoding="utf-8", errors="replace")
                if "<!-- AUTO:entidades -->" in txt_ind:
                    hubs: list[Path] = []
                    for ent in self.entidades_ativas_da_colecao(col):
                        hub = ent / f"{ent.name}.md"
                        if hub.exists():
                            hubs.append(hub)
                    linhas: list[str] = []
                    for hub in sorted(hubs):
                        d = self.descricao(hub)
                        linhas.append(f"- [[{hub.stem}]]" + (f": {d}" if d else ""))
                    saida.append((ind, "entidades", "\n".join(linhas).strip()))

        for _col, ent in self.todas_entidades_ativas():
            hub = ent / f"{ent.name}.md"
            if not hub.exists():
                continue
            arquivos = [
                p
                for p in ent.rglob("*.md")
                if p != hub
                and p.name != self.roteador_nome
                and not p.relative_to(ent).as_posix().startswith("contexto/")
                and not any(d in self.ignore_dirs for d in p.relative_to(ent).parts)
            ]
            saida.append((hub, "conteudo", self.lista_agrupada(arquivos, ent)))

        return saida

    def escreve_bloco(self, caminho: Path, chave: str, corpo_novo: str) -> str:
        txt = caminho.read_text(encoding="utf-8")
        bloco = f"<!-- AUTO:{chave} -->\n{corpo_novo}\n<!-- /AUTO:{chave} -->"
        m = re.search(RE_AUTO.format(k=re.escape(chave)), txt, re.S)
        if not m:
            return "sem-marcador"
        if m.group(0) == bloco:
            return "igual"
        caminho.write_text(txt[: m.start()] + bloco + txt[m.end() :], encoding="utf-8")
        return "atualizado"

    def indexar(self, verbose: bool = True) -> list[str]:
        mudados: list[str] = []
        for caminho, chave, corpo_novo in self.blocos_esperados():
            r = self.escreve_bloco(caminho, chave, corpo_novo)
            rel = caminho.relative_to(self.root).as_posix()
            if r == "atualizado":
                mudados.append(rel)
                if verbose:
                    print(f"  atualizado: {rel}")
            elif r == "sem-marcador" and verbose:
                print(f"  SEM MARCADOR AUTO:{chave}: {rel}")
        if verbose:
            print(f"{len(mudados)} indice(s) atualizado(s)." if mudados else "indices em dia.")
        return mudados

    # ------------------------------------------------------------ helpers doctor

    def _comando_existe(self, cmd: str) -> bool:
        candidatos = [
            self.root / ".agents" / "skills" / cmd / "SKILL.md",
            self.root / ".agents" / "skills" / cmd,
            self.root / ".agent" / "skills" / cmd / "SKILL.md",
            self.root / ".agent" / "skills" / cmd,
            self.root / ".agy" / "commands" / f"{cmd}.md",
            self.root / ".agy" / "workflows" / f"{cmd}.md",
            self.root / ".agy" / "skills" / cmd,
            self.root / ".agent" / "workflows" / f"{cmd}.md",
            self.root / "skills" / cmd / "SKILL.md",
            self.root / "skills" / cmd,
        ]
        if any(c.exists() for c in candidatos):
            return True

        # Plugins instalados no workspace (.agents/plugins/*/skills/<cmd>)
        plugins_ws = self.root / ".agents" / "plugins"
        if plugins_ws.is_dir():
            for plg in plugins_ws.iterdir():
                if (plg / "skills" / cmd / "SKILL.md").exists() or (plg / "skills" / cmd).exists():
                    return True

        # Diretorios de plugins/skills declarados na config
        for extra_dir in self.cfg.get("plugins_skills_dirs") or []:
            base = Path(os.path.expanduser(extra_dir))
            if not base.is_absolute():
                base = self.root / base
            if (base / cmd / "SKILL.md").exists() or (base / cmd).exists():
                return True
            if base.is_dir():
                for sub in base.iterdir():
                    if (sub / "skills" / cmd / "SKILL.md").exists():
                        return True
        return False

    def _checa_dna_edital(self, r: str, txt: str, fm: dict[str, Any]) -> list[dict[str, Any]]:
        erros: list[dict[str, Any]] = []
        # 1. Todo campo 'desconhecido' no frontmatter deve constar em lacunas
        lacunas = fm_list(fm, "lacunas")
        lacunas_txt = sem_acento(" ".join(lacunas).lower())
        for k, v in fm.items():
            if k == "lacunas":
                continue
            if isinstance(v, str) and sem_acento(v.strip().lower()) == "desconhecido":
                chave_base = sem_acento(k.lower()).split("_")[0]
                if chave_base not in lacunas_txt and sem_acento(k.lower()) not in lacunas_txt:
                    erros.append(
                        {
                            "nota": r,
                            "motivo": f"campo '{k}: desconhecido' ausente de lacunas",
                        }
                    )

        # 2. Tabela de pesos por pontos (se houver cabecalho com Pct Pontos / Fonte)
        linhas = txt.splitlines()
        i = 0
        while i < len(linhas):
            l = linhas[i].strip()
            if l.startswith("|") and l.endswith("|"):
                cab = [sem_acento(c.strip().lower()) for c in l.strip("|").split("|")]
                idx_pct = next((idx for idx, c in enumerate(cab) if "pct" in c and "ponto" in c), None)
                idx_fonte = next((idx for idx, c in enumerate(cab) if c == "fonte"), None)
                if idx_pct is not None and i + 1 < len(linhas) and "---" in linhas[i + 1]:
                    soma_pct = 0.0
                    todos_conhecidos = True
                    linhas_dados = 0
                    j = i + 2
                    while j < len(linhas) and linhas[j].strip().startswith("|"):
                        cols = [c.strip() for c in linhas[j].strip().strip("|").split("|")]
                        if len(cols) > idx_pct:
                            linhas_dados += 1
                            raw_pct = cols[idx_pct].replace("%", "").replace(",", ".").strip()
                            if sem_acento(raw_pct.lower()) == "desconhecido":
                                todos_conhecidos = False
                                if "incidencia" not in lacunas_txt and "peso" not in lacunas_txt and "ponto" not in lacunas_txt:
                                    erros.append(
                                        {
                                            "nota": r,
                                            "motivo": "pct_pontos desconhecido na tabela sem entrada em lacunas",
                                        }
                                    )
                            else:
                                try:
                                    soma_pct += float(raw_pct)
                                except ValueError:
                                    erros.append(
                                        {
                                            "nota": r,
                                            "motivo": f"pct_pontos invalido na tabela: '{cols[idx_pct]}'",
                                        }
                                    )
                        if idx_fonte is not None:
                            fonte_val = cols[idx_fonte].strip() if len(cols) > idx_fonte else ""
                            if not fonte_val or fonte_val in ("-", "\u2014"):
                                erros.append(
                                    {
                                        "nota": r,
                                        "motivo": f"linha {j + 1} da tabela de pesos sem fonte",
                                    }
                                )
                        j += 1
                    if linhas_dados > 0 and todos_conhecidos and abs(soma_pct - 100.0) > 0.05:
                        erros.append(
                            {
                                "nota": r,
                                "motivo": f"soma de pct_pontos = {soma_pct:.2f}% (esperado 100.0% +- 0.05)",
                            }
                        )
                    i = j
                    continue
            i += 1
        return erros

    def _checa_citacoes_e_lacunas(self, r: str, txt: str, fm: dict[str, Any]) -> list[dict[str, Any]]:
        """Check #22 (opt-in): ativa apenas quando a nota possui secao '## Fontes'."""
        m_fontes = re.search(r"^##\s+Fontes\b.*$", txt, re.M)
        if not m_fontes:
            return []

        erros: list[dict[str, Any]] = []
        resto = txt[m_fontes.end() :]
        m_prox = re.search(r"^##\s+", resto, re.M)
        secao_fontes = resto[: m_prox.start()] if m_prox else resto
        texto_corpo = txt[: m_fontes.start()] + (resto[m_prox.start() :] if m_prox else "")

        # Parse das fontes definidas em ## Fontes: captura [F-1] ou F-1 ou F1 e o bloco seguinte
        definicoes: dict[str, str] = {}
        matches = list(re.finditer(r"^(?:[-*]\s+)?(?:\*{0,2})\[?(F-?\d+)\]?(?:\*{0,2})\s*[:\-]?", secao_fontes, re.M))
        for idx, m in enumerate(matches):
            fid = m.group(1)
            fim = matches[idx + 1].start() if idx + 1 < len(matches) else len(secao_fontes)
            definicoes[fid] = secao_fontes[m.start() : fim]

        # (a) Todo [F-n] citado no corpo deve existir em ## Fontes
        citados = sorted(set(re.findall(r"\[(F-?\d+)\]", texto_corpo)))
        for fid in citados:
            if fid not in definicoes:
                erros.append({"nota": r, "motivo": f"marcador [{fid}] ausente em ## Fontes"})

        # (b) Exclusao mutua entre lacunas e citacoes ([F-n] ou {{chave}})
        lacunas = fm_list(fm, "lacunas")
        citados_chaves = set(re.findall(r"\{\{([^}]+)\}\}", texto_corpo))
        for lac in lacunas:
            lac_fids = re.findall(r"\b(F-?\d+)\b", lac)
            for fid in lac_fids:
                if fid in citados:
                    erros.append(
                        {
                            "nota": r,
                            "motivo": f"exclusao mutua violada: {fid} consta em lacunas e citado no corpo",
                        }
                    )
            chave_lac = lac.split(":", 1)[0].strip()
            if chave_lac and any(sem_acento(chave_lac.lower()) == sem_acento(c.lower().strip()) for c in citados_chaves):
                erros.append(
                    {
                        "nota": r,
                        "motivo": f"exclusao mutua violada: lacuna '{chave_lac}' citada como {{{{{chave_lac}}}}}",
                    }
                )
            # Se a frase no corpo menciona a chave da lacuna com [F-n] explicitamente colado
            if chave_lac and len(chave_lac) >= 4:
                for linha in texto_corpo.splitlines():
                    if re.search(r"\[(F-?\d+)\]", linha):
                        if re.search(rf"\b{re.escape(chave_lac)}\b", linha, re.I) and "lacuna" not in linha.lower():
                            # Verifica apenas se a lacuna e especifica (nao generica de 1 palavra comum)
                            if ":" in lac and len(chave_lac.split()) >= 2:
                                erros.append(
                                    {
                                        "nota": r,
                                        "motivo": f"exclusao mutua violada: '{chave_lac}' declarado em lacunas e ancorado com [F-n]",
                                    }
                                )
                                break

        # (c) Verificacao mecanica de trecho_literal: [F-n] "texto"
        for m_tr in re.finditer(
            r'trecho_literal\s*(?:\[(F-?\d+)\])?\s*:\s*["\'](.+?)["\']',
            texto_corpo,
            re.I,
        ):
            fid, trecho = m_tr.group(1), m_tr.group(2)
            trecho_norm = normaliza_espacos(trecho)
            if fid:
                alvo_txt = definicoes.get(fid, "")
                if not alvo_txt or trecho_norm not in normaliza_espacos(alvo_txt):
                    erros.append(
                        {
                            "nota": r,
                            "motivo": f"trecho_literal nao encontrado literalmente em [{fid}]",
                        }
                    )
            else:
                todo_fontes = normaliza_espacos(secao_fontes)
                if trecho_norm not in todo_fontes:
                    erros.append(
                        {
                            "nota": r,
                            "motivo": "trecho_literal nao encontrado literalmente em ## Fontes",
                        }
                    )

        return erros

    def _checa_auditoria_publica(self, blocklist_extra: Path | None = None) -> list[dict[str, Any]]:
        """Check #20 (fail-closed): executada quando --audit-public e ativado."""
        achados: list[dict[str, Any]] = []
        pa = self.cfg.get("public_audit") or PADRAO["public_audit"]
        ext_bloq = {e.lower() for e in (pa.get("extensoes_bloqueadas") or [])}
        caminhos_bloq = list(pa.get("caminhos_bloqueados") or [])
        termos = list(pa.get("termos_bloqueados") or [])
        wl_files = set(pa.get("whitelist_creditos_arquivos") or [])
        wl_terms = set(pa.get("whitelist_creditos_termos") or [])

        # Blocklist privada local opcional (config ou --blocklist CLI)
        caminhos_bl: list[Path] = []
        bl_path = pa.get("blocklist_local_path")
        if bl_path:
            p_bl = Path(bl_path)
            if not p_bl.is_absolute():
                p_bl = self.root / p_bl
            caminhos_bl.append(p_bl)
        if blocklist_extra is not None:
            caminhos_bl.append(blocklist_extra.resolve())

        for p_bl in caminhos_bl:
            if not p_bl.is_file():
                continue
            try:
                extra = json.loads(p_bl.read_text(encoding="utf-8"))
                if isinstance(extra, list):
                    termos.extend(str(x) for x in extra if x)
                elif isinstance(extra, dict):
                    termos.extend(str(x) for x in (extra.get("termos_bloqueados") or []) if x)
                    wl_terms.update(str(x) for x in (extra.get("whitelist_creditos_termos") or []) if x)
                    wl_files.update(str(x) for x in (extra.get("whitelist_creditos_arquivos") or []) if x)
            except Exception:
                achados.append({"arquivo": str(p_bl), "motivo": "blocklist local ilegivel"})

        ignora_walk = {".git", ".tmp", "__pycache__", "node_modules"}
        re_cpf = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
        re_token = re.compile(r"(AIza[0-9A-Za-z_-]{35}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{20,})")
        re_email = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
        re_uuid_nlm = re.compile(
            r"(?:notebook|caderno)[^\n]{0,40}[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
            re.I,
        )
        emails_placeholder = {"exemplo.com", "example.com", "dominio.com", "seudominio.com"}

        for dp, dn, fn in os.walk(self.root):
            dn[:] = [d for d in dn if d not in ignora_walk]
            for f in fn:
                p = Path(dp) / f
                rel = p.relative_to(self.root).as_posix()

                # Extensoes bloqueadas
                if p.suffix.lower() in ext_bloq:
                    achados.append({"arquivo": rel, "motivo": f"extensao bloqueada: {p.suffix}"})
                    continue

                # Caminhos bloqueados
                for cb in caminhos_bloq:
                    if rel == cb or rel.startswith(cb) or f"/{cb}" in f"/{rel}":
                        achados.append({"arquivo": rel, "motivo": f"caminho privado bloqueado: {cb}"})

                # Arquivos textuais
                if p.suffix.lower() not in (".md", ".tmpl", ".json", ".yaml", ".yml", ".txt", ".py", ".sh", ".svg"):
                    continue
                try:
                    txt = p.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue

                if re_cpf.search(txt):
                    achados.append({"arquivo": rel, "motivo": "possivel CPF detectado"})
                if re_token.search(txt):
                    achados.append({"arquivo": rel, "motivo": "possivel token/chave secreta detectada"})
                if re_uuid_nlm.search(txt):
                    achados.append({"arquivo": rel, "motivo": "possivel UUID de NotebookLM detectado"})
                for em in set(re_email.findall(txt)):
                    dom = em.split("@", 1)[1].lower()
                    if dom not in emails_placeholder:
                        achados.append({"arquivo": rel, "motivo": f"e-mail pessoal detectado: {em}"})

                # Hardcodes Grupos A, B e C
                txt_sem_creditos = txt
                if p.name in wl_files:
                    # Remove apenas a secao de Creditos para verificar whitelist de termos
                    txt_sem_creditos = re.sub(
                        r"^##\s+Cr[eé]ditos[^\n]*\n.*?(?=^##\s+|\Z)",
                        "",
                        txt,
                        flags=re.M | re.S | re.I,
                    )

                for termo in termos:
                    if not termo:
                        continue
                    alvo_busca = txt_sem_creditos if (p.name in wl_files and termo in wl_terms) else txt
                    # Usa fronteira de palavra quando o termo e puramente alfanumerico
                    if re.fullmatch(r"[A-Za-z0-9_-]+", termo):
                        pat = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(termo)}(?![A-Za-z0-9_])")
                    else:
                        pat = re.compile(re.escape(termo))
                    if pat.search(alvo_busca):
                        achados.append({"arquivo": rel, "motivo": f"termo privado/hardcode bloqueado: {termo}"})

        return achados

    # ------------------------------------------------------------------ doctor

    def doctor(
        self,
        audit_public: bool = False,
        hoje: date | None = None,
        blocklist_path: Path | None = None,
    ) -> dict[str, Any]:
        hoje_ref = hoje or date.today()
        todas = self.notas()
        rel = lambda p: p.relative_to(self.root).as_posix()
        por_basename: dict[str, list[str]] = {}
        for p in todas:
            por_basename.setdefault(p.stem, []).append(rel(p))

        conteudos = {rel(p): p.read_text(encoding="utf-8", errors="replace") for p in todas}
        frontmatters = {r: parse_frontmatter(txt) for r, txt in conteudos.items()}
        prob: dict[str, list[Any]] = {k: [] for k in ROTULO}
        entrada: dict[str, int] = {r: 0 for r in conteudos}

        ent_por_pasta = {c["pasta"]: c for c in self.entidades_cfg}
        amostra_min = int(self.telemetria_cfg.get("amostra_pequena_n", 10))
        vig_ttl = int(self.telemetria_cfg.get("vigencia_normativa_dias", 180))

        # Mapa de familia cognitiva por pasta de disciplina
        familia_por_pasta: dict[str, str] = {}
        for col, ent in self.todas_entidades_ativas():
            sk = ent / "SKILL.md"
            if sk.exists():
                sk_rel = rel(sk)
                fam = fm_str(frontmatters.get(sk_rel, {}), "familia_cognitiva").lower()
                if fam:
                    familia_por_pasta[ent.relative_to(self.root).as_posix()] = fam

        # Indice de notas revogadas (para check #23)
        notas_revogadas: dict[str, dict[str, Any]] = {}
        for r, fm in frontmatters.items():
            if "_arquivados" in r or "_templates" in r:
                continue
            st = fm_str(fm, "status").lower()
            nr = fm_str(fm, "norma_revogada").lower()
            if st == "revogado" or nr in ("true", "sim", "1"):
                notas_revogadas[r] = {
                    "stem": Path(r).stem,
                    "atualizado": fm_str(fm, "atualizado") or "0000-00-00",
                }

        for r, txt in conteudos.items():
            nome = os.path.basename(r)
            eh_exemplo = nome in self.docs_de_convencao or "_templates" in r
            arquivado = "_arquivados" in r
            fm = frontmatters[r]

            # #1 e #2: wikilinks
            for w in re.findall(r"\[\[([^\]\|]+?)(?:\|[^\]]*)?\]\]", txt):
                w = w.strip()
                if w.endswith(".md"):
                    w = w[:-3]
                if not w or PLACEHOLDER.match(w):
                    continue
                alvos = por_basename.get(w, [])
                if not alvos:
                    if not eh_exemplo and not self.eh_falso_positivo(r, "link_quebrado", w):
                        prob["link_quebrado"].append({"nota": r, "alvo": f"[[{w}]]"})
                elif len(alvos) > 1:
                    if not eh_exemplo and not self.eh_falso_positivo(r, "wikilink_ambiguo", w):
                        prob["wikilink_ambiguo"].append({"nota": r, "alvo": f"[[{w}]]", "n": len(alvos)})
                else:
                    entrada[alvos[0]] += 1

            # #1: links relativos
            base = os.path.dirname(r)
            for m in re.findall(r"\[[^\]]*\]\(([^)\s]+\.md(?:#[^)\s]*)?)\)", txt):
                alvo_raw = m.split("#")[0]
                if "{" in alvo_raw or alvo_raw.startswith(("http", "mailto:")) \
                        or PLACEHOLDER.match(os.path.basename(alvo_raw)):
                    continue
                alvo = os.path.normpath(os.path.join(base, alvo_raw.replace("%20", " "))).replace("\\", "/")
                if alvo in conteudos:
                    entrada[alvo] += 1
                elif not eh_exemplo and not self.eh_falso_positivo(r, "link_quebrado", m):
                    prob["link_quebrado"].append({"nota": r, "alvo": m})

            # #4: tipo_invalido
            tipo = fm_str(fm, "tipo")
            if tipo and self.tipos_validos and tipo not in self.tipos_validos and "|" not in tipo:
                if not self.eh_falso_positivo(r, "tipo_invalido", tipo):
                    prob["tipo_invalido"].append({"nota": r, "tipo": tipo})

            # #5: sem_frontmatter
            if not fm and not arquivado and nome not in ("README.md", self.roteador_nome) \
                    and self.exige_frontmatter and r.startswith(self.exige_frontmatter):
                if not self.eh_falso_positivo(r, "sem_frontmatter"):
                    prob["sem_frontmatter"].append(r)

            # #11: placeholder_pendente
            if self.exige_preenchimento and any(x in "/" + r for x in self.exige_preenchimento) and not arquivado:
                phs = len(re.findall(r"^\*\(.*(?:preencher|ex:|ex\.).*\)\*", txt, re.M))
                secoes = max(1, len(re.findall(r"^## ", txt, re.M)))
                if (phs >= 3 or phs / secoes >= 0.5) and not self.eh_falso_positivo(r, "placeholder_pendente"):
                    prob["placeholder_pendente"].append({"nota": r, "lacunas": phs, "secoes": secoes})

            # #13: sem_elo_com_hub (multi-entidade)
            partes = r.split("/")
            if len(partes) > 2 and partes[0] in ent_por_pasta and not arquivado \
                    and partes[1] not in NAO_ENTIDADE and nome != self.roteador_nome \
                    and nome != f"{partes[1]}.md" and f"[[{partes[1]}]]" not in txt:
                if not self.eh_falso_positivo(r, "sem_elo_com_hub"):
                    prob["sem_elo_com_hub"].append({"nota": r, "falta": f"relacionados: [[{partes[1]}]]"})

            # #14: nome_datado_sem_assunto
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", nome) and not arquivado \
                    and self.nome_datado_escopo and any(x in "/" + r for x in self.nome_datado_escopo):
                if not self.eh_falso_positivo(r, "nome_datado_sem_assunto"):
                    prob["nome_datado_sem_assunto"].append(r)

            # #12: referencia_fantasma (regex corrigida {1,} + plugins)
            if nome in self.docs_de_convencao:
                for s in set(re.findall(r"`/([a-z][a-z0-9-]{1,})`", txt)):
                    if not self._comando_existe(s) and not self.eh_falso_positivo(r, "referencia_fantasma", f"/{s}"):
                        prob["referencia_fantasma"].append({"nota": r, "cita": f"/{s}"})
                for m_md in set(re.findall(r"`([a-z0-9_./-]+\.md)`", txt)):
                    if "{" in m_md or m_md.startswith("http") or PLACEHOLDER.match(os.path.basename(m_md)):
                        continue
                    if re.search(r"\(ex[.:][^)]*`" + re.escape(m_md) + r"`", txt):
                        continue
                    if os.path.basename(m_md)[:-3] not in por_basename \
                            and not self.eh_falso_positivo(r, "referencia_fantasma", m_md):
                        prob["referencia_fantasma"].append({"nota": r, "cita": m_md})

            # #17: ascii_box_detectado
            if not arquivado and RE_ASCII_BOX.search(txt):
                if not self.eh_falso_positivo(r, "ascii_box_detectado"):
                    for idx_l, lin in enumerate(txt.splitlines(), 1):
                        if RE_ASCII_BOX.search(lin):
                            prob["ascii_box_detectado"].append(
                                {"nota": r, "linha": idx_l, "amostra": recorta(lin.strip(), 50)}
                            )
                            break

            # #18 e #24: telemetria_sem_data e amostra_pequena_nao_sinalizada
            if not arquivado and not eh_exemplo:
                m_tel = re.search(r"^##\s+Telemetria\b.*$", txt, re.M)
                if m_tel:
                    resto_t = txt[m_tel.end() :]
                    m_next = re.search(r"^##\s+", resto_t, re.M)
                    sec_tel = resto_t[: m_next.start()] if m_next else resto_t
                    tem_metrica = bool(re.search(r"\d+(?:[.,]\d+)?%|\bN\s*=\s*\d+", sec_tel))
                    tem_data = bool(re.search(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{2}/\d{2}/\d{4}\b", sec_tel))
                    if tem_metrica and not tem_data and not self.eh_falso_positivo(r, "telemetria_sem_data"):
                        prob["telemetria_sem_data"].append({"nota": r, "secao": "## Telemetria"})

                    # Check #24: N < amostra_pequena_n junto com percentual sem aviso
                    sec_sem_acento = sem_acento(sec_tel.lower())
                    sinalizado_secao = ("amostra pequena" in sec_sem_acento) or ("wilson" in sec_sem_acento) or ("ic 95%" in sec_sem_acento)
                    for m_n in re.finditer(r"\bN\s*=\s*(\d+)\b", sec_tel, re.I):
                        n_val = int(m_n.group(1))
                        if 0 < n_val < amostra_min and not sinalizado_secao:
                            if not self.eh_falso_positivo(r, "amostra_pequena_nao_sinalizada"):
                                prob["amostra_pequena_nao_sinalizada"].append(
                                    {"nota": r, "n": n_val, "minimo": amostra_min}
                                )
                            break

                # Tambem checa PRIORIDADES.md se houver metas numericas sem data
                prio_rel = (self.cfg.get("paths") or {}).get("prioridades", "memory/PRIORIDADES.md")
                if r == prio_rel:
                    m_met = re.search(r"^##\s+Metas\b.*$", txt, re.M | re.I)
                    if m_met:
                        resto_m = txt[m_met.end() :]
                        m_nm = re.search(r"^##\s+", resto_m, re.M)
                        sec_m = resto_m[: m_nm.start()] if m_nm else resto_m
                        if re.search(r"\d+%", sec_m) and not re.search(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{2}/\d{2}/\d{4}\b", sec_m):
                            if not self.eh_falso_positivo(r, "telemetria_sem_data"):
                                prob["telemetria_sem_data"].append({"nota": r, "secao": "## Metas"})

            # #19: vigencia_normativa_vencida
            if not arquivado and not eh_exemplo:
                vig = fm_str(fm, "vigencia_verificada")
                if vig:
                    fam_nota = fm_str(fm, "familia_cognitiva").lower()
                    if not fam_nota and len(partes) >= 2:
                        fam_nota = familia_por_pasta.get(f"{partes[0]}/{partes[1]}", "")
                    if fam_nota in ("normativa", ""):
                        try:
                            dias_vig = (hoje_ref - date.fromisoformat(vig)).days
                        except ValueError:
                            dias_vig = 9999
                        if dias_vig > vig_ttl and not self.eh_falso_positivo(r, "vigencia_normativa_vencida"):
                            prob["vigencia_normativa_vencida"].append(
                                {"nota": r, "vigencia_verificada": vig, "dias": dias_vig, "limite": vig_ttl}
                            )

            # #21: dna_edital_inconsistente
            if not arquivado and not eh_exemplo and (tipo == "edital" or nome == "edital.md"):
                for err in self._checa_dna_edital(r, txt, fm):
                    if not self.eh_falso_positivo(r, "dna_edital_inconsistente", err["motivo"]):
                        prob["dna_edital_inconsistente"].append(err)

            # #22: citacao_ou_lacuna_invalida (opt-in quando existe ## Fontes)
            if not arquivado and not eh_exemplo:
                for err in self._checa_citacoes_e_lacunas(r, txt, fm):
                    if not self.eh_falso_positivo(r, "citacao_ou_lacuna_invalida", err["motivo"]):
                        prob["citacao_ou_lacuna_invalida"].append(err)

            # #23: norma_revogada_propagacao
            if not arquivado and not eh_exemplo and r not in notas_revogadas:
                atual_nota = fm_str(fm, "atualizado") or "0000-00-00"
                for rev_path, rev_info in notas_revogadas.items():
                    stem_rev = rev_info["stem"]
                    citou = f"[[{stem_rev}]]" in txt or rev_path in txt or Path(rev_path).name in txt
                    if citou and atual_nota < rev_info["atualizado"]:
                        if not self.eh_falso_positivo(r, "norma_revogada_propagacao", rev_path):
                            prob["norma_revogada_propagacao"].append(
                                {
                                    "nota": r,
                                    "depende_de": rev_path,
                                    "atualizado_nota": atual_nota,
                                    "revogada_em": rev_info["atualizado"],
                                }
                            )

        # #3: orfas
        ignora_orfa = (
            "_templates",
            "_arquivados",
            ".agents/",
            ".agent/",
            ".agy/",
            "skills/",
            self.roteador_nome,
            "COMO-USAR.md",
            "CONVENCOES.md",
            "README.md",
        )
        for r, n in entrada.items():
            if n == 0 and not any(x in r for x in ignora_orfa) and not self.eh_falso_positivo(r, "orfa"):
                prob["orfa"].append(r)

        # #6: indice_defasado
        for caminho, chave, corpo_novo in self.blocos_esperados():
            txt = caminho.read_text(encoding="utf-8")
            m = re.search(RE_AUTO.format(k=re.escape(chave)), txt, re.S)
            esperado = f"<!-- AUTO:{chave} -->\n{corpo_novo}\n<!-- /AUTO:{chave} -->"
            r_c = caminho.relative_to(self.root).as_posix()
            if (m.group(0) if m else None) != esperado and not self.eh_falso_positivo(r_c, "indice_defasado"):
                prob["indice_defasado"].append(r_c)

        # #15: entidade_fora_do_indice_canonico
        for col in self.entidades_cfg:
            ativas = self.entidades_ativas_da_colecao(col)
            if not ativas:
                continue
            ind = self.root / col["pasta"] / col["indice_canonico"]
            if not ind.exists():
                r_ind = f"{col['pasta']}/{col['indice_canonico']}"
                if not self.eh_falso_positivo(r_ind, "entidade_fora_do_indice_canonico"):
                    prob["entidade_fora_do_indice_canonico"].append(
                        {"colecao": col["pasta"], "falta": f"indice canonico {r_ind} ausente"}
                    )
                continue
            txt_ind = ind.read_text(encoding="utf-8", errors="replace")
            for ent in ativas:
                if f"[[{ent.name}]]" not in txt_ind and f"({ent.name}/" not in txt_ind:
                    r_ent = ent.relative_to(self.root).as_posix()
                    if not self.eh_falso_positivo(r_ent, "entidade_fora_do_indice_canonico", ent.name):
                        prob["entidade_fora_do_indice_canonico"].append(
                            {col["label"]: ent.name, "indice": f"{col['pasta']}/{col['indice_canonico']}"}
                        )

        # #16: skill_disciplina_incompleta
        for col, ent in self.todas_entidades_ativas():
            if not col.get("exige_skill_disciplina"):
                continue
            faltam = [a for a in SKILL_DISCIPLINA_ARQUIVOS if not (ent / a).exists()]
            sk_path = ent / "SKILL.md"
            fam_ok = False
            fam_val = ""
            if sk_path.exists():
                fm_sk = parse_frontmatter(sk_path.read_text(encoding="utf-8", errors="replace"))
                fam_val = fm_str(fm_sk, "familia_cognitiva").lower()
                fam_ok = fam_val in self.familias_validas
            if faltam or not fam_ok:
                r_ent = ent.relative_to(self.root).as_posix()
                if not self.eh_falso_positivo(r_ent, "skill_disciplina_incompleta"):
                    motivos: list[str] = []
                    if faltam:
                        motivos.append("faltam: " + ", ".join(faltam))
                    if sk_path.exists() and not fam_ok:
                        motivos.append(f"familia_cognitiva invalida/ausente: '{fam_val or '(vazia)'}'")
                    prob["skill_disciplina_incompleta"].append(
                        {col["label"]: ent.name, "motivo": "; ".join(motivos)}
                    )

        # #7, #8, #9: estado_defasado, estado_incompleto, thread_sem_dono (multi-entidade)
        secoes_obrig = list(self.estado_schema.get("secoes_obrigatorias") or PADRAO["estado_schema"]["secoes_obrigatorias"])
        sec_threads = self.estado_schema.get("secao_threads") or "## Threads abertas"
        re_dono = self.estado_schema.get("regex_dono") or PADRAO["estado_schema"]["regex_dono"]
        re_data = self.estado_schema.get("regex_data") or PADRAO["estado_schema"]["regex_data"]

        for col, ent in self.todas_entidades_ativas():
            estado = ent / col["estado"]
            dir_ev = ent / col["eventos"]
            r_est = estado.relative_to(self.root).as_posix()
            if estado.exists() and dir_ev.is_dir():
                eventos = [p for p in dir_ev.rglob("*.md") if re.match(r"\d{4}-\d{2}-\d{2}", p.stem)]
                if eventos:
                    d_ev = max(p.stem[:10] for p in eventos)
                    m_dt = re.search(
                        r"^atualizado:\s*(\d{4}-\d{2}-\d{2})",
                        estado.read_text(encoding="utf-8", errors="replace"),
                        re.M | re.I,
                    )
                    d_est = m_dt.group(1) if m_dt else "0000-00-00"
                    if d_est < d_ev:
                        try:
                            atraso = (date.fromisoformat(d_ev) - date.fromisoformat(d_est)).days
                        except ValueError:
                            atraso = 9999
                        if atraso > col["dias_defasagem_ok"] and not self.eh_falso_positivo(r_est, "estado_defasado"):
                            prob["estado_defasado"].append(
                                {col["label"]: ent.name, "estado": d_est, "ultimo_evento": d_ev, "dias": atraso}
                            )

            if not estado.exists():
                continue
            txt_e = estado.read_text(encoding="utf-8", errors="replace")
            falta = [s for s in secoes_obrig if not re.search(r"^" + re.escape(s), txt_e, re.M)]
            if falta and not self.eh_falso_positivo(r_est, "estado_incompleto"):
                prob["estado_incompleto"].append({col["label"]: ent.name, "falta": ", ".join(falta)})

            if sec_threads in txt_e:
                secao = txt_e.split(sec_threads, 1)[1].split("\n## ", 1)[0]
                faltosas: list[tuple[str, str]] = []
                for linha in re.findall(r"^- \[ \] (.+)$", secao, re.M):
                    nu = re.sub(r"[*_`]", "", linha)
                    tem_dono = bool(re.search(re_dono, nu, re.I))
                    tem_data = bool(re.search(re_data, nu, re.I))
                    if not (tem_dono and tem_data):
                        falta_t = " e ".join(
                            x for x, ok in (("dono", tem_dono), ("data", tem_data)) if not ok
                        )
                        faltosas.append((falta_t, recorta(nu, 46)))
                if faltosas and not self.eh_falso_positivo(r_est, "thread_sem_dono"):
                    prob["thread_sem_dono"].append(
                        {col["label"]: ent.name, "n": len(faltosas), "falta": faltosas[0][0], "ex": faltosas[0][1]}
                    )

        # #10: resumo_ausente
        vistos: set[str] = set()
        for caminho, _chave, corpo_novo in self.blocos_esperados():
            base = caminho.parent
            for linha in corpo_novo.splitlines():
                m = re.match(
                    r"-\s+\[(?:\[)?([^\]]+?)(?:\])?\](?:\(([^)]*)\))?\s*(?::\s*(.*))?$",
                    linha.strip(),
                )
                if not m:
                    continue
                rotulo, destino, frase = m.group(1), m.group(2), (m.group(3) or "").strip()
                if frase and self.prosa_util(frase):
                    continue
                if destino:
                    alvo = (base / destino.replace("%20", " ")).resolve()
                else:
                    cands = por_basename.get(rotulo, [])
                    alvo = (self.root / cands[0]).resolve() if len(cands) == 1 else None
                if not alvo or not alvo.exists():
                    continue
                r_a = alvo.relative_to(self.root).as_posix()
                if r_a in vistos or (self.sem_resumo_ok & set(alvo.parts)):
                    continue
                vistos.add(r_a)
                if not self.eh_falso_positivo(r_a, "resumo_ausente"):
                    prob["resumo_ausente"].append(
                        {"nota": r_a, "indice": caminho.relative_to(self.root).as_posix(), "frase": frase or "(vazia)"}
                    )

        # #20: violacao_auditoria_publica (quando --audit-public)
        if audit_public:
            prob["violacao_auditoria_publica"] = self._checa_auditoria_publica(blocklist_extra=blocklist_path)

        return {
            "gerado_em": hoje_ref.isoformat(),
            "notas": len(todas),
            "links_entrada": sum(entrada.values()),
            "problemas": {k: v for k, v in prob.items() if v},
            "total_problemas": sum(len(v) for v in prob.values()),
        }

    # -------------------------------------------------------------------- nota

    def cria_nota(self, args: argparse.Namespace) -> int:
        if self.tipos_validos and args.tipo not in self.tipos_validos:
            print(
                f"tipo invalido: {args.tipo}. validos: {', '.join(sorted(self.tipos_validos))}",
                file=sys.stderr,
            )
            return 1
        data = args.data or date.today().isoformat()
        slug = slugifica(args.titulo)
        nome = f"{data}-{slug}.md" if args.datado else f"{slug}.md"
        destino = self.root / args.pasta / nome
        if destino.exists():
            print(f"ja existe: {destino.relative_to(self.root).as_posix()}", file=sys.stderr)
            return 1
        destino.parent.mkdir(parents=True, exist_ok=True)

        # Determina o label da entidade conforme a colecao da pasta
        ent_label = self.entidades_cfg[0]["label"] if self.entidades_cfg else "entidade"
        pasta_top = Path(args.pasta).parts[0] if Path(args.pasta).parts else ""
        for col in self.entidades_cfg:
            if col["pasta"] == pasta_top:
                ent_label = col["label"]
                break

        fm = [f"tipo: {args.tipo}"]
        if args.entidade:
            fm.append(f"{ent_label}: {args.entidade}")
        if args.area:
            fm.append(f"area: {args.area}")
        if args.datado:
            fm.append(f"data: {data}")
        if args.tags:
            fm.append(f"tags: [{args.tags}]")
        if args.resumo:
            fm.append(f"resumo: {args.resumo}")
        rels = [x.strip() for x in (args.relacionados or "").split(",") if x.strip()]
        if args.entidade and args.entidade not in rels:
            rels.append(args.entidade)
        if rels:
            fm.append("relacionados: " + ", ".join(f"[[{x}]]" for x in rels))

        texto = args.corpo
        if texto == "-":
            texto = sys.stdin.read()
        destino.write_text(
            "---\n" + "\n".join(fm) + f"\n---\n\n# {args.titulo}\n\n" + (texto or "") + "\n",
            encoding="utf-8",
        )
        print(f"criada: {destino.relative_to(self.root).as_posix()}")
        self.indexar(verbose=False)
        print("indices regenerados.")
        return 0

    # ---------------------------------------------------------------- arquivar

    def _atualiza_status_frontmatter(self, caminho: Path, novo_status: str) -> bool:
        if not caminho.is_file():
            return False
        txt = caminho.read_text(encoding="utf-8", errors="replace")
        m_open = re.match(r"^---[ \t]*\r?\n", txt)
        if not m_open:
            return False
        m_close = re.search(r"\r?\n---[ \t]*(?:\r?\n|$)", txt[m_open.end() :])
        if not m_close:
            return False
        bloco = txt[m_open.end() : m_open.end() + m_close.start()]
        if re.search(r"^status\s*:", bloco, re.M):
            bloco_novo = re.sub(r"^status\s*:.*$", f"status: {novo_status}", bloco, count=1, flags=re.M)
        else:
            bloco_novo = bloco + f"\nstatus: {novo_status}"
        novo_txt = txt[: m_open.end()] + bloco_novo + txt[m_open.end() + m_close.start() :]
        caminho.write_text(novo_txt, encoding="utf-8")
        return True

    def arquivar(self, colecao: str, nome: str) -> int:
        origem = self.root / colecao / nome
        if not origem.is_dir():
            print(f"entidade nao encontrada: {colecao}/{nome}", file=sys.stderr)
            return 1
        destino_dir = self.root / colecao / "_arquivados"
        destino = destino_dir / nome
        if destino.exists():
            print(f"destino ja existe: {colecao}/_arquivados/{nome}", file=sys.stderr)
            return 1

        # Detecta links externos impactados antes de mover
        impactados: list[str] = []
        prefixo_orig = f"{colecao}/{nome}/"
        for p in self.notas():
            rel = p.relative_to(self.root).as_posix()
            if rel.startswith(prefixo_orig) or "_arquivados" in rel:
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            if f"[[{nome}]]" in txt or f"({nome}/" in txt or prefixo_orig in txt:
                impactados.append(rel)

        # Atualiza status no hub e estado.md antes de mover
        col_cfg = next((c for c in self.entidades_cfg if c["pasta"] == colecao), None)
        estado_nome = col_cfg["estado"] if col_cfg else "estado.md"
        self._atualiza_status_frontmatter(origem / f"{nome}.md", "arquivado")
        self._atualiza_status_frontmatter(origem / estado_nome, "arquivado")

        destino_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(origem), str(destino))
        print(f"arquivada: {colecao}/{nome} -> {colecao}/_arquivados/{nome}")
        if impactados:
            print(f"aviso: {len(impactados)} nota(s) externa(s) ainda referenciam '{nome}':")
            for imp in impactados[:15]:
                print(f"  - {imp}")
        self.indexar(verbose=False)
        print("indices regenerados.")
        return 0

    # --------------------------------------------------------- refatorar-links

    def refatorar_links(self, antigo: str, novo: str, aplicar: bool = False) -> int:
        antigo_stem = antigo[:-3] if antigo.endswith(".md") else antigo
        novo_stem = novo[:-3] if novo.endswith(".md") else novo

        re_wiki = re.compile(rf"\[\[{re.escape(antigo_stem)}(\.md)?(\|[^\]]*)?\]\]")
        re_md = re.compile(rf"(\[[^\]]*\]\()([^)\s]*{re.escape(antigo)}[^)\s]*)(\))")

        total_arqs = 0
        total_subs = 0

        for p in self.notas():
            rel = p.relative_to(self.root).as_posix()
            if "_arquivados" in rel:
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            novo_txt = txt

            def _sub_wiki(m: re.Match[str]) -> str:
                ext = m.group(1) or ""
                alias = m.group(2) or ""
                return f"[[{novo_stem}{ext}{alias}]]"

            def _sub_md(m: re.Match[str]) -> str:
                href = m.group(2).replace(antigo, novo)
                return f"{m.group(1)}{href}{m.group(3)}"

            novo_txt, c1 = re_wiki.subn(_sub_wiki, novo_txt)
            novo_txt, c2 = re_md.subn(_sub_md, novo_txt)
            mud = c1 + c2
            if mud > 0:
                total_arqs += 1
                total_subs += mud
                modo = "aplicado" if aplicar else "dry-run"
                print(f"  [{modo}] {rel}: {mud} referencia(s) ({antigo} -> {novo})")
                if aplicar:
                    p.write_text(novo_txt, encoding="utf-8")

        if total_arqs == 0:
            print(f"nenhuma referencia encontrada para '{antigo}'.")
            return 0

        if not aplicar:
            print(f"\nDry-run: {total_subs} substituicao(oes) em {total_arqs} arquivo(s). Rode com --apply para gravar.")
            return 0

        self.indexar(verbose=False)
        rep = self.doctor()
        print(
            f"\nAplicado: {total_subs} substituicao(oes) em {total_arqs} arquivo(s). "
            f"Indices regenerados; doctor: {rep['total_problemas']} ponto(s) de atencao."
        )
        return 0

    # ------------------------------------------------------------- anki-export

    def _valida_cloze(self, texto: str) -> str | None:
        if "{{" not in texto and "}}" not in texto:
            return None
        if texto.count("{{") != texto.count("}}"):
            return "chaves Cloze desbalanceadas ({{ vs }})"
        for bloco in re.findall(r"\{\{[^}]*\}\}", texto):
            if not re.fullmatch(r"\{\{c[1-9]\d*::[^:}]+(?:::[^}]+)?\}\}", bloco):
                return f"Cloze malformado: '{bloco}'"
        return None

    def anki_export(
        self,
        origem: Path,
        out: Path | None = None,
        sep: str = "\t",
        tag_erro_confiante: bool = False,
        strict: bool = False,
        hoje: date | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Extrai flashcards atomicos, valida contrato RN-40 e gera TSV para Anki."""
        hoje_ref = hoje or date.today()
        alvo = origem if origem.is_absolute() else (self.root / origem)
        if not alvo.exists():
            return 1, {"erro": f"caminho nao encontrado: {origem}"}

        arquivos = sorted(alvo.rglob("*.md")) if alvo.is_dir() else [alvo]
        brutos: list[tuple[str, str, str, str]] = []  # (frente, verso, tags, fonte_arq)
        erros: list[dict[str, Any]] = []
        avisos: list[dict[str, Any]] = []

        for arq in arquivos:
            txt = arq.read_text(encoding="utf-8", errors="replace")
            rel = arq.relative_to(self.root).as_posix() if arq.is_relative_to(self.root) else arq.name
            extraiu_bloco = False

            # 1. Blocos cercados ```tsv ou ```anki
            for m_blk in re.finditer(r"```(?:tsv|anki)\s*\r?\n(.*?)```", txt, re.S | re.I):
                extraiu_bloco = True
                for idx_l, linha in enumerate(m_blk.group(1).splitlines(), 1):
                    s = linha.strip()
                    if not s or s.startswith("#"):
                        continue
                    if "\t" in linha:
                        partes = [c.strip() for c in linha.split("\t")]
                    elif ";" in linha:
                        partes = [c.strip() for c in linha.split(";")]
                    else:
                        partes = [s]
                    if len(partes) > 3:
                        erros.append({"arquivo": rel, "linha": idx_l, "motivo": "excesso de colunas (delimitador interno nao escapado)"})
                        continue
                    frente = partes[0]
                    verso = partes[1] if len(partes) >= 2 else ""
                    tags = partes[2] if len(partes) == 3 else ""
                    brutos.append((frente, verso, tags, rel))

            # 2. Fallback: tabela Markdown sob ## Flashcards / ## Cards (se nao veio bloco tsv)
            if not extraiu_bloco:
                m_sec = re.search(r"^##\s+(?:Top\s+\d+\+?\s+)?(?:Flashcards|Cards)\b.*$", txt, re.M | re.I)
                if m_sec:
                    resto = txt[m_sec.end() :]
                    m_px = re.search(r"^##\s+", resto, re.M)
                    sec = resto[: m_px.start()] if m_px else resto
                    linhas = sec.splitlines()
                    i = 0
                    while i < len(linhas):
                        l = linhas[i].strip()
                        if l.startswith("|") and l.endswith("|") and i + 1 < len(linhas) and "---" in linhas[i + 1]:
                            cab = [sem_acento(c.strip().lower()) for c in l.strip("|").split("|")]
                            if any("frente" in c or "pergunta" in c or "cloze" in c for c in cab):
                                j = i + 2
                                while j < len(linhas) and linhas[j].strip().startswith("|"):
                                    cols = [c.strip() for c in linhas[j].strip().strip("|").split("|")]
                                    frente = cols[0] if len(cols) >= 1 else ""
                                    verso = cols[1] if len(cols) >= 2 else ""
                                    tags = cols[2] if len(cols) >= 3 else ""
                                    if frente and frente != "-":
                                        brutos.append((frente, verso, tags, rel))
                                    j += 1
                                i = j
                                continue
                        i += 1

        if not brutos and not erros:
            return 1, {"erro": "nenhum bloco de flashcards (```tsv/```anki ou tabela ## Flashcards) encontrado"}

        cards_validos: list[tuple[str, str, str]] = []
        vistos: set[tuple[str, str]] = set()
        re_rotulo = re.compile(r"^(?:frente|verso|pergunta|resposta)\s*:", re.I)
        re_err_conf = re.compile(r"\[?erro[\s_-]*confiante\]?|certeza\s*\+\s*erro", re.I)

        for idx, (frente, verso, tags, rel) in enumerate(brutos, 1):
            if not frente:
                erros.append({"card": idx, "arquivo": rel, "motivo": "frente vazia"})
                continue
            if re_rotulo.match(frente) or (verso and re_rotulo.match(verso)):
                erros.append({"card": idx, "arquivo": rel, "motivo": "rotulo artificial proibido ('Frente:'/'Verso:')"})
                continue
            err_cloze = self._valida_cloze(frente) or (self._valida_cloze(verso) if verso else None)
            if err_cloze:
                erros.append({"card": idx, "arquivo": rel, "motivo": err_cloze})
                continue

            if "**" in frente or "**" in verso:
                if strict:
                    erros.append({"card": idx, "arquivo": rel, "motivo": "negrito markdown '**' proibido no payload TSV"})
                    continue
                avisos.append({"card": idx, "arquivo": rel, "aviso": "negrito '**' removido automaticamente do payload"})
                frente = frente.replace("**", "")
                verso = verso.replace("**", "")

            if len(frente) > 220:
                msg = f"frente acima de 220 caracteres ({len(frente)} chars) - revisar atomicidade"
                if strict:
                    erros.append({"card": idx, "arquivo": rel, "motivo": msg})
                    continue
                avisos.append({"card": idx, "arquivo": rel, "aviso": msg})

            # Normaliza tags e aplica erro-confiante quando marcado ou solicitado
            tag_list = [t.strip() for t in re.split(r"[\s,]+", tags) if t.strip()]
            marcado_conf = bool(re_err_conf.search(frente) or re_err_conf.search(verso) or re_err_conf.search(tags))
            if marcado_conf:
                frente = normaliza_espacos(re_err_conf.sub("", frente))
            if (marcado_conf or tag_erro_confiante) and "erro-confiante" not in tag_list:
                if marcado_conf or tag_erro_confiante:
                    tag_list.append("erro-confiante")

            # Remove delimitador interno acidental
            if sep in frente or sep in verso:
                erros.append({"card": idx, "arquivo": rel, "motivo": f"delimitador {sep!r} presente dentro do texto do card"})
                continue

            chave_dedup = (frente, verso)
            if chave_dedup in vistos:
                continue
            vistos.add(chave_dedup)
            cards_validos.append((frente, verso, " ".join(tag_list)))

        if erros:
            return 1, {"cards_exportados": 0, "erros": erros, "avisos": avisos}

        sep_map = {"\t": "tab", ";": "semicolon", "|": "pipe", ",": "comma"}
        sep_nome = sep_map.get(sep, "tab")
        destino = out if out is not None else (self.root / ".tmp" / f"anki-{hoje_ref.isoformat()}.tsv")
        if not destino.is_absolute():
            destino = self.root / destino
        destino.parent.mkdir(parents=True, exist_ok=True)

        linhas_out = [
            f"#separator:{sep_nome}",
            "#html:false",
            f"#columns:Front{sep}Back{sep}Tags",
        ]
        for frente, verso, tags in cards_validos:
            linhas_out.append(f"{frente}{sep}{verso}{sep}{tags}")
        destino.write_text("\n".join(linhas_out) + "\n", encoding="utf-8")

        return 0, {
            "arquivo_saida": destino.relative_to(self.root).as_posix() if destino.is_relative_to(self.root) else str(destino),
            "separador": sep_nome,
            "cards_exportados": len(cards_validos),
            "cards_erro_confiante": sum(1 for _, _, t in cards_validos if "erro-confiante" in t.split()),
            "avisos": avisos,
            "erros": [],
        }

    # -------------------------------------------------------- cobertura-edital

    def _ler_telemetria_disciplina(self, slug: str, hoje_ref: date) -> dict[str, Any]:
        z = float(self.telemetria_cfg.get("wilson_z", 1.96))
        n_peq = int(self.telemetria_cfg.get("amostra_pequena_n", 10))
        dom_min = float(self.telemetria_cfg.get("dominio_acerto_min", 70.0))
        dom_n = int(self.telemetria_cfg.get("dominio_n_min", 3))

        disc_dir = self.root / "disciplinas" / slug
        est_path = disc_dir / "estado.md"
        if not est_path.is_file():
            return {
                "disciplina": slug,
                "existe": False,
                "atualizado": None,
                "dias_sem_atualizar": None,
                "cobertura_pct": 0.0,
                "estudo": avaliar_telemetria(0, 0, z=z, amostra_pequena_n=n_peq, dominio_acerto_min=dom_min, dominio_n_min=dom_n),
                "diagnostico": {"n": 0, "pct": None},
                "erros_confiantes": 0,
            }

        txt = est_path.read_text(encoding="utf-8", errors="replace")
        fm = parse_frontmatter(txt)
        atual = fm_str(fm, "atualizado") or None
        dias_sem: int | None = None
        if atual:
            try:
                dias_sem = (hoje_ref - date.fromisoformat(atual)).days
            except ValueError:
                dias_sem = None

        m_tel = re.search(r"^##\s+Telemetria\b.*$", txt, re.M)
        sec_tel = ""
        if m_tel:
            resto = txt[m_tel.end() :]
            m_px = re.search(r"^##\s+", resto, re.M)
            sec_tel = resto[: m_px.start()] if m_px else resto

        # Cobertura do edital declarada
        m_cob = re.search(r"cobertura\s+do\s+edital[^:]*:\s*(\d+(?:[.,]\d+)?)%", sec_tel, re.I)
        cobertura_pct = float(m_cob.group(1).replace(",", ".")) if m_cob else 0.0

        # Erros confiantes
        m_ec = re.search(r"(\d+)\s+erros?\s+confiantes?", sec_tel, re.I)
        erros_confiantes = int(m_ec.group(1)) if m_ec else 0

        # Procedencia separada: diagnostico vs estudo
        diag_n = 0
        diag_pct: float | None = None
        m_diag = re.search(r"diagnostico\s*\(([^)]+)\)", sec_tel, re.I)
        if m_diag:
            bl_d = m_diag.group(1)
            mn = re.search(r"\bN\s*=\s*(\d+)", bl_d, re.I)
            mp = re.search(r"(\d+(?:[.,]\d+)?)%", bl_d)
            if mn:
                diag_n = int(mn.group(1))
            if mp:
                diag_pct = float(mp.group(1).replace(",", "."))

        est_n = 0
        est_pct: float | None = None
        # Prioridade 1: linha explicita 'Acerto estudo ...: XX% ... (N = YY)'
        m_ae = re.search(r"acerto\s+estudo[^:\n]*:\s*(\d+(?:[.,]\d+)?)%[^\n]*\bN\s*=\s*(\d+)", sec_tel, re.I)
        if m_ae:
            est_pct = float(m_ae.group(1).replace(",", "."))
            est_n = int(m_ae.group(2))
        else:
            # Prioridade 2: bloco 'estudo (N = YY · XX%)'
            m_ep = re.search(r"estudo\s*\(([^)]+)\)", sec_tel, re.I)
            if m_ep:
                bl_e = m_ep.group(1)
                mn = re.search(r"\bN\s*=\s*(\d+)", bl_e, re.I)
                mp = re.search(r"(\d+(?:[.,]\d+)?)%", bl_e)
                if mn:
                    est_n = int(mn.group(1))
                if mp:
                    est_pct = float(mp.group(1).replace(",", "."))
            else:
                # Fallback: linha generica 'Acerto ...: XX% ... (N = YY)'
                m_ag = re.search(r"acerto[^:\n]*:\s*(\d+(?:[.,]\d+)?)%[^\n]*\bN\s*=\s*(\d+)", sec_tel, re.I)
                if m_ag:
                    est_pct = float(m_ag.group(1).replace(",", "."))
                    est_n = int(m_ag.group(2))

        if est_n > 0 and est_pct is not None:
            acertos_est = max(0, min(est_n, round((est_pct / 100.0) * est_n)))
            est_eval = avaliar_telemetria(
                acertos_est,
                est_n,
                z=z,
                amostra_pequena_n=n_peq,
                dominio_acerto_min=dom_min,
                dominio_n_min=dom_n,
            )
            est_eval["pct"] = round(est_pct, 1)
        else:
            est_eval = avaliar_telemetria(
                0,
                0,
                z=z,
                amostra_pequena_n=n_peq,
                dominio_acerto_min=dom_min,
                dominio_n_min=dom_n,
            )

        return {
            "disciplina": slug,
            "existe": True,
            "atualizado": atual,
            "dias_sem_atualizar": dias_sem,
            "cobertura_pct": round(cobertura_pct, 1),
            "estudo": est_eval,
            "diagnostico": {"n": diag_n, "pct": diag_pct},
            "erros_confiantes": erros_confiantes,
        }

    def _parse_edital_pesos_e_relacoes(self, edital_path: Path) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
        txt = edital_path.read_text(encoding="utf-8", errors="replace")
        pesos: list[dict[str, Any]] = []
        relacoes: dict[str, list[dict[str, Any]]] = {}
        linhas = txt.splitlines()
        i = 0
        while i < len(linhas):
            l = linhas[i].strip()
            if l.startswith("|") and l.endswith("|") and i + 1 < len(linhas) and "---" in linhas[i + 1]:
                cab = [sem_acento(c.strip().lower()) for c in l.strip("|").split("|")]
                idx_disc = next((k for k, c in enumerate(cab) if "disciplina" in c), None)
                idx_pct = next((k for k, c in enumerate(cab) if "pct" in c and "ponto" in c), None)
                idx_pts = next((k for k, c in enumerate(cab) if c == "pontos"), None)
                idx_rel = next((k for k, c in enumerate(cab) if "relacao" in c), None)
                idx_dest = next((k for k, c in enumerate(cab) if "destino" in c), None)

                j = i + 2
                if idx_disc is not None and idx_pct is not None:
                    while j < len(linhas) and linhas[j].strip().startswith("|"):
                        cols = [c.strip() for c in linhas[j].strip().strip("|").split("|")]
                        if len(cols) > max(idx_disc, idx_pct):
                            m_w = re.search(r"\[\[([^\]|]+)", cols[idx_disc])
                            slug = m_w.group(1).strip() if m_w else slugifica(cols[idx_disc])
                            raw_pct = cols[idx_pct].replace("%", "").replace(",", ".").strip()
                            try:
                                pct_val: float | None = float(raw_pct)
                            except ValueError:
                                pct_val = None
                            pts_val: float | None = None
                            if idx_pts is not None and len(cols) > idx_pts:
                                try:
                                    pts_val = float(cols[idx_pts].replace(",", "."))
                                except ValueError:
                                    pts_val = None
                            if slug and not PLACEHOLDER.match(slug):
                                pesos.append({"disciplina": slug, "pct_pontos": pct_val, "pontos": pts_val})
                        j += 1
                    i = j
                    continue

                if idx_rel is not None and idx_dest is not None:
                    while j < len(linhas) and linhas[j].strip().startswith("|"):
                        cols = [c.strip() for c in linhas[j].strip().strip("|").split("|")]
                        if len(cols) > max(idx_rel, idx_dest):
                            dest_txt = cols[idx_dest].strip("` ")
                            rel_tipo = sem_acento(cols[idx_rel].strip().lower())
                            m_d = re.search(r"disciplinas/([^/]+)/", dest_txt)
                            d_slug = m_d.group(1) if m_d else ""
                            if d_slug and rel_tipo in ("equivalencia", "subconjunto", "direta"):
                                peso_rel = 0.5 if rel_tipo == "subconjunto" else 1.0
                                relacoes.setdefault(d_slug, []).append(
                                    {
                                        "topico": cols[0],
                                        "destino": dest_txt,
                                        "relacao": rel_tipo,
                                        "peso": peso_rel,
                                    }
                                )
                        j += 1
                    i = j
                    continue
            i += 1
        return pesos, relacoes

    def cobertura_edital(
        self,
        concurso_slug: str | None = None,
        semanal: bool = False,
        hoje: date | None = None,
    ) -> dict[str, Any]:
        """Calcula cobertura ponderada por pontos, equivalencia/subconjunto, Wilson 95% e resumo semanal."""
        hoje_ref = hoje or date.today()
        z = float(self.telemetria_cfg.get("wilson_z", 1.96))
        n_peq = int(self.telemetria_cfg.get("amostra_pequena_n", 10))

        base_conc = self.root / "concursos"
        concursos_dirs: list[Path] = []
        if base_conc.is_dir():
            for d in sorted(base_conc.iterdir()):
                if not d.is_dir() or d.name in NAO_ENTIDADE or d.name.startswith("."):
                    continue
                if concurso_slug and d.name != concurso_slug:
                    continue
                concursos_dirs.append(d)

        relatorio_concursos: list[dict[str, Any]] = []
        disc_por_concurso: dict[str, set[str]] = {}

        for cdir in concursos_dirs:
            edital_p = cdir / "edital.md"
            if not edital_p.is_file():
                relatorio_concursos.append(
                    {"concurso": cdir.name, "lacuna": "edital.md nao encontrado"}
                )
                continue
            pesos, relacoes = self._parse_edital_pesos_e_relacoes(edital_p)
            if not pesos:
                relatorio_concursos.append(
                    {"concurso": cdir.name, "lacuna": "nenhuma disciplina encontrada na tabela de pesos"}
                )
                continue

            todos_pct = all(p["pct_pontos"] is not None for p in pesos)
            metodo = "pontos" if todos_pct else "uniforme_no_edital"
            peso_unif = 100.0 / len(pesos)

            itens_disc: list[dict[str, Any]] = []
            alertas_parciais: list[str] = []
            soma_pesos_cob = 0.0
            soma_cob_pond = 0.0

            soma_pesos_est = 0.0
            soma_est_pct = 0.0
            soma_est_inf = 0.0
            soma_est_sup = 0.0
            n_total_estudo = 0
            n_total_diag = 0

            disc_por_concurso[cdir.name] = set()

            for p in pesos:
                d_slug = p["disciplina"]
                disc_por_concurso[cdir.name].add(d_slug)
                w = p["pct_pontos"] if todos_pct and p["pct_pontos"] is not None else peso_unif
                tel = self._ler_telemetria_disciplina(d_slug, hoje_ref)

                rels_d = relacoes.get(d_slug, [])
                n_sub = sum(1 for r in rels_d if r["relacao"] == "subconjunto")
                n_eq = sum(1 for r in rels_d if r["relacao"] in ("equivalencia", "direta"))
                cob_base = tel["cobertura_pct"]
                if rels_d:
                    fator_rel = (n_eq * 1.0 + n_sub * 0.5) / len(rels_d)
                    cob_efetiva = round((cob_base if cob_base > 0 else 100.0) * fator_rel, 1)
                else:
                    fator_rel = 1.0
                    cob_efetiva = cob_base

                if n_sub > 0:
                    alertas_parciais.append(
                        f"{d_slug}: {n_sub} topico(s) em relacao subconjunto (peso 0.5) - revisar delta exclusivo"
                    )

                soma_pesos_cob += w
                soma_cob_pond += cob_efetiva * w

                est = tel["estudo"]
                n_total_diag += tel["diagnostico"]["n"]
                if est["total"] > 0 and est["pct"] is not None:
                    n_total_estudo += est["total"]
                    soma_pesos_est += w
                    soma_est_pct += est["pct"] * w
                    soma_est_inf += (est["wilson_inf"] or 0.0) * w
                    soma_est_sup += (est["wilson_sup"] or 0.0) * w

                itens_disc.append(
                    {
                        "disciplina": d_slug,
                        "peso_pct": round(w, 1),
                        "cobertura_declarada_pct": cob_base,
                        "cobertura_efetiva_pct": cob_efetiva,
                        "subconjuntos_parciais": n_sub,
                        "estudo": est,
                        "diagnostico": tel["diagnostico"],
                        "erros_confiantes": tel["erros_confiantes"],
                    }
                )

            cob_global = round(soma_cob_pond / soma_pesos_cob, 1) if soma_pesos_cob > 0 else 0.0
            if soma_pesos_est > 0:
                pront_pct: float | None = round(soma_est_pct / soma_pesos_est, 1)
                pront_inf: float | None = round(soma_est_inf / soma_pesos_est, 1)
                pront_sup: float | None = round(soma_est_sup / soma_pesos_est, 1)
            else:
                pront_pct = pront_inf = pront_sup = None

            relatorio_concursos.append(
                {
                    "concurso": cdir.name,
                    "metodo_ponderacao": metodo,
                    "cobertura_ponderada_pct": cob_global,
                    "prontidao_estudo_pct": pront_pct,
                    "wilson_inf": pront_inf,
                    "wilson_sup": pront_sup,
                    "n_total_estudo": n_total_estudo,
                    "n_total_diagnostico": n_total_diag,
                    "amostra_pequena": n_total_estudo < n_peq,
                    "alertas_cobertura_parcial": alertas_parciais,
                    "disciplinas": itens_disc,
                }
            )

        # Reaproveitamento multi-edital
        multi_edital: dict[str, Any] = {}
        if len(disc_por_concurso) >= 2:
            contagem: dict[str, int] = {}
            for ds in disc_por_concurso.values():
                for d in ds:
                    contagem[d] = contagem.get(d, 0) + 1
            nucleo = sorted(d for d, c in contagem.items() if c >= 2)
            exclusivas = {
                conc: sorted(d for d in ds if contagem.get(d, 0) == 1)
                for conc, ds in disc_por_concurso.items()
            }
            multi_edital = {"nucleo_comum": nucleo, "exclusivas_por_concurso": exclusivas}

        resultado: dict[str, Any] = {
            "gerado_em": hoje_ref.isoformat(),
            "wilson_z": z,
            "concursos": relatorio_concursos,
        }
        if multi_edital:
            resultado["multi_edital"] = multi_edital

        # Fio da Memoria (c): relatorio semanal deterministico
        if semanal:
            base_disc = self.root / "disciplinas"
            tocadas: list[str] = []
            dominadas: list[dict[str, Any]] = []
            candidatos_rever: list[dict[str, Any]] = []
            limite_7d = (hoje_ref - timedelta(days=7)).isoformat()

            if base_disc.is_dir():
                for d in sorted(base_disc.iterdir()):
                    if not d.is_dir() or d.name in NAO_ENTIDADE or d.name.startswith("."):
                        continue
                    tel = self._ler_telemetria_disciplina(d.name, hoje_ref)
                    if tel["atualizado"] and tel["atualizado"] >= limite_7d:
                        tocadas.append(d.name)
                    est = tel["estudo"]
                    if est["status_dominio"] == "dominado":
                        dominadas.append({"disciplina": d.name, "pct": est["pct"], "n": est["total"]})
                    candidatos_rever.append(
                        {
                            "disciplina": d.name,
                            "erros_confiantes": tel["erros_confiantes"],
                            "pct_estudo": est["pct"],
                            "n_estudo": est["total"],
                            "amostra_pequena": est["amostra_pequena"],
                            "dias_sem_atualizar": tel["dias_sem_atualizar"],
                        }
                    )

            candidatos_rever.sort(
                key=lambda x: (
                    -x["erros_confiantes"],
                    x["pct_estudo"] if x["pct_estudo"] is not None else 999.0,
                    -(x["dias_sem_atualizar"] or 0),
                    x["disciplina"],
                )
            )
            resultado["semanal"] = {
                "janela_inicio": limite_7d,
                "janela_fim": hoje_ref.isoformat(),
                "disciplinas_tocadas_semana": tocadas,
                "disciplinas_dominadas": dominadas,
                "top_para_rever": candidatos_rever[:5],
            }

        return resultado

    # ---------------------------------------------------------- simular-edital

    def simular_edital(self, concurso_slug: str, hoje: date | None = None) -> tuple[int, dict[str, Any]]:
        """Simulador deterministico de ROI de migracao multi-edital (anti-efeito borboleta)."""
        hoje_ref = hoje or date.today()
        edital_p = self.root / "concursos" / concurso_slug / "edital.md"
        if not edital_p.is_file():
            return 1, {"erro": f"edital nao encontrado: concursos/{concurso_slug}/edital.md"}

        pesos, relacoes = self._parse_edital_pesos_e_relacoes(edital_p)
        if not pesos:
            return 1, {"erro": "tabela de pesos por pontos vazia no edital"}

        todos_pct = all(p["pct_pontos"] is not None for p in pesos)
        metodo = "pontos" if todos_pct else "uniforme_no_edital"
        w_unif = 100.0 / len(pesos)

        pct_dominado = 0.0
        pct_construcao = 0.0
        pct_inedito = 0.0
        dominadas: list[str] = []
        em_construcao: list[str] = []
        ineditas: list[str] = []
        parciais: list[str] = []

        for p in pesos:
            slug = p["disciplina"]
            w = p["pct_pontos"] if todos_pct and p["pct_pontos"] is not None else w_unif
            tel = self._ler_telemetria_disciplina(slug, hoje_ref)
            status = tel["estudo"]["status_dominio"] if tel["existe"] else "nao_visto"

            rels = relacoes.get(slug, [])
            if any(r["relacao"] == "subconjunto" for r in rels):
                parciais.append(slug)

            if status == "dominado":
                pct_dominado += w
                dominadas.append(slug)
            elif tel["existe"] and (tel["cobertura_pct"] > 0 or tel["estudo"]["total"] > 0):
                pct_construcao += w
                em_construcao.append(slug)
            else:
                pct_inedito += w
                ineditas.append(slug)

        total_w = pct_dominado + pct_construcao + pct_inedito
        norm = (lambda x: round((x / total_w) * 100.0, 1)) if total_w > 0 else (lambda x: 0.0)
        return 0, {
            "concurso": concurso_slug,
            "metodo_ponderacao": metodo,
            "pct_pontos_dominados": norm(pct_dominado),
            "pct_pontos_em_construcao": norm(pct_construcao),
            "pct_pontos_ineditos": norm(pct_inedito),
            "disciplinas_dominadas": dominadas,
            "disciplinas_em_construcao": em_construcao,
            "disciplinas_ineditas": ineditas,
            "disciplinas_com_subconjunto_parcial": parciais,
        }

    # ----------------------------------------------------- importar-telemetria

    def importar_telemetria(
        self,
        arquivo: Path,
        disciplina_filtro: str | None = None,
        procedencia: str = "estudo",
        hoje: date | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Contrato agnostico CSV/JSON para ingestao deterministica de questoes com Wilson 95%."""
        hoje_ref = hoje or date.today()
        alvo = arquivo if arquivo.is_absolute() else (self.root / arquivo)
        if not alvo.is_file():
            return 1, {"erro": f"arquivo nao encontrado: {arquivo}"}

        z = float(self.telemetria_cfg.get("wilson_z", 1.96))
        n_peq = int(self.telemetria_cfg.get("amostra_pequena_n", 10))
        dom_min = float(self.telemetria_cfg.get("dominio_acerto_min", 70.0))
        dom_n = int(self.telemetria_cfg.get("dominio_n_min", 3))

        linhas_raw: list[dict[str, Any]] = []
        if alvo.suffix.lower() == ".json":
            try:
                dado = json.loads(alvo.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                return 1, {"erro": f"JSON invalido: {exc}"}
            if isinstance(dado, dict):
                linhas_raw = list(dado.get("disciplinas") or dado.get("itens") or [])
            elif isinstance(dado, list):
                linhas_raw = dado
        else:
            raw_txt = alvo.read_text(encoding="utf-8-sig", errors="replace")
            amostra = raw_txt[:2048]
            delim = ";" if amostra.count(";") > amostra.count(",") else ("\t" if amostra.count("\t") > amostra.count(",") else ",")
            reader = csv.DictReader(raw_txt.splitlines(), delimiter=delim)
            linhas_raw = list(reader)

        agregado: dict[str, dict[str, int]] = {}
        ignorados_revisao = 0

        for row in linhas_raw:
            norm = {sem_acento(str(k).strip().lower()): v for k, v in row.items() if k is not None}
            proc_row = sem_acento(str(norm.get("procedencia") or norm.get("tipo") or procedencia).strip().lower())
            if proc_row in ("revisao_cartao", "flashcard", "anki"):
                ignorados_revisao += 1
                continue

            disc_raw = str(norm.get("disciplina") or norm.get("materia") or norm.get("assunto") or "").strip()
            if not disc_raw:
                continue
            d_slug = slugifica(disc_raw)
            if disciplina_filtro and d_slug != slugifica(disciplina_filtro):
                continue

            def _int(chaves: tuple[str, ...]) -> int | None:
                for ch in chaves:
                    val = norm.get(ch)
                    if val is not None and str(val).strip() != "":
                        try:
                            return int(float(str(val).replace(",", ".").strip()))
                        except ValueError:
                            return None
                return None

            acertos = _int(("acertos", "certas", "corretas"))
            erros = _int(("erros", "erradas", "incorretas"))
            total = _int(("total", "questoes", "resolvidas", "n"))
            err_conf = _int(("erros_confiantes", "erro_confiante", "confianca_erro")) or 0

            if total is None and acertos is not None and erros is not None:
                total = acertos + erros
            if acertos is None and total is not None and erros is not None:
                acertos = max(0, total - erros)
            if total is None or acertos is None or total <= 0:
                continue
            acertos = max(0, min(total, acertos))

            slot = agregado.setdefault(d_slug, {"acertos": 0, "total": 0, "erros_confiantes": 0})
            slot["acertos"] += acertos
            slot["total"] += total
            slot["erros_confiantes"] += err_conf

        if not agregado:
            return 1, {"erro": "nenhum registro valido de disciplina encontrado no arquivo"}

        saida_disc: list[dict[str, Any]] = []
        for d_slug, vals in sorted(agregado.items()):
            ev = avaliar_telemetria(
                vals["acertos"],
                vals["total"],
                z=z,
                amostra_pequena_n=n_peq,
                dominio_acerto_min=dom_min,
                dominio_n_min=dom_n,
            )
            aviso_peq = " · amostra pequena" if ev["amostra_pequena"] else ""
            linha_md = (
                f"- **Fonte e data:** {alvo.name} · {hoje_ref.isoformat()}\n"
                f"- **Acerto {procedencia} (Wilson 95%):** {ev['pct']:.1f}% "
                f"[{ev['wilson_inf']:.1f}% a {ev['wilson_sup']:.1f}%] "
                f"(N = {ev['total']}{aviso_peq} · status: {ev['status_dominio']})\n"
                f"- **Calibracao:** {vals['erros_confiantes']} erros confiantes (certeza + erro)"
            )
            saida_disc.append(
                {
                    "disciplina": d_slug,
                    "procedencia": procedencia,
                    "erros_confiantes": vals["erros_confiantes"],
                    **ev,
                    "bloco_markdown": linha_md,
                }
            )

        return 0, {
            "fonte": alvo.name,
            "data": hoje_ref.isoformat(),
            "procedencia": procedencia,
            "ignorados_flashcards": ignorados_revisao,
            "disciplinas": saida_disc,
        }

    # --------------------------------------------------------- export-template

    def export_template(
        self,
        dest: Path,
        kit_comercial: bool = False,
        validate_plugin: bool = False,
        blocklist_path: Path | None = None,
        force: bool = False,
    ) -> tuple[int, dict[str, Any]]:
        """Exporta Core Publico (Starter Kit + Plugin Agy) ou recorte --kit-comercial com portao fail-closed."""
        pkg_src = self.root / "public-package"
        if not pkg_src.is_dir():
            return 1, {"erro": f"diretorio fonte public-package nao encontrado em {self.root}"}

        dest_res = dest.resolve()
        if dest_res.exists() and any(dest_res.iterdir()):
            if not force:
                return 1, {"erro": f"destino nao vazio: {dest_res} (use --force para sobrescrever)"}
            shutil.rmtree(dest_res)
        dest_res.mkdir(parents=True, exist_ok=True)

        if kit_comercial:
            kit_src = pkg_src / "kit-comercial"
            if not kit_src.is_dir():
                return 1, {"erro": "public-package/kit-comercial nao encontrado"}
            for item in kit_src.iterdir():
                if item.is_file():
                    shutil.copy2(item, dest_res / item.name)
                elif item.is_dir():
                    shutil.copytree(item, dest_res / item.name)
            ex_src = pkg_src / "exemplos-neutros"
            if ex_src.is_dir():
                shutil.copytree(ex_src, dest_res / "exemplos-neutros")
        else:
            # 1. Raiz do Plugin Nativo Agy + Docs + CI
            copias_dir = [
                (pkg_src / ".antigravity-plugin", dest_res / ".antigravity-plugin"),
                (pkg_src / ".github", dest_res / ".github"),
                (pkg_src / "assets", dest_res / "assets"),
                (pkg_src / "rules", dest_res / "rules"),
                (pkg_src / "docs", dest_res / "docs"),
                (pkg_src / "packs", dest_res / "packs"),
                (self.root / "agents", dest_res / "agents"),
                (self.root / "skills", dest_res / "skills"),
            ]
            for src_d, dst_d in copias_dir:
                if src_d.is_dir():
                    shutil.copytree(src_d, dst_d)

            copias_arq = [
                (pkg_src / "hooks.json", dest_res / "hooks.json"),
                (self.root / "assets" / "session-start-hook.py", dest_res / "scripts" / "session-start-hook.py"),
                (pkg_src / "README.md", dest_res / "README.md"),
                (pkg_src / "CONTRIBUTING.md", dest_res / "CONTRIBUTING.md"),
                (pkg_src / "LICENSE", dest_res / "LICENSE"),
                (self.root / "templates" / "gitignore.tmpl", dest_res / ".gitignore"),
            ]
            for src_f, dst_f in copias_arq:
                if src_f.is_file():
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)

            # 2. Distribuicao 1: starter-kit/
            sk_bin = dest_res / "starter-kit" / "bin"
            sk_bin.mkdir(parents=True, exist_ok=True)
            for src_b, dst_nome in (
                ("brain.py", "brain.py"),
                ("tema_visual.py", "tema_visual.py"),
                ("session-start.py", "session-start.py"),
                ("session-start-hook.py", "session-start-hook.py"),
                ("hooks.json", "hooks.json"),
                ("brain-config.json", "brain-config.example.json"),
            ):
                p_b = self.root / "assets" / src_b
                if p_b.is_file():
                    shutil.copy2(p_b, sk_bin / dst_nome)
            if (self.root / "templates").is_dir():
                shutil.copytree(self.root / "templates", dest_res / "starter-kit" / "templates")
            if (pkg_src / "exemplos-neutros").is_dir():
                shutil.copytree(pkg_src / "exemplos-neutros", dest_res / "starter-kit" / "exemplos-neutros")

            # Trava anti-sombreamento: zero AGENTS.md na raiz do repo publico
            if (dest_res / "AGENTS.md").exists():
                return 1, {"erro": "AGENTS.md proibido na raiz do pacote publico"}

        # 3. Portao obrigatorio fail-closed: doctor --audit-public
        bl_efetiva = blocklist_path
        if bl_efetiva is None:
            cand_bl = self.root / ".tmp" / "private-audit-blocklist.json"
            if cand_bl.is_file():
                bl_efetiva = cand_bl

        auditor = Brain(root=dest_res, config_path=self.config_path, silent_missing=True)
        rep_aud = auditor.doctor(audit_public=True, blocklist_path=bl_efetiva)
        violacoes = rep_aud["problemas"].get("violacao_auditoria_publica", [])
        if violacoes:
            return 1, {
                "erro": "exportacao abortada pelo portao --audit-public (fail-closed)",
                "destino": str(dest_res),
                "violacoes": violacoes,
            }

        # 4. Validacao nativa opcional via CLI agy
        plugin_status = "nao_solicitada"
        plugin_saida = ""
        if validate_plugin and not kit_comercial:
            agy_bin = shutil.which("agy")
            if not agy_bin:
                plugin_status = "agy_nao_encontrado_no_path"
            else:
                res_agy = subprocess.run(
                    [agy_bin, "plugin", "validate", "--strict", str(dest_res)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=30,
                )
                plugin_saida = (res_agy.stdout or "") + (res_agy.stderr or "")
                if res_agy.returncode != 0:
                    return 1, {
                        "erro": "agy plugin validate --strict falhou",
                        "destino": str(dest_res),
                        "agy_output": plugin_saida.strip(),
                    }
                plugin_status = "aprovado_strict"

        arquivos_gerados = sum(1 for p in dest_res.rglob("*") if p.is_file())
        return 0, {
            "destino": str(dest_res),
            "modo": "kit_comercial" if kit_comercial else "core_publico_duplo",
            "arquivos_exportados": arquivos_gerados,
            "audit_public_violacoes": 0,
            "plugin_validate": plugin_status,
            "agy_output": plugin_saida.strip(),
        }

    # ------------------------------------------------------------------- bench

    def bench(self) -> int:
        chars_por_token = 4
        perguntas = self.cfg.get("bench_perguntas") or []
        if not perguntas:
            print("bench_perguntas esta vazio em brain-config.json.")
            print("preencha com as perguntas reais do teste de aceitacao, no formato")
            print('  [{"pergunta": "...", "termos": ["a", "b"]}]')
            return 1
        todas = self.notas()
        textos = {p: p.read_text(encoding="utf-8", errors="replace") for p in todas}
        total = sum(len(t) for t in textos.values()) // chars_por_token

        indices = [
            p
            for p in todas
            if p.name == self.roteador_nome or p.stem == p.parent.name or p.name == "CONVENCOES.md"
        ]
        tk_indice = sum(len(textos[p]) for p in indices) // chars_por_token

        print(f"Corpus inteiro: ~{total:,} tokens em {len(todas)} notas")
        print(
            f"Camada de indice (roteadores + indices + hubs): ~{tk_indice:,} tokens "
            f"em {len(indices)} arquivos\n"
        )
        print(f"{'pergunta':<52}{'ingenuo':>10}{'indice':>10}{'ganho':>9}")
        print("-" * 81)

        soma_i = soma_c = 0
        for q in perguntas:
            termos = [sem_acento(t.lower()) for t in q["termos"]]
            cand = [p for p, t in textos.items() if any(x in sem_acento(t.lower()) for x in termos)]
            tk_ing = sum(len(textos[p]) for p in cand) // chars_por_token
            melhor = max(
                cand,
                key=lambda p: sum(sem_acento(p.as_posix().lower()).count(x) for x in termos),
                default=None,
            )
            tk_com = tk_indice + ((len(textos[melhor]) // chars_por_token) if melhor else 0)
            soma_i += tk_ing
            soma_c += tk_com
            g = (tk_ing / tk_com) if tk_com else 0
            print(f"{recorta(q['pergunta'], 50):<52}{tk_ing:>10,}{tk_com:>10,}{g:>8.1f}x")

        print("-" * 81)
        print(f"{'TOTAL':<52}{soma_i:>10,}{soma_c:>10,}{(soma_i / soma_c if soma_c else 0):>8.1f}x")
        print("\nLeitura: 'ingenuo' abre toda nota que menciona os termos; 'indice' carrega a")
        print("camada de indice uma vez e abre uma nota. O ganho depende de a camada de indice")
        print("estar verdadeira, que e o que `doctor` garante.")
        return 0


def imprime_doctor(rep: dict[str, Any]) -> None:
    print(f"OS: {rep['notas']} notas, {rep['links_entrada']} links de entrada resolvidos")
    probs = rep["problemas"]
    if not probs:
        print("\nsem problemas. o OS esta honesto.")
        return
    print(f"\n{rep['total_problemas']} ponto(s) de atencao\n")
    for k, itens in sorted(probs.items(), key=lambda x: -len(x[1])):
        print(f"## {ROTULO.get(k, k)} ({len(itens)})")
        for it in itens[:15]:
            print(
                "   - "
                + (it if isinstance(it, str) else "  ".join(f"{a}={b}" for a, b in it.items()))
            )
        if len(itens) > 15:
            print(f"   ... e {len(itens) - 15} outro(s)")
        print()
    print("conserto mecanico: python bin/brain.py indexar")
    print("o resto exige julgamento: leve para uma varredura de manutencao")


# ------------------------------------------------------------------------- cli


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="brain.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--root", help="diretorio raiz do OS (padrao: pasta pai de bin/)")
    ap.add_argument("--config", help="caminho explicito para brain-config.json")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("doctor", help="diagnostico do OS, sem escrever nada")
    d.add_argument("--json", action="store_true")
    d.add_argument("--strict", action="store_true", help="sai com codigo 1 se houver qualquer problema")
    d.add_argument("--fail-on", help="lista separada por virgula de categorias que retornam codigo 1")
    d.add_argument("--audit-public", action="store_true", help="ativa auditoria publica anti-vazamento (fail-closed)")
    d.add_argument("--blocklist", help="arquivo JSON local com termos privados bloqueados para --audit-public")

    i = sub.add_parser("indexar", help="regenera os blocos AUTO dos indices")
    i.add_argument("--check", action="store_true", help="so avisa o que esta defasado")

    n = sub.add_parser("nota", help="cria nota com frontmatter valido e fecha o indice")
    n.add_argument("--pasta", required=True)
    n.add_argument("--tipo", required=True)
    n.add_argument("--titulo", required=True)
    n.add_argument("--datado", action="store_true")
    n.add_argument("--data")
    n.add_argument("--entidade")
    n.add_argument("--area")
    n.add_argument("--tags")
    n.add_argument("--resumo")
    n.add_argument("--relacionados")
    n.add_argument("--corpo", default="", help="texto, ou - para ler do stdin")

    arq = sub.add_parser("arquivar", help="arquiva uma entidade ativa em _arquivados e atualiza status")
    arq.add_argument("colecao", help="pasta da colecao (ex.: disciplinas, concursos, projetos)")
    arq.add_argument("nome", help="nome da pasta da entidade")

    ref = sub.add_parser("refatorar-links", help="varre e opcionalmente atualiza links apos renomeacao")
    ref.add_argument("--de", required=True, dest="antigo", help="nome ou caminho antigo")
    ref.add_argument("--para", required=True, dest="novo", help="nome ou caminho novo")
    ref.add_argument("--apply", action="store_true", help="aplica as substituicoes (padrao: dry-run)")

    ank = sub.add_parser("anki-export", help="valida flashcards atomicos e exporta TSV pronto para Anki")
    ank.add_argument("caminho", help="arquivo ou pasta contendo blocos de flashcards")
    ank.add_argument("--out", help="arquivo de saida (padrao: .tmp/anki-AAAA-MM-DD.tsv)")
    ank.add_argument("--sep", default="\t", help="separador de colunas (padrao: TAB)")
    ank.add_argument("--tag-erro-confiante", action="store_true", help="aplica tag erro-confiante aos cards exportados")
    ank.add_argument("--strict", action="store_true", help="falha em avisos de atomicidade (>220 chars) ou negrito **")
    ank.add_argument("--json", action="store_true")

    cob = sub.add_parser("cobertura-edital", help="calcula cobertura ponderada por pontos, Wilson 95%% e resumo semanal")
    cob.add_argument("concurso", nargs="?", help="slug do concurso especifico (opcional)")
    cob.add_argument("--semanal", action="store_true", help="inclui sintese semanal Fio da Memoria (c)")
    cob.add_argument("--json", action="store_true")

    sim = sub.add_parser("simular-edital", help="calcula ROI de migracao multi-edital por pontos dominados vs ineditos")
    sim.add_argument("concurso", help="slug do concurso candidato em concursos/")
    sim.add_argument("--json", action="store_true")

    imp = sub.add_parser("importar-telemetria", help="importa CSV/JSON agnostico de questoes calculando Wilson 95%%")
    imp.add_argument("arquivo", help="caminho do CSV ou JSON exportado")
    imp.add_argument("--disciplina", help="filtra por slug de disciplina")
    imp.add_argument("--procedencia", choices=["estudo", "diagnostico"], default="estudo")
    imp.add_argument("--json", action="store_true")

    exp = sub.add_parser("export-template", help="exporta Core Publico (Starter Kit + Plugin Agy) ou --kit-comercial com auditoria fail-closed")
    exp.add_argument("--dest", required=True, help="diretorio de destino para exportacao")
    exp.add_argument("--kit-comercial", action="store_true", help="exporta apenas o recorte sanitizado do Kit Digital comercializavel")
    exp.add_argument("--validate-plugin", action="store_true", help="executa agy plugin validate --strict no destino")
    exp.add_argument("--blocklist", help="arquivo JSON local com termos privados bloqueados")
    exp.add_argument("--force", action="store_true", help="permite sobrescrever diretorio de destino nao vazio")
    exp.add_argument("--json", action="store_true")

    sub.add_parser("bench", help="tokens do caminho ingenuo vs caminho do indice")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else DEFAULT_ROOT
    cfg_path = Path(a.config).resolve() if a.config else None
    brain = Brain(root=root, config_path=cfg_path)

    if a.cmd == "doctor":
        bl_path = Path(a.blocklist).resolve() if a.blocklist else None
        rep = brain.doctor(audit_public=a.audit_public, blocklist_path=bl_path)
        if a.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            imprime_doctor(rep)
        if a.audit_public and rep["problemas"].get("violacao_auditoria_publica"):
            return 1
        if a.strict and rep["total_problemas"] > 0:
            return 1
        if a.fail_on:
            cats = {c.strip() for c in a.fail_on.split(",") if c.strip()}
            if any(rep["problemas"].get(c) for c in cats):
                return 1
        return 0

    if a.cmd == "indexar":
        if a.check:
            defasados = []
            for c, k, novo in brain.blocos_esperados():
                m = re.search(RE_AUTO.format(k=re.escape(k)), c.read_text(encoding="utf-8"), re.S)
                esperado = f"<!-- AUTO:{k} -->\n{novo}\n<!-- /AUTO:{k} -->"
                if (m.group(0) if m else None) != esperado:
                    defasados.append(c.relative_to(brain.root).as_posix())
            print("\n".join(defasados) if defasados else "indices em dia.")
            return 1 if defasados else 0
        brain.indexar()
        return 0

    if a.cmd == "nota":
        return brain.cria_nota(a)

    if a.cmd == "arquivar":
        return brain.arquivar(a.colecao, a.nome)

    if a.cmd == "refatorar-links":
        return brain.refatorar_links(a.antigo, a.novo, aplicar=a.apply)

    if a.cmd == "anki-export":
        out_p = Path(a.out) if a.out else None
        sep_val = "\t" if a.sep in ("\\t", "tab", "\t") else a.sep
        rc, rep = brain.anki_export(
            Path(a.caminho),
            out=out_p,
            sep=sep_val,
            tag_erro_confiante=a.tag_erro_confiante,
            strict=a.strict,
        )
        if a.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            if rc != 0:
                print("anki-export falhou:", rep.get("erro") or f"{len(rep.get('erros', []))} erro(s)", file=sys.stderr)
                for e in rep.get("erros") or []:
                    print("  -", e, file=sys.stderr)
            else:
                print(
                    f"exportado: {rep['arquivo_saida']} ({rep['cards_exportados']} card(s), "
                    f"{rep['cards_erro_confiante']} erro-confiante, sep={rep['separador']})"
                )
                for av in rep.get("avisos") or []:
                    print("  aviso:", av)
        return rc

    if a.cmd == "cobertura-edital":
        rep = brain.cobertura_edital(concurso_slug=a.concurso, semanal=a.semanal)
        if a.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            for c in rep["concursos"]:
                if "lacuna" in c:
                    print(f"[{c['concurso']}] lacuna: {c['lacuna']}")
                    continue
                pront = (
                    f"{c['prontidao_estudo_pct']:.1f}% [IC 95%: {c['wilson_inf']:.1f}% a {c['wilson_sup']:.1f}%]"
                    if c["prontidao_estudo_pct"] is not None
                    else "sem dados de estudo"
                )
                aviso_n = " (amostra pequena)" if c["amostra_pequena"] else ""
                print(
                    f"[{c['concurso']}] cobertura ponderada ({c['metodo_ponderacao']}): "
                    f"{c['cobertura_ponderada_pct']:.1f}% | prontidao estudo: {pront} "
                    f"(N={c['n_total_estudo']}{aviso_n} | diag N={c['n_total_diagnostico']})"
                )
                for al in c.get("alertas_cobertura_parcial") or []:
                    print(f"  aviso parcial: {al}")
            if rep.get("semanal"):
                sem = rep["semanal"]
                print(f"\nSemanal ({sem['janela_inicio']} a {sem['janela_fim']}):")
                print("  tocadas:", ", ".join(sem["disciplinas_tocadas_semana"]) or "(nenhuma)")
                print("  dominadas:", ", ".join(x["disciplina"] for x in sem["disciplinas_dominadas"]) or "(nenhuma)")
                print("  top para rever:", ", ".join(x["disciplina"] for x in sem["top_para_rever"]) or "(nenhuma)")
        return 0

    if a.cmd == "simular-edital":
        rc, rep = brain.simular_edital(a.concurso)
        if a.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            if rc != 0:
                print("simular-edital falhou:", rep.get("erro"), file=sys.stderr)
            else:
                print(
                    f"[{rep['concurso']}] ({rep['metodo_ponderacao']}) "
                    f"dominados: {rep['pct_pontos_dominados']:.1f}% | "
                    f"em construcao: {rep['pct_pontos_em_construcao']:.1f}% | "
                    f"ineditos: {rep['pct_pontos_ineditos']:.1f}%"
                )
                if rep["disciplinas_ineditas"]:
                    print("  ineditas:", ", ".join(rep["disciplinas_ineditas"]))
                if rep["disciplinas_com_subconjunto_parcial"]:
                    print("  cobertura parcial (0.5):", ", ".join(rep["disciplinas_com_subconjunto_parcial"]))
        return rc

    if a.cmd == "importar-telemetria":
        rc, rep = brain.importar_telemetria(
            Path(a.arquivo),
            disciplina_filtro=a.disciplina,
            procedencia=a.procedencia,
        )
        if a.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            if rc != 0:
                print("importar-telemetria falhou:", rep.get("erro"), file=sys.stderr)
            else:
                for d in rep["disciplinas"]:
                    print(f"## {d['disciplina']}\n{d['bloco_markdown']}\n")
        return rc

    if a.cmd == "export-template":
        bl_p = Path(a.blocklist).resolve() if a.blocklist else None
        rc, rep = brain.export_template(
            dest=Path(a.dest),
            kit_comercial=a.kit_comercial,
            validate_plugin=a.validate_plugin,
            blocklist_path=bl_p,
            force=a.force,
        )
        if a.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            if rc != 0:
                print("export-template falhou:", rep.get("erro"), file=sys.stderr)
                for v in rep.get("violacoes") or []:
                    print("  -", v, file=sys.stderr)
                if rep.get("agy_output"):
                    print(rep["agy_output"], file=sys.stderr)
            else:
                print(
                    f"exportado ({rep['modo']}): {rep['destino']} "
                    f"({rep['arquivos_exportados']} arquivo(s) · audit_public=0 · plugin={rep['plugin_validate']})"
                )
        return rc

    if a.cmd == "bench":
        return brain.bench()

    return 1


if __name__ == "__main__":
    sys.exit(main())
