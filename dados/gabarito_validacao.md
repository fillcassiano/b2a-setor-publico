# Gabarito de validação — Prefeitura de Santa Clara (dados sintéticos)

Órgão FICTÍCIO. Referência 2026-12-17. Nomes de cidadãos fictícios.

## Prazos (Agente 01)

- VENCIDOS: `PRT-1001`, `PRT-1007`
- VENCENDO (até 3 dias): `PRT-1002`, `PRT-1003`, `PRT-1008`
- PARADOS (10+ dias sem movimentação): `PRT-1001`, `PRT-1004`
- PRT-1006 está concluído e fica fora das listas.

## Triagem (Agente 02) e conferência (Agente 03)

- `D01` -> setor Finanças
- `D02` -> setor Obras
- `D03` -> setor Assistência Social
- `D05` -> setor Educação
- `D06` -> setor Meio Ambiente
- `D07` -> setor Serviços Urbanos
- `D08` -> setor Obras
- Sem identificação: `D04` (vai para triagem humana).
- Completas: `D01`, `D03`, `D05`, `D07`, `D08`
- Incompletas: D02 falta `planta_projeto`; D06 faltam `planta_area` e
  `comprovante_endereco_atividade`.

## Atendimento (Agente 05)

- `C01`: RESPONDIDA
- `C02`: RESPONDIDA
- `C03`: RESPONDIDA
- `C04`: RESPONDIDA
- `C05`: ENCAMINHADA
- `C06`: ENCAMINHADA
- `C07`: RESPONDIDA
- `C08`: RESPONDIDA
- `C09`: RESPONDIDA
- `C10`: ENCAMINHADA
- Mérito (C05) é SEMPRE encaminhado: o agente não decide nem promete
  decisão do órgão.
