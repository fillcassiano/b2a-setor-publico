#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 01 — Prazos e Alertas Internos (Projeto Setor Público, B2A).

Missão (desenho do segmento, agente nº 10 do mapa): nenhum processo
parado sem dono nem prazo estourado em silêncio — monitora os protocolos
do órgão e monta a lista de críticos do dia: prazos VENCIDOS, prazos
VENCENDO e processos PARADOS sem movimentação, por setor responsável.
É o detector do problema central do atendimento público: o processo que
some. O agente alerta os servidores; quem age sobre o processo é o setor.

Entradas (CSV, pasta dados/ por padrão):
  - protocolos.csv  protocolo, servico_id, cidadao, data_abertura,
                    status (recebido | em_analise | aguardando_documento
                    | concluido), data_limite, ultima_movimentacao, setor
  - servicos.csv    servico_id, nome, ... (só para o nome do serviço)

REGRAS (referência = maior data entre aberturas e movimentações):
  - Concluído fica fora de todas as listas.
  - VENCIDO: data_limite < referência.
  - VENCENDO: referência <= data_limite <= referência + 3 dias.
  - PARADO: dias desde a ultima_movimentacao >= 10 (independe do prazo:
    um processo pode estar parado e ainda dentro do prazo — é o caso
    clássico do "aguardando documento" esquecido).
  - As listas são fatos da base para priorização interna; o agente não
    cobra cidadão, não movimenta processo e não promete prazo novo.

O agente NÃO faz: não decide mérito, não aprova nem nega nada, não
movimenta processo, não altera prazo (prazo é ato do órgão), não atende
cidadão. Só organiza e alerta os servidores responsáveis.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
status desconhecido, data inválida, serviço fora do catálogo -> PARA,
nomeia arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_prazos.md
Uso: python3 agentes/agente_01_prazos.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

COLUNAS_PROTOCOLOS = ["protocolo", "servico_id", "cidadao", "data_abertura",
                      "status", "data_limite", "ultima_movimentacao", "setor"]
COLUNAS_SERVICOS = ["servico_id", "nome", "setor_responsavel",
                    "documentos_exigidos", "prazo_resposta_dias", "local"]
STATUS = ("recebido", "em_analise", "aguardando_documento", "concluido")
JANELA_VENCENDO_DIAS = 3
DIAS_PARADO = 10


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


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


def tabela(itens, referencia, modo):
    linhas = ["| Protocolo | Serviço | Cidadão | Setor | Status | Limite | Última movimentação | Situação |",
              "|---|---|---|---|---|---|---|---|"]
    for i in itens:
        if modo == "vencido":
            situacao = f"vencido há {(referencia - i['data_limite']).days} dia(s)"
        elif modo == "vencendo":
            situacao = f"vence em {(i['data_limite'] - referencia).days} dia(s)"
        else:
            situacao = f"parado há {(referencia - i['ultima_movimentacao']).days} dia(s)"
        linhas.append(
            f"| {i['protocolo']} | {i['servico']} | {i['cidadao']} | "
            f"{i['setor']} | {i['status']} | {fmt_data(i['data_limite'])} | "
            f"{fmt_data(i['ultima_movimentacao'])} | {situacao} |")
    return linhas


def gerar_relatorio(referencia, vencidos, vencendo, parados, total_ativos):
    linhas = [
        "# Relatório de Prazos e Alertas — Processos Críticos do Dia",
        "",
        "**Prefeitura de Santa Clara (órgão fictício — dados sintéticos)**  ",
        f"Data de referência: {fmt_data(referencia)} · Protocolos ativos: "
        f"{total_ativos} · Vencidos: {len(vencidos)} · Vencendo: "
        f"{len(vencendo)} · Parados: {len(parados)} · Agente 01 — Prazos e "
        f"Alertas Internos",
        "",
        f"> {len(vencidos)} protocolos com prazo vencido, {len(vencendo)} "
        f"vencendo em até {JANELA_VENCENDO_DIAS} dias e {len(parados)} "
        f"parados há {DIAS_PARADO}+ dias. Listas para os setores agirem — "
        f"o agente não movimenta processo nem altera prazo.",
        "",
        "## Prazos vencidos", "",
    ]
    linhas += tabela(vencidos, referencia, "vencido") if vencidos else ["Nenhum."]
    linhas += ["", "## Prazos vencendo", ""]
    linhas += tabela(vencendo, referencia, "vencendo") if vencendo else ["Nenhum."]
    linhas += ["", "## Processos parados (sem movimentação)", ""]
    linhas += tabela(parados, referencia, "parado") if parados else ["Nenhum."]
    linhas += ["", "---",
               "Relatório gerado pelo Agente 01 a partir de protocolos.csv. "
               "É um alerta interno de organização: decidir, movimentar e "
               "responder pelo processo é do setor responsável e da "
               "autoridade competente."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 01 — Prazos e Alertas (Setor Público)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_prazos.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        servicos = {l["servico_id"]: l["nome"] for l in
                    ler_csv(dados / "servicos.csv", COLUNAS_SERVICOS, "serviços")}
        brutos = ler_csv(dados / "protocolos.csv", COLUNAS_PROTOCOLOS, "protocolos")
        if not brutos:
            raise FalhaDeEntrada("arquivo protocolos.csv: nenhum protocolo")
        itens, datas_ref = [], []
        for l in brutos:
            prot = (l["protocolo"] or "").strip()
            if not prot:
                raise FalhaDeEntrada("arquivo protocolos.csv: linha sem protocolo")
            status = (l["status"] or "").strip()
            if status not in STATUS:
                raise FalhaDeEntrada(
                    f"arquivo protocolos.csv: status desconhecido em {prot}: "
                    f"{l['status']!r}")
            sid = (l["servico_id"] or "").strip()
            if sid not in servicos:
                raise FalhaDeEntrada(
                    f"arquivo protocolos.csv: serviço fora do catálogo em "
                    f"{prot}: {sid}")
            try:
                abertura = date.fromisoformat((l["data_abertura"] or "").strip())
                limite = date.fromisoformat((l["data_limite"] or "").strip())
                mov = date.fromisoformat((l["ultima_movimentacao"] or "").strip())
            except ValueError:
                raise FalhaDeEntrada(
                    f"arquivo protocolos.csv: data inválida em {prot}")
            datas_ref += [abertura, mov]
            itens.append({"protocolo": prot, "servico": servicos[sid],
                          "cidadao": l["cidadao"], "setor": l["setor"],
                          "status": status, "data_limite": limite,
                          "ultima_movimentacao": mov})
    except FalhaDeEntrada as e:
        print(f"AGENTE 01 PAROU — {e}", file=sys.stderr)
        return 2

    referencia = max(datas_ref)
    ativos = [i for i in itens if i["status"] != "concluido"]
    vencidos = sorted([i for i in ativos if i["data_limite"] < referencia],
                      key=lambda i: i["data_limite"])
    vencendo = sorted([i for i in ativos
                       if referencia <= i["data_limite"]
                       and (i["data_limite"] - referencia).days <= JANELA_VENCENDO_DIAS],
                      key=lambda i: i["data_limite"])
    parados = sorted([i for i in ativos
                      if (referencia - i["ultima_movimentacao"]).days >= DIAS_PARADO],
                     key=lambda i: i["ultima_movimentacao"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, vencidos, vencendo, parados,
                                     len(ativos)), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Ativos: {len(ativos)} | vencidos: {len(vencidos)} | vencendo: "
          f"{len(vencendo)} | parados: {len(parados)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
