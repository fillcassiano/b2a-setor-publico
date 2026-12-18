#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 05 — Atendimento Digital ao Cidadão (Projeto Setor Público, B2A).

Missão (desenho do segmento, agente nº 2 do mapa): responder o cidadão
em segundos, com informação oficial — serviços, documentos, prazos,
endereços e o andamento do próprio protocolo — registrando tudo e
encaminhando para humano o que foge do padrão. Nunca inventa regra: o
que não está na base oficial, ele encaminha.

Entradas (CSV, pasta dados/ por padrão):
  - consultas_cidadao.csv  consulta_id, canal, tipo, referencia,
    mensagem — tipos: informacao, servico, andamento, merito,
    reclamacao, outro
  - informacoes.csv  info_id, tema, texto (informações oficiais)
  - servicos.csv     catálogo oficial (documentos, prazo, local, setor)
  - protocolos.csv   protocolos existentes (para consulta de andamento)
  - demandas.csv     só para a data de referência (maior data_entrada)

REGRAS:
  1) informacao: responde com o texto oficial cadastrado, sem acréscimo.
  2) servico: responde documentos exigidos, prazo oficial e local a
     partir do catálogo — a mesma informação em todos os canais.
  3) andamento: responde status e última movimentação do protocolo a
     partir da base. Se o protocolo está aguardando documento, informa
     o status cadastrado (fato da base), sem inventar o que falta.
  4) merito: ENCAMINHA sempre — o agente não diz se um pedido será
     aprovado, não promete decisão nem prazo além do oficial.
  5) reclamacao e outro: ENCAMINHA para a ouvidoria/atendimento humano.
  6) Referência fora da base é erro de entrada (falha limpa): a base de
     consultas é simulada e conferida.

O agente NÃO faz: não decide mérito, não aprova nem nega benefício ou
pedido, não autua, não altera processo, não substitui o servidor.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
tipo de consulta desconhecido, referência desconhecida -> PARA, nomeia
arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_atendimento.md
Uso: python3 agentes/agente_05_atendimento.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

COLUNAS_CONSULTAS = ["consulta_id", "canal", "tipo", "referencia", "mensagem"]
COLUNAS_INFORMACOES = ["info_id", "tema", "texto"]
COLUNAS_SERVICOS = ["servico_id", "nome", "setor_responsavel",
                    "documentos_exigidos", "prazo_resposta_dias", "local"]
COLUNAS_PROTOCOLOS = ["protocolo", "servico_id", "cidadao", "data_abertura",
                      "status", "data_limite", "ultima_movimentacao", "setor"]
COLUNAS_DEMANDAS = ["demanda_id", "canal", "servico_id",
                    "documentos_apresentados", "data_entrada"]
TIPOS_RESPONDE = ("informacao", "servico", "andamento")
TIPOS_ENCAMINHA = ("merito", "reclamacao", "outro")
STATUS_TEXTO = {"recebido": "recebido", "em_analise": "em análise",
                "aguardando_documento": "aguardando documento",
                "concluido": "concluído"}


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


def fmt_data(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def responder(consulta, informacoes, servicos, protocolos):
    tipo, ref = consulta["tipo"], consulta["referencia"]
    if tipo == "merito":
        return "ENCAMINHADA", ("Encaminhada para o setor responsável — a "
                               "decisão sobre o pedido é do órgão; o "
                               "atendimento digital não antecipa nem promete "
                               "decisão.")
    if tipo == "reclamacao":
        return "ENCAMINHADA", "Encaminhada para a ouvidoria — reclamação é tratada por servidor."
    if tipo == "outro":
        return "ENCAMINHADA", "Encaminhada para atendimento humano — assunto fora do cadastro oficial."
    if tipo == "informacao":
        return "RESPONDIDA", informacoes[ref]["texto"]
    if tipo == "servico":
        s = servicos[ref]
        docs = ", ".join(d.strip() for d in s["documentos_exigidos"].split(";"))
        return "RESPONDIDA", (f"{s['nome']}: documentos necessários: {docs}. "
                              f"Prazo oficial de resposta: "
                              f"{s['prazo_resposta_dias']} dias. Local: "
                              f"{s['local']}. Setor responsável: "
                              f"{s['setor_responsavel']}.")
    # andamento
    p = protocolos[ref]
    status = STATUS_TEXTO[p["status"]]
    base = (f"Seu protocolo {ref} está {status}. Última movimentação em "
            f"{fmt_data(p['ultima_movimentacao'])}. Prazo oficial de "
            f"resposta: {fmt_data(p['data_limite'])}.")
    if p["status"] == "aguardando_documento":
        base += (" Consta pendência de documento — a Central de Atendimento "
                 "informa o item faltante.")
    return "RESPONDIDA", base


def gerar_relatorio(referencia, resultados):
    respondidas = [r for r in resultados if r["desfecho"] == "RESPONDIDA"]
    encaminhadas = [r for r in resultados if r["desfecho"] == "ENCAMINHADA"]
    linhas = [
        "# Relatório de Atendimento Digital ao Cidadão",
        "",
        "**Prefeitura de Santa Clara (órgão fictício — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · Consultas "
        f"simuladas: {len(resultados)} · Respondidas pelo agente: "
        f"{len(respondidas)} · Encaminhadas para humano: {len(encaminhadas)} "
        f"· Agente 05 — Atendimento Digital",
        "",
        f"> {len(respondidas)} consultas respondidas com a informação "
        f"oficial cadastrada; {len(encaminhadas)} encaminhadas — mérito é "
        f"sempre do órgão, nunca do agente.",
        "",
        "## Consultas do dia (simuladas)",
        "",
        "| Consulta | Canal | Tipo | Referência | Desfecho | Resposta / Encaminhamento |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        linhas.append(f"| {r['consulta_id']} | {r['canal']} | {r['tipo']} | "
                      f"{r['referencia'] or '—'} | {r['desfecho']} | {r['resposta']} |")
    linhas += ["", "---",
               "Relatório gerado pelo Agente 05 a partir de "
               "consultas_cidadao.csv (simuladas), informacoes.csv, "
               "servicos.csv e protocolos.csv. Respostas usam apenas a "
               "base oficial; decisão de mérito é sempre do órgão."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 05 — Atendimento Digital (Setor Público)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_atendimento.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        consultas_raw = ler_csv(dados / "consultas_cidadao.csv",
                                COLUNAS_CONSULTAS, "consultas")
        informacoes = {l["info_id"]: l for l in
                       ler_csv(dados / "informacoes.csv", COLUNAS_INFORMACOES,
                               "informações")}
        servicos = {l["servico_id"]: l for l in
                    ler_csv(dados / "servicos.csv", COLUNAS_SERVICOS, "serviços")}
        protocolos = {l["protocolo"]: l for l in
                      ler_csv(dados / "protocolos.csv", COLUNAS_PROTOCOLOS,
                              "protocolos")}
        demandas = ler_csv(dados / "demandas.csv", COLUNAS_DEMANDAS, "demandas")
        if not demandas:
            raise FalhaDeEntrada("arquivo demandas.csv: nenhuma demanda")
        try:
            referencia = max(date.fromisoformat((l["data_entrada"] or "").strip())
                             for l in demandas)
        except ValueError:
            raise FalhaDeEntrada("arquivo demandas.csv: data_entrada inválida")
    except FalhaDeEntrada as e:
        print(f"AGENTE 05 PAROU — {e}", file=sys.stderr)
        return 2

    bases = {"informacao": informacoes, "servico": servicos,
             "andamento": protocolos}
    resultados = []
    for l in consultas_raw:
        cid = (l["consulta_id"] or "").strip()
        tipo = (l["tipo"] or "").strip().lower()
        ref = (l["referencia"] or "").strip()
        if not cid:
            print("AGENTE 05 PAROU — arquivo consultas_cidadao.csv: linha sem consulta_id",
                  file=sys.stderr)
            return 2
        if tipo not in TIPOS_RESPONDE + TIPOS_ENCAMINHA:
            print(f"AGENTE 05 PAROU — arquivo consultas_cidadao.csv: tipo "
                  f"desconhecido na consulta {cid}: {l['tipo']!r}", file=sys.stderr)
            return 2
        if tipo in TIPOS_RESPONDE and ref not in bases[tipo]:
            print(f"AGENTE 05 PAROU — arquivo consultas_cidadao.csv: "
                  f"referência desconhecida na consulta {cid}: {ref}",
                  file=sys.stderr)
            return 2
        consulta = {"consulta_id": cid, "canal": (l["canal"] or "").strip(),
                    "tipo": tipo, "referencia": ref}
        desfecho, resposta = responder(consulta, informacoes, servicos, protocolos)
        resultados.append({**consulta, "desfecho": desfecho, "resposta": resposta})
    resultados.sort(key=lambda r: r["consulta_id"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, resultados), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Consultas: {len(resultados)} | respondidas: "
          f"{sum(1 for r in resultados if r['desfecho'] == 'RESPONDIDA')} | "
          f"encaminhadas: {sum(1 for r in resultados if r['desfecho'] == 'ENCAMINHADA')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
