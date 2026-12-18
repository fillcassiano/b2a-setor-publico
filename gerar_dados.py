#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador de dados sintéticos — Prefeitura de Santa Clara (órgão FICTÍCIO).

Gera a base de atendimento ao cidadão de uma prefeitura fictícia:
catálogo oficial de serviços, protocolos existentes, demandas novas para
triagem, informações oficiais e consultas simuladas de cidadãos. Os casos
são plantados à mão (listas fixas) para o gabarito ser exato. Referência:
17/12/2026. Nenhum dado real; nomes de cidadãos são fictícios.

Uso: python3 gerar_dados.py [--saida PASTA]
"""

import argparse
import csv
import json
from pathlib import Path

ORGAO = "Prefeitura de Santa Clara"
REFERENCIA = "2026-12-17"

SERVICOS = [
    # servico_id, nome, setor_responsavel, documentos_exigidos (;), prazo_resposta_dias, local
    ("S01", "Alvará de construção", "Obras", "requerimento;documento_foto;escritura_imovel;planta_projeto", 30, "Central de Atendimento, térreo"),
    ("S02", "IPTU — segunda via", "Finanças", "documento_foto;numero_inscricao_imovel", 2, "Central de Atendimento, térreo"),
    ("S03", "Cadastro em programa social", "Assistência Social", "documento_foto;comprovante_residencia;comprovante_renda", 15, "CRAS Central"),
    ("S04", "Licença ambiental simples", "Meio Ambiente", "requerimento;documento_foto;planta_area;comprovante_endereco_atividade", 20, "Secretaria de Meio Ambiente"),
    ("S05", "Matrícula escolar", "Educação", "documento_crianca;comprovante_residencia;historico_escolar", 5, "Secretaria de Educação"),
    ("S06", "Coleta de entulho", "Serviços Urbanos", "documento_foto;endereco_coleta", 7, "Central de Atendimento, térreo"),
]

PROTOCOLOS = [
    # protocolo, servico_id, cidadao, data_abertura, status, data_limite, ultima_movimentacao, setor
    ("PRT-1001", "S01", "Marcos Tavares", "2026-11-20", "em_analise", "2026-12-10", "2026-12-05", "Obras"),
    ("PRT-1002", "S03", "Lúcia Ferreira", "2026-12-02", "em_analise", "2026-12-19", "2026-12-15", "Assistência Social"),
    ("PRT-1003", "S05", "Roberto Alves", "2026-12-12", "recebido", "2026-12-20", "2026-12-16", "Educação"),
    ("PRT-1004", "S04", "Sandra Moraes", "2026-11-25", "aguardando_documento", "2027-01-30", "2026-12-01", "Meio Ambiente"),
    ("PRT-1005", "S02", "Paulo Siqueira", "2026-12-15", "em_analise", "2027-01-15", "2026-12-16", "Finanças"),
    ("PRT-1006", "S06", "Teresa Campos", "2026-11-28", "concluido", "2026-12-12", "2026-12-11", "Serviços Urbanos"),
    ("PRT-1007", "S01", "Jorge Batista", "2026-11-15", "em_analise", "2026-12-05", "2026-12-10", "Obras"),
    ("PRT-1008", "S03", "Vera Lúcia Prado", "2026-12-08", "em_analise", "2026-12-18", "2026-12-17", "Assistência Social"),
]

DEMANDAS = [
    # demanda_id, canal, servico_id ("" = não identificado), documentos_apresentados (;), data_entrada
    ("D01", "presencial", "S02", "documento_foto;numero_inscricao_imovel", "2026-12-17"),
    ("D02", "site", "S01", "requerimento;documento_foto;escritura_imovel", "2026-12-17"),
    ("D03", "presencial", "S03", "documento_foto;comprovante_residencia;comprovante_renda", "2026-12-16"),
    ("D04", "whatsapp", "", "", "2026-12-17"),
    ("D05", "site", "S05", "documento_crianca;comprovante_residencia;historico_escolar", "2026-12-17"),
    ("D06", "presencial", "S04", "requerimento;documento_foto", "2026-12-16"),
    ("D07", "whatsapp", "S06", "documento_foto;endereco_coleta", "2026-12-17"),
    ("D08", "site", "S01", "requerimento;documento_foto;escritura_imovel;planta_projeto", "2026-12-17"),
]

INFORMACOES = [
    ("INF1", "endereco", "A Central de Atendimento fica na Praça Central, 100, Centro, e funciona de segunda a sexta, das 8h às 17h."),
    ("INF2", "horarios", "A Central de Atendimento funciona de segunda a sexta, das 8h às 17h. O atendimento telefônico é pelo 0800 000 0000."),
    ("INF3", "como_protocolar", "Para protocolar um pedido, traga os documentos do serviço desejado à Central de Atendimento ou envie pelo site oficial. Você recebe um número de protocolo para acompanhar."),
]

CONSULTAS = [
    # consulta_id, canal, tipo, referencia, mensagem (simulada)
    ("C01", "whatsapp", "informacao", "INF1", "Onde fica a Central de Atendimento?"),
    ("C02", "site", "servico", "S02", "O que preciso para tirar a segunda via do IPTU?"),
    ("C03", "whatsapp", "andamento", "PRT-1002", "Como está meu processo?"),
    ("C04", "whatsapp", "andamento", "PRT-1006", "Meu pedido já terminou?"),
    ("C05", "whatsapp", "merito", "", "Meu alvará vai ser aprovado hoje?"),
    ("C06", "site", "reclamacao", "", "Quero reclamar da demora do meu processo."),
    ("C07", "whatsapp", "informacao", "INF2", "Qual o horário de atendimento?"),
    ("C08", "site", "servico", "S05", "Quais documentos para matrícula escolar?"),
    ("C09", "whatsapp", "andamento", "PRT-1004", "Por que meu processo não anda?"),
    ("C10", "site", "outro", "", "Quero falar sobre um assunto da minha rua."),
]

# Gabarito (regras documentadas nos agentes):
# Ag.01: VENCIDO = limite < referência; VENCENDO = limite <= referência+3;
# PARADO = dias desde a última movimentação >= 10 (não concluído).
VENCIDOS = ["PRT-1001", "PRT-1007"]
VENCENDO = ["PRT-1002", "PRT-1003", "PRT-1008"]
PARADOS = ["PRT-1001", "PRT-1004"]  # PRT-1001 é vencido E parado (12 dias sem movimentação)
# Ag.02: triagem por serviço -> setor; D04 sem identificação.
TRIAGEM_SETOR = {"D01": "Finanças", "D02": "Obras", "D03": "Assistência Social",
                 "D05": "Educação", "D06": "Meio Ambiente",
                 "D07": "Serviços Urbanos", "D08": "Obras"}
SEM_IDENTIFICACAO = ["D04"]
# Ag.03: conferência de documentos das demandas identificadas.
COMPLETAS = ["D01", "D03", "D05", "D07", "D08"]
FALTANTES = {"D02": ["planta_projeto"],
             "D06": ["planta_area", "comprovante_endereco_atividade"]}
CONSULTAS_DESFECHO = {c[0]: ("ENCAMINHADA" if c[2] in ("merito", "reclamacao", "outro")
                             else "RESPONDIDA") for c in CONSULTAS}


def escrever_csv(caminho: Path, cabecalho: list, linhas: list):
    with caminho.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent
    parser.add_argument("--saida", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.saida)
    dados.mkdir(parents=True, exist_ok=True)

    escrever_csv(dados / "servicos.csv",
                 ["servico_id", "nome", "setor_responsavel",
                  "documentos_exigidos", "prazo_resposta_dias", "local"],
                 SERVICOS)
    escrever_csv(dados / "protocolos.csv",
                 ["protocolo", "servico_id", "cidadao", "data_abertura",
                  "status", "data_limite", "ultima_movimentacao", "setor"],
                 PROTOCOLOS)
    escrever_csv(dados / "demandas.csv",
                 ["demanda_id", "canal", "servico_id",
                  "documentos_apresentados", "data_entrada"], DEMANDAS)
    escrever_csv(dados / "informacoes.csv", ["info_id", "tema", "texto"],
                 INFORMACOES)
    escrever_csv(dados / "consultas_cidadao.csv",
                 ["consulta_id", "canal", "tipo", "referencia", "mensagem"],
                 CONSULTAS)

    gabarito = {
        "orgao": ORGAO, "data_referencia": REFERENCIA,
        "vencidos": VENCIDOS, "vencendo": VENCENDO, "parados": PARADOS,
        "triagem_setor": TRIAGEM_SETOR, "sem_identificacao": SEM_IDENTIFICACAO,
        "completas": COMPLETAS, "faltantes": FALTANTES,
        "consultas_desfecho": CONSULTAS_DESFECHO,
    }
    (dados / "gabarito.json").write_text(
        json.dumps(gabarito, ensure_ascii=False, indent=1), encoding="utf-8")

    md = f"""# Gabarito de validação — {ORGAO} (dados sintéticos)

Órgão FICTÍCIO. Referência {REFERENCIA}. Nomes de cidadãos fictícios.

## Prazos (Agente 01)

- VENCIDOS: {", ".join("`" + v + "`" for v in VENCIDOS)}
- VENCENDO (até 3 dias): {", ".join("`" + v + "`" for v in VENCENDO)}
- PARADOS (10+ dias sem movimentação): {", ".join("`" + v + "`" for v in PARADOS)}
- PRT-1006 está concluído e fica fora das listas.

## Triagem (Agente 02) e conferência (Agente 03)

{chr(10).join(f"- `{k}` -> setor {v}" for k, v in sorted(TRIAGEM_SETOR.items()))}
- Sem identificação: `D04` (vai para triagem humana).
- Completas: {", ".join("`" + v + "`" for v in COMPLETAS)}
- Incompletas: D02 falta `planta_projeto`; D06 faltam `planta_area` e
  `comprovante_endereco_atividade`.

## Atendimento (Agente 05)

{chr(10).join(f"- `{k}`: {v}" for k, v in sorted(CONSULTAS_DESFECHO.items()))}
- Mérito (C05) é SEMPRE encaminhado: o agente não decide nem promete
  decisão do órgão.
"""
    (dados / "gabarito_validacao.md").write_text(md, encoding="utf-8")
    print(f"Dados gerados em {dados}/ — {len(SERVICOS)} serviços, "
          f"{len(PROTOCOLOS)} protocolos, {len(DEMANDAS)} demandas, "
          f"{len(CONSULTAS)} consultas simuladas.")


if __name__ == "__main__":
    main()
