from jogo import EstadoDoJogo, agentes_aleatorios, jogar_partida

SEED = 40

NOMES = [
    "Gabriel",
    "Ian",
    "Gabriel F",
    "Renan"
]


# 1. CRIAR A PARTIDA
jogo = EstadoDoJogo.nova_partida(
    nomes_jogadores=NOMES,
    seed=SEED
)

print("\nESTADO INICIAL:")
jogo.mostrar_estado()


# 2. RODAR A PARTIDA DO INÍCIO AO FIM
agentes = agentes_aleatorios(jogo)

vencedor = jogar_partida(jogo, agentes)


# 3. MOSTRAR O QUE ACONTECEU
jogo.mostrar_historico()

print("\nESTADO FINAL:")
jogo.mostrar_estado()

if vencedor is None:
    print("\nA partida nao chegou a um vencedor.")
else:
    print(f"\nVencedor: {vencedor.nome}")
