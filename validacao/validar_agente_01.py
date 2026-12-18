#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 01 — Prazos e Alertas (Setor Público).

NÃO importa o código do agente. Recalcula vencidos/vencendo/parados de
protocolos.csv (referência = maior data de abertura/movimentação;
concluídos fora) e confere relatorio_prazos.md e o gabarito.
Repetibilidade; falha limpa sem protocolos.csv.

Uso: python3 validacao/validar_agente_01.py [--dados PASTA]
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

FALHAS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        FALHAS.append(msg)


def ler_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def secao(texto, titulo):
    if titulo not in texto:
        return ""
    return texto.split(titulo, 1)[1].split("\n## ", 1)[0]


def protocolos_da_secao(sec):
    out = []
    for l in sec.splitlines():
        if l.startswith("| PRT"):
            out.append([c.strip() for c in l.strip().strip("|").split("|")][0])
    return out


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    rel = base / "agentes" / "saidas" / "relatorio_prazos.md"
    if not rel.exists():
        print("relatorio_prazos.md não existe — rode o Agente 01 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    prots = ler_csv(dados / "protocolos.csv")
    referencia = max(max(date.fromisoformat(l["data_abertura"]),
                         date.fromisoformat(l["ultima_movimentacao"]))
                     for l in prots)
    ativos = [l for l in prots if l["status"] != "concluido"]
    venc = sorted(l["protocolo"] for l in ativos
                  if date.fromisoformat(l["data_limite"]) < referencia)
    vndo = sorted(l["protocolo"] for l in ativos
                  if referencia <= date.fromisoformat(l["data_limite"])
                  and (date.fromisoformat(l["data_limite"]) - referencia).days <= 3)
    par = sorted(l["protocolo"] for l in ativos
                 if (referencia - date.fromisoformat(l["ultima_movimentacao"])).days >= 10)

    ok(sorted(protocolos_da_secao(secao(texto, "## Prazos vencidos"))) == venc == gab["vencidos"],
       f"vencidos == recálculo e gabarito ({venc})")
    ok(sorted(protocolos_da_secao(secao(texto, "## Prazos vencendo"))) == vndo == gab["vencendo"],
       f"vencendo == recálculo e gabarito ({vndo})")
    ok(sorted(protocolos_da_secao(secao(texto, "## Processos parados"))) == par == gab["parados"],
       f"parados == recálculo e gabarito ({par})")
    ok("PRT-1006" not in texto.split("## Prazos vencidos")[1],
       "concluído (PRT-1006) fora das listas de críticos")
    ok(f"Protocolos ativos: {len(ativos)}" in texto, "total de ativos confere")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_01_prazos.py"
        r1, r2 = tmp / "p1.md", tmp / "p2.md"
        for destino in (r1, r2):
            res = subprocess.run([sys.executable, str(agente), "--dados", str(dados),
                                  "--saida", str(destino)],
                                 capture_output=True, text=True)
            if res.returncode != 0:
                ok(False, f"agente rodou na repetibilidade ({res.stderr.strip()})")
                break
        else:
            ok(r1.read_bytes() == r2.read_bytes(), "repetibilidade: idênticas")
        copia = tmp / "dados"
        copia.mkdir()
        for f in dados.iterdir():
            if f.name != "protocolos.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "protocolos.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem protocolos.csv -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
