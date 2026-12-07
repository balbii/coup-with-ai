###Torneios automáticos utilizando as sessões e os agentes da API.
import asyncio
import random
from collections import Counter
from time import perf_counter

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictInt

from . import servico

router = APIRouter(prefix="/torneios", tags=["Torneios"])
_lock = asyncio.Lock()


class TorneioEntrada(BaseModel):
    agentes: list[str] = Field(default_factory=lambda: ["aleatorio", "aleatorio"],
                               min_length=2, max_length=6)
    partidas: StrictInt = Field(default=1000, ge=1, le=10000)
    seed: StrictInt = 42
    max_turnos: StrictInt = Field(default=500, ge=1, le=500)


async def rodar_torneio(entrada: TorneioEntrada):
    fabricas = dict(servico.FABRICAS_AGENTES)
    desconhecidos = sorted(set(entrada.agentes) - fabricas.keys())
    if desconhecidos:
        raise HTTPException(422, detail={"agentes_invalidos": desconhecidos})

    rng = random.Random(entrada.seed)
    contagem = Counter()
    assentos = []
    for tipo in entrada.agentes:
        contagem[tipo] += 1
        assentos.append({"nome": f"{tipo}_{contagem[tipo]}",
                        "controlador": "agente", "agente_id": tipo})
    vitorias = Counter({a["nome"]: 0 for a in assentos})
    sem_vencedor = 0
    turnos = 0
    inicio = perf_counter()

    for i in range(entrada.partidas):
        ordem = assentos.copy()
        rng.shuffle(ordem)
        sessao = servico.SessaoPartida(ordem, fabricas=fabricas,
                                      seed=rng.getrandbits(64),
                                      max_turnos=entrada.max_turnos)
        # Sessões privadas: não entram no dicionário de partidas públicas.
        await sessao.iniciar()
        if sessao.tarefa is not None:
            await sessao.tarefa
        if sessao.status != "finalizada":
            raise HTTPException(500, detail={"erro": "falha_na_partida",
                                             "partida": i + 1})
        vencedor = sessao.estado.vencedor
        if vencedor is None:
            sem_vencedor += 1
        else:
            vitorias[vencedor.nome] += 1
        turnos += sessao.turnos

    resultados = [{"nome": a["nome"], "agente_id": a["agente_id"],
                   "vitorias": vitorias[a["nome"]],
                   "taxa_vitoria": 100 * vitorias[a["nome"]] / entrada.partidas}
                  for a in assentos]
    resultados.sort(key=lambda r: (-r["vitorias"], r["nome"]))
    return {"partidas": entrada.partidas, "seed": entrada.seed,
            "max_turnos": entrada.max_turnos, "sem_vencedor": sem_vencedor,
            "media_turnos": turnos / entrada.partidas,
            "tempo_segundos": round(perf_counter() - inicio, 3),
            "resultados": resultados}


@router.get("/agentes")
def listar_agentes():
    return {"agentes": sorted(servico.FABRICAS_AGENTES)}


@router.post("")
async def criar_torneio(entrada: TorneioEntrada):
    # Limita a um torneio por processo, sem bloquear o loop da API.
    if _lock.locked():
        raise HTTPException(429, detail="Já existe um torneio em execução.")
    async with _lock:
        return await rodar_torneio(entrada)
