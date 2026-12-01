
from typing import Dict, Optional

from .componentes import Jogador, TipoReacao, ACOES_QUE_TIRAM_INFLUENCIA
from .estado import EstadoDoJogo
from .agentes import Agente, AgenteAleatorio


# 1. ORDEM EM QUE OS JOGADORES SÃO CONSULTADOS
# O mais interessado responde primeiro: o alvo da ação,
# ou o autor da ação quando o que está em jogo é um bloqueio.
def ordem_de_reacao(estado: EstadoDoJogo):
    total = len(estado.jogadores)

    ordem = [
        estado.jogadores[(estado.turno_atual + i) % total]
        for i in range(1, total)
    ]

    if estado.bloqueio is not None:
        prioritario = estado.jogador_da_vez
        ordem.remove(estado.bloqueio)
    else:
        prioritario = estado.alvo_acao

    if prioritario is not None:
        if prioritario in ordem:
            ordem.remove(prioritario)
        ordem.insert(0, prioritario)

    return [
        jogador
        for jogador in ordem
        if jogador.esta_vivo
    ]


# 2. CONSULTAR ATÉ ALGUÉM REAGIR
def _coletar_reacao(estado, agentes):
    for jogador in ordem_de_reacao(estado):

        if not estado.reacoes_disponiveis(jogador.nome):
            continue

        reacao = agentes[jogador.nome].reagir(estado)

        if reacao is not None:
            return jogador, reacao

    return None, None


# 3. APLICAR A REAÇÃO ESCOLHIDA
def _aplicar_reacao(estado, agentes, jogador, reacao):
    if reacao.tipo is TipoReacao.BLOQUEIO:
        estado.bloqueio_acao(jogador.nome, reacao.influencia)
        return

    estado.desafio_acao(jogador.nome)

    perdedor = estado.perdedor_do_desafio
    indice = agentes[perdedor.nome].escolher_carta_perdida(
        estado,
        perdedor
    )

    estado.resolver_desafio(indice)


# 4. UM TURNO COMPLETO
def jogar_turno(estado: EstadoDoJogo, agentes: Dict[str, Agente]):
    agente = agentes[estado.jogador_da_vez.nome]

    acao, alvo = agente.escolher_acao(estado)
    estado.declarar_acao(acao, alvo)

    jogador, reacao = _coletar_reacao(estado, agentes)

    if reacao is not None:
        _aplicar_reacao(estado, agentes, jogador, reacao)

        # Um bloqueio declarado ainda pode ser desafiado
        if reacao.tipo is TipoReacao.BLOQUEIO:
            desafiante, desafio = _coletar_reacao(estado, agentes)

            if desafio is not None:
                _aplicar_reacao(
                    estado,
                    agentes,
                    desafiante,
                    desafio
                )

    # Quem perde influência é quem escolhe qual revelar
    indice = None

    if (
        estado.acao_tera_efeito
        and estado.acao_pendente in ACOES_QUE_TIRAM_INFLUENCIA
    ):
        indice = agentes[estado.alvo_acao.nome].escolher_carta_perdida(
            estado,
            estado.alvo_acao
        )

    estado.executar_acao(indice)

    if estado.troca_pendente:
        indices = agente.escolher_troca(
            estado,
            estado.opcoes_de_troca()
        )
        estado.finalizar_troca(indices)

    estado.finalizar_turno()


# 5. PARTIDA DO INÍCIO AO FIM
def jogar_partida(
    estado: EstadoDoJogo,
    agentes: Dict[str, Agente],
    max_turnos: int = 500
) -> Optional[Jogador]:

    turnos = 0

    while estado.vencedor is None and turnos < max_turnos:
        jogar_turno(estado, agentes)
        turnos += 1

    if estado.vencedor is not None:
        estado.historico.append(
            f"VENCEDOR: {estado.vencedor.nome} em {turnos} turnos"
        )
    else:
        estado.historico.append(
            f"Partida encerrada sem vencedor em {max_turnos} turnos"
        )

    return estado.vencedor


# 6. UM AGENTE ALEATÓRIO PARA CADA JOGADOR
def agentes_aleatorios(
    estado: EstadoDoJogo,
    chance_de_reagir: float = 0.25
):
    return {
        jogador.nome: AgenteAleatorio(
            jogador.nome,
            estado.rng,
            chance_de_reagir
        )
        for jogador in estado.jogadores
    }
