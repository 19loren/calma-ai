#!/usr/bin/env bash
# Verifica um Calma.AI no ar: interface, API, tutor, trilha e métricas.
# Uso: scripts/deploy/smoke_test.sh [URL_BASE]   (padrão http://localhost:8000)
# Com CALMA_METRICAS_TOKEN definido no servidor, exporte-o aqui também.
set -euo pipefail

BASE="${1:-http://localhost:8000}"
BASE="${BASE%/}"
ID="smoke-$(date +%s)"
AUTH=()
[ -n "${CALMA_METRICAS_TOKEN:-}" ] && AUTH=(-H "X-Metricas-Token: ${CALMA_METRICAS_TOKEN}")

json() { python3 -c "import json,sys; d=json.load(sys.stdin); print($1)"; }
ok() { printf '  ✔ %s\n' "$1"; }

echo "Testando $BASE"

for _ in $(seq 1 60); do
  curl -fsS "$BASE/api/health" >/dev/null 2>&1 && break
  sleep 2
done
SAUDE=$(curl -fsS "$BASE/api/health")
ok "API no ar: versão $(echo "$SAUDE" | json 'd["versao"]'), tutor $(echo "$SAUDE" | json 'd["modo_tutor"]')"

curl -fsS "$BASE/" | grep -q '<div id="root">' && ok "interface servida em /"

CHAT=$(curl -fsS -X POST "$BASE/api/chat" -H 'Content-Type: application/json' \
  -d "{\"student_id\":\"$ID\",\"mensagem\":\"Como calculo 20% de 50 reais?\",\"materia\":\"matematica\"}")
ORIGEM=$(echo "$CHAT" | json 'd["origem"]')
[ "$ORIGEM" != "falha" ] || { echo "  ✘ tutor respondeu com falha: $CHAT"; exit 1; }
ok "tutor respondeu (origem: $ORIGEM)"

AULAS=$(curl -fsS "$BASE/api/trilhas/matematica?student_id=$ID" | json 'len(d)')
[ "$AULAS" -gt 0 ] || { echo "  ✘ trilha vazia"; exit 1; }
ok "trilha com $AULAS aulas"

APROVADO=$(curl -fsS -X POST "$BASE/api/trilhas/MAT-M01-A01/submeter" -H 'Content-Type: application/json' \
  -d "{\"student_id\":\"$ID\",\"respostas\":[1,2]}" | json 'd["aprovado"]')
[ "$APROVADO" = "True" ] && ok "nota da aula registrada"

TURNOS=$(curl -fsS "${AUTH[@]}" "$BASE/api/metricas" | json 'd["uso"]["turnos"]')
[ "$TURNOS" -ge 1 ] && ok "métricas registrando ($TURNOS turnos)"

echo "Tudo certo."
