"""
Servidor gRPC em Python do gerenciador de tarefas.

Implementa os 4 tipos de comunicacao do gRPC definidos em ../proto/tarefas.proto:
unario, server streaming, client streaming e bidirecional.
Tambem demonstra metadata (token de autenticacao), codigos de erro e deadline.
"""

import os
import threading
import time
from concurrent import futures
from datetime import datetime

import grpc

import tarefas_pb2 as pb
import tarefas_pb2_grpc as pb_grpc

TOKEN_VALIDO = "Bearer token-sd-2026"


def log(cliente, metodo, mensagem):
    hora = datetime.now().strftime("%H:%M:%S")
    print(f"[{hora}] [{cliente:>7}] {metodo:<19} {mensagem}", flush=True)


def nome_status(valor):
    return pb.StatusTarefa.Name(valor)


class TarefaService(pb_grpc.TarefaServiceServicer):
    def __init__(self):
        self._tarefas = {}
        self._proximo_id = 1
        self._lock = threading.Lock()  # varios clientes podem chamar ao mesmo tempo
        self._salvar("Ler slides da Aula 06", "Comunicacao em SD", "servidor")
        self._salvar("Instalar o gRPC", "pip, npm e maven", "servidor")
        self._salvar("Gravar o video", "No maximo 5 minutos", "servidor")

    # ---------- auxiliares ----------

    def _salvar(self, titulo, descricao, autor):
        with self._lock:
            tarefa = pb.Tarefa(
                id=self._proximo_id,
                titulo=titulo,
                descricao=descricao,
                status=pb.PENDENTE,
                criada_por=autor,
            )
            self._tarefas[tarefa.id] = tarefa
            self._proximo_id += 1
        return tarefa

    def _autenticar(self, context, metodo):
        """Le a metadata (equivalente aos cabecalhos HTTP) enviada pelo cliente."""
        metadata = dict(context.invocation_metadata())
        cliente = metadata.get("x-cliente", "?")
        if metadata.get("authorization") != TOKEN_VALIDO:
            log(cliente, metodo, "REJEITADO: token invalido -> UNAUTHENTICATED")
            context.abort(grpc.StatusCode.UNAUTHENTICATED, "Token ausente ou invalido")
        return cliente

    # ---------- 1) Unario ----------

    def CriarTarefa(self, request, context):
        cliente = self._autenticar(context, "CriarTarefa")
        if not request.titulo.strip():
            log(cliente, "CriarTarefa", "titulo vazio -> INVALID_ARGUMENT")
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "O titulo e obrigatorio")
        tarefa = self._salvar(request.titulo, request.descricao, cliente)
        log(cliente, "CriarTarefa", f"criou #{tarefa.id} '{tarefa.titulo}'")
        return tarefa

    def BuscarTarefa(self, request, context):
        cliente = self._autenticar(context, "BuscarTarefa")
        with self._lock:
            tarefa = self._tarefas.get(request.id)
        if tarefa is None:
            log(cliente, "BuscarTarefa", f"#{request.id} nao existe -> NOT_FOUND")
            context.abort(grpc.StatusCode.NOT_FOUND, f"Tarefa {request.id} nao encontrada")
        log(cliente, "BuscarTarefa", f"retornou #{tarefa.id}")
        return tarefa

    # ---------- 2) Server streaming ----------

    def ListarTarefas(self, request, context):
        cliente = self._autenticar(context, "ListarTarefas")
        with self._lock:
            tarefas = list(self._tarefas.values())

        enviadas = 0
        for tarefa in tarefas:
            if request.filtrar_por_status and tarefa.status != request.status:
                continue
            if not context.is_active():  # cliente cancelou ou o deadline expirou
                log(cliente, "ListarTarefas", "deadline expirou/cancelado -> parando o stream")
                return
            log(cliente, "ListarTarefas", f"enviando #{tarefa.id} pelo stream")
            yield tarefa
            enviadas += 1
            time.sleep(0.5)  # pausa proposital para o streaming ficar visivel no video
        log(cliente, "ListarTarefas", f"stream finalizado ({enviadas} tarefas)")

    # ---------- 3) Client streaming ----------

    def CriarVariasTarefas(self, request_iterator, context):
        cliente = self._autenticar(context, "CriarVariasTarefas")
        ids = []
        for nova in request_iterator:
            tarefa = self._salvar(nova.titulo, nova.descricao, cliente)
            ids.append(tarefa.id)
            log(cliente, "CriarVariasTarefas", f"recebeu do stream: #{tarefa.id} '{tarefa.titulo}'")
        log(cliente, "CriarVariasTarefas", f"cliente fechou o stream -> resumo com {len(ids)} tarefas")
        return pb.ResumoCriacao(quantidade=len(ids), ids=ids)

    # ---------- 4) Bidirecional ----------

    def AtualizarStatus(self, request_iterator, context):
        cliente = self._autenticar(context, "AtualizarStatus")
        for pedido in request_iterator:
            with self._lock:
                tarefa = self._tarefas.get(pedido.id)
                if tarefa is not None:
                    antigo = tarefa.status
                    tarefa.status = pedido.novo_status

            if tarefa is None:
                mensagem = f"tarefa #{pedido.id} nao existe"
                log(cliente, "AtualizarStatus", mensagem)
                yield pb.EventoTarefa(mensagem=mensagem)
                continue

            mensagem = f"#{tarefa.id}: {nome_status(antigo)} -> {nome_status(tarefa.status)}"
            log(cliente, "AtualizarStatus", mensagem)
            yield pb.EventoTarefa(mensagem=mensagem, tarefa=tarefa)
        log(cliente, "AtualizarStatus", "cliente encerrou o stream bidirecional")


def main():
    porta = os.environ.get("PORTA", "50051")
    servidor = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    pb_grpc.add_TarefaServiceServicer_to_server(TarefaService(), servidor)
    servidor.add_insecure_port(f"0.0.0.0:{porta}")
    servidor.start()
    print(f"Servidor gRPC (Python) ouvindo em 0.0.0.0:{porta}", flush=True)
    print("Aguardando clientes... (Ctrl+C para encerrar)\n", flush=True)
    try:
        servidor.wait_for_termination()
    except KeyboardInterrupt:
        servidor.stop(grace=1)


if __name__ == "__main__":
    main()
