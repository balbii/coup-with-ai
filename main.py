from jogo import EstadoDoJogo, Carta, Personagem, Acao

# 1. CRIAR UMA PARTIDA
jogo = EstadoDoJogo.nova_partida(
    nomes_jogadores= [
        "Gabriel",
        "Ana",
        "Pedro"
    ],
    seed = 42
)


# 2. MOSTRAR O ESTADO INICIAL
print("\nESTADO INICIAL:")
jogo.mostrar_estado()


# 3. GABRIEL EXECUTA RENDA
# Acao nao pode ser desafiada
jogo.declarar_acao(Acao.RENDA)
jogo.executar_acao()
jogo.finalizar_turno()


# 4. ANA EXECUTA AJUDA EXTERNA
# Pedro declara ter Duque e bloqueia Ana
# Ana desafia Pedro
# Pedro não tem Duque e perde 01 influência
# Ana realiza ajuda externa
jogo.declarar_acao(Acao.AJUDA_EXTERNA)
jogo.bloqueio_acao("Pedro", Personagem.DUQUE) 
jogo.desafio_acao("Ana")
jogo.resolver_desafio(indice_carta = 0) 
jogo.executar_acao()    
jogo.finalizar_turno()


# 5. PEDRO EXECUTA IMPOSTO
# Acao nao foi desafiada
jogo.declarar_acao(Acao.IMPOSTO)
jogo.executar_acao()
jogo.finalizar_turno()

# 6. GABRIEL ASSASSINA ANA
# Ana declara ter Condessa e bloqueia Gabriel
# Pedro desafia Ana
# Ana não tem Condessa e perde 01 influência
# Gabriel realiza assasinar
# Ana perde 01 influência
# Ana está fora do jogo
jogo.declarar_acao(
    Acao.ASSASSINAR,
    alvo="Ana"
)
jogo.bloqueio_acao("Ana", Personagem.CONDESSA)
jogo.desafio_acao("Pedro")
jogo.resolver_desafio(indice_carta = 1)
jogo.executar_acao(indice_carta = 0)
jogo.finalizar_turno()

# 7. PEDRO EXTORQUE GABRIEL
# Gabriel declara Capitao e bloqueia Pedro
# Bloqueio não é desafiado
jogo.declarar_acao(
    Acao.EXTORQUIR,
    alvo="Gabriel"
)
jogo.bloqueio_acao("Gabriel", Personagem.CAPITAO)
jogo.executar_acao()
jogo.finalizar_turno()

# 8. GABRIEL EXECUTA TROCA
# Acao nao é desafiada
jogo.declarar_acao(Acao.TROCAR)
jogo.executar_acao()

print("\n==========================")

print("\nCARTAS DISPONÍVEIS PARA GABRIEL:")

# 9. MOSTRAR CARTAS DISPONÍVEIS PARA TROCA
print("\nCARTAS DISPONÍVEIS PARA GABRIEL:")

for i, carta in enumerate(jogo.opcoes_de_troca()):
    print(i, carta)


# 10. GABRIEL ESCOLHE DUAS CARTAS
jogo.finalizar_troca((0, 2))
jogo.finalizar_turno()

# 11. MOSTRAR O ESTADO FINAL
print("\nESTADO FINAL:")
jogo.mostrar_estado()


# 12. CONSULTAR O DESCARTE
print("\nCARTAS NO DESCARTE:")

for carta in jogo.obter_descarte():
    print(carta)
