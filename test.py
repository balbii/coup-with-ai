from jogo import EstadoDoJogo, Carta, Personagem, Acao
from jogo import Agente, AgenteAleatorio, Reacao, TipoReacao
from jogo import agentes_aleatorios, jogar_partida, jogar_turno
from jogo.componentes import ACOES_COM_ALVO
from jogo.partida import ordem_de_reacao

NOMES = [
    "Gabriel",
    "Ana",
    "Pedro"
]

# 1. FUNÇÃO PARA CRIAR UMA PARTIDA DE TESTE
def nova():
    return EstadoDoJogo.nova_partida(
    nomes_jogadores= NOMES,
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


# ============================================================
# TESTES DE CORRECAO DE ESTADO TRAVADO
# ============================================================


# 27. DESAFIO INVALIDO NAO TRAVA A PARTIDA
# Renda nao pode ser desafiada
# A recusa nao deve deixar desafio pendente para sempre

jogo = nova()

jogo.declarar_acao(Acao.RENDA)

verificar_erro(
    lambda: jogo.desafio_acao("Ana")
)

assert jogo.desafio_pendente is False
assert jogo.desafio is None

jogo.executar_acao()
jogo.finalizar_turno()

assert jogo.jogador_da_vez.nome == "Ana"

print("Teste 27: Desafio invalido nao trava a partida OK")


# 28. INDICE INVALIDO NO DESAFIO
# resolver_desafio deve recusar indice fora da faixa,
# indice negativo e valor que nao e inteiro

jogo = nova()

jogo.declarar_acao(Acao.IMPOSTO)
jogo.desafio_acao("Ana")

for invalido in (10, -1, None, "0"):
    verificar_erro(
        lambda: jogo.resolver_desafio(invalido)
    )

assert jogo.desafio_pendente is True
assert len(jogo.obter_descarte()) == 0

jogo.resolver_desafio(0)

assert len(jogo.obter_descarte()) == 1

print("Teste 28: Indice invalido no desafio OK")


# 29. ALVO ELIMINADO DURANTE O DESAFIO
# Gabriel assassina Ana, que esta na ultima influencia
# Ana blefa Condessa e Pedro desafia o bloqueio
# Ana perde a ultima influencia e sai do jogo
# A acao perde o alvo e o turno precisa fechar normalmente

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]
pedro = jogo.jogadores[2]

gabriel.moedas = 3
ana.cartas = [Carta(Personagem.ASSASSINO)]

pedro.cartas = [
    Carta(Personagem.CAPITAO),
    Carta(Personagem.EMBAIXADOR)
]

jogo.declarar_acao(
    Acao.ASSASSINAR,
    alvo="Ana"
)

jogo.bloqueio_acao("Ana", Personagem.CONDESSA)
jogo.desafio_acao("Pedro")
jogo.resolver_desafio(indice_carta=0)

assert ana.esta_vivo is False
assert jogo.acao_tera_efeito is False

jogo.executar_acao()
jogo.finalizar_turno()

assert jogo.acao_pendente is None
assert jogo.jogador_da_vez.nome == "Pedro"
assert len(ana.cartas_mortas) == 1

print("Teste 29: Alvo eliminado durante o desafio OK")


# 30. PARTIDAS NAO COMPARTILHAM O GERADOR ALEATORIO
# A mesma seed deve reproduzir a partida inteira,
# mesmo com outras partidas criadas e jogadas no meio

def historico_de(seed):
    jogo = EstadoDoJogo.nova_partida(NOMES, seed=seed)
    jogar_partida(jogo, agentes_aleatorios(jogo))
    return list(jogo.historico)

esperado = historico_de(7)

jogo = EstadoDoJogo.nova_partida(NOMES, seed=7)

interferencia = EstadoDoJogo.nova_partida(NOMES, seed=999)
jogar_partida(interferencia, agentes_aleatorios(interferencia))

jogar_partida(jogo, agentes_aleatorios(jogo))

assert jogo.historico == esperado

print("Teste 30: Partidas nao compartilham o gerador OK")


# ============================================================
# TESTES DE CONSULTA DE LEGALIDADE
# ============================================================


# 31. ACOES DISPONIVEIS POR QUANTIDADE DE MOEDAS

jogo = nova()
gabriel = jogo.jogadores[0]

gabriel.moedas = 2
assert Acao.GOLPE not in jogo.acoes_disponiveis()
assert Acao.ASSASSINAR not in jogo.acoes_disponiveis()
assert Acao.RENDA in jogo.acoes_disponiveis()

gabriel.moedas = 3
assert Acao.ASSASSINAR in jogo.acoes_disponiveis()
assert Acao.GOLPE not in jogo.acoes_disponiveis()

gabriel.moedas = 7
assert Acao.GOLPE in jogo.acoes_disponiveis()

gabriel.moedas = 10
assert jogo.acoes_disponiveis() == [Acao.GOLPE]

print("Teste 31: Acoes disponiveis por moedas OK")


# 32. CONSULTA E VALIDACAO CONCORDAM
# Toda acao oferecida por acoes_disponiveis e aceita
# por declarar_acao, e toda acao fora dela e recusada

for moedas in (0, 2, 3, 7, 10):
    for acao in Acao:
        jogo = nova()
        jogo.jogadores[0].moedas = moedas

        alvo = "Ana" if acao in ACOES_COM_ALVO else None
        esperado = acao in jogo.acoes_disponiveis()

        try:
            jogo.declarar_acao(acao, alvo)
            aceita = True
        except ValueError:
            aceita = False

        assert aceita == esperado

print("Teste 32: Consulta e validacao concordam OK")


# 33. ALVOS DISPONIVEIS IGNORAM ELIMINADOS E O PROPRIO JOGADOR

jogo = nova()
ana = jogo.jogadores[1]

nomes = [j.nome for j in jogo.alvos_disponiveis()]
assert nomes == ["Ana", "Pedro"]

ana.descartar_carta(ana.cartas[0])
ana.descartar_carta(ana.cartas[0])

nomes = [j.nome for j in jogo.alvos_disponiveis()]
assert nomes == ["Pedro"]

print("Teste 33: Alvos disponiveis OK")


# 34. REACOES DISPONIVEIS POR ACAO

jogo = nova()
jogo.declarar_acao(Acao.RENDA)
assert jogo.reacoes_disponiveis("Ana") == []

jogo = nova()
jogo.declarar_acao(Acao.AJUDA_EXTERNA)
assert jogo.reacoes_disponiveis("Ana") == [
    Reacao(TipoReacao.BLOQUEIO, Personagem.DUQUE)
]

jogo = nova()
jogo.declarar_acao(Acao.IMPOSTO)
assert jogo.reacoes_disponiveis("Ana") == [
    Reacao(TipoReacao.DESAFIO)
]

# Extorquir: qualquer um desafia, so o alvo bloqueia
jogo = nova()
jogo.declarar_acao(Acao.EXTORQUIR, alvo="Ana")

assert jogo.reacoes_disponiveis("Ana") == [
    Reacao(TipoReacao.DESAFIO),
    Reacao(TipoReacao.BLOQUEIO, Personagem.CAPITAO),
    Reacao(TipoReacao.BLOQUEIO, Personagem.EMBAIXADOR)
]

assert jogo.reacoes_disponiveis("Pedro") == [
    Reacao(TipoReacao.DESAFIO)
]

# O proprio jogador da vez nunca reage
assert jogo.reacoes_disponiveis("Gabriel") == []

print("Teste 34: Reacoes disponiveis por acao OK")


# 35. REACOES DISPONIVEIS APOS BLOQUEIO E APOS DESAFIO

jogo = nova()
jogo.declarar_acao(Acao.AJUDA_EXTERNA)
jogo.bloqueio_acao("Ana", Personagem.DUQUE)

# Quem bloqueou nao desafia a si mesmo
assert jogo.reacoes_disponiveis("Ana") == []

# Os demais so podem desafiar o bloqueio
assert jogo.reacoes_disponiveis("Pedro") == [
    Reacao(TipoReacao.DESAFIO)
]
assert jogo.reacoes_disponiveis("Gabriel") == [
    Reacao(TipoReacao.DESAFIO)
]

# Com desafio declarado, a janela de reacao fecha
jogo = nova()
jogo.declarar_acao(Acao.IMPOSTO)
jogo.desafio_acao("Ana")

assert jogo.reacoes_disponiveis("Pedro") == []

print("Teste 35: Reacoes disponiveis apos bloqueio OK")


# 36. PERDEDOR DO DESAFIO

# Desafio de acao com sucesso: quem declarou a acao perde
jogo = nova()
jogo.jogadores[0].cartas = [
    Carta(Personagem.CONDESSA),
    Carta(Personagem.ASSASSINO)
]

jogo.declarar_acao(Acao.IMPOSTO)
jogo.desafio_acao("Ana")

assert jogo.perdedor_do_desafio.nome == "Gabriel"

# Desafio de acao sem sucesso: quem desafiou perde
jogo = nova()
jogo.jogadores[0].cartas = [
    Carta(Personagem.DUQUE),
    Carta(Personagem.ASSASSINO)
]

jogo.declarar_acao(Acao.IMPOSTO)
jogo.desafio_acao("Ana")

assert jogo.perdedor_do_desafio.nome == "Ana"

# Desafio de bloqueio com sucesso: quem bloqueou perde
jogo = nova()
jogo.jogadores[1].cartas = [
    Carta(Personagem.CAPITAO),
    Carta(Personagem.ASSASSINO)
]

jogo.declarar_acao(Acao.AJUDA_EXTERNA)
jogo.bloqueio_acao("Ana", Personagem.DUQUE)
jogo.desafio_acao("Pedro")

assert jogo.perdedor_do_desafio.nome == "Ana"

print("Teste 36: Perdedor do desafio OK")


# ============================================================
# TESTES DE AGENTE
# ============================================================


# 37. AGENTE DE DECISAO FIXA PARA OS TESTES DE TURNO
class AgenteFixo(Agente):

    def __init__(
        self,
        nome,
        acao=Acao.RENDA,
        alvo=None,
        reacao=None,
        indice_carta=0
    ):
        super().__init__(nome)
        self.acao = acao
        self.alvo = alvo
        self.reacao = reacao
        self.indice_carta = indice_carta
        self.consultas = 0

    def escolher_acao(self, estado):
        return self.acao, self.alvo

    def reagir(self, estado):
        self.consultas += 1

        if self.reacao is None:
            return None

        if self.reacao in estado.reacoes_disponiveis(self.nome):
            return self.reacao

        return None

    def escolher_carta_perdida(self, estado, jogador):
        return min(self.indice_carta, len(jogador.cartas) - 1)

    def escolher_troca(self, estado, opcoes):
        quantidade = len(estado.jogador_da_vez.cartas)
        return tuple(range(quantidade))


def fixos(**configuracoes):
    agentes = {
        nome: AgenteFixo(nome)
        for nome in NOMES
    }

    for nome, config in configuracoes.items():
        agentes[nome] = AgenteFixo(nome, **config)

    return agentes


# 38. AGENTE ALEATORIO SO ESCOLHE OPCOES LEGAIS

for seed in range(40):
    jogo = EstadoDoJogo.nova_partida(NOMES, seed=seed)
    agente = AgenteAleatorio("Gabriel", jogo.rng, chance_de_reagir=1.0)

    jogo.jogadores[0].moedas = seed % 12

    acao, alvo = agente.escolher_acao(jogo)

    assert acao in jogo.acoes_disponiveis()

    if acao in ACOES_COM_ALVO:
        assert alvo in [j.nome for j in jogo.alvos_disponiveis()]
    else:
        assert alvo is None

    jogo.declarar_acao(acao, alvo)

    reacao_ana = AgenteAleatorio(
        "Ana",
        jogo.rng,
        chance_de_reagir=1.0
    ).reagir(jogo)

    disponiveis = jogo.reacoes_disponiveis("Ana")

    if disponiveis:
        assert reacao_ana in disponiveis
    else:
        assert reacao_ana is None

print("Teste 38: Agente aleatorio so escolhe opcoes legais OK")


# 39. AGENTE ALEATORIO RESPEITA A TROCA

jogo = nova()
agente = AgenteAleatorio("Gabriel", jogo.rng)

jogo.declarar_acao(Acao.TROCAR)
jogo.executar_acao()

indices = agente.escolher_troca(jogo, jogo.opcoes_de_troca())

assert len(indices) == 2
assert len(set(indices)) == 2
assert all(0 <= i < 4 for i in indices)

jogo.finalizar_troca(indices)

assert len(jogo.jogadores[0].cartas) == 2

print("Teste 39: Agente aleatorio respeita a troca OK")


# ============================================================
# TESTES DO CICLO DE JOGO
# ============================================================


# 40. ORDEM DE CONSULTA DAS REACOES
# Alvo tem prioridade sobre os terceiros

jogo = nova()
jogo.declarar_acao(Acao.EXTORQUIR, alvo="Pedro")

assert [j.nome for j in ordem_de_reacao(jogo)] == ["Pedro", "Ana"]

# Sem alvo, vale a ordem de assento a partir do jogador da vez
jogo = nova()
jogo.declarar_acao(Acao.AJUDA_EXTERNA)

assert [j.nome for j in ordem_de_reacao(jogo)] == ["Ana", "Pedro"]

# No desafio de bloqueio, o autor da acao vem primeiro
# e quem bloqueou nunca e consultado
jogo = nova()
jogo.declarar_acao(Acao.AJUDA_EXTERNA)
jogo.bloqueio_acao("Pedro", Personagem.DUQUE)

assert [j.nome for j in ordem_de_reacao(jogo)] == ["Gabriel", "Ana"]

# Eliminados nao sao consultados
jogo = nova()
ana = jogo.jogadores[1]
ana.descartar_carta(ana.cartas[0])
ana.descartar_carta(ana.cartas[0])

jogo.declarar_acao(Acao.AJUDA_EXTERNA)

assert [j.nome for j in ordem_de_reacao(jogo)] == ["Pedro"]

print("Teste 40: Ordem de consulta das reacoes OK")


# 41. A CONSULTA PARA NO PRIMEIRO QUE REAGE
# Ana desafia o Imposto de Gabriel, que tem Duque
# Pedro nunca chega a ser perguntado

jogo = nova()
jogo.jogadores[0].cartas = [
    Carta(Personagem.DUQUE),
    Carta(Personagem.CONDESSA)
]

agentes = fixos(
    Gabriel={"acao": Acao.IMPOSTO},
    Ana={"reacao": Reacao(TipoReacao.DESAFIO)}
)

jogar_turno(jogo, agentes)

assert agentes["Ana"].consultas == 1
assert agentes["Pedro"].consultas == 0
assert jogo.jogadores[0].moedas == 5
assert len(jogo.jogadores[1].cartas) == 1

# Quem bloqueia nao e consultado na rodada de desafio do bloqueio
jogo = nova()

agentes = fixos(
    Gabriel={"acao": Acao.AJUDA_EXTERNA},
    Ana={"reacao": Reacao(TipoReacao.BLOQUEIO, Personagem.DUQUE)}
)

jogar_turno(jogo, agentes)

assert agentes["Ana"].consultas == 1
assert agentes["Pedro"].consultas == 1
assert jogo.jogadores[0].moedas == 2

print("Teste 41: Consulta para no primeiro que reage OK")


# 42. TURNO COM ACAO LIMPA

jogo = nova()
agentes = fixos(Gabriel={"acao": Acao.IMPOSTO})

jogar_turno(jogo, agentes)

assert jogo.jogadores[0].moedas == 5
assert jogo.jogador_da_vez.nome == "Ana"
assert jogo.acao_pendente is None

print("Teste 42: Turno com acao limpa OK")


# 43. TURNO COM ACAO DESAFIADA COM SUCESSO
# Gabriel blefa Imposto sem Duque e Ana desafia

jogo = nova()
jogo.jogadores[0].cartas = [
    Carta(Personagem.CONDESSA),
    Carta(Personagem.ASSASSINO)
]

agentes = fixos(
    Gabriel={"acao": Acao.IMPOSTO},
    Ana={"reacao": Reacao(TipoReacao.DESAFIO)}
)

jogar_turno(jogo, agentes)

assert jogo.jogadores[0].moedas == 2
assert len(jogo.jogadores[0].cartas) == 1
assert len(jogo.jogadores[1].cartas) == 2

print("Teste 43: Turno com acao desafiada OK")


# 44. TURNO COM BLOQUEIO DESAFIADO COM SUCESSO
# Ana blefa Duque para bloquear e Pedro desafia o bloqueio
# O bloqueio cai e Gabriel recebe a Ajuda Externa

jogo = nova()
jogo.jogadores[1].cartas = [
    Carta(Personagem.CAPITAO),
    Carta(Personagem.ASSASSINO)
]

agentes = fixos(
    Gabriel={"acao": Acao.AJUDA_EXTERNA},
    Ana={"reacao": Reacao(TipoReacao.BLOQUEIO, Personagem.DUQUE)},
    Pedro={"reacao": Reacao(TipoReacao.DESAFIO)}
)

jogar_turno(jogo, agentes)

assert jogo.jogadores[0].moedas == 4
assert len(jogo.jogadores[1].cartas) == 1
assert len(jogo.jogadores[2].cartas) == 2

print("Teste 44: Turno com bloqueio desafiado OK")


# 45. TURNO EM QUE O ALVO SAI DO JOGO NO DESAFIO
# Mesma situacao do teste 29, agora conduzida pelo loop

jogo = nova()

gabriel = jogo.jogadores[0]
ana = jogo.jogadores[1]
pedro = jogo.jogadores[2]

gabriel.moedas = 3
ana.cartas = [Carta(Personagem.ASSASSINO)]

pedro.cartas = [
    Carta(Personagem.CAPITAO),
    Carta(Personagem.EMBAIXADOR)
]

agentes = fixos(
    Gabriel={"acao": Acao.ASSASSINAR, "alvo": "Ana"},
    Ana={"reacao": Reacao(TipoReacao.BLOQUEIO, Personagem.CONDESSA)},
    Pedro={"reacao": Reacao(TipoReacao.DESAFIO)}
)

jogar_turno(jogo, agentes)

assert ana.esta_vivo is False
assert jogo.acao_pendente is None
assert jogo.jogador_da_vez.nome == "Pedro"

print("Teste 45: Turno em que o alvo sai no desafio OK")


# 46. O ALVO ESCOLHE QUAL INFLUENCIA PERDER
# Gabriel golpeia Ana, mas e a agente de Ana
# que decide qual carta revelar

jogo = nova()
jogo.jogadores[0].moedas = 7

ana = jogo.jogadores[1]
carta_mantida = ana.cartas[0]
carta_revelada = ana.cartas[1]

agentes = fixos(
    Gabriel={"acao": Acao.GOLPE, "alvo": "Ana", "indice_carta": 0},
    Ana={"indice_carta": 1}
)

jogar_turno(jogo, agentes)

assert ana.cartas == [carta_mantida]
assert ana.cartas_mortas == [carta_revelada]

print("Teste 46: O alvo escolhe a influencia perdida OK")


# 47. PARTIDA COMPLETA COM 2, 3, 4, 5 E 6 JOGADORES

todos = [
    "Gabriel",
    "Ana",
    "Pedro",
    "Marina",
    "Caio",
    "Bia"
]

for quantidade in range(2, 7):
    nomes = todos[:quantidade]

    jogo = EstadoDoJogo.nova_partida(nomes, seed=quantidade)
    vencedor = jogar_partida(jogo, agentes_aleatorios(jogo))

    vivos = [j for j in jogo.jogadores if j.esta_vivo]

    assert vencedor is not None
    assert vivos == [vencedor]
    assert jogo.vencedor is vencedor
    assert jogo.historico[-1].startswith("VENCEDOR:")
    assert vencedor.nome in jogo.historico[-1]

    # Nenhuma carta se perde ao longo da partida
    total = (
        len(jogo.baralho)
        + len(jogo.obter_descarte())
        + sum(len(j.cartas) for j in jogo.jogadores)
    )
    assert total == 15

print("Teste 47: Partida completa de 2 a 6 jogadores OK")


# 48. PARTIDA E REPRODUZIVEL E SEEDS DIFERENTES DIVERGEM

assert historico_de(11) == historico_de(11)
assert historico_de(11) != historico_de(12)

vencedores = set()

for seed in range(30):
    jogo = EstadoDoJogo.nova_partida(NOMES, seed=seed)
    vencedor = jogar_partida(jogo, agentes_aleatorios(jogo))
    vencedores.add(vencedor.nome)

assert len(vencedores) == 3

print("Teste 48: Partida reproduzivel e seeds divergem OK")


# 49. NENHUMA PARTIDA ESTOURA O LIMITE DE TURNOS

for seed in range(100):
    jogo = EstadoDoJogo.nova_partida(NOMES, seed=seed)
    vencedor = jogar_partida(jogo, agentes_aleatorios(jogo))

    assert vencedor is not None
    assert not jogo.historico[-1].startswith("Partida encerrada")

print("Teste 49: Nenhuma partida estoura o limite de turnos OK")
print("\nTODOS OS TESTES PASSARAM!")
