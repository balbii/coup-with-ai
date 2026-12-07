import random
from itertools import combinations

from .agentes import Agente

from .componentes import (
    Acao,
    Personagem,
    TipoReacao,
    ACOES_COM_ALVO,
    PERSONAGEM_POR_ACAO
)

from .estado import CUSTO_POR_ACAO

from .probabilidades import (
    remaining_cards,
    hand_size,
    prob,
    probability_block
)


###valores arbitrários, testar como o agente se sai e modificar qualquer coisa
COIN_VALUE = 1.0
INFLUENCE_VALUE = 12.0
ELIMINATION_BONUS = 5.0
OWN_INFLUENCE_PENALTY = 15.0
EXCHANGE_VALUE = 1.5

###  Calcula a utilidade esperada de uma decisão.
def expected_utility(outcomes):

    return sum(
        probability * utility
        for probability, utility in outcomes
    )


class AgenteProbabilistico(Agente):

    def __init__(self, nome, rng=None):
        super().__init__(nome)

        self.rng = (
            rng if rng is not None
            else random.Random()
        )

    def _meu_jogador(self, estado):

        return next(
            jogador
            for jogador in estado.jogadores
            if jogador.nome == self.nome
        )

    def _possui_personagem(self, estado, personagem):

        jogador = self._meu_jogador(estado)

        return any(
            carta.personagem == personagem
            for carta in jogador.cartas
        )

    def _recompensa(self, acao, alvo=None):

        if acao == Acao.RENDA:
            return 1 * COIN_VALUE

        if acao == Acao.AJUDA_EXTERNA:
            return 2 * COIN_VALUE

        if acao == Acao.IMPOSTO:
            return 3 * COIN_VALUE

        if acao == Acao.EXTORQUIR:
            return min(2, alvo.moedas) * COIN_VALUE

        if acao in (Acao.GOLPE, Acao.ASSASSINAR):

            recompensa = INFLUENCE_VALUE

            if hand_size(alvo) == 1:
                recompensa += ELIMINATION_BONUS

            return recompensa

        if acao == Acao.TROCAR:
            return EXCHANGE_VALUE

        return 0.0


    def _utilidade_acao(self, estado, acao, alvo=None):

        personagem = PERSONAGEM_POR_ACAO.get(acao)

        # Não realizar blefes nesta versão.
        if personagem is not None:

            if not self._possui_personagem(
                estado, personagem
            ):
                return float("-inf")

        recompensa = self._recompensa(acao, alvo)

        custo = (
            CUSTO_POR_ACAO.get(acao, 0)
            * COIN_VALUE
        )

        risco = probability_block(
            estado,
            self.nome,
            acao,
            alvo.nome if alvo is not None else None
        )

        sucesso = 1 - risco

        return expected_utility([
            (sucesso, recompensa - custo),
            (risco, 0.0)
        ])

    def escolher_acao(self, estado):

        options = []

        for acao in estado.acoes_disponiveis():

            if acao in ACOES_COM_ALVO:

                for alvo in estado.alvos_disponiveis():

                    eu = self._utilidade_acao(
                        estado, acao, alvo
                    )

                    options.append(
                        (eu, acao, alvo.nome)
                    )

            else:

                eu = self._utilidade_acao(
                    estado, acao
                )

                options.append(
                    (eu, acao, None)
                )

        maior_utilidade = max(
            option[0] for option in options
        )

        melhores = [
            option
            for option in options
            if option[0] == maior_utilidade
        ]

        _, acao, alvo = self.rng.choice(melhores)

        return acao, alvo

    def _probabilidade_blefe(
        self, estado, adversario, personagem
    ):

        remaining = remaining_cards(
            estado, self.nome
        )

        return prob(
            lambda world: personagem not in world,
            remaining,
            hand_size(adversario),
            declarations=[personagem]
        )


    def _utilidade_desafio(self, estado):

        if estado.bloqueio is not None:

            adversario = estado.bloqueio

            personagem = (
                estado.influencia_declarada_bloqueio
            )

        else:

            adversario = estado.jogador_da_vez

            personagem = PERSONAGEM_POR_ACAO.get(
                estado.acao_pendente
            )

        if personagem is None:
            return float("-inf")

        p_blefe = self._probabilidade_blefe(
            estado, adversario, personagem
        )

        recompensa = INFLUENCE_VALUE

        if hand_size(adversario) == 1:
            recompensa += ELIMINATION_BONUS

        penalidade = OWN_INFLUENCE_PENALTY

        if hand_size(self._meu_jogador(estado)) == 1:
            penalidade *= 2

        return expected_utility([
            (p_blefe, recompensa),
            (1 - p_blefe, -penalidade)
        ])

    def reagir(self, estado):

        reacoes = estado.reacoes_disponiveis(
            self.nome
        )

        # Passar é sempre uma opção.
        options = [(0.0, None)]

        for reacao in reacoes:

            if reacao.tipo == TipoReacao.BLOQUEIO:

                if not self._possui_personagem(
                    estado, reacao.influencia
                ):
                    continue

                if estado.acao_pendente == Acao.ASSASSINAR:

                    eu = OWN_INFLUENCE_PENALTY

                    if hand_size(
                        self._meu_jogador(estado)
                    ) == 1:
                        eu *= 2

                elif estado.acao_pendente == Acao.EXTORQUIR:

                    eu = min(
                        2,
                        self._meu_jogador(estado).moedas
                    ) * COIN_VALUE

                else:
                    eu = 2 * COIN_VALUE

                options.append((eu, reacao))

            elif reacao.tipo == TipoReacao.DESAFIO:

                eu = self._utilidade_desafio(
                    estado
                )

                options.append((eu, reacao))

        melhor = max(
            options,
            key=lambda option: option[0]
        )

        return melhor[1]

    def _valor_carta(self, carta):

        valores = {
            Personagem.DUQUE: 5,
            Personagem.CAPITAO: 4,
            Personagem.ASSASSINO: 4,
            Personagem.CONDESSA: 3,
            Personagem.EMBAIXADOR: 2
        }

        return valores[carta.personagem]

    def _valor_mao(self, cartas):

        valor = sum(
            self._valor_carta(carta)
            for carta in cartas
        )

        diversidade = len({
            carta.personagem
            for carta in cartas
        })

        return valor + diversidade

    def escolher_carta_perdida(self, estado, jogador):

        return min(
            range(len(jogador.cartas)),
            key=lambda i: self._valor_carta(
                jogador.cartas[i]
            )
        )

    def escolher_troca(self, estado, opcoes):

        quantidade = hand_size(
            self._meu_jogador(estado)
        )

        options = []

        for indices in combinations(
            range(len(opcoes)),
            quantidade
        ):

            cartas = [
                opcoes[i]
                for i in indices
            ]

            valor = self._valor_mao(cartas)

            options.append((valor, indices))

        melhor = max(
            options,
            key=lambda option: option[0]
        )

        return melhor[1]