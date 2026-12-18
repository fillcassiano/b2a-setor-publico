# Projeto Setor Público — B2A Agentes de IA

Órgão-modelo fictício **Prefeitura de Santa Clara** (dados sintéticos)
com a cadeia principal de agentes de atendimento ao cidadão construída e
validada, no mesmo padrão do piloto da Distribuidora Horizonte. Desenho
de referência:
`~/workspace/goals/b2a-service-sales-launch/files/projeto-empresa-agentes-setor-publico.md`
(17 agentes desenhados; aqui a cadeia principal de 6).

## A cadeia (ordem de execução)

| # | Agente | Arquivo | O que faz |
|---|---|---|---|
| 01 | Prazos e Alertas Internos | `agentes/agente_01_prazos.py` | Lista os processos críticos do dia: prazos vencidos, vencendo e processos parados sem movimentação, por setor |
| 02 | Triagem de Demandas | `agentes/agente_02_triagem.py` | Direciona cada demanda nova ao setor do catálogo oficial; sem serviço identificado vai para triagem humana |
| 03 | Conferência Inicial de Documentos | `agentes/agente_03_conferencia.py` | Confere completude da documentação contra a lista oficial e nomeia o que falta (sem julgar mérito) |
| 04 | Protocolo e Acompanhamento | `agentes/agente_04_protocolo.py` | Gera registros de protocolo (rascunho) só para demandas completas APROVADAS por servidor, com prazo oficial |
| 05 | Atendimento Digital ao Cidadão | `agentes/agente_05_atendimento.py` | Responde com a informação oficial (serviços, documentos, prazos, andamento); mérito é sempre encaminhado |
| 06 | Coordenador Orquestrador | `agentes/agente_06_orquestrador.py` | Confere os 5 relatórios (com fechamentos entre elos) e entrega o resumo do dia |

## Dados (sintéticos)

`python3 gerar_dados.py` recria `dados/`: catálogo com 6 serviços,
8 protocolos existentes, 8 demandas novas, 3 informações oficiais e
10 consultas simuladas de cidadãos. Casos plantados e gabarito em
`dados/gabarito_validacao.md` e `dados/gabarito.json`. A aprovação para
protocolar (`dados/aprovacao_protocolo.csv`) é cenário de simulação
rotulado.

## Validação

Um validador independente por agente em `validacao/validar_agente_0X.py`,
resultado real em `validacao/resultado_agente_0X.md`. **Status: 6/6
agentes validados sem divergências** — 2 prazos vencidos, 3 vencendo,
2 processos parados; 7 demandas direcionadas (5 completas); 4 protocolos
gerados; 10 atendimentos (7 respondidos, 3 encaminhados).

## Fronteiras (absolutas neste segmento)

**Nenhum agente decide ato administrativo ou mérito**: não aprova nem
nega pedido ou benefício, não autua, não movimenta processo, não altera
prazo oficial. Os agentes informam (só da base oficial), triam pelo
catálogo, conferem completude, alertam prazos e protocolam em rascunho
somente com aprovação registrada de servidor. Falha de entrada = parar,
nomear o erro, exit 2, sem saída parcial.

Backlog do desenho (não construídos nesta fase): Informações de Serviços
como base viva, Linguagem Simples, Agendamento, Senhas e Fila,
Ouvidoria completa, Pesquisa de Satisfação, Comunicação, Portal,
Integração entre Órgãos, Escalas e BI (dos 17 desenhados).
