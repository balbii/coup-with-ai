# coup-with-ai

Implementação do jogo de cartas Coup com agentes de IA. Projeto acadêmico, Python puro, sem dependências externas.

As regras seguidas são as de [chickencoup.com](https://chickencoup.com), com uma decisão da casa: desafio e bloqueio são respostas mutuamente exclusivas a uma ação. Se alguém desafia, a janela de bloqueio fecha, mesmo quando o desafio falha.

## Estrutura

```
jogo/
  componentes.py   personagens, ações, cartas, jogadores e as tabelas de regra
  estado.py        EstadoDoJogo: toda a regra do jogo vive aqui
  agentes.py       interface Agente e o AgenteAleatorio
  partida.py       o ciclo de jogo: turnos, reações e fim de partida
main.py            roda uma partida automática do início ao fim
test.py            suíte de testes
```

A regra fica inteira dentro de `estado.py`. O loop em `partida.py` não conhece regra nenhuma: ele pergunta ao estado o que é legal, pergunta ao agente o que fazer, e devolve a escolha ao estado. O agente só lê o estado, nunca o modifica. É essa separação que vai permitir trocar o `AgenteAleatorio` por um agente de IA sem tocar no loop.

## Como rodar

```bash
python3 test.py      # a suíte de testes
python3 main.py      # uma partida inteira, do começo ao fim
```

## test.py

A suíte é um script de asserts executados no nível do módulo, sem framework. Rodar o arquivo é rodar os testes.

Cada caso imprime uma linha quando passa, e o script termina em `TODOS OS TESTES PASSARAM!`. Como são asserts diretos, **a primeira falha derruba o script ali mesmo**: você vê o traceback apontando a linha exata, e o último `OK` impresso te diz em que ponto a suíte parou. Os casos não são isolados entre si e não dá para rodar um só.

Os blocos, na ordem do arquivo:

| Casos | O que cobrem |
|---|---|
| 1 a 11 | cada ação altera o estado corretamente e ações inválidas são recusadas |
| 12 a 18 | jogador, descarte, avanço de turno e identificação do vencedor |
| 19 a 26 | desafios e bloqueios, inclusive desafio de bloqueio |
| 27 a 30 | estados travados que já foram bugs, e isolamento do gerador aleatório |
| 31 a 36 | consultas de legalidade do estado |
| 38 e 39 | o agente aleatório só escolhe opções legais |
| 40 a 46 | o ciclo de um turno conduzido pelo loop |
| 47 a 49 | partidas completas de 2 a 6 jogadores |

Dois casos merecem atenção porque protegem contra erros difíceis de notar. O **32** declara toda ação possível em várias situações de moedas e exige que `acoes_disponiveis()` e `declarar_acao()` concordem sempre, o que impede as duas camadas de divergirem com o tempo. O **30** joga uma partida inteira de interferência no meio de outra e exige que o histórico saia idêntico, o que garante que uma partida não mexe no acaso da outra.

Ao adicionar um caso novo, siga o padrão do arquivo: um comentário numerado explicando o cenário, o setup, os asserts, e um `print` de confirmação no final. Para testar que algo é recusado, use o helper `verificar_erro`, que exige um `ValueError`.

## A seed no main.py

No topo do `main.py` existem duas constantes:

```python
SEED = 42

NOMES = [
    "Gabriel",
    "Ana",
    "Pedro",
    "Marina"
]
```

`NOMES` aceita de 2 a 6 jogadores. `SEED` controla **todo** o acaso da partida: o embaralhamento inicial, as cartas compradas em desafios e trocas, e cada decisão dos agentes aleatórios.

Cada partida tem o seu próprio gerador, um `random.Random(seed)` guardado em `estado.rng`. Isso tem duas consequências práticas:

- **A mesma seed reproduz a partida inteira, jogada por jogada.** Se você vir um comportamento estranho, anote a seed e a cena volta exatamente igual quantas vezes você quiser. É a principal ferramenta de depuração do projeto.
- **Uma partida não interfere na outra.** Criar ou jogar outra partida no meio não desloca o acaso da primeira, o que importa quando o backend estiver servindo várias partidas ao mesmo tempo.

`SEED = None` dá uma partida diferente a cada execução, sem reprodutibilidade.

Para partidas mais movimentadas, aumente a disposição dos agentes de reagir:

```python
agentes = agentes_aleatorios(jogo, chance_de_reagir=0.6)
```

O padrão é `0.25`. Com `0.6` aparecem desafios e bloqueios em quase todo turno, o que é útil para exercitar esses caminhos do motor.
