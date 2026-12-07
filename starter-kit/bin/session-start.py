#!/usr/bin/env python3
"""Script de inicio de sessao portavel (Windows/macOS/Linux) para o Antigravity (Agy).

Injeta contexto enxuto no comeco do trabalho (custo zero de LLM):
  1. Prioridades atuais (sem a secao 'Nao fazer agora', ate 35 linhas)
  2. Pendencias do ultimo diario datado (ate 15 linhas)
  3. Contagem regressiva de prova ativa (<= 90 dias; destaque especial em Semana da Prova D-7..D-0)
  4. Disciplinas com revisao atrasada (> dias_defasagem_ok, ate 3, so se houver alerta)
  5. Saude do OS via bin/brain.py doctor --json (silencioso quando limpo; aviso visivel se falhar)

Modos de uso:
  - Terminal ou ritual /abrir:
      python bin/session-start.py
  - Hook nativo SessionStart (.agents/hooks.json via shim scripts/session-start-hook.py):
      python bin/session-start.py --hook
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

ROTULO: dict[str, str] = {
    "link_quebrado": "link quebrado",
    "wikilink_ambiguo": "wikilink ambiguo",
    "orfa": "nota orfa",
    "tipo_invalido": "tipo fora do enum",
    "sem_frontmatter": "sem frontmatter",
    "indice_defasado": "indice defasado",
    "estado_defasado": "estado compilado velho",
    "estado_incompleto": "estado compilado incompleto",
    "thread_sem_dono": "thread aberta sem dono ou data",
    "resumo_ausente": "item indexado sem frase util",
    "placeholder_pendente": "contexto por preencher",
    "referencia_fantasma": "roteador citando o que nao existe",
    "sem_elo_com_hub": "nota sem elo com o hub",
    "nome_datado_sem_assunto": "nome datado sem assunto",
    "entidade_fora_do_indice_canonico": "entidade fora do indice canonico",
    "skill_disciplina_incompleta": "skill de disciplina incompleta",
    "ascii_box_detectado": "caractere ASCII box-drawing detectado",
    "telemetria_sem_data": "telemetria ou meta sem data",
    "vigencia_normativa_vencida": "vigencia normativa vencida",
    "violacao_auditoria_publica": "violacao de auditoria publica",
    "dna_edital_inconsistente": "DnaConcurso do edital inconsistente",
    "citacao_ou_lacuna_invalida": "citacao [F-n] ou lacuna invalida",
    "norma_revogada_propagacao": "norma revogada com dependentes desatualizados",
    "amostra_pequena_nao_sinalizada": "amostra pequena (N < limite) sem sinalizacao",
}

NAO_ENTIDADE = {"_templates", "_arquivados", "directives", "_assets"}
MAX_LINHAS_PRIORIDADES = 35
MAX_LINHAS_PENDENCIAS = 15


def load_config(root: Path) -> dict[str, Any]:
    cfg_path = root / "bin" / "brain-config.json"
    if not cfg_path.is_file():
        return {}
    try:
        return json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def get_entidades_cfg(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    default_dias = int(cfg.get("dias_defasagem_ok", 14))
    entidades = cfg.get("entidades") or []
    if entidades:
        out: list[dict[str, Any]] = []
        for item in entidades:
            pasta = item.get("pasta")
            if not pasta:
                continue
            out.append(
                {
                    "pasta": pasta,
                    "label": item.get("label") or pasta.rstrip("s"),
                    "estado": item.get("estado") or "estado.md",
                    "exige_skill_disciplina": bool(item.get("exige_skill_disciplina", False)),
                    "dias_defasagem_ok": int(item.get("dias_defasagem_ok", default_dias)),
                }
            )
        return out
    ent_pasta = cfg.get("entidade_pasta")
    if ent_pasta:
        return [
            {
                "pasta": ent_pasta,
                "label": cfg.get("entidade_label") or "entidade",
                "estado": cfg.get("entidade_estado") or "estado.md",
                "exige_skill_disciplina": False,
                "dias_defasagem_ok": default_dias,
            }
        ]
    return []


def resolve_root(hook_payload: dict[str, Any] | None = None) -> Path:
    if hook_payload:
        cwd = hook_payload.get("cwd")
        if cwd and ((Path(cwd) / "bin" / "brain-config.json").exists() or (Path(cwd) / "bin" / "brain.py").exists()):
            return Path(cwd).resolve()
        for wp in hook_payload.get("workspacePaths") or []:
            if (Path(wp) / "bin" / "brain-config.json").exists() or (Path(wp) / "bin" / "brain.py").exists():
                return Path(wp).resolve()

    for env_key in ("AGY_PROJECT_DIR", "PROJECT_DIR"):
        val = os.environ.get(env_key)
        if val:
            return Path(val).resolve()

    script_dir = Path(__file__).resolve().parent
    if (script_dir / "brain.py").exists() or (script_dir / "brain-config.json").exists():
        return script_dir.parent
    if (script_dir.parent.parent / "bin" / "brain.py").exists():
        return script_dir.parent.parent

    return Path.cwd().resolve()


def read_prioridades(root: Path, cfg: dict[str, Any]) -> str:
    paths_cfg = cfg.get("paths") or {}
    rel_prio = paths_cfg.get("prioridades") or "memory/PRIORIDADES.md"
    parar_re = paths_cfg.get("parar_prioridades_em") or r"^##\s+N[aã]o fazer agora"

    path = root / rel_prio
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[str] = []
    started = False
    for line in lines:
        if not started and line.startswith("# "):
            started = True
        if started:
            # Break ANTES de append para nao vazar a linha '## Nao fazer agora'
            if re.match(parar_re, line, re.I):
                break
            out.append(line)
            if len(out) >= MAX_LINHAS_PRIORIDADES:
                break
    if not out:
        for line in lines[:MAX_LINHAS_PRIORIDADES]:
            if re.match(parar_re, line, re.I):
                break
            out.append(line)
    body = "\n".join(out).strip()
    return f"### Prioridades atuais ({rel_prio})\n{body}" if body else ""


def read_ultimo_diario(root: Path, cfg: dict[str, Any]) -> str:
    paths_cfg = cfg.get("paths") or {}
    rel_diario = paths_cfg.get("diario_dir") or "memory/diario"
    pend_re = paths_cfg.get("secao_pendencias") or r"^##\s+Pend"

    diario_dir = root / rel_diario
    if not diario_dir.is_dir():
        return ""
    dated = sorted(
        p
        for p in diario_dir.iterdir()
        if p.is_file() and re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", p.name)
    )
    if not dated:
        return ""
    ultimo = dated[-1]
    lines = ultimo.read_text(encoding="utf-8", errors="replace").splitlines()
    pend: list[str] = []
    in_pend = False
    for line in lines:
        if re.match(pend_re, line, re.I):
            in_pend = True
        elif in_pend and line.startswith("## "):
            break
        if in_pend:
            pend.append(line)
            if len(pend) >= MAX_LINHAS_PENDENCIAS:
                break
    if not pend:
        return ""
    body = "\n".join(pend).strip()
    return f"### Onde parei, ultimo diario ({ultimo.stem})\n{body}"


def _extrai_campo_data(txt: str, campo: str) -> str | None:
    m = re.search(rf"^{campo}\s*:\s*[\"']?(\d{{4}}-\d{{2}}-\d{{2}})[\"']?", txt, re.M | re.I)
    return m.group(1) if m else None


def _extrai_status(txt: str) -> str:
    m = re.search(r"^status\s*:\s*[\"']?([a-zA-Z0-9_-]+)[\"']?", txt, re.M | re.I)
    return m.group(1).lower() if m else "ativo"


def read_provas_ativas(root: Path, cfg: dict[str, Any], hoje: date | None = None) -> str:
    hoje_ref = hoje or date.today()
    entidades = get_entidades_cfg(cfg)
    linhas: list[str] = []

    for col in entidades:
        if col["label"] != "concurso" and col["pasta"] != "concursos":
            continue
        base = root / col["pasta"]
        if not base.is_dir():
            continue
        for ent in sorted(base.iterdir()):
            if not ent.is_dir() or ent.name in NAO_ENTIDADE or ent.name.startswith("."):
                continue
            data_str: str | None = None
            status = "ativo"
            for arq_nome in (col["estado"], "edital.md"):
                arq = ent / arq_nome
                if not arq.is_file():
                    continue
                txt = arq.read_text(encoding="utf-8", errors="replace")
                if arq_nome == col["estado"]:
                    status = _extrai_status(txt)
                if not data_str:
                    data_str = _extrai_campo_data(txt, "data_prova")
            if status != "ativo" or not data_str:
                continue
            try:
                delta = (date.fromisoformat(data_str) - hoje_ref).days
            except ValueError:
                continue
            if 0 <= delta <= 7:
                linhas.append(
                    f"- SEMANA DA PROVA ({ent.name}: D-{delta} · priorizar revisao e pontos fracos, zero teoria inedita)"
                )
            elif 8 <= delta <= 90:
                linhas.append(f"- Prova {ent.name}: D-{delta}")

    if not linhas:
        return ""
    return "### Radar de provas\n" + "\n".join(linhas)


def read_disciplinas_atrasadas(root: Path, cfg: dict[str, Any], hoje: date | None = None) -> str:
    hoje_ref = hoje or date.today()
    entidades = get_entidades_cfg(cfg)
    atrasadas: list[tuple[int, str, str]] = []

    for col in entidades:
        if not (col.get("exige_skill_disciplina") or col["label"] == "disciplina"):
            continue
        base = root / col["pasta"]
        if not base.is_dir():
            continue
        limite = int(col["dias_defasagem_ok"])
        for ent in sorted(base.iterdir()):
            if not ent.is_dir() or ent.name in NAO_ENTIDADE or ent.name.startswith("."):
                continue
            est = ent / col["estado"]
            if not est.is_file():
                continue
            txt = est.read_text(encoding="utf-8", errors="replace")
            if _extrai_status(txt) != "ativo":
                continue
            dt_str = _extrai_campo_data(txt, "atualizado")
            if not dt_str:
                continue
            try:
                dias = (hoje_ref - date.fromisoformat(dt_str)).days
            except ValueError:
                continue
            if dias > limite:
                atrasadas.append((dias, ent.name, dt_str))

    if not atrasadas:
        return ""
    atrasadas.sort(key=lambda x: (-x[0], x[1]))
    top3 = atrasadas[:3]
    linhas = [f"- {nome}: {dias} dias sem atualizacao (ultimo: {dt})" for dias, nome, dt in top3]
    return "### Disciplinas sem revisao recente\n" + "\n".join(linhas)


def read_doctor_alerts(root: Path) -> str:
    brain = root / "bin" / "brain.py"
    if not brain.is_file():
        return ""
    try:
        res = subprocess.run(
            [sys.executable, str(brain), "--root", str(root), "doctor", "--json"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
    except subprocess.TimeoutExpired:
        return "### OS: aviso tecnico\nAviso: brain.py doctor falhou (timeout > 15s). Rode manualmente: `python bin/brain.py doctor`"
    except OSError as exc:
        return f"### OS: aviso tecnico\nAviso: brain.py doctor falhou ({exc}). Rode manualmente: `python bin/brain.py doctor`"

    if res.returncode != 0:
        err_msg = (res.stderr or res.stdout or f"exit {res.returncode}").strip().splitlines()[0]
        return f"### OS: aviso tecnico\nAviso: brain.py doctor falhou ({err_msg}). Rode manualmente: `python bin/brain.py doctor`"
    if not res.stdout.strip():
        return "### OS: aviso tecnico\nAviso: brain.py doctor falhou (saida vazia). Rode manualmente: `python bin/brain.py doctor`"

    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError as exc:
        return f"### OS: aviso tecnico\nAviso: brain.py doctor falhou (JSON invalido: {exc.msg}). Rode manualmente: `python bin/brain.py doctor`"

    probs = data.get("problemas") or {}
    if not probs:
        return ""  # silencioso quando limpo (RN-29)

    lines = [f"### OS: {data.get('total_problemas', 0)} ponto(s) de atencao"]
    for k, v in sorted(probs.items(), key=lambda x: -len(x[1])):
        lines.append(f"- {ROTULO.get(k, k)}: {len(v)}")
    lines.append("Detalhe: `python bin/brain.py doctor` · conserto mecanico: `python bin/brain.py indexar`")
    return "\n".join(lines)


def build_context(root: Path, hoje: date | None = None) -> str:
    cfg = load_config(root)
    blocos = [
        read_prioridades(root, cfg),
        read_ultimo_diario(root, cfg),
        read_provas_ativas(root, cfg, hoje=hoje),
        read_disciplinas_atrasadas(root, cfg, hoje=hoje),
        read_doctor_alerts(root),
    ]
    return "\n\n".join(b for b in blocos if b).strip()


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    hook_mode = "--hook" in args
    root_override: Path | None = None
    if "--root" in args:
        idx = args.index("--root")
        if idx + 1 < len(args):
            root_override = Path(args[idx + 1]).resolve()

    payload: dict[str, Any] | None = None
    if hook_mode and not sys.stdin.isatty():
        try:
            raw = sys.stdin.read().strip()
            if raw:
                payload = json.loads(raw)
        except Exception:
            payload = None

    root = root_override or resolve_root(payload)
    context = build_context(root)

    if hook_mode:
        if not context:
            print("{}")
        else:
            print(
                json.dumps(
                    {
                        "injectSteps": [
                            {
                                "systemMessage": {
                                    "systemMessage": context,
                                }
                            }
                        ]
                    },
                    ensure_ascii=False,
                )
            )
        return 0

    if context:
        print(context)
    return 0


if __name__ == "__main__":
    sys.exit(main())
