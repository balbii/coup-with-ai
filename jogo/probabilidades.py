from collections import Counter
from itertools import combinations
from math import comb, prod

from .componentes import (
    Personagem,
    Acao,
    BLOQUEIO_POR_ACAO
)

### Contabilizar as cartas desconhecidas pelo agente
def remaining_cards(estado, nome):

    remaining = Counter({
        personagem: 3
        for personagem in Personagem
    })

    proprio = next(
        j for j in estado.jogadores
        if j.nome == nome
    )

    # Remove as cartas do próprio agente.
    remaining.subtract(
        carta.personagem
        for carta in proprio.cartas
    )

    # Remove as cartas publicamente reveladas.
    for jogador in estado.jogadores:

        if hasattr(jogador, "cartas_reveladas"):
            remaining.subtract(
                Personagem[p]
                for p in jogador.cartas_reveladas
            )

        else:
            remaining.subtract(
                carta.personagem
                for carta in jogador.cartas_mortas
            )

    if any(q < 0 for q in remaining.values()):
        raise ValueError("Contagem inconsistente")

    return remaining


### Retorna a quantidade de influências vivas.
def hand_size(jogador):

    if hasattr(jogador, "influencias"):
        return jogador.influencias

    return len(jogador.cartas)

### Gera as mãos possíveis de um adversário e suas respectivas probabilidades.
def enumerate_worlds(remaining, n):
    
    cards = list(remaining.elements())

    if (
        any(q < 0 for q in remaining.values())
        or not 0 <= n <= len(cards)
    ):
        raise ValueError("Contagem inválida")

    worlds = Counter(
        tuple(sorted(hand, key=lambda p: p.name))
        for hand in combinations(cards, n)
    )

    total = comb(len(cards), n)

    for world, count in worlds.items():
        yield world, count / total




### Probabilidade de declarar um personagem considerando determinada mão.
def likelihood(world, personagem):

# probabilidades escolhidas arbritrariamente == TESTAR SE VAMOS DEIXAR ESSA MESMO
    if personagem in world:
        return 0.8

    return 0.2




### Atualiza as probabilidades dos mundos considerando as declarações observadas.
def posterior_worlds(remaining, n, declarations=()):

    declarations = tuple(declarations)

    weighted = []

    for world, prior in enumerate_worlds(remaining, n):

        evidence = prod(
            likelihood(world, personagem)
            for personagem in declarations
        )

        weight = prior * evidence

        weighted.append((world, weight))

    total = sum(
        weight for _, weight in weighted
    )

    if total == 0:
        raise ValueError("Evidência impossível")

    return [
        (world, weight / total)
        for world, weight in weighted
    ]



### Calcula a probabilidade de uma proposição ser verdadeira.
def prob(phi, remaining, n, declarations=()):
    
    return sum(
        p
        for world, p in posterior_worlds(
            remaining, n, declarations
        )
        if phi(world)
    )



### Calcula a probabilidade de possuir cada personagem.
def character_beliefs(remaining, n, declarations=()):

    worlds = posterior_worlds(
        remaining, n, declarations
    )

    return {
        personagem: sum(
            p
            for world, p in worlds
            if personagem in world
        )
        for personagem in Personagem
    }



### Calcula as crenças sobre todos os adversários vivos.
def beliefs(estado, nome, declarations=None):

    declarations = declarations or {}

    remaining = remaining_cards(estado, nome)

    return {
        jogador.nome: character_beliefs(
            remaining,
            hand_size(jogador),
            declarations.get(jogador.nome, ())
        )

        for jogador in estado.jogadores

        if jogador.nome != nome
        and jogador.esta_vivo
    }




###  Probabilidade a priori de existir um bloqueio verdadeiro contra a ação.
def probability_block(estado, nome, acao, alvo=None):

    blockers = BLOQUEIO_POR_ACAO[acao]

    if not blockers:
        return 0.0

    remaining = remaining_cards(estado, nome)

    if acao == Acao.AJUDA_EXTERNA:

        n = sum(
            hand_size(jogador)
            for jogador in estado.jogadores
            if jogador.nome != nome
        )

    else:

        jogador = next(
            j for j in estado.jogadores
            if j.nome == alvo and j.nome != nome
        )

        n = hand_size(jogador)

    N = sum(remaining.values())

    K = sum(
        remaining[p]
        for p in blockers
    )

    return 1 - comb(N - K, n) / comb(N, n)