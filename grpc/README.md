# Trabalho de Sistemas Distribuídos: gRPC

Gerenciador de tarefas distribuído usando **gRPC**, com:

- **Servidor em Python**
- **Cliente em Node.js** (stub gerado em tempo de execução)
- **Cliente em Java** (stub gerado em tempo de compilação pelo Maven)

Os três usam **o mesmo contrato**: `proto/tarefas.proto`.

```
grpc/
├── proto/tarefas.proto        <- contrato (IDL) compartilhado
├── servidor-python/
│   ├── servidor.py
│   ├── gerar_codigo.sh        <- gera os stubs Python a partir do .proto
│   └── requirements.txt
├── cliente-node/
│   ├── cliente.js
│   └── package.json
└── cliente-java/
    ├── pom.xml                <- gera os stubs Java a partir do .proto
    └── src/main/java/br/uff/sd/ClienteGrpc.java
```

---

## Requisitos (Debian/Ubuntu)

```bash
sudo apt install python3 python3-venv nodejs npm openjdk-17-jdk maven
```

- Python 3.9+, Node.js 18+, Java 17+ e Maven 3.8+

---

## Como executar

### 1. Servidor Python (terminal 1)

```bash
cd servidor-python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sh gerar_codigo.sh          # gera tarefas_pb2.py e tarefas_pb2_grpc.py
python3 servidor.py         # ouve na porta 50051
```

### 2. Cliente Node.js (terminal 2)

```bash
cd cliente-node
npm install
node cliente.js
```

### 3. Cliente Java (terminal 3)

```bash
cd cliente-java
mvn -q compile exec:java    # o compile gera as classes a partir do .proto
```

### Rodando em máquinas diferentes (distribuição)

O servidor ouve em `0.0.0.0`, então aceita conexões de outras máquinas da rede.
Nos clientes, basta apontar para o IP do servidor:

```bash
SERVIDOR=192.168.0.10:50051 node cliente.js
SERVIDOR=192.168.0.10:50051 mvn -q compile exec:java
```

---

## O que cada parte demonstra

| Recurso do gRPC | Onde aparece |
|---|---|
| **IDL / contrato forte** | `tarefas.proto`, um único arquivo para 3 linguagens |
| **Geração de código (stubs)** | `gerar_codigo.sh` (Python), `proto-loader` (Node), `pom.xml` (Java) |
| **Protocol Buffers (binário)** | todas as mensagens trafegam serializadas em binário |
| **HTTP/2** | base do gRPC: várias chamadas e streams na mesma conexão |
| **Unário** | `CriarTarefa`, `BuscarTarefa` |
| **Server streaming** | `ListarTarefas` (servidor envia uma tarefa a cada 0,5 s) |
| **Client streaming** | `CriarVariasTarefas` (cliente envia várias, recebe 1 resumo) |
| **Bidirecional** | `AtualizarStatus` (cliente envia pedidos e recebe eventos ao mesmo tempo) |
| **Metadata** | token `authorization` e `x-cliente` (equivalem a cabeçalhos HTTP) |
| **Status codes** | `NOT_FOUND`, `INVALID_ARGUMENT`, `UNAUTHENTICATED`, `DEADLINE_EXCEEDED` |
| **Deadline** | cliente define prazo de 1,2 s; servidor percebe e para o stream |
| **Interoperabilidade** | campo `criada_por` mostra tarefas criadas por Node e Java no mesmo servidor Python |
| **Concorrência** | servidor com pool de threads e `Lock`, atende vários clientes ao mesmo tempo |

---

## Roteiro sugerido para o vídeo (máx. 5 min)

1. **(0:00 a 0:40)** Explique a arquitetura: 1 servidor Python, 2 clientes em outras linguagens, todos ligados pelo `.proto`.
2. **(0:40 a 1:30)** Mostre o `tarefas.proto` e explique os 4 tipos de RPC. Rode o `gerar_codigo.sh` e mostre que o Maven também gera código a partir do mesmo arquivo.
3. **(1:30 a 2:45)** Com o servidor aberto ao lado, rode o **cliente Node**. Comente cada seção enquanto o log do servidor mostra as chamadas chegando.
4. **(2:45 a 4:00)** Rode o **cliente Java**. Destaque que a listagem mostra tarefas `criada por: node`, provando que linguagens diferentes compartilham o mesmo serviço.
5. **(4:00 a 5:00)** Mostre os erros, o deadline e resuma as vantagens: desempenho (binário + HTTP/2), contrato forte, streaming e várias linguagens.

Dica: deixe o terminal do servidor e o do cliente lado a lado, assim a comunicação fica visível.

---

## Pontos de teoria para comentar

- **RPC:** permite chamar um procedimento remoto como se fosse local. O **stub** do cliente faz o *marshalling* (empacota os parâmetros) e o do servidor faz o *unmarshalling*.
- **Transparência de distribuição:** no Java, `bloqueante.criarTarefa(...)` parece uma chamada local, mas atravessa a rede.
- **Comunicação síncrona x assíncrona:** o Java usa stub bloqueante (síncrono) e stub assíncrono (`StreamObserver`); o Node usa callbacks/eventos.
- **Acoplamento:** gRPC é mais acoplado que REST, pois cliente e servidor precisam do mesmo contrato. Em troca, ganha checagem de tipos e geração automática de código.
- **Quando usar:** comunicação interna entre microsserviços, sistemas com muito tráfego, streaming em tempo real.
- **Limitações:** não funciona direto no navegador (precisa de gRPC-Web), mensagens binárias não são legíveis por humanos.
