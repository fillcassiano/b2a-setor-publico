#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 02 — Triagem de Demandas (Projeto Setor Público, B2A).

Missão (desenho do segmento, agente nº 5 do mapa): cada pedido nasce no
setor certo — lê as demandas novas do cidadão, identifica o serviço no
catálogo oficial e direciona ao setor responsável, registrando a
triagem para ninguém precisar repetir a história. Demanda sem serviço
identificado não é chutada para um setor: vai para a triagem humana.

Entradas (CSV, pasta dados/ por padrão):
  - demandas.csv   demanda_id, canal, servico_id (pode vir vazio),
                   documentos_apresentados, data_entrada
  - servicos.csv   servico_id, nome, setor_responsavel, ... (catálogo
                   oficial: a ÚNICA fonte de direcionamento)

REGRAS:
  1) Direcionamento = setor_responsavel do serviço no catálogo. O agente
     não interpreta texto livre nem inventa setor: trabalha com o
     serviço declarado/identificado no atendimento.
  2) servico_id vazio -> "sem identificação": entra na lista de triagem
     humana, sem setor atribuído.
  3) servico_id fora do catálogo é erro de entrada (falha limpa): o
     catálogo e a fila precisam estar consistentes.
  4) A triagem NÃO confere documentos (isso é o Agente 03) e NÃO gera
     protocolo (Agente 04, com aprovação).

O agente NÃO faz: não decide mérito, não promete prazo ao cidadão além
do prazo oficial do catálogo, não atende o pedido — só direciona e
registra.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
data inválida, serviço fora do catálogo -> PARA, nomeia arquivo/campo,
sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_triagem.md
Uso: python3 agentes/agente_02_triagem.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from collections import Counter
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


def gerar_relatorio(referencia, triadas, sem_identificacao):
    contagem = Counter(t["setor"] for t in triadas)
    linhas = [
        "# Relatório de Triagem de Demandas",
        "",
        "**Prefeitura de Santa Clara (órgão fictício — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · Demandas: "
        f"{len(triadas) + len(sem_identificacao)} · Direcionadas: "
        f"{len(triadas)} · Sem identificação: {len(sem_identificacao)} · "
        f"Agente 02 — Triagem de Demandas",
        "",
        f"> {len(triadas)} demandas direcionadas ao setor do catálogo "
        f"oficial; {len(sem_identificacao)} sem serviço identificado, para "
        f"a triagem humana. Direcionar não é decidir: a análise do pedido "
        f"é do setor.",
        "",
        "## Demandas direcionadas",
        "",
        "| Demanda | Canal | Serviço | Setor responsável | Entrada |",
        "|---|---|---|---|---|",
    ]
    for t in sorted(triadas, key=lambda x: (x["setor"], x["demanda_id"])):
        linhas.append(f"| {t['demanda_id']} | {t['canal']} | {t['servico']} | "
                      f"{t['setor']} | {t['entrada']} |")
    linhas += ["", "## Resumo por setor", "",
               "| Setor | Demandas |", "|---|---|"]
    for setor, n in sorted(contagem.items()):
        linhas.append(f"| {setor} | {n} |")
    if sem_identificacao:
        linhas += ["", "## Sem identificação — triagem humana", "",
                   "| Demanda | Canal | Entrada |", "|---|---|---|"]
        for t in sem_identificacao:
            linhas.append(f"| {t['demanda_id']} | {t['canal']} | {t['entrada']} |")
    linhas += ["", "---",
               "Relatório gerado pelo Agente 02 a partir de demandas.csv e "
               "do catálogo oficial servicos.csv. O direcionamento segue o "
               "catálogo; demanda sem serviço identificado não é atribuída "
               "a setor nenhum pelo agente."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 02 — Triagem de Demandas (Setor Público)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_triagem.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        servicos = {l["servico_id"]: l for l in
                    ler_csv(dados / "servicos.csv", COLUNAS_SERVICOS, "serviços")}
        brutas = ler_csv(dados / "demandas.csv", COLUNAS_DEMANDAS, "demandas")
        if not brutas:
            raise FalhaDeEntrada("arquivo demandas.csv: nenhuma demanda")
        triadas, sem_identificacao, entradas = [], [], []
        for l in brutas:
            did = (l["demanda_id"] or "").strip()
            if not did:
                raise FalhaDeEntrada("arquivo demandas.csv: linha sem demanda_id")
            try:
                entrada = date.fromisoformat((l["data_entrada"] or "").strip())
            except ValueError:
                raise FalhaDeEntrada(
                    f"arquivo demandas.csv: data_entrada inválida em {did}")
            entradas.append(entrada)
            sid = (l["servico_id"] or "").strip()
            registro = {"demanda_id": did, "canal": (l["canal"] or "").strip(),
                        "entrada": entrada.strftime("%d/%m/%Y")}
            if not sid:
                sem_identificacao.append(registro)
                continue
            if sid not in servicos:
                raise FalhaDeEntrada(
                    f"arquivo demandas.csv: serviço fora do catálogo em "
                    f"{did}: {sid}")
            registro.update({"servico": servicos[sid]["nome"],
                             "setor": servicos[sid]["setor_responsavel"]})
            triadas.append(registro)
    except FalhaDeEntrada as e:
        print(f"AGENTE 02 PAROU — {e}", file=sys.stderr)
        return 2

    referencia = max(entradas)
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, triadas, sem_identificacao),
                     encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Demandas: {len(triadas) + len(sem_identificacao)} | direcionadas: "
          f"{len(triadas)} | sem identificação: {len(sem_identificacao)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
