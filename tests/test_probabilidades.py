from collections import Counter
from unittest import TestCase

from jogo import EstadoDoJogo, Personagem, Acao
from api.servico import VisaoAgente

from jogo.probabilidades import (
    remaining_cards,
    enumerate_worlds,
    prob,
    beliefs,
    probability_block
)


class TestProbabilidades(TestCase):

    def test_prior_posterior(self):

        d = Personagem.DUQUE

        remaining = Counter({
            d: 2,
            Personagem.CAPITAO: 2,
            Personagem.ASSASSINO: 3,
            Personagem.EMBAIXADOR: 3,
            Personagem.CONDESSA: 3
        })

        # A soma dos mundos precisa ser 1.
        self.assertAlmostEqual(
            sum(
                p for _, p
                in enumerate_worlds(remaining, 2)
            ),
            1
        )

        # Probabilidade antes da evidência.
        prior = prob(
            lambda world: d in world,
            remaining,
            2
        )

        self.assertAlmostEqual(prior, 23 / 78)

        # Probabilidade após a declaração.
        posterior = prob(
            lambda world: d in world,
            remaining,
            2,
            declarations=[d]
        )

        self.assertAlmostEqual(
            posterior,
            92 / 147
        )

    def test_estado(self):

        estado = EstadoDoJogo.nova_partida(
            ["A", "B", "C"],
            seed=42
        )

        visao = VisaoAgente(
            estado, "A", []
        )

        self.assertEqual(
            sum(remaining_cards(estado, "A").values()),
            13
        )

        self.assertEqual(
            remaining_cards(estado, "A"),
            remaining_cards(visao, "A")
        )

        antes = beliefs(estado, "A")

        # Troca as mãos ocultas dos adversários.
        b = estado.jogadores[1]
        c = estado.jogadores[2]

        b.cartas, c.cartas = c.cartas, b.cartas

        # As crenças não podem mudar.
        self.assertEqual(
            antes,
            beliefs(estado, "A")
        )

        self.assertEqual(
            antes,
            beliefs(visao, "A")
        )

        self.assertEqual(
            probability_block(
                estado, "A", Acao.GOLPE
            ),
            0
        )