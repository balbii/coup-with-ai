from jogo import EstadoDoJogo, Carta, Personagem, Acao

# 1. FUNÇÃO PARA CRIAR UMA PARTIDA DE TESTE
def nova():
    return EstadoDoJogo.nova_partida(
    nomes_jogadores= [
        "Gabriel",
        "Ana",
        "Pedro"
    ],
    seed = 42
    )

# 2. FUNÇÃO PARA VERIFICAR ERROS
def verificar_erro(funcao):
    try:
        funcao()
    except ValueError:
        return

    raise AssertionError(
        "Era esperado um ValueError."
    )

print("\nVisualizar Cartas:")
print()
for personagem in Personagem:
    Carta(personagem).descricao()
    print()

# 3. TESTAR RENDA
jogo = nova()

jogo.declarar_acao(Acao.RENDA)
jogo.executar_acao()

assert jogo.jogadores[0].moedas == 3
assert jogo.jogador_da_vez.nome == "Gabriel"

print("Teste 1: Renda OK")


# 4. TESTAR AJUDA EXTERNA
jogo = nova()

jogo.declarar_acao(Acao.AJUDA_EXTERNA)
jogo.executar_acao()

assert jogo.jogadores[0].moedas == 4

print("Teste 2: Ajuda externa OK")


# 5. TESTAR IMPOSTO
jogo = nova()

jogo.declarar_acao(Acao.IMPOSTO)
jogo.executar_acao()

assert jogo.jogadores[0].moedas == 5

print("Teste 3: Imposto OK")


# 6. TESTAR GOLPE DE ESTADO
jogo = nova()
jogo.jogadores[0].moedas = 7

jogo.declarar_acao(
    Acao.GOLPE,
    alvo="Ana"    
)
jogo.executar_acao(indice_carta=0)

assert jogo.jogadores[0].moedas == 0
assert len(jogo.jogadores[1].cartas) == 1
assert len(jogo.jogadores[1].cartas_mortas) == 1

print("Teste 4: Golpe de Estado OK")


# 7. TESTAR ASSASSINATO
jogo = nova()
jogo.jogadores[0].moedas = 3

jogo.declarar_acao(
    Acao.ASSASSINAR,
    alvo="Ana"    
)
jogo.executar_acao(indice_carta=1)

assert jogo.jogadores[0].moedas == 0
assert len(jogo.jogadores[1].cartas) == 1
assert len(jogo.obter_descarte()) == 1

print("Teste 5: Assassinato OK")


# 8. TESTAR EXTORSÃO
jogo = nova()
jogo.jogadores[1].moedas = 1

jogo.declarar_acao(
    Acao.EXTORQUIR,
    alvo="Ana"
)
jogo.executar_acao()

assert jogo.jogadores[0].moedas == 3
assert jogo.jogadores[1].moedas == 0

print("Teste 6: Extorsão OK")


# 9. TESTAR TROCA
jogo = nova()

jogo.declarar_acao(Acao.TROCAR)
jogo.executar_acao()

assert jogo.troca_pendente
assert len(jogo.opcoes_de_troca()) == 4
assert len(jogo.baralho) == 7

verificar_erro(
    lambda: jogo.finalizar_troca((0, 0))
)

jogo.finalizar_troca((0, 2))

assert not jogo.troca_pendente
assert len(jogo.jogadores[0].cartas) == 2
assert len(jogo.baralho) == 9
assert jogo.jogador_da_vez.nome == "Gabriel"

print("Teste 7: Troca OK")


# 10. TESTAR REGRA DAS 10 MOEDAS
jogo = nova()
jogo.jogadores[0].moedas = 10

verificar_erro(
    lambda: jogo.declarar_acao(Acao.RENDA)
)

assert jogo.jogadores[0].moedas == 10
assert jogo.jogador_da_vez.nome == "Gabriel"

print("Teste 8: Regra das 10 moedas OK")


# 11. TESTAR MOEDAS INSUFICIENTES
jogo = nova()

verificar_erro(
    lambda: jogo.declarar_acao(
        Acao.GOLPE,
        alvo="Ana",
    )
)

assert jogo.jogadores[0].moedas == 2
assert len(jogo.obter_descarte()) == 0

print("Teste 9: Moedas insuficientes OK")


# 12. TESTAR ALVO INVÁLIDO
jogo = nova()
jogo.jogadores[0].moedas = 7

verificar_erro(
    lambda: jogo.declarar_acao(
        Acao.GOLPE,
        alvo="Gabriel"
    )
)

print("Teste 10: Alvo inválido OK")


# 13. TESTAR ÍNDICE INVÁLIDO
jogo = nova()
jogo.jogadores[0].moedas = 7
jogo.declarar_acao(Acao.GOLPE,alvo="Ana")

verificar_erro(
    lambda: jogo.executar_acao(
        indice_carta=10
    )
)

assert jogo.jogadores[0].moedas == 7

print("Teste 11: Índice inválido OK")


# 14. TESTAR MÉTODO DESCARTAR_CARTA DA TASK 1
jogo = nova()
ana = jogo.jogadores[1]

carta = ana.cartas[0]

resultado = ana.buscar_carta(carta)
ana.descartar_carta(carta)

assert resultado is True
assert len(ana.cartas) == 1
assert len(ana.cartas_mortas) == 1

print("Teste 12: Descartar carta OK")


# 15. TESTAR RETORNO VALUE ERROR
jogo = nova()
ana = jogo.jogadores[1]

carta = ana.cartas[0]

# A segunda tentativa deve falhar
# se não houver outra carta igual na mão.
# Para garantir a condição, esvaziamos a mão.
while ana.cartas:
    ana.descartar_carta(ana.cartas[0])

verificar_erro(
    lambda: ana.descartar_carta(carta)
)

print("Teste 13: Retorno ValueError OK")


# 16. TESTAR OBTENÇÃO DO DESCARTE
jogo = nova()

ana = jogo.jogadores[1]
pedro = jogo.jogadores[2]

ana.descartar_carta(ana.cartas[0])
pedro.descartar_carta(pedro.cartas[0])

descarte = jogo.obter_descarte()

assert len(descarte) == 2
assert len(jogo.baralho) == 9

print("Teste 14: Obter descarte OK")


# 17. TESTAR AVANÇO DE TURNO
# Ana fica fora do jogo e deve ser pulada
jogo = nova()

ana = jogo.jogadores[1]

ana.descartar_carta(ana.cartas[0])
ana.descartar_carta(ana.cartas[0])

jogo.declarar_acao(Acao.RENDA)
jogo.executar_acao()
jogo.finalizar_turno()

assert jogo.jogador_da_vez.nome == "Pedro"

print("Teste 15: Pular jogador eliminado OK")


# 18. TESTAR IDENTIFICAÇÃO DO VENCEDOR
jogo = nova()

for jogador in jogo.jogadores[1:]:
    while jogador.cartas:
        jogador.descartar_carta(jogador.cartas[0])

assert jogo.vencedor.nome == "Gabriel"

verificar_erro(
    lambda: jogo.declarar_acao(Acao.RENDA)
)

print("Teste 16: Identificação do vencedor OK")


# ============================================================
# TESTES DE DESAFIOS E BLOQUEIOS
# ============================================================


# 19. TESTAR DESAFIO DE ACAO COM SUCESSO
# Gabriel declara Imposto, mas não possui Duque
# Ana desafia Gabriel
# Gabriel perde a carta escolhida (indice 1)
# A ação não é executada

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]

carta_gabriel = Carta(Personagem.CONDESSA)

gabriel.cartas = [
    Carta(Personagem.ASSASSINO),
    carta_gabriel
]

ana.cartas = [
    Carta(Personagem.CAPITAO),
    Carta(Personagem.EMBAIXADOR)
]

jogo.declarar_acao(Acao.IMPOSTO)
jogo.desafio_acao("Ana")
jogo.resolver_desafio(indice_carta=1)
jogo.executar_acao()

assert len(gabriel.cartas) == 1
assert carta_gabriel in gabriel.cartas_mortas
assert gabriel.cartas[0].personagem == Personagem.ASSASSINO
assert gabriel.moedas == 2

print("Teste 19: Desafio de ação com sucesso OK")


# 20. TESTAR DESAFIO DE ACAO SEM SUCESSO
# Gabriel declara Imposto e possui Duque
# Ana desafia Gabriel
# Ana perde a carta escolhida (indice 1)
# Gabriel troca a carta revelada por outra do baralho
# Gabriel realiza Imposto e recebe 3 moedas

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]

carta_duque = Carta(Personagem.DUQUE)

gabriel.cartas = [
    carta_duque,
    Carta(Personagem.CONDESSA)
]

ana.cartas = [
    Carta(Personagem.ASSASSINO),
    Carta(Personagem.CAPITAO)
]

jogo.baralho = [
    Carta(Personagem.EMBAIXADOR),
    Carta(Personagem.ASSASSINO),
    Carta(Personagem.CONDESSA)
]

jogo.declarar_acao(Acao.IMPOSTO)
jogo.desafio_acao("Ana")
jogo.resolver_desafio(indice_carta=1)
jogo.executar_acao()

assert len(gabriel.cartas) == 2
assert all(carta is not carta_duque for carta in gabriel.cartas)
assert len(ana.cartas) == 1
assert ana.cartas[0].personagem == Personagem.ASSASSINO
assert ana.cartas_mortas[0].personagem == Personagem.CAPITAO
assert gabriel.moedas == 5

print("Teste 20: Desafio de ação sem sucesso OK")


# 21. TESTAR BLOQUEIO DE ASSASSINATO PELA CONDESSA
# Gabriel declara Assassinato contra Ana
# Ana bloqueia utilizando Condessa
# Bloqueio não é desafiado
# Gabriel não realiza Assassinato
# Ana não perde influência e Gabriel não perde moedas

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]

gabriel.moedas = 3

cartas_ana = list(ana.cartas)

jogo.declarar_acao(
    Acao.ASSASSINAR,
    alvo="Ana"
)

jogo.bloqueio_acao("Ana", Personagem.CONDESSA)
jogo.executar_acao()

assert gabriel.moedas == 3
assert ana.cartas == cartas_ana
assert len(ana.cartas_mortas) == 0
assert jogo.acao_pendente is None

print("Teste 21: Bloqueio de Assassinato pela Condessa OK")


# 22. TESTAR BLOQUEIO DE AJUDA EXTERNA PELO DUQUE
# Gabriel declara Ajuda Externa
# Ana bloqueia utilizando Duque
# Bloqueio não é desafiado
# Gabriel não recebe moedas

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]

jogo.declarar_acao(Acao.AJUDA_EXTERNA)
jogo.bloqueio_acao("Ana", Personagem.DUQUE)
jogo.executar_acao()

assert gabriel.moedas == 2
assert jogo.acao_pendente is None
assert len(gabriel.cartas_mortas) == 0
assert len(ana.cartas_mortas) == 0

print("Teste 22: Bloqueio de Ajuda Externa pelo Duque OK")


# 23. TESTAR BLOQUEIO DE EXTORSAO PELO CAPITAO
# Gabriel declara Extorsão contra Ana
# Ana bloqueia utilizando Capitão
# Bloqueio não é desafiado
# Nenhum jogador recebe ou perde moedas

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]

jogo.declarar_acao(
    Acao.EXTORQUIR,
    alvo="Ana"
)

jogo.bloqueio_acao("Ana", Personagem.CAPITAO)
jogo.executar_acao()

assert gabriel.moedas == 2
assert ana.moedas == 2
assert jogo.acao_pendente is None

print("Teste 23: Bloqueio de Extorsão pelo Capitão OK")


# 24. TESTAR BLOQUEIO DE EXTORSAO PELO EMBAIXADOR
# Gabriel declara Extorsão contra Ana
# Ana bloqueia utilizando Embaixador
# Bloqueio não é desafiado
# Nenhum jogador recebe ou perde moedas

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]

jogo.declarar_acao(
    Acao.EXTORQUIR,
    alvo="Ana"
)

jogo.bloqueio_acao("Ana", Personagem.EMBAIXADOR)
jogo.executar_acao()

assert gabriel.moedas == 2
assert ana.moedas == 2
assert jogo.acao_pendente is None

print("Teste 24: Bloqueio de Extorsão pelo Embaixador OK")


# 25. TESTAR DESAFIO DE BLOQUEIO COM SUCESSO
# Gabriel declara Ajuda Externa
# Ana bloqueia declarando possuir Duque, mas não possui
# Pedro desafia Ana
# Ana perde a carta escolhida (indice 1)
# O bloqueio é invalidado
# Gabriel realiza Ajuda Externa e recebe 2 moedas

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]
pedro = jogo.jogadores[2]

carta_ana = Carta(Personagem.CONDESSA)

ana.cartas = [
    Carta(Personagem.ASSASSINO),
    carta_ana
]

pedro.cartas = [
    Carta(Personagem.CAPITAO),
    Carta(Personagem.EMBAIXADOR)
]

jogo.declarar_acao(Acao.AJUDA_EXTERNA)
jogo.bloqueio_acao("Ana", Personagem.DUQUE)
jogo.desafio_acao("Pedro")
jogo.resolver_desafio(indice_carta=1)
jogo.executar_acao()

assert len(ana.cartas) == 1
assert carta_ana in ana.cartas_mortas
assert ana.cartas[0].personagem == Personagem.ASSASSINO

assert len(pedro.cartas) == 2
assert len(pedro.cartas_mortas) == 0

assert gabriel.moedas == 4
assert jogo.acao_pendente is None

print("Teste 25: Desafio de bloqueio com sucesso OK")


# 26. TESTAR DESAFIO DE BLOQUEIO SEM SUCESSO
# Gabriel declara Ajuda Externa
# Ana bloqueia declarando possuir Duque e realmente possui
# Pedro desafia Ana
# Pedro perde a carta escolhida (indice 1)
# O bloqueio é mantido
# Gabriel não recebe moedas

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]
pedro = jogo.jogadores[2]

ana.cartas = [
    Carta(Personagem.DUQUE),
    Carta(Personagem.CONDESSA)
]

pedro.cartas = [
    Carta(Personagem.ASSASSINO),
    Carta(Personagem.CAPITAO)
]

jogo.declarar_acao(Acao.AJUDA_EXTERNA)
jogo.bloqueio_acao("Ana", Personagem.DUQUE)
jogo.desafio_acao("Pedro")
jogo.resolver_desafio(indice_carta=1)
jogo.executar_acao()

assert len(pedro.cartas) == 1
assert pedro.cartas[0].personagem == Personagem.ASSASSINO
assert pedro.cartas_mortas[0].personagem == Personagem.CAPITAO

assert len(ana.cartas) == 2
assert gabriel.moedas == 2
assert jogo.acao_pendente is None

print("Teste 26: Desafio de bloqueio sem sucesso OK")
print("\nTODOS OS TESTES PASSARAM!")
