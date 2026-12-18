#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 03 — Conferência de Documentos
(Setor Público).

NÃO importa o código do agente. Recalcula faltantes (exigidos −
apresentados, na ordem oficial) de demandas.csv + servicos.csv e confere
relatorio_conferencia.md e o gabarito. Demanda sem identificação não é
conferida. Repetibilidade; falha limpa sem demandas.csv.

Uso: python3 validacao/validar_agente_03.py [--dados PASTA]
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

FALHAS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        FALHAS.append(msg)


def ler_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def docs(texto):
    return [d.strip() for d in (texto or "").split(";") if d.strip()]


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    rel = base / "agentes" / "saidas" / "relatorio_conferencia.md"
    if not rel.exists():
        print("relatorio_conferencia.md não existe — rode o Agente 03 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    servicos = {l["servico_id"]: l for l in ler_csv(dados / "servicos.csv")}
    demandas = ler_csv(dados / "demandas.csv")

    esperado = {}
    for l in demandas:
        if not l["servico_id"]:
            continue
        exigidos = docs(servicos[l["servico_id"]]["documentos_exigidos"])
        apresentados = docs(l["documentos_apresentados"])
        esperado[l["demanda_id"]] = [d for d in exigidos if d not in apresentados]

    linhas = {}
    for l in texto.splitlines():
        if l.startswith("| D"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) == 5 and c[0] != "Demanda":
                linhas[c[0]] = c
    ok(set(linhas) == set(esperado),
       f"conferidas == demandas identificadas ({len(linhas)})")
    for did, falt in sorted(esperado.items()):
        if did not in linhas:
            continue
        c = linhas[did]
        resultado = "COMPLETA" if not falt else "INCOMPLETA"
        falt_rel = [] if c[4] == "—" else [x.strip() for x in c[4].split(",")]
        ok(c[3] == resultado and falt_rel == falt,
           f"{did}: {resultado}, faltantes {falt_rel} == recálculo")
    ok({d for d, f in esperado.items() if not f} == set(gab["completas"]),
       "completas == gabarito")
    ok({d: f for d, f in esperado.items() if f} == gab["faltantes"],
       "faltantes == gabarito")
    ok("D04" not in linhas, "D04 (sem identificação) não é conferida")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_03_conferencia.py"
        r1, r2 = tmp / "c1.md", tmp / "c2.md"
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
            if f.name != "demandas.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "demandas.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem demandas.csv -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
