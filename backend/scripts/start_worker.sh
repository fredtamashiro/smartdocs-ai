#!/bin/sh
set -e

# Keep the blocking Redis dequeue short enough to survive idle connections.
rq worker smart_ingest --url "${REDIS_URL}" --worker-ttl 120
