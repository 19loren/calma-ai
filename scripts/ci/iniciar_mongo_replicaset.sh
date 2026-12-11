#!/usr/bin/env bash
# Sobe um MongoDB 7 de nó único em modo replica set (rs0) via Docker.
# progresso.py usa transações, que o Mongo só aceita em replica set.
# Uso: scripts/ci/iniciar_mongo_replicaset.sh  (depois exporte
#      MONGODB_TEST_URI="mongodb://localhost:27017/?replicaSet=rs0")
set -euo pipefail

NOME="${MONGO_CONTAINER:-calma-mongo-teste}"
IMAGEM="${MONGO_IMAGEM:-mongo:7}"

docker rm -f "$NOME" >/dev/null 2>&1 || true
docker run -d --name "$NOME" -p 27017:27017 "$IMAGEM" --replSet rs0 --bind_ip_all >/dev/null

for _ in $(seq 1 60); do
  if docker exec "$NOME" mongosh --quiet --eval "db.adminCommand('ping').ok" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

docker exec "$NOME" mongosh --quiet --eval \
  "try { rs.status() } catch (e) { rs.initiate({_id: 'rs0', members: [{_id: 0, host: 'localhost:27017'}]}) }" >/dev/null

for _ in $(seq 1 60); do
  if [ "$(docker exec "$NOME" mongosh --quiet --eval 'db.hello().isWritablePrimary')" = "true" ]; then
    echo "MongoDB replica set pronto em mongodb://localhost:27017/?replicaSet=rs0"
    exit 0
  fi
  sleep 1
done

echo "MongoDB não ficou primário a tempo" >&2
docker logs "$NOME" >&2 || true
exit 1
