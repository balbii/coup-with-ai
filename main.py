
from coup import EstadoDoJogo

# Criar uma partida com 4 jogadores
jogo = EstadoDoJogo.nova_partida([
    "Gabriel",
    "Ian",
    "Renan",
    "Ferreira"
])

# Inspecionar o estado inicial
jogo.mostrar_estado()
