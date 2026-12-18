#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente dos Agentes 02 e 03 — Triagem e Conferência
(Setor Público). (Um validador por agente: este arquivo valida o 02;
o do 03 é validar_agente_03.py.)

NÃO importa o código do agente. Confere relatorio_triagem.md contra
demandas.csv + servicos.csv e o gabarito: setor por demanda, resumo por
setor e lista de sem identificação. Repetibilidade; falha limpa.

Uso: python3 validacao/validar_agente_02.py [--dados PASTA]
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


def secao(texto, titulo):
    if titulo not in texto:
        return ""
    return texto.split(titulo, 1)[1].split("\n## ", 1)[0]


def linhas(sec):
    out = []
    for l in sec.splitlines():
        if l.startswith("|") and "---" not in l:
            out.append([c.strip() for c in l.strip().strip("|").split("|")])
    return out


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    rel = base / "agentes" / "saidas" / "relatorio_triagem.md"
    if not rel.exists():
        print("relatorio_triagem.md não existe — rode o Agente 02 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    servicos = {l["servico_id"]: l for l in ler_csv(dados / "servicos.csv")}
    demandas = ler_csv(dados / "demandas.csv")

    triadas = {c[0]: c[3] for c in linhas(secao(texto, "## Demandas direcionadas"))
               if c[0] != "Demanda"}
    esperado = {l["demanda_id"]: servicos[l["servico_id"]]["setor_responsavel"]
                for l in demandas if l["servico_id"]}
    ok(triadas == esperado == gab["triagem_setor"],
       f"direcionamento por demanda == catálogo e gabarito ({len(triadas)})")
    sem = [c[0] for c in linhas(secao(texto, "## Sem identificação"))
           if c[0] != "Demanda"]
    ok(sem == gab["sem_identificacao"], f"sem identificação == gabarito ({sem})")
    resumo = {c[0]: int(c[1]) for c in linhas(secao(texto, "## Resumo por setor"))
              if c[0] != "Setor"}
    contagem = {}
    for setor in esperado.values():
        contagem[setor] = contagem.get(setor, 0) + 1
    ok(resumo == contagem, "resumo por setor confere com as demandas direcionadas")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_02_triagem.py"
        r1, r2 = tmp / "t1.md", tmp / "t2.md"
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
