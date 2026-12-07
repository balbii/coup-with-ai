import asyncio
from dataclasses import asdict
from typing import Annotated

from fastapi import FastAPI, Header, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from jogo.agente_heuristico import PERFIS_HEURISTICOS, PerfilHeuristico
from .servico import ErroAPI, SessaoPartida
from .torneios import router as torneios_router

class ConfiguracaoHeuristicaEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    perfil: PerfilHeuristico = PerfilHeuristico.EQUILIBRADO
    pesos: dict[str, StrictInt] | None = None


class AssentoEntrada(BaseModel):
    nome: str
    controlador: str
    agente_id: str | None = None
    config_heuristica: ConfiguracaoHeuristicaEntrada | None = None


class CriarPartidaEntrada(BaseModel):
    jogadores: list[AssentoEntrada]
    seed: StrictInt | None = None
    intervalo_turno: Annotated[StrictInt, Field(ge=0, le=60)] = 0


class DecisaoEntrada(BaseModel):
    decisao_id: str
    tipo: str
    acao: str | None = None
    alvo_id: str | None = None
    reacao: str | None = None
    influencia: str | None = None
    indice: int | None = None
    indices: list[int] | None = None


app = FastAPI(title="Coup com IA", version="0.1.0")
app.include_router(torneios_router)
partidas: dict[str, SessaoPartida] = {}


@app.exception_handler(ErroAPI)
async def tratar_erro_api(_, exc: ErroAPI):
    return JSONResponse(
        status_code=exc.status,
        content={"erro": exc.codigo, "mensagem": exc.mensagem},
    )


def obter_partida(partida_id: str):
    partida = partidas.get(partida_id)
    if partida is None:
        raise ErroAPI(404, "partida_nao_encontrada", "Partida não encontrada.")
    return partida


def token_http(authorization: str | None):
    if not authorization or not authorization.startswith("Bearer "):
        raise ErroAPI(401, "sem_credencial", "Use Authorization: Bearer <token>.")
    return authorization[7:]


@app.get("/agentes/heuristico/perfis")
def perfis_heuristicos():
    return {perfil.value: asdict(pesos) for perfil, pesos in PERFIS_HEURISTICOS.items()}


@app.post("/partidas", status_code=201)
async def criar_partida(entrada: CriarPartidaEntrada):
    partida = SessaoPartida(
        [j.model_dump() for j in entrada.jogadores], seed=entrada.seed, intervalo_turno=entrada.intervalo_turno,
    )
    partidas[partida.id] = partida
    await partida.iniciar()
    token = partida.token_humano or partida.token_observador
    return {
        "partida_id": partida.id,
        "token_observador": partida.token_observador,
        "token_jogador": partida.token_humano,
        "estado": await partida.ler(token),
    }


@app.get("/partidas/{partida_id}")
async def consultar_partida(
    partida_id: str,
    authorization: str | None = Header(default=None),
    desde: int = Query(default=0, ge=0),
):
    return await obter_partida(partida_id).ler(token_http(authorization), desde)


@app.post("/partidas/{partida_id}/decisoes")
async def enviar_decisao(
    partida_id: str,
    entrada: DecisaoEntrada,
    authorization: str | None = Header(default=None),
):
    return await obter_partida(partida_id).decidir(
        token_http(authorization), entrada.model_dump(exclude_none=True)
    )


@app.websocket("/partidas/{partida_id}/eventos")
async def eventos_partida(websocket: WebSocket, partida_id: str):
    partida = partidas.get(partida_id)
    await websocket.accept()
    if partida is None:
        await websocket.close(code=1008)
        return

    fila = None
    recebimento = None
    atualizacao = None
    try:
        autenticacao = await websocket.receive_json()
        token = autenticacao.get("token") if isinstance(autenticacao, dict) else None
        try:
            papel, fila, visao = await partida.inscrever(token)
        except ErroAPI:
            await websocket.close(code=1008)
            return
        await websocket.send_json(visao)
        ultima_versao = visao["versao"]
        ultima_sequencia = visao["ultima_sequencia"]

        recebimento = asyncio.create_task(websocket.receive())
        atualizacao = asyncio.create_task(fila.get())
        while True:
            concluidas, _ = await asyncio.wait(
                (recebimento, atualizacao), return_when=asyncio.FIRST_COMPLETED
            )
            if recebimento in concluidas:
                mensagem = recebimento.result()
                if mensagem["type"] == "websocket.disconnect":
                    return
                recebimento = asyncio.create_task(websocket.receive())
            if atualizacao in concluidas:
                atualizacao.result()
                async with partida.lock:
                    visao = partida._visao(papel, ultima_sequencia)
                if visao["versao"] > ultima_versao:
                    await websocket.send_json(visao)
                    ultima_versao = visao["versao"]
                    ultima_sequencia = visao["ultima_sequencia"]
                atualizacao = asyncio.create_task(fila.get())
    except WebSocketDisconnect:
        pass
    finally:
        tarefas = [t for t in (recebimento, atualizacao) if t is not None]
        for tarefa in tarefas:
            if not tarefa.done():
                tarefa.cancel()
        if fila is not None:
            partida.inscritos.discard(fila)
