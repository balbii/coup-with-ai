import random

from jogo import (
    EstadoDoJogo,
    agentes_aleatorios,
    jogar_partida
)

from jogo.agente_probabilistico import (
    AgenteProbabilistico
)


estado = EstadoDoJogo.nova_partida(
    ["Probabilistico", "Aleatorio1", "Aleatorio2"],
    seed=42
)

agentes = agentes_aleatorios(estado)

agentes["Probabilistico"] = AgenteProbabilistico(
    "Probabilistico",
    rng=random.Random(42)
)

vencedor = jogar_partida(
    estado,
    agentes,
    max_turnos=500
)

estado.mostrar_historico()
estado.mostrar_estado()

if vencedor is not None:
    print(f"\nVencedor: {vencedor.nome}")
else:
    print("\nPartida sem vencedor.")