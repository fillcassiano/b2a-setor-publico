#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 06 — Coordenador (Setor Público).

NÃO importa o código do agente. Extrai os números dos 5 relatórios-fonte
de forma independente e confere o relatorio_do_dia.md, incluindo os
fechamentos entre elos. Falha limpa com a pasta de saídas vazia.

Uso: python3 validacao/validar_agente_06.py
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

FALHAS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        FALHAS.append(msg)


def num(texto, padrao):
    m = re.search(padrao, texto)
    return int(m.group(1)) if m else None


def main():
    base = Path(__file__).resolve().parent.parent
    saidas = base / "agentes" / "saidas"
    rel = saidas / "relatorio_do_dia.md"
    if not rel.exists():
        print("relatorio_do_dia.md não existe — rode o Agente 06 antes.")
        return 1
    resumo = rel.read_text(encoding="utf-8")
    prz = (saidas / "relatorio_prazos.md").read_text(encoding="utf-8")
    tri = (saidas / "relatorio_triagem.md").read_text(encoding="utf-8")
    con = (saidas / "relatorio_conferencia.md").read_text(encoding="utf-8")
    pro = (saidas / "relatorio_protocolos.md").read_text(encoding="utf-8")
    ate = (saidas / "relatorio_atendimento.md").read_text(encoding="utf-8")

    pares = [
        ("ativos", num(prz, r"Protocolos ativos: (\d+)"),
         num(resumo, r"Protocolos ativos: (\d+)")),
        ("vencidos", num(prz, r"Vencidos: (\d+)"),
         num(resumo, r"vencidos (\d+) ·")),
        ("parados", num(prz, r"Parados: (\d+)"),
         num(resumo, r"· parados (\d+)")),
        ("demandas", num(tri, r"Demandas: (\d+)"),
         num(resumo, r"Demandas novas: (\d+)")),
        ("completas", num(con, r"Completas: (\d+)"),
         num(resumo, r"· (\d+) completas ·")),
        ("gerados", num(pro, r"Protocolos gerados: (\d+)"),
         num(resumo, r"Protocolos gerados \(rascunho\): (\d+)")),
        ("consultas", num(ate, r"Consultas simuladas: (\d+)"),
         num(resumo, r"Atendimento digital: (\d+) consultas")),
        ("encaminhadas", num(ate, r"Encaminhadas para humano: (\d+)"),
         num(resumo, r"· (\d+) encaminhadas")),
    ]
    for rotulo, fonte, no_resumo in pares:
        ok(fonte is not None and fonte == no_resumo,
           f"{rotulo}: fonte {fonte} == resumo {no_resumo}")
    ok(num(tri, r"Direcionadas: (\d+)") == num(con, r"Demandas conferidas: (\d+)"),
       "fechamento Ag.02 x Ag.03 confere")
    ok(num(pro, r"Protocolos gerados: (\d+)") + num(pro, r"Recusadas: (\d+)")
       == num(con, r"Completas: (\d+)"),
       "fechamento Ag.03 x Ag.04 confere")
    ok("nenhuma decisão de mérito" in resumo,
       "fronteira declarada (resumo sem decisão de mérito)")

    with tempfile.TemporaryDirectory() as tmp:
        vazia = Path(tmp) / "saidas"
        vazia.mkdir()
        agente = base / "agentes" / "agente_06_orquestrador.py"
        res = subprocess.run([sys.executable, str(agente), "--saidas", str(vazia),
                              "--saida", str(Path(tmp) / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "relatorio_prazos.md" in res.stderr
           and not (Path(tmp) / "x.md").exists(),
           "falha limpa: pasta vazia -> exit 2 nomeando o relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
