"""
API REST em Python (FastAPI) do gerenciador de tarefas.

Demonstra: recursos e URIs, metodos HTTP, codigos de status, JSON,
comunicacao stateless (token em toda requisicao), cache com ETag,
paginacao/filtros por query string, HATEOAS (links) e documentacao OpenAPI (/docs).
"""

import hashlib
import json
import os
import time
from datetime import datetime
from enum import Enum
from typing import Optional

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

TOKEN_VALIDO = "Bearer token-sd-2026"

app = FastAPI(
    title="API de Tarefas (REST)",
    description="Trabalho de Sistemas Distribuidos: servidor em Python, clientes em Node.js e Java.",
    version="1.0.0",
)


# ---------- modelos (formato do JSON) ----------

class StatusTarefa(str, Enum):
    pendente = "pendente"
    em_andamento = "em_andamento"
    concluida = "concluida"


class TarefaEntrada(BaseModel):
    titulo: str = Field(min_length=1, max_length=100)
    descricao: str = ""
    status: StatusTarefa = StatusTarefa.pendente


class TarefaParcial(BaseModel):
    titulo: Optional[str] = Field(default=None, min_length=1, max_length=100)
    descricao: Optional[str] = None
    status: Optional[StatusTarefa] = None


# ---------- "banco de dados" em memoria ----------

tarefas: dict[int, dict] = {}
proximo_id = 1


def salvar(dados: dict, autor: str) -> dict:
    global proximo_id
    tarefa = {"id": proximo_id, **dados, "criada_por": autor}
    tarefas[proximo_id] = tarefa
    proximo_id += 1
    return tarefa


for _titulo in ("Ler slides da Aula 06", "Instalar o FastAPI", "Gravar o video"):
    salvar({"titulo": _titulo, "descricao": "", "status": "pendente"}, "servidor")


# ---------- auxiliares ----------

def representar(tarefa: dict) -> dict:
    """Adiciona links (HATEOAS): o cliente descobre as URIs pela propria resposta."""
    return {**tarefa, "links": {"self": f"/tarefas/{tarefa['id']}", "colecao": "/tarefas"}}


def calcular_etag(tarefa: dict) -> str:
    conteudo = json.dumps(tarefa, sort_keys=True, ensure_ascii=False).encode()
    return '"' + hashlib.md5(conteudo).hexdigest()[:16] + '"'


def obter_ou_404(tarefa_id: int) -> dict:
    tarefa = tarefas.get(tarefa_id)
    if tarefa is None:
        raise HTTPException(status_code=404, detail=f"Tarefa {tarefa_id} nao encontrada")
    return tarefa


def exigir_token(authorization: Optional[str] = Header(default=None)):
    """Stateless: o servidor nao guarda sessao, entao o token vai em TODA requisicao."""
    if authorization != TOKEN_VALIDO:
        raise HTTPException(
            status_code=401,
            detail="Token ausente ou invalido",
            headers={"WWW-Authenticate": "Bearer"},
        )


def nome_cliente(request: Request) -> str:
    return request.headers.get("x-cliente") or request.headers.get("user-agent", "?").split("/")[0]


# ---------- log de cada requisicao (para aparecer no video) ----------

@app.middleware("http")
async def registrar(request: Request, call_next):
    inicio = time.perf_counter()
    resposta = await call_next(request)
    ms = (time.perf_counter() - inicio) * 1000
    hora = datetime.now().strftime("%H:%M:%S")
    caminho = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    print(
        f"[{hora}] [{nome_cliente(request):>7}] {request.method:<6} {caminho:<38} "
        f"-> {resposta.status_code} ({ms:.1f} ms)",
        flush=True,
    )
    return resposta


# ---------- endpoints ----------

@app.get("/", tags=["descoberta"])
async def raiz():
    return {
        "api": "Tarefas",
        "versao": "1.0",
        "links": {"tarefas": "/tarefas", "documentacao": "/docs"},
    }


@app.get("/tarefas", tags=["tarefas"])
async def listar(
    response: Response,
    filtro_status: Optional[StatusTarefa] = Query(default=None, alias="status"),
    pagina: int = Query(default=1, ge=1),
    tamanho: int = Query(default=10, ge=1, le=100),
):
    itens = [t for t in tarefas.values() if filtro_status is None or t["status"] == filtro_status.value]
    total = len(itens)
    inicio = (pagina - 1) * tamanho

    extra = f"&status={filtro_status.value}" if filtro_status else ""
    links = {"self": f"/tarefas?pagina={pagina}&tamanho={tamanho}{extra}"}
    if inicio + tamanho < total:
        links["proxima"] = f"/tarefas?pagina={pagina + 1}&tamanho={tamanho}{extra}"
    if pagina > 1:
        links["anterior"] = f"/tarefas?pagina={pagina - 1}&tamanho={tamanho}{extra}"

    response.headers["Cache-Control"] = "no-cache"
    return {
        "total": total,
        "pagina": pagina,
        "tamanho": tamanho,
        "itens": [representar(t) for t in itens[inicio:inicio + tamanho]],
        "links": links,
    }


@app.get("/tarefas/{tarefa_id}", tags=["tarefas"])
async def buscar(tarefa_id: int, request: Request, response: Response):
    tarefa = obter_ou_404(tarefa_id)
    etag = calcular_etag(tarefa)
    # GET condicional: se o cliente ja tem a versao atual, responde 304 sem corpo
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": "no-cache"})
    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = "no-cache"
    return representar(tarefa)


@app.post("/tarefas", status_code=201, tags=["tarefas"], dependencies=[Depends(exigir_token)])
async def criar(entrada: TarefaEntrada, response: Response, cliente: str = Depends(nome_cliente)):
    tarefa = salvar(entrada.model_dump(mode="json"), cliente)
    response.headers["Location"] = f"/tarefas/{tarefa['id']}"
    return representar(tarefa)


@app.put("/tarefas/{tarefa_id}", tags=["tarefas"], dependencies=[Depends(exigir_token)])
async def substituir(tarefa_id: int, entrada: TarefaEntrada):
    """PUT substitui o recurso inteiro (idempotente)."""
    tarefa = obter_ou_404(tarefa_id)
    tarefa.update(entrada.model_dump(mode="json"))
    return representar(tarefa)


@app.patch("/tarefas/{tarefa_id}", tags=["tarefas"], dependencies=[Depends(exigir_token)])
async def atualizar(tarefa_id: int, entrada: TarefaParcial):
    """PATCH altera so os campos enviados."""
    tarefa = obter_ou_404(tarefa_id)
    tarefa.update(entrada.model_dump(mode="json", exclude_unset=True))
    return representar(tarefa)


@app.delete("/tarefas/{tarefa_id}", status_code=204, tags=["tarefas"], dependencies=[Depends(exigir_token)])
async def remover(tarefa_id: int):
    obter_ou_404(tarefa_id)
    del tarefas[tarefa_id]
    return Response(status_code=204)


if __name__ == "__main__":
    porta = int(os.environ.get("PORTA", "8000"))
    print(f"API REST (Python/FastAPI) em http://0.0.0.0:{porta}  |  documentacao: http://localhost:{porta}/docs\n")
    uvicorn.run(app, host="0.0.0.0", port=porta, access_log=False)
