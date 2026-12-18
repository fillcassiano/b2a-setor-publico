#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 06 — Coordenador Orquestrador (Projeto Setor Público, B2A).

Missão (desenho do segmento, agente nº 1 do mapa): o relatório vivo da
gestão do atendimento — confere os relatórios da cadeia do dia e entrega
UM resumo consolidado: prazos críticos, triagem, conferência, protocolos
gerados e atendimento ao cidadão. Se qualquer elo falhar ou um número
não fechar, para e nomeia o elo — nunca monta um resumo parcial como se
fosse o dia completo.

Cadeia: Agente 01 (Prazos) -> 02 (Triagem) -> 03 (Conferência) ->
04 (Protocolo) -> 05 (Atendimento Digital). O coordenador NÃO roda os
agentes: lê os relatórios já gerados em agentes/saidas/ e confere número
a número, incluindo os fechamentos entre elos:
  - demandas direcionadas (Ag. 02) == demandas conferidas (Ag. 03)
  - protocolos gerados + recusadas (Ag. 04) == demandas completas (Ag. 03)
  - respondidas + encaminhadas (Ag. 05) == consultas (Ag. 05)

O resumo é de gestão do atendimento: nenhuma decisão de mérito é tomada
ou registrada aqui.

Exceções (falha limpa): relatório faltando, número ilegível, soma que
não fecha -> PARA, nomeia o relatório e a conferência, sem resumo
parcial, código 2.

Saída: agentes/saidas/relatorio_do_dia.md
Uso: python3 agentes/agente_06_orquestrador.py [--saidas PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import re
import sys
from pathlib import Path


class FalhaDeEntrada(Exception):
    """Erro de entrada: o agente para e reporta, sem relatório parcial."""


def ler_relatorio(saidas: Path, nome: str, agente: str) -> str:
    caminho = saidas / nome
    if not caminho.exists():
        raise FalhaDeEntrada(
            f"relatório não encontrado: {nome} ({agente}). A cadeia do dia "
            f"está incompleta — rode o agente correspondente antes.")
    return caminho.read_text(encoding="utf-8")


def extrair(texto, padrao, rotulo, arquivo):
    m = re.search(padrao, texto)
    if not m:
        raise FalhaDeEntrada(
            f"{arquivo}: número '{rotulo}' não encontrado em formato esperado")
    return m


def gerar_resumo(referencia, r):
    linhas = [
        "# Resumo do Dia — Coordenador do Atendimento",
        "",
        "**Prefeitura de Santa Clara (órgão fictício — dados sintéticos)**  ",
        f"Data de referência: {referencia} · Agente 06 — Coordenador "
        f"Orquestrador",
        "",
        f"> Dia consolidado: {r['vencidos']} protocolos com prazo vencido e "
        f"{r['parados']} parados pedindo ação dos setores; {r['gerados']} "
        f"protocolos novos gerados (rascunho) a partir de demandas "
        f"completas e aprovadas; {r['encaminhadas']} atendimentos nas mãos "
        f"de servidores.",
        "",
        "## Números do dia",
        "",
        f"- Protocolos ativos: {r['ativos']} · vencidos {r['vencidos']} · vencendo {r['vencendo']} · parados {r['parados']}",
        f"- Demandas novas: {r['demandas']} · direcionadas {r['direcionadas']} · sem identificação {r['sem_id']}",
        f"- Conferência de documentos: {r['conferidas']} conferidas · {r['completas']} completas · {r['incompletas']} incompletas",
        f"- Protocolos gerados (rascunho): {r['gerados']} · protocolações recusadas pelo servidor: {r['recusadas']}",
        f"- Atendimento digital: {r['consultas']} consultas · {r['respondidas']} respondidas · {r['encaminhadas']} encaminhadas",
        "",
        "## Conferências entre os relatórios",
        "",
        "- Direcionadas (Ag. 02) == conferidas (Ag. 03) ✔",
        "- Gerados + recusadas (Ag. 04) == completas (Ag. 03) ✔",
        "- Respondidas + encaminhadas (Ag. 05) == consultas (Ag. 05) ✔",
        "",
        "---",
        "Resumo gerado pelo Agente 06 somente a partir dos relatórios dos "
        "Agentes 01–05, com conferência cruzada. Nenhum fato novo é criado "
        "aqui e nenhuma decisão de mérito é tomada: decidir é do órgão.",
    ]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 06 — Coordenador (Setor Público)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--saidas", default=str(base / "agentes" / "saidas"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_do_dia.md"))
    args = parser.parse_args()
    saidas = Path(args.saidas)
    try:
        prz = ler_relatorio(saidas, "relatorio_prazos.md", "Agente 01 — Prazos")
        tri = ler_relatorio(saidas, "relatorio_triagem.md", "Agente 02 — Triagem")
        con = ler_relatorio(saidas, "relatorio_conferencia.md", "Agente 03 — Conferência")
        pro = ler_relatorio(saidas, "relatorio_protocolos.md", "Agente 04 — Protocolo")
        ate = ler_relatorio(saidas, "relatorio_atendimento.md", "Agente 05 — Atendimento")

        referencia = extrair(prz, r"Data de referência: (\d{2}/\d{2}/\d{4})",
                             "referência", "relatorio_prazos.md").group(1)
        ativos = int(extrair(prz, r"Protocolos ativos: (\d+)", "ativos",
                             "relatorio_prazos.md").group(1))
        vencidos = int(extrair(prz, r"Vencidos: (\d+)", "vencidos",
                               "relatorio_prazos.md").group(1))
        vencendo = int(extrair(prz, r"Vencendo: (\d+)", "vencendo",
                               "relatorio_prazos.md").group(1))
        parados = int(extrair(prz, r"Parados: (\d+)", "parados",
                              "relatorio_prazos.md").group(1))
        demandas = int(extrair(tri, r"Demandas: (\d+)", "demandas",
                               "relatorio_triagem.md").group(1))
        direcionadas = int(extrair(tri, r"Direcionadas: (\d+)", "direcionadas",
                                   "relatorio_triagem.md").group(1))
        sem_id = int(extrair(tri, r"Sem identificação: (\d+)", "sem identificação",
                             "relatorio_triagem.md").group(1))
        if direcionadas + sem_id != demandas:
            raise FalhaDeEntrada(
                f"relatorio_triagem.md: direcionadas ({direcionadas}) + sem "
                f"identificação ({sem_id}) != demandas ({demandas})")
        conferidas = int(extrair(con, r"Demandas conferidas: (\d+)",
                                 "conferidas", "relatorio_conferencia.md").group(1))
        completas = int(extrair(con, r"Completas: (\d+)", "completas",
                                "relatorio_conferencia.md").group(1))
        incompletas = int(extrair(con, r"Incompletas: (\d+)", "incompletas",
                                  "relatorio_conferencia.md").group(1))
        if direcionadas != conferidas:
            raise FalhaDeEntrada(
                f"conferidas ({conferidas}) != direcionadas ({direcionadas}) "
                f"do Agente 02")
        if completas + incompletas != conferidas:
            raise FalhaDeEntrada(
                f"relatorio_conferencia.md: completas + incompletas != conferidas")
        gerados = int(extrair(pro, r"Protocolos gerados: (\d+)", "gerados",
                              "relatorio_protocolos.md").group(1))
        recusadas = int(extrair(pro, r"Recusadas: (\d+)", "recusadas",
                                "relatorio_protocolos.md").group(1))
        if gerados + recusadas != completas:
            raise FalhaDeEntrada(
                f"relatorio_protocolos.md: gerados ({gerados}) + recusadas "
                f"({recusadas}) != completas ({completas}) do Agente 03")
        consultas = int(extrair(ate, r"Consultas simuladas: (\d+)", "consultas",
                                "relatorio_atendimento.md").group(1))
        respondidas = int(extrair(ate, r"Respondidas pelo agente: (\d+)",
                                  "respondidas", "relatorio_atendimento.md").group(1))
        encaminhadas = int(extrair(ate, r"Encaminhadas para humano: (\d+)",
                                   "encaminhadas", "relatorio_atendimento.md").group(1))
        if respondidas + encaminhadas != consultas:
            raise FalhaDeEntrada(
                f"relatorio_atendimento.md: respondidas + encaminhadas != consultas")
    except FalhaDeEntrada as e:
        print(f"AGENTE 06 PAROU — {e}", file=sys.stderr)
        return 2

    r = {"ativos": ativos, "vencidos": vencidos, "vencendo": vencendo,
         "parados": parados, "demandas": demandas,
         "direcionadas": direcionadas, "sem_id": sem_id,
         "conferidas": conferidas, "completas": completas,
         "incompletas": incompletas, "gerados": gerados,
         "recusadas": recusadas, "consultas": consultas,
         "respondidas": respondidas, "encaminhadas": encaminhadas}
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_resumo(referencia, r), encoding="utf-8")
    print(f"Resumo do dia gerado: {saida}")
    print(f"Resumo: {vencidos} vencidos | {gerados} protocolos gerados | "
          f"{consultas} atendimentos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
