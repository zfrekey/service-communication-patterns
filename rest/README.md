# Trabalho de Sistemas Distribuídos: REST

Gerenciador de tarefas distribuído usando **REST**, com:

- **Servidor em Python** (FastAPI)
- **Cliente em Node.js** (sem bibliotecas, só `fetch` nativo)
- **Cliente em Java** (sem bibliotecas, só o `HttpClient` do JDK)

Nenhum contrato precisa ser compartilhado: basta falar **HTTP + JSON**.

```
rest/
├── servidor-python/
│   ├── servidor.py
│   └── requirements.txt
├── cliente-node/
│   ├── cliente.js
│   └── package.json
└── cliente-java/
    └── ClienteRest.java
```

---

## Requisitos (Debian/Ubuntu)

```bash
sudo apt install python3 python3-venv nodejs openjdk-17-jdk curl
```

- Python 3.9+, Node.js 18+, Java 11+

---

## Como executar

### 1. Servidor Python (terminal 1)

```bash
cd servidor-python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 servidor.py          # http://localhost:8000
```

Documentação interativa (Swagger/OpenAPI): **http://localhost:8000/docs**

### 2. Cliente Node.js (terminal 2)

```bash
cd cliente-node
node cliente.js
```

### 3. Cliente Java (terminal 3)

```bash
cd cliente-java
java ClienteRest.java        # Java 11+ roda o arquivo direto, sem compilar antes
```

### 4. Qualquer outra ferramenta (curl, navegador, Postman)

```bash
curl -i http://localhost:8000/tarefas
curl -i -X POST http://localhost:8000/tarefas \
  -H "Authorization: Bearer token-sd-2026" \
  -H "Content-Type: application/json" \
  -d '{"titulo": "Criada pelo curl"}'
```

### Rodando em máquinas diferentes (distribuição)

O servidor ouve em `0.0.0.0`. Nos clientes, aponte para o IP do servidor:

```bash
SERVIDOR=http://192.168.0.10:8000 node cliente.js
SERVIDOR=http://192.168.0.10:8000 java ClienteRest.java
```

---

## O que cada parte demonstra

| Característica do REST | Onde aparece |
|---|---|
| **Recursos e URIs** | `/tarefas` (coleção) e `/tarefas/{id}` (item) |
| **Interface uniforme (métodos HTTP)** | `GET` lê, `POST` cria, `PUT` substitui, `PATCH` altera parte, `DELETE` remove |
| **Códigos de status** | `200`, `201` (+ `Location`), `204`, `304`, `401`, `404`, `422` |
| **Stateless** | o token `Authorization` vai em toda requisição; o servidor não guarda sessão |
| **Cache** | `ETag` + `If-None-Match` geram `304 Not Modified` sem reenviar o corpo |
| **JSON (texto legível)** | corpo das requisições e respostas |
| **Query string** | filtro `?status=` e paginação `?pagina=&tamanho=` |
| **HATEOAS** | respostas trazem `links` para os próximos recursos |
| **Documentação OpenAPI** | `/docs`, gerado automaticamente pelo FastAPI |
| **Interoperabilidade** | Node, Java, curl e navegador usam a mesma API sem gerar código |
| **Cliente-servidor desacoplado** | os clientes não importam nada do servidor; só conhecem as URIs |

---

## Roteiro sugerido para o vídeo (máx. 5 min)

1. **(0:00 a 0:40)** Explique a arquitetura: servidor Python expondo recursos, clientes em linguagens diferentes falando HTTP.
2. **(0:40 a 1:20)** Mostre o código das rotas no `servidor.py` e abra o **/docs** no navegador, executando um `GET /tarefas` por lá.
3. **(1:20 a 2:40)** Rode o **cliente Node** com o log do servidor ao lado. Comente cada método e código de status.
4. **(2:40 a 3:40)** Rode o **cliente Java**. Destaque que a listagem mostra a tarefa `criada_por: node`, e que nenhum dos dois precisou de biblioteca.
5. **(3:40 a 4:20)** Faça uma chamada com `curl -i` para mostrar os cabeçalhos HTTP crus.
6. **(4:20 a 5:00)** Resuma as vantagens: simplicidade, universalidade (qualquer linguagem/navegador), cache, baixo acoplamento.

---

## Pontos de teoria para comentar

- **REST é um estilo arquitetural**, não um protocolo: usa o HTTP e suas regras (Roy Fielding, 2000).
- **Restrições do REST:** cliente-servidor, stateless, cache, interface uniforme, sistema em camadas e código sob demanda (opcional).
- **Idempotência:** `GET`, `PUT` e `DELETE` podem ser repetidos sem efeito extra; `POST` cria um novo recurso a cada chamada.
- **Comunicação:** requisição/resposta síncrona sobre HTTP/1.1, um pedido por vez. Não há streaming nativo como no gRPC.
- **REST x gRPC:** REST usa texto (JSON) e contrato flexível, ótimo para APIs públicas e navegadores; gRPC usa binário (Protobuf) e contrato forte, melhor para comunicação interna de alto desempenho.
- **Limitações:** JSON é maior e mais lento de processar que binário; sem contrato obrigatório, erros de formato só aparecem em tempo de execução (por isso o `422`).
