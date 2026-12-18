#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 03 — Conferência Inicial de Documentos (Projeto Setor Público, B2A).

Missão (desenho do segmento, agente nº 9 do mapa): o cidadão descobre o
que falta NA HORA, não depois de semanas — para cada demanda triada
(Agente 02), confere se a documentação apresentada está completa
conforme a lista oficial do serviço e aponta o item faltante. Confere
COMPLETUDE, não julga mérito: documento presente não significa pedido
aprovado, e documento faltante não é indeferimento — é pendência.

Entradas (CSV, pasta dados/ por padrão):
  - demandas.csv   demanda_id, canal, servico_id, documentos_apresentados
                   (lista separada por ";"), data_entrada
  - servicos.csv   servico_id, nome, setor_responsavel,
                   documentos_exigidos (lista separada por ";"), ...

REGRAS:
  1) Faltantes = documentos_exigidos do serviço − documentos_apresentados
     da demanda, na ordem da lista oficial.
  2) Demanda sem serviço identificado (triagem humana) NÃO é conferida
     aqui — não há lista oficial para conferir sem serviço.
  3) Resultado por demanda: COMPLETA (pronta para protocolo, Agente 04)
     ou INCOMPLETA (com os faltantes nomeados, para o cidadão ser
     avisado com orientação clara).

O agente NÃO faz: não avalia o conteúdo nem a validade jurídica dos
documentos, não decide mérito, não indefere nada, não gera protocolo.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
serviço fora do catálogo -> PARA, nomeia arquivo/campo, sem relatório
parcial, código 2.

Saída: agentes/saidas/relatorio_conferencia.md
Uso: python3 agentes/agente_03_conferencia.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

COLUNAS_DEMANDAS = ["demanda_id", "canal", "servico_id",
                    "documentos_apresentados", "data_entrada"]
COLUNAS_SERVICOS = ["servico_id", "nome", "setor_responsavel",
                    "documentos_exigidos", "prazo_resposta_dias", "local"]


class FalhaDeEntrada(Exception):
    """Erro de entrada: o agente para e reporta, sem relatório parcial."""


def ler_csv(caminho: Path, colunas_obrigatorias: list, rotulo: str) -> list:
    if not caminho.exists():
        raise FalhaDeEntrada(f"arquivo de {rotulo} não encontrado: {caminho}")
    with caminho.open(newline="", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f)
        if leitor.fieldnames is None:
            raise FalhaDeEntrada(f"arquivo de {rotulo} vazio ou ilegível: {caminho}")
        faltando = [c for c in colunas_obrigatorias if c not in leitor.fieldnames]
        if faltando:
            raise FalhaDeEntrada(
                f"arquivo de {rotulo} ({caminho.name}): coluna(s) obrigatória(s) "
                f"ausente(s) ou renomeada(s): {', '.join(faltando)}")
        return list(leitor)


def lista_docs(texto):
    return [d.strip() for d in (texto or "").split(";") if d.strip()]


def gerar_relatorio(referencia, conferidas):
    completas = [c for c in conferidas if not c["faltantes"]]
    incompletas = [c for c in conferidas if c["faltantes"]]
    linhas = [
        "# Relatório de Conferência Inicial de Documentos",
        "",
        "**Prefeitura de Santa Clara (órgão fictício — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · Demandas "
        f"conferidas: {len(conferidas)} · Completas: {len(completas)} · "
        f"Incompletas: {len(incompletas)} · Agente 03 — Conferência de "
        f"Documentos",
        "",
        f"> {len(completas)} demandas com a documentação completa (prontas "
        f"para protocolo) e {len(incompletas)} com pendência — o cidadão é "
        f"avisado do item faltante na hora. Conferência é de completude, "
        f"não de mérito.",
        "",
        "## Resultado por demanda",
        "",
        "| Demanda | Serviço | Setor | Resultado | Documentos faltantes |",
        "|---|---|---|---|---|",
    ]
    for c in sorted(conferidas, key=lambda x: x["demanda_id"]):
        resultado = "COMPLETA" if not c["faltantes"] else "INCOMPLETA"
        falt = ", ".join(c["faltantes"]) if c["faltantes"] else "—"
        linhas.append(f"| {c['demanda_id']} | {c['servico']} | {c['setor']} | "
                      f"{resultado} | {falt} |")
    linhas += ["", "---",
               "Relatório gerado pelo Agente 03 a partir de demandas.csv e "
               "da lista oficial de documentos de servicos.csv. Documento "
               "completo não é pedido aprovado: a análise de mérito é do "
               "setor responsável."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 03 — Conferência de Documentos (Setor Público)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_conferencia.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        servicos = {l["servico_id"]: l for l in
                    ler_csv(dados / "servicos.csv", COLUNAS_SERVICOS, "serviços")}
        brutas = ler_csv(dados / "demandas.csv", COLUNAS_DEMANDAS, "demandas")
        if not brutas:
            raise FalhaDeEntrada("arquivo demandas.csv: nenhuma demanda")
        conferidas, entradas = [], []
        for l in brutas:
            did = (l["demanda_id"] or "").strip()
            if not did:
                raise FalhaDeEntrada("arquivo demandas.csv: linha sem demanda_id")
            try:
                entradas.append(date.fromisoformat((l["data_entrada"] or "").strip()))
            except ValueError:
                raise FalhaDeEntrada(
                    f"arquivo demandas.csv: data_entrada inválida em {did}")
            sid = (l["servico_id"] or "").strip()
            if not sid:
                continue  # sem identificação: triagem humana, sem conferência
            if sid not in servicos:
                raise FalhaDeEntrada(
                    f"arquivo demandas.csv: serviço fora do catálogo em "
                    f"{did}: {sid}")
            exigidos = lista_docs(servicos[sid]["documentos_exigidos"])
            apresentados = lista_docs(l["documentos_apresentados"])
            faltantes = [d for d in exigidos if d not in apresentados]
            conferidas.append({"demanda_id": did,
                               "servico": servicos[sid]["nome"],
                               "setor": servicos[sid]["setor_responsavel"],
                               "faltantes": faltantes})
    except FalhaDeEntrada as e:
        print(f"AGENTE 03 PAROU — {e}", file=sys.stderr)
        return 2

    referencia = max(entradas)
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, conferidas), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Conferidas: {len(conferidas)} | completas: "
          f"{sum(1 for c in conferidas if not c['faltantes'])} | incompletas: "
          f"{sum(1 for c in conferidas if c['faltantes'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
