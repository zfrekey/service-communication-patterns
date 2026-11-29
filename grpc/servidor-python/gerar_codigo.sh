#!/bin/sh
# Gera o codigo Python (mensagens + stubs) a partir do contrato .proto
python3 -m grpc_tools.protoc \
  -I ../proto \
  --python_out=. \
  --pyi_out=. \
  --grpc_python_out=. \
  ../proto/tarefas.proto

echo "Gerados: tarefas_pb2.py, tarefas_pb2.pyi e tarefas_pb2_grpc.py"
