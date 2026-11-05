
from coup import EstadoDoJogo, Acao


# 1. FUNÇÃO PARA CRIAR UMA PARTIDA DE TESTE
def nova():
    return EstadoDoJogo.nova_partida([
        "Gabriel",
        "Ana",
        "Pedro"
    ])


# 2. FUNÇÃO PARA VERIFICAR ERROS
def verificar_erro(funcao):
    try:
        funcao()
    except ValueError:
        return

    raise AssertionError(
        "Era esperado um ValueError."
    )


# 3. TESTAR RENDA
jogo = nova()

jogo.executar_acao(Acao.RENDA)

assert jogo.jogadores[0].moedas == 3
assert jogo.jogador_da_vez.nome == "Ana"

print("Teste 1: Renda OK")


# 4. TESTAR AJUDA EXTERNA
jogo = nova()

jogo.executar_acao(Acao.AJUDA_EXTERNA)

assert jogo.jogadores[0].moedas == 4

print("Teste 2: Ajuda externa OK")


# 5. TESTAR IMPOSTO
jogo = nova()

jogo.executar_acao(Acao.IMPOSTO)

assert jogo.jogadores[0].moedas == 5

print("Teste 3: Imposto OK")


# 6. TESTAR GOLPE DE ESTADO
jogo = nova()
jogo.jogadores[0].moedas = 7

jogo.executar_acao(
    Acao.GOLPE,
    alvo="Ana",
    indice_carta=0
)

assert jogo.jogadores[0].moedas == 0
assert len(jogo.jogadores[1].cartas) == 1
assert len(jogo.jogadores[1].cartas_mortas) == 1

print("Teste 4: Golpe de Estado OK")


# 7. TESTAR ASSASSINATO
jogo = nova()
jogo.jogadores[0].moedas = 3

jogo.executar_acao(
    Acao.ASSASSINAR,
    alvo="Ana",
    indice_carta=1
)

assert jogo.jogadores[0].moedas == 0
assert len(jogo.jogadores[1].cartas) == 1
assert len(jogo.obter_descarte()) == 1

print("Teste 5: Assassinato OK")


# 8. TESTAR EXTORSÃO
jogo = nova()
jogo.jogadores[1].moedas = 1

jogo.executar_acao(
    Acao.EXTORQUIR,
    alvo="Ana"
)

assert jogo.jogadores[0].moedas == 3
assert jogo.jogadores[1].moedas == 0

print("Teste 6: Extorsão OK")


# 9. TESTAR TROCA
jogo = nova()

jogo.executar_acao(Acao.TROCAR)

assert jogo.troca_pendente
assert len(jogo.opcoes_de_troca()) == 4
assert len(jogo.baralho) == 7

verificar_erro(
    lambda: jogo.executar_acao(Acao.RENDA)
)

verificar_erro(
    lambda: jogo.finalizar_troca((0, 0))
)

jogo.finalizar_troca((0, 2))

assert not jogo.troca_pendente
assert len(jogo.jogadores[0].cartas) == 2
assert len(jogo.baralho) == 9
assert jogo.jogador_da_vez.nome == "Ana"

print("Teste 7: Troca OK")


# 10. TESTAR REGRA DAS 10 MOEDAS
jogo = nova()
jogo.jogadores[0].moedas = 10

verificar_erro(
    lambda: jogo.executar_acao(Acao.RENDA)
)

assert jogo.jogadores[0].moedas == 10
assert jogo.jogador_da_vez.nome == "Gabriel"

print("Teste 8: Regra das 10 moedas OK")


# 11. TESTAR MOEDAS INSUFICIENTES
jogo = nova()

verificar_erro(
    lambda: jogo.executar_acao(
        Acao.GOLPE,
        alvo="Ana",
        indice_carta=0
    )
)

assert jogo.jogadores[0].moedas == 2
assert len(jogo.obter_descarte()) == 0

print("Teste 9: Moedas insuficientes OK")


# 12. TESTAR ALVO INVÁLIDO
jogo = nova()
jogo.jogadores[0].moedas = 7

verificar_erro(
    lambda: jogo.executar_acao(
        Acao.GOLPE,
        alvo="Gabriel",
        indice_carta=0
    )
)

print("Teste 10: Alvo inválido OK")


# 13. TESTAR ÍNDICE INVÁLIDO
jogo = nova()
jogo.jogadores[0].moedas = 7

verificar_erro(
    lambda: jogo.executar_acao(
        Acao.GOLPE,
        alvo="Ana",
        indice_carta=10
    )
)

assert jogo.jogadores[0].moedas == 7

print("Teste 11: Índice inválido OK")


# 14. TESTAR MÉTODO REVELAR_CARTA DA TASK 1
jogo = nova()
ana = jogo.jogadores[1]

carta = ana.cartas[0]

resultado = ana.revelar_carta(carta)

assert resultado is True
assert len(ana.cartas) == 1
assert len(ana.cartas_mortas) == 1

print("Teste 12: Revelar carta OK")


# 15. TESTAR RETORNO FALSE
jogo = nova()
ana = jogo.jogadores[1]

carta = ana.cartas[0]

ana.revelar_carta(carta)

# A segunda tentativa deve falhar
# se não houver outra carta igual na mão.
# Para garantir a condição, esvaziamos a mão.
while ana.cartas:
    ana.revelar_carta(ana.cartas[0])

resultado = ana.revelar_carta(carta)

assert resultado is False

print("Teste 13: Retorno False OK")


# 16. TESTAR OBTENÇÃO DO DESCARTE
jogo = nova()

ana = jogo.jogadores[1]
pedro = jogo.jogadores[2]

ana.revelar_carta(ana.cartas[0])
pedro.revelar_carta(pedro.cartas[0])

descarte = jogo.obter_descarte()

assert len(descarte) == 2
assert len(jogo.baralho) == 9

print("Teste 14: Obter descarte OK")


# 17. TESTAR AVANÇO DE TURNO
jogo = nova()

ana = jogo.jogadores[1]

ana.revelar_carta(ana.cartas[0])
ana.revelar_carta(ana.cartas[0])

jogo.executar_acao(Acao.RENDA)

assert jogo.jogador_da_vez.nome == "Pedro"

print("Teste 15: Pular jogador eliminado OK")


# 18. TESTAR IDENTIFICAÇÃO DO VENCEDOR
jogo = nova()

for jogador in jogo.jogadores[1:]:
    while jogador.cartas:
        jogador.revelar_carta(jogador.cartas[0])

assert jogo.vencedor.nome == "Gabriel"

verificar_erro(
    lambda: jogo.executar_acao(Acao.RENDA)
)

print("Teste 16: Identificação do vencedor OK")


print("\nTODOS OS TESTES PASSARAM!")
