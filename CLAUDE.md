# CLAUDE.md — Projeto Setor Público (B2A)

Contexto para continuar este projeto (leia antes de mexer).

## O que é

Cadeia principal de agentes de IA para o segmento Setor Público da B2A,
sobre o órgão-modelo fictício **Prefeitura de Santa Clara**. Dados 100%
sintéticos. Desenho completo do segmento (17 agentes):
`~/workspace/goals/b2a-service-sales-launch/files/projeto-empresa-agentes-setor-publico.md`.
Padrão herdado do piloto: `~/workspace/b2a/distribuidora-horizonte/`.

## Estado atual (18/12/2026)

- **6/6 agentes da cadeia principal construídos e VALIDADOS sem
  divergências** (ver `validacao/resultado_agente_0X.md`).
- Números da rodada de referência (17/12/2026): 7 protocolos ativos —
  2 vencidos, 3 vencendo, 2 parados; 8 demandas — 7 direcionadas,
  5 completas, 2 incompletas, 1 sem identificação; 4 protocolos gerados;
  10 atendimentos — 7 respondidos, 3 encaminhados.

## Como rodar

```bash
python3 gerar_dados.py
python3 agentes/agente_01_prazos.py
python3 agentes/agente_02_triagem.py
python3 agentes/agente_03_conferencia.py
python3 agentes/agente_04_protocolo.py   # exige dados/aprovacao_protocolo.csv
python3 agentes/agente_05_atendimento.py
python3 agentes/agente_06_orquestrador.py
python3 validacao/validar_agente_01.py   # ... até o 06
```

## Convenções (não quebrar)

- Python somente biblioteca padrão; comentários e textos em pt-BR.
- Falha limpa: entrada ausente/inválida = parar, nomear arquivo/campo,
  exit 2, NENHUM relatório parcial.
- **Fronteira absoluta: nenhum agente decide mérito ou ato
  administrativo. Não aprova, não nega, não promete decisão, não altera
  prazo. Tipo de consulta "merito" é SEMPRE encaminhado.**
- Prazos: referência = maior data (abertura/movimentação); VENCIDO =
  limite < referência; VENCENDO = limite em até 3 dias; PARADO = 10+
  dias sem movimentação (pode coexistir com vencido); concluído fora.
- Triagem só pelo catálogo oficial (servicos.csv); serviço vazio =
  triagem humana; serviço fora do catálogo = falha limpa.
- Conferência é de COMPLETUDE (exigidos − apresentados), nunca mérito.
- Protocolo (Ag. 04) é rascunho: só demanda COMPLETA + aprovação de
  servidor registrada; número PROT-<ano>-NNN por demanda crescente;
  prazo = referência + prazo oficial do serviço.
- Gabarito em `dados/gabarito.json` (+ `.md`); `dados/aprovacao_protocolo.csv`
  é cenário de simulação rotulado, não gerado pelo gerador.
- Ao alterar um agente: rodar o validador dele E o do Agente 06.

## Próximos passos sugeridos

1. Backlog do desenho: Ouvidoria completa (classificação e prazo de
   resposta), Agendamento de serviços, Senhas e Fila, BI de gestão.
2. Publicação (GitHub/LinkedIn) é fase posterior, após validação — não
   publicar sem instrução expressa.
