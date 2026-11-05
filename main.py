

from coup import EstadoDoJogo, Acao


# 1. CRIAR UMA PARTIDA
jogo = EstadoDoJogo.nova_partida([
    "Gabriel",
    "Ana",
    "Pedro"
])


# 2. MOSTRAR O ESTADO INICIAL
print("\nESTADO INICIAL:")
jogo.mostrar_estado()


# 3. GABRIEL EXECUTA RENDA
jogo.executar_acao(Acao.RENDA)


# 4. ANA EXECUTA AJUDA EXTERNA
jogo.executar_acao(Acao.AJUDA_EXTERNA)


# 5. PEDRO EXECUTA IMPOSTO
jogo.executar_acao(Acao.IMPOSTO)


# 6. GABRIEL ASSASSINA ANA
# Ana perderá a carta da posição 0.
jogo.executar_acao(
    Acao.ASSASSINAR,
    alvo="Ana",
    indice_carta=0
)


# 7. ANA EXTORQUE PEDRO
jogo.executar_acao(
    Acao.EXTORQUIR,
    alvo="Pedro"
)


# 8. PEDRO EXECUTA TROCA
jogo.executar_acao(Acao.TROCAR)


# 9. MOSTRAR CARTAS DISPONÍVEIS PARA TROCA
print("\nCARTAS DISPONÍVEIS PARA PEDRO:")

for i, carta in enumerate(jogo.opcoes_de_troca()):
    print(i, carta)


# 10. PEDRO ESCOLHE DUAS CARTAS
jogo.finalizar_troca((0, 2))


# 11. MOSTRAR O ESTADO FINAL
print("\nESTADO FINAL:")
jogo.mostrar_estado()


# 12. CONSULTAR O DESCARTE
print("\nCARTAS NO DESCARTE:")

for carta in jogo.obter_descarte():
    print(carta)
