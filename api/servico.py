import asyncio
from copy import deepcopy
from dataclasses import dataclass
import logging
import random
import secrets
from typing import Callable
from uuid import uuid4

from jogo import Acao, Agente, AgenteAleatorio, Carta, EstadoDoJogo, Personagem, Reacao, TipoReacao
from jogo.agente_logico import AgenteLogico
from jogo.agente_probabilistico import AgenteProbabilistico
from jogo.componentes import ACOES_COM_ALVO
from .coordenador import EventoTurno, PedidoDecisao, conduzir_turno
from jogo.agente_heuristico import AgenteHeuristico, ConfiguracaoHeuristica, JustificativaHeuristica, PesosHeuristicos


logger = logging.getLogger(__name__)


class ErroAPI(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        self.status = status
        self.codigo = codigo
        self.mensagem = mensagem


@dataclass(frozen=True)
class JogadorObservavel:
    nome: str
    moedas: int
    influencias: int
    cartas_reveladas: tuple[str, ...]
    cartas: tuple[Carta, ...] | None

    @property
    def esta_vivo(self):
        return self.influencias > 0


class VisaoAgente:
    def __init__(self, estado: EstadoDoJogo, nome: str, eventos: list[dict]):
        self.jogadores = tuple(
            JogadorObservavel(
                jogador.nome,
                jogador.moedas,
                len(jogador.cartas),
                tuple(c.personagem.name for c in jogador.cartas_mortas),
                tuple(Carta(c.personagem) for c in jogador.cartas)
                if jogador.nome == nome else None,
            )
            for jogador in estado.jogadores
        )
        jogadores_por_nome = {j.nome: j for j in self.jogadores}
        self.jogador_da_vez = self.jogadores[estado.turno_atual]
        self.acao_pendente = estado.acao_pendente
        self.autor_acao = self.jogador_da_vez if self.acao_pendente is not None else None
        self.alvo_acao = jogadores_por_nome[estado.alvo_acao.nome] if estado.alvo_acao else None
        self.bloqueio = jogadores_por_nome[estado.bloqueio.nome] if estado.bloqueio else None
        self.influencia_declarada_bloqueio = estado.influencia_declarada_bloqueio
        self.desafio = jogadores_por_nome[estado.desafio.nome] if estado.desafio else None
        self.desafio_pendente = estado.desafio_pendente
        self.sucesso_desafio = estado.sucesso_desafio
        self.historico = tuple(deepcopy(evento) for evento in eventos)
        self._nome = nome
        self._acoes = tuple(estado.acoes_disponiveis())
        self._alvos = tuple(j.nome for j in estado.alvos_disponiveis())
        self._reacoes = tuple(estado.reacoes_disponiveis(nome))
        
        
    def acoes_disponiveis(self):
        return list(self._acoes)

    def alvos_disponiveis(self):
        return [j for j in self.jogadores if j.nome in self._alvos]

    def reacoes_disponiveis(self, nome: str):
        return list(self._reacoes) if nome == self._nome else []

def _criar_heuristico(nome: str, _rng: random.Random, configuracao=None):
    return AgenteHeuristico(nome, configuracao)


FABRICAS_AGENTES: dict[str, Callable[..., Agente]] = {
    "aleatorio": AgenteAleatorio,
    "logico": lambda nome, rng: AgenteLogico(nome),
    "heuristico": _criar_heuristico,
    "probabilistico": AgenteProbabilistico,
}

def _configuracao_heuristica(dados: dict) -> ConfiguracaoHeuristica:
    try:
        pesos = dados.get("pesos")
        return ConfiguracaoHeuristica(**{
            **dados,
            "pesos": PesosHeuristicos(**pesos) if pesos is not None else None
        })
    except TypeError as exc:
        raise ErroAPI(422, "pesos_invalidos", "Informe apenas os quatro pesos heurísticos, todos obrigatórios.") from exc
    except ValueError as exc:
        raise ErroAPI(422, "pesos_invalidos", str(exc)) from exc

        
class SessaoPartida:
    def __init__(self, assentos: list[dict], fabricas=None, max_turnos: int = 500,
                 *, seed: int | None = None, intervalo_turno: int = 0):

        self.intervalo_turno = intervalo_turno

        if type(intervalo_turno) is not int or not 0 <= intervalo_turno <= 60:
            raise ErroAPI(
                422,
                "intervalo_invalido",
                "O intervalo deve ser um inteiro entre 0 e 60."
            )

        if intervalo_turno > 0 and any(
            a["controlador"] == "humano" for a in assentos
        ):
            raise ErroAPI(
                422,
                "intervalo_invalido",
                "O intervalo só é permitido em partidas entre agentes."
            )

        if not 2 <= len(assentos) <= 6:
            raise ErroAPI(422, "assentos_invalidos", "Informe de 2 a 6 jogadores.")
        nomes = [a["nome"] for a in assentos]
        if any(not isinstance(n, str) or not n.strip() for n in nomes) or len(set(nomes)) != len(nomes):
            raise ErroAPI(422, "nomes_invalidos", "Os nomes devem ser únicos e não vazios.")
        humanos = [a for a in assentos if a["controlador"] == "humano"]
        if len(humanos) > 1:
            raise ErroAPI(422, "humanos_invalidos", "Esta versão aceita no máximo um humano.")

        self.fabricas = fabricas or FABRICAS_AGENTES
        for assento in assentos:
            if assento["controlador"] not in ("humano", "agente"):
                raise ErroAPI(422, "controlador_invalido", "Controlador desconhecido.")
            if assento["controlador"] == "agente" and assento.get("agente_id") not in self.fabricas:
                raise ErroAPI(422, "agente_invalido", "Agente não registrado.")
            if assento["controlador"] == "humano" and assento.get("agente_id") is not None:
                raise ErroAPI(422, "agente_invalido", "Assento humano não usa agente_id.")
         
            configuracao = assento.get("config_heuristica")

            if configuracao is not None:
                if (assento["controlador"] != "agente"
                        or assento.get("agente_id") != "heuristico"):
                    raise ErroAPI(
                        422,
                        "configuracao_invalida",
                        "A configuração é exclusiva do agente heurístico."
                    )

                _configuracao_heuristica(configuracao)

            if configuracao is not None:
                if (assento["controlador"] != "agente"
                        or assento.get("agente_id") != "heuristico"):
                    raise ErroAPI(
                        422,
                        "configuracao_invalida",
                        "A configuração é exclusiva do agente heurístico."
                    )

                _configuracao_heuristica(configuracao)
                
        self.id = str(uuid4())
        self.assentos = [
            {"id": f"j{i+1}", "nome": a["nome"], "controlador": a["controlador"]}
            for i, a in enumerate(assentos)
        ]
        self.id_por_nome = {a["nome"]: a["id"] for a in self.assentos}
        self.nome_por_id = {a["id"]: a["nome"] for a in self.assentos}
        self.humano = humanos[0]["nome"] if humanos else None
        self.token_humano = secrets.token_urlsafe(32) if self.humano else None
        self.token_observador = secrets.token_urlsafe(32)
        self.agentes = {}

        self.configuracoes_heuristicas: dict[
            str, ConfiguracaoHeuristica
        ] = {}

        self.justificativas_heuristicas: dict[
            str, tuple[str, JustificativaHeuristica]
        ] = {}

        for i, a in enumerate(assentos):
            if a["controlador"] != "agente":
                continue

            rng = random.Random(
                f"agente:{seed}:{i}" if seed is not None else None
            )

            fabrica = self.fabricas[a["agente_id"]]

            if a["agente_id"] == "heuristico":
                dados = a.get("config_heuristica")

                configuracao = (
                    _configuracao_heuristica(dados)
                    if dados is not None
                    else ConfiguracaoHeuristica()
                )

                self.configuracoes_heuristicas[
                    self.id_por_nome[a["nome"]]
                ] = configuracao

                self.agentes[a["nome"]] = fabrica(
                    a["nome"], rng, configuracao
                )
            else:
                self.agentes[a["nome"]] = fabrica(
                    a["nome"], rng
                )

        self.estado = EstadoDoJogo.nova_partida(nomes, seed=seed)
        self.lock = asyncio.Lock()
        self.inscritos: set[asyncio.Queue] = set()
        self.eventos: list[dict] = []
        self.sequencia = 0
        self.versao = 0
        self.numero_decisao = 0
        self.decisao_id = None
        self.pedido: PedidoDecisao | None = None
        self.fluxo = None
        self.turnos = 0
        self.max_turnos = max_turnos
        self.status = "em_andamento"
        self.tarefa: asyncio.Task | None = None
        self._novo_turno()

    def papel(self, token: str | None):
        if not token:
            raise ErroAPI(401, "sem_credencial", "Credencial necessária.")
        if self.token_humano and secrets.compare_digest(token, self.token_humano):
            return "humano"
        if secrets.compare_digest(token, self.token_observador):
            return "observador"
        raise ErroAPI(403, "credencial_invalida", "Credencial inválida.")

    def _avisar(self):
        for fila in self.inscritos:
            if fila.empty():
                fila.put_nowait(self.versao)

    def _registrar(self, evento: EventoTurno):
        self.sequencia += 1
        self.versao += 1
        dados = {
            chave: self.id_por_nome.get(valor, valor)
            if chave in ("jogador", "desafiado", "alvo", "proximo", "vencedor")
            else valor
            for chave, valor in evento.dados.items()
        }
        self.eventos.append({"sequencia": self.sequencia, "tipo": evento.tipo, "dados": dados})
        self._avisar()

    def _adotar_pedido(self, pedido: PedidoDecisao):
        self.pedido = pedido
        self.numero_decisao += 1
        self.decisao_id = f"d{self.numero_decisao}"
        self.versao += 1
        self._avisar()

    def _novo_turno(self):
        self.fluxo = conduzir_turno(self.estado)
        self._adotar_pedido(next(self.fluxo))

    def _aplicar(self, decisao):
        try:
            item = self.fluxo.send(decisao)
            while True:
                if isinstance(item, EventoTurno):
                    self._registrar(item)
                    item = self.fluxo.send(None)
                else:
                    self._adotar_pedido(item)
                    return
        except StopIteration:
            self.turnos += 1
            if self.estado.vencedor or self.turnos >= self.max_turnos:
                self.status = "finalizada"
                self.pedido = None
                self.decisao_id = None
                self._registrar(EventoTurno("partida_finalizada", {
                    "vencedor": self.estado.vencedor.nome if self.estado.vencedor else None,
                    "turnos": self.turnos,
                }))
            else:
                self._novo_turno()

    def _opcoes(self):
        pedido = self.pedido
        if pedido is None:
            return None
        if pedido.tipo == "acao":
            acoes = self.estado.acoes_disponiveis()
            return {
                "acoes": [a.name for a in acoes],
                "alvos": [self.id_por_nome[j.nome] for j in self.estado.alvos_disponiveis()],
                "acoes_com_alvo": [a.name for a in acoes if a in ACOES_COM_ALVO],
            }
        if pedido.tipo == "reacao":
            return {"reacoes": [
                {"tipo": r.tipo.name, "influencia": r.influencia.name if r.influencia else None}
                for r in self.estado.reacoes_disponiveis(pedido.jogador)
            ] + [{"tipo": "PASSAR", "influencia": None}]}
        if pedido.tipo == "carta_perdida":
            jogador = next(j for j in self.estado.jogadores if j.nome == pedido.jogador)
            return {"cartas": [c.personagem.name for c in jogador.cartas]}
        return {
            "cartas": [c.personagem.name for c in self.estado.opcoes_de_troca()],
            "quantidade": len(self.estado.jogador_da_vez.cartas),
        }

    def _visao(self, papel: str, desde: int = 0):
        estado = self.estado
        visao = {
            "partida_id": self.id,
            "status": self.status,
            "versao": self.versao,
            "ultima_sequencia": self.sequencia,
            "intervalo_turno": self.intervalo_turno,
            "jogadores": [
                {
                    **a,
                    "moedas": j.moedas,
                    "influencias": len(j.cartas),
                    "cartas_reveladas": [
                        c.personagem.name for c in j.cartas_mortas
                    ],
                    "vivo": j.esta_vivo,
                }
                for a, j in zip(self.assentos, estado.jogadores)
            ],
            "jogador_da_vez": self.id_por_nome[estado.jogador_da_vez.nome],
            "acao_pendente": estado.acao_pendente.name if estado.acao_pendente else None,
            "alvo": self.id_por_nome.get(estado.alvo_acao.nome) if estado.alvo_acao else None,
            "bloqueio": self.id_por_nome.get(estado.bloqueio.nome) if estado.bloqueio else None,
            "desafio": self.id_por_nome.get(estado.desafio.nome) if estado.desafio else None,
            "fase": self.pedido.tipo if self.pedido else None,
            "aguardando": self.id_por_nome[self.pedido.jogador] if self.pedido else None,
            "vencedor": self.id_por_nome[estado.vencedor.nome] if estado.vencedor else None,
            "eventos": [
                e for e in self.eventos if e["sequencia"] > desde
            ],
        }

        if papel == "humano":
            jogador = next(
                j for j in estado.jogadores if j.nome == self.humano
            )
            visao["meu_assento"] = self.id_por_nome[self.humano]
            visao["minhas_cartas"] = [
                c.personagem.name for c in jogador.cartas
            ]

            if self.pedido and self.pedido.jogador == self.humano:
                visao["decisao_pendente"] = {
                    "id": self.decisao_id,
                    "tipo": self.pedido.tipo,
                    "opcoes": self._opcoes(),
                }
            else:
                visao["decisao_pendente"] = None

        return visao

    async def ler(self, token: str, desde: int = 0):
        papel = self.papel(token)
        async with self.lock:
            return self._visao(papel, desde)

    def _validar_resultado(self, decisao):
        pedido = self.pedido
        if pedido.tipo == "acao":
            if not isinstance(decisao, tuple) or len(decisao) != 2:
                raise ValueError("Ação inválida.")
            acao, alvo = decisao
            if acao not in self.estado.acoes_disponiveis():
                raise ValueError("Ação indisponível.")
            if acao in ACOES_COM_ALVO:
                if alvo not in [j.nome for j in self.estado.alvos_disponiveis()]:
                    raise ValueError("Alvo indisponível.")
            elif alvo is not None:
                raise ValueError("Esta ação não aceita alvo.")
        elif pedido.tipo == "reacao":
            if decisao is not None and decisao not in self.estado.reacoes_disponiveis(pedido.jogador):
                raise ValueError("Reação indisponível.")
        elif pedido.tipo == "carta_perdida":
            jogador = next(j for j in self.estado.jogadores if j.nome == pedido.jogador)
            if type(decisao) is not int or not 0 <= decisao < len(jogador.cartas):
                raise ValueError("Índice de carta inválido.")
        else:
            opcoes = self.estado.opcoes_de_troca()
            quantidade = len(self.estado.jogador_da_vez.cartas)
            if (not isinstance(decisao, tuple) or len(decisao) != quantidade
                    or any(type(i) is not int or not 0 <= i < len(opcoes) for i in decisao)
                    or len(set(decisao)) != quantidade):
                raise ValueError("Índices de troca inválidos.")
        return decisao

    def _converter_entrada(self, dados: dict):
        pedido = self.pedido
        if dados.get("tipo") != pedido.tipo:
            raise ValueError("Tipo de decisão incompatível com a fase.")
        if pedido.tipo == "acao":
            acao = Acao.__members__.get(dados.get("acao"))
            alvo_id = dados.get("alvo_id")
            if alvo_id is not None and alvo_id not in self.nome_por_id:
                raise ValueError("Alvo desconhecido.")
            return acao, self.nome_por_id.get(alvo_id)
        if pedido.tipo == "reacao":
            tipo = dados.get("reacao")
            if tipo == "PASSAR":
                return None
            if tipo == "DESAFIO":
                return Reacao(TipoReacao.DESAFIO)
            if tipo == "BLOQUEIO":
                influencia = Personagem.__members__.get(dados.get("influencia"))
                return Reacao(TipoReacao.BLOQUEIO, influencia)
            raise ValueError("Reação desconhecida.")
        if pedido.tipo == "carta_perdida":
            return dados.get("indice")
        indices = dados.get("indices")
        return tuple(indices) if isinstance(indices, list) else None

    async def decidir(self, token: str, dados: dict):
        if self.papel(token) != "humano":
            raise ErroAPI(403, "somente_jogador", "O observador não pode decidir.")
        async with self.lock:
            if self.status != "em_andamento" or self.pedido is None:
                raise ErroAPI(409, "partida_encerrada", "A partida não aceita decisões.")
            if self.pedido.jogador != self.humano:
                raise ErroAPI(409, "fora_da_vez", "Não há decisão humana pendente.")
            if dados.get("decisao_id") != self.decisao_id:
                raise ErroAPI(409, "decisao_obsoleta", "A decisão já foi processada ou mudou.")
            try:
                decisao = self._validar_resultado(self._converter_entrada(dados))
            except (ValueError, TypeError) as exc:
                raise ErroAPI(422, "decisao_invalida", str(exc)) from exc
            self._aplicar(decisao)
            resposta = self._visao("humano")
            self._agendar()
            return resposta

    def _agendar(self):
        if (self.status != "em_andamento" or self.pedido is None
                or self.pedido.jogador == self.humano):
            return
        if self.tarefa is not None and not self.tarefa.done():
            self.tarefa.add_done_callback(lambda _: self._agendar())
            return
        self.tarefa = asyncio.create_task(self._avancar_agentes())

    async def iniciar(self):
        async with self.lock:
            self._agendar()

    async def _avancar_agentes(self):
        while True:
            try:
                async with self.lock:
                    if (self.status != "em_andamento" or self.pedido is None
                            or self.pedido.jogador == self.humano):
                        return
                    pedido = self.pedido
                    versao = self.versao
                    agente = self.agentes[pedido.jogador]
                    visao = VisaoAgente(self.estado, pedido.jogador, self.eventos)
                    jogador = next(j for j in visao.jogadores if j.nome == pedido.jogador)
                    opcoes = ([Carta(c.personagem) for c in self.estado.opcoes_de_troca()]
                              if pedido.tipo == "troca" else None)
                if pedido.tipo == "acao" and self.intervalo_turno > 0:
                    await asyncio.sleep(self.intervalo_turno)
                if pedido.tipo == "acao":
                    decisao = await asyncio.to_thread(agente.escolher_acao, visao)
                elif pedido.tipo == "reacao":
                    decisao = await asyncio.to_thread(agente.reagir, visao)
                elif pedido.tipo == "carta_perdida":
                    decisao = await asyncio.to_thread(agente.escolher_carta_perdida, visao, jogador)
                else:
                    decisao = await asyncio.to_thread(agente.escolher_troca, visao, opcoes)
                async with self.lock:
                    if self.versao != versao or self.pedido != pedido:
                        continue

                    decisao = self._validar_resultado(decisao)

                    if isinstance(agente, AgenteHeuristico):
                        justificativa = agente.justificativa

                        if justificativa is not None:
                            self.justificativas_heuristicas[
                                self.decisao_id
                            ] = (
                                self.id_por_nome[pedido.jogador],
                                justificativa
                            )

                    self._aplicar(decisao)
            except Exception:
                logger.exception("Falha ao avançar agentes na partida %s", self.id)
                async with self.lock:
                    self.status = "erro"
                    self.pedido = None
                    self.decisao_id = None
                    self._registrar(EventoTurno("partida_interrompida", {}))
                return
            await asyncio.sleep(0)

    async def inscrever(self, token: str):
        papel = self.papel(token)
        fila = asyncio.Queue(maxsize=1)
        async with self.lock:
            self.inscritos.add(fila)
            visao = self._visao(papel)
        return papel, fila, visao

    async def desinscrever(self, fila: asyncio.Queue):
        async with self.lock:
            self.inscritos.discard(fila)
