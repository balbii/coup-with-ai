from dataclasses import dataclass, field

from jogo import EstadoDoJogo, TipoReacao
from jogo.componentes import ACOES_QUE_TIRAM_INFLUENCIA, PERSONAGEM_POR_ACAO
from jogo.partida import ordem_de_reacao


@dataclass(frozen=True)
class PedidoDecisao:
    tipo: str
    jogador: str


@dataclass(frozen=True)
class EventoTurno:
    tipo: str
    dados: dict = field(default_factory=dict)


def _janela_de_reacoes(estado: EstadoDoJogo):
    for jogador in ordem_de_reacao(estado):
        opcoes = estado.reacoes_disponiveis(jogador.nome)
        if not opcoes:
            continue

        reacao = yield PedidoDecisao("reacao", jogador.nome)
        if reacao is None:
            yield EventoTurno("reacao_passada", {"jogador": jogador.nome})
            continue
        if reacao not in opcoes:
            raise ValueError("Reação indisponível.")

        if reacao.tipo is TipoReacao.BLOQUEIO:
            estado.bloqueio_acao(jogador.nome, reacao.influencia)
            yield EventoTurno("bloqueio_declarado", {
                "jogador": jogador.nome,
                "influencia": reacao.influencia.name,
            })
            return TipoReacao.BLOQUEIO

        defensor = estado.bloqueio or estado.jogador_da_vez
        influencia = (
            estado.influencia_declarada_bloqueio
            if estado.bloqueio else PERSONAGEM_POR_ACAO[estado.acao_pendente]
        )
        estado.desafio_acao(jogador.nome)
        yield EventoTurno("desafio_declarado", {
            "jogador": jogador.nome,
            "desafiado": defensor.nome,
            "influencia": influencia.name,
        })
        yield EventoTurno("desafio_resultado", {
            "sucesso": estado.sucesso_desafio,
            "desafiado": defensor.nome,
            "influencia": influencia.name,
        })
        perdedor = estado.perdedor_do_desafio
        indice = yield PedidoDecisao("carta_perdida", perdedor.nome)
        carta = perdedor.cartas[indice]
        estado.resolver_desafio(indice)
        yield EventoTurno("influencia_perdida", {
            "jogador": perdedor.nome,
            "influencia": carta.personagem.name,
        })
        return TipoReacao.DESAFIO
    return None


def conduzir_turno(estado: EstadoDoJogo):
    autor = estado.jogador_da_vez.nome
    acao, alvo = yield PedidoDecisao("acao", autor)
    estado.declarar_acao(acao, alvo)
    yield EventoTurno("acao_declarada", {
        "jogador": autor, "acao": acao.name, "alvo": alvo,
    })

    primeira_reacao = yield from _janela_de_reacoes(estado)
    if primeira_reacao is TipoReacao.BLOQUEIO:
        yield from _janela_de_reacoes(estado)

    indice = None
    carta = None
    vitima = estado.alvo_acao
    tera_efeito = estado.acao_tera_efeito
    acao_pendente = estado.acao_pendente
    if tera_efeito and acao_pendente in ACOES_QUE_TIRAM_INFLUENCIA:
        indice = yield PedidoDecisao("carta_perdida", vitima.nome)
        carta = vitima.cartas[indice]

    estado.executar_acao(indice)
    yield EventoTurno("acao_resolvida", {
        "jogador": autor, "acao": acao.name, "teve_efeito": tera_efeito,
    })
    if carta is not None:
        yield EventoTurno("influencia_perdida", {
            "jogador": vitima.nome, "influencia": carta.personagem.name,
        })

    if estado.troca_pendente:
        yield EventoTurno("troca_iniciada", {"jogador": autor})
        indices = yield PedidoDecisao("troca", autor)
        estado.finalizar_troca(indices)
        yield EventoTurno("troca_concluida", {"jogador": autor})

    estado.finalizar_turno()
    yield EventoTurno("turno_finalizado", {
        "jogador": autor,
        "proximo": estado.jogador_da_vez.nome if estado.vencedor is None else None,
        "vencedor": estado.vencedor.nome if estado.vencedor else None,
    })
