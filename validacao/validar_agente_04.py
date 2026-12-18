#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 04 — Protocolo (Setor Público).

NÃO importa o código do agente. Confere relatorio_protocolos.md contra
o relatório do Agente 03, aprovacao_protocolo.csv e servicos.csv:
protocolos == demandas completas APROVADAS, numeração sequencial
PROT-<ano>-NNN por demanda crescente, prazo == referência + prazo do
catálogo; recusadas == seção; incompletas citadas; e a fronteira: sem
aprovação o agente para (exit 2, sem relatório).

Uso: python3 validacao/validar_agente_04.py [--dados PASTA]
"""

import argparse
import csv
import re
import subprocess
import sys
import tempfile
from datetime import date, timedelta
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
    saidas = base / "agentes" / "saidas"
    rel = saidas / "relatorio_protocolos.md"
    if not rel.exists():
        print("relatorio_protocolos.md não existe — rode o Agente 04 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    conf = (saidas / "relatorio_conferencia.md").read_text(encoding="utf-8")
    completas = {c[0]: c for c in linhas(secao(conf, "## Resultado por demanda"))
                 if c[0] != "Demanda" and c[3] == "COMPLETA"}
    incompletas = {c[0] for c in linhas(secao(conf, "## Resultado por demanda"))
                   if c[0] != "Demanda" and c[3] == "INCOMPLETA"}
    aprovacao = {l["demanda_id"]: l for l in ler_csv(dados / "aprovacao_protocolo.csv")}
    ok(set(aprovacao) == set(completas),
       "aprovação cobre exatamente as demandas completas")
    servicos = {l["nome"]: int(l["prazo_resposta_dias"])
                for l in ler_csv(dados / "servicos.csv")}
    referencia = date(2026, 12, 17)

    prots = {c[1]: c for c in linhas(secao(texto, "## Protocolos gerados"))
             if c[0].startswith("PROT-")}
    aprovadas = sorted(d for d, a in aprovacao.items() if a["decisao"] == "APROVADO")
    ok(sorted(prots) == aprovadas,
       f"protocoladas == completas aprovadas ({aprovadas})")
    for i, did in enumerate(aprovadas, 1):
        if did not in prots:
            continue
        c = prots[did]
        numero_esp = f"PROT-{referencia.year}-{i:03d}"
        prazo = servicos[completas[did][1]]
        data_esp = (referencia + timedelta(days=prazo)).strftime("%d/%m/%Y")
        ok(c[0] == numero_esp and c[4].startswith(data_esp),
           f"{did}: número {c[0]} == {numero_esp}; prazo {data_esp} ({prazo} dias)")
    recusadas = {c[0] for c in linhas(secao(texto, "## Demandas não protocoladas"))
                 if c[0] != "Demanda"}
    ok(recusadas == {d for d, a in aprovacao.items() if a["decisao"] == "RECUSADO"},
       f"recusadas == decisões RECUSADO ({sorted(recusadas)})")
    ok(all(d in texto for d in incompletas),
       "incompletas citadas como pendências (não protocoladas)")
    ok("Protocolizar não é aprovar o pedido" in texto,
       "fronteira declarada (protocolar não é aprovar o mérito)")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        copia = tmp / "dados"
        copia.mkdir()
        for f in dados.iterdir():
            if f.name != "aprovacao_protocolo.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        agente = base / "agentes" / "agente_04_protocolo.py"
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "aprovacao_protocolo.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem aprovação -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
