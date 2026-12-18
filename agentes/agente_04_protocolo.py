#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 04 — Protocolo e Acompanhamento (Projeto Setor Público, B2A).

Missão (desenho do segmento, agente nº 8 do mapa): processo protocolado
nunca some — transforma as demandas COMPLETAS (Agente 03) APROVADAS por
servidor em registros de protocolo (rascunho): número sequencial, setor,
serviço e prazo oficial de resposta, prontos para o registro oficial e
para o cidadão acompanhar. Sem aprovação registrada de servidor, não há
protocolo gerado pelo agente.

Entradas:
  - agentes/saidas/relatorio_conferencia.md — saída do Agente 03
    (demandas COMPLETA/INCOMPLETA, com serviço e setor)
  - dados/aprovacao_protocolo.csv — decisão do servidor sobre CADA
    demanda completa: demanda_id, decisao (APROVADO ou RECUSADO),
    observacao
  - dados/servicos.csv — prazo oficial de resposta do serviço

REGRAS (aprovação humana é a fronteira):
  1) SEM o arquivo de aprovação, o agente PARA.
  2) Só demanda COMPLETA pode ser aprovada; decisão sobre demanda
     incompleta ou desconhecida -> PARA (consistência da cadeia).
  3) APROVADO: recebe número PROT-<ano>-NNN, sequencial por demanda_id
     crescente, com prazo oficial = data de referência + prazo do
     serviço no catálogo. É um RASCUNHO de registro: o protocolo oficial
     é o do sistema do órgão, lançado pelo servidor.
  4) RECUSADO: fica fora, com a observação registrada.
  5) INCOMPLETA nunca é protocolada aqui — volta como pendência para o
     cidadão completar (Agente 03).

O agente NÃO faz: não decide mérito, não aprova o PEDIDO do cidadão (a
aprovação aqui é a do servidor para PROTOCOLAR, não a decisão sobre o
pedido), não movimenta processo existente, não altera prazo oficial.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
relatório do Agente 03 em formato inesperado, aprovação incompleta ->
PARA, nomeia arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_protocolos.md
Uso: python3 agentes/agente_04_protocolo.py [--dados PASTA]
     [--conferencia ARQUIVO] [--aprovacao ARQUIVO] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import re
import sys
from datetime import date, timedelta
from pathlib import Path

COLUNAS_SERVICOS = ["servico_id", "nome", "setor_responsavel",
                    "documentos_exigidos", "prazo_resposta_dias", "local"]
COLUNAS_APROVACAO = ["demanda_id", "decisao", "observacao"]
DECISOES = ("APROVADO", "RECUSADO")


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


def inteiro(valor, arquivo, campo, chave):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def ler_conferencia(caminho: Path):
    if not caminho.exists():
        raise FalhaDeEntrada(
            f"relatório do Agente 03 não encontrado: {caminho} "
            f"(rode o Agente 03 antes)")
    texto = caminho.read_text(encoding="utf-8")
    m = re.search(r"Data de referência: (\d{2})/(\d{2})/(\d{4})", texto)
    if not m:
        raise FalhaDeEntrada("relatorio_conferencia.md: cabeçalho em formato inesperado")
    referencia = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    completas, incompletas = {}, []
    secao = texto.split("## Resultado por demanda", 1)
    if len(secao) < 2:
        raise FalhaDeEntrada("relatorio_conferencia.md: seção de resultados não encontrada")
    for linha in secao[1].splitlines():
        if not linha.startswith("|") or "---" in linha:
            continue
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        if len(c) == 5 and c[0] != "Demanda":
            if c[3] == "COMPLETA":
                completas[c[0]] = {"demanda_id": c[0], "servico": c[1],
                                    "setor": c[2]}
            elif c[3] == "INCOMPLETA":
                incompletas.append(c[0])
    if not completas:
        raise FalhaDeEntrada("relatorio_conferencia.md: nenhuma demanda completa")
    return referencia, completas, incompletas


def ler_aprovacao(caminho: Path, completas):
    linhas = ler_csv(caminho, COLUNAS_APROVACAO, "aprovação de protocolo")
    decisoes = {}
    for l in linhas:
        did = (l["demanda_id"] or "").strip()
        if not did:
            raise FalhaDeEntrada("arquivo aprovacao_protocolo.csv: linha sem demanda_id")
        if did in decisoes:
            raise FalhaDeEntrada(
                f"arquivo aprovacao_protocolo.csv: demanda duplicada: {did}")
        if did not in completas:
            raise FalhaDeEntrada(
                f"arquivo aprovacao_protocolo.csv: decisão sobre demanda que "
                f"não está COMPLETA no Agente 03: {did}")
        decisao = (l["decisao"] or "").strip().upper()
        if decisao not in DECISOES:
            raise FalhaDeEntrada(
                f"arquivo aprovacao_protocolo.csv: decisão inválida para "
                f"{did}: {l['decisao']!r} (esperado APROVADO ou RECUSADO)")
        decisoes[did] = {"decisao": decisao,
                         "observacao": (l["observacao"] or "").strip()}
    faltando = [d for d in completas if d not in decisoes]
    if faltando:
        raise FalhaDeEntrada(
            "arquivo aprovacao_protocolo.csv: demanda(s) completa(s) sem "
            "decisão: " + ", ".join(sorted(faltando)))
    return decisoes


def gerar_relatorio(referencia, protocoladas, recusadas, incompletas):
    linhas = [
        "# Relatório de Protocolos Gerados — Rascunho de Registro",
        "",
        "**Prefeitura de Santa Clara (órgão fictício — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · Protocolos "
        f"gerados: {len(protocoladas)} · Recusadas: {len(recusadas)} · "
        f"Agente 04 — Protocolo e Acompanhamento",
        "",
        f"> {len(protocoladas)} demandas completas e aprovadas por servidor "
        f"viraram registro de protocolo (rascunho), com prazo oficial do "
        f"catálogo. O registro oficial é lançado pelo servidor no sistema "
        f"do órgão.",
        "",
        "## Protocolos gerados (rascunho)",
        "",
        "| Protocolo | Demanda | Serviço | Setor | Prazo oficial de resposta |",
        "|---|---|---|---|---|",
    ]
    for p in protocoladas:
        linhas.append(f"| {p['protocolo']} | {p['demanda_id']} | {p['servico']} "
                      f"| {p['setor']} | {p['prazo_data']} ({p['prazo_dias']} dias) |")
    if recusadas:
        linhas += ["", "## Demandas não protocoladas (decisão do servidor)", "",
                   "| Demanda | Serviço | Observação |", "|---|---|---|"]
        for r in recusadas:
            linhas.append(f"| {r['demanda_id']} | {r['servico']} | "
                          f"{r['observacao'] or '—'} |")
    if incompletas:
        linhas += ["", "## Pendências que voltam ao cidadão", "",
                   "Demandas incompletas do Agente 03 (não protocoladas): "
                   + ", ".join(incompletas) + " — o cidadão é avisado do "
                   "documento faltante para completar o pedido."]
    linhas += ["", "---",
               "Relatório gerado pelo Agente 04 a partir do relatório do "
               "Agente 03 e de aprovacao_protocolo.csv (decisão de servidor "
               "registrada). Protocolizar não é aprovar o pedido: a análise "
               "de mérito é do setor responsável."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 04 — Protocolo (Setor Público)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--conferencia",
                        default=str(base / "agentes" / "saidas" / "relatorio_conferencia.md"))
    parser.add_argument("--aprovacao", default=None)
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_protocolos.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    aprovacao_path = (Path(args.aprovacao) if args.aprovacao
                      else dados / "aprovacao_protocolo.csv")
    try:
        referencia, completas, incompletas = ler_conferencia(Path(args.conferencia))
        servicos_por_nome = {}
        for l in ler_csv(dados / "servicos.csv", COLUNAS_SERVICOS, "serviços"):
            servicos_por_nome[l["nome"]] = inteiro(
                l["prazo_resposta_dias"], "servicos.csv",
                "prazo_resposta_dias", l["servico_id"])
        for did, c in completas.items():
            if c["servico"] not in servicos_por_nome:
                raise FalhaDeEntrada(
                    f"serviço {c['servico']} da demanda {did} não está no catálogo")
        decisoes = ler_aprovacao(aprovacao_path, completas)
    except FalhaDeEntrada as e:
        print(f"AGENTE 04 PAROU — {e}", file=sys.stderr)
        return 2

    protocoladas, recusadas = [], []
    for did in sorted(completas):
        c = completas[did]
        if decisoes[did]["decisao"] == "RECUSADO":
            recusadas.append({**c, "observacao": decisoes[did]["observacao"]})
            continue
        prazo_dias = servicos_por_nome[c["servico"]]
        protocoladas.append({
            **c, "protocolo": f"PROT-{referencia.year}-{len(protocoladas) + 1:03d}",
            "prazo_dias": prazo_dias,
            "prazo_data": (referencia + timedelta(days=prazo_dias)).strftime("%d/%m/%Y")})
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, protocoladas, recusadas,
                                     incompletas), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Protocolos gerados: {len(protocoladas)} | recusadas: {len(recusadas)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
