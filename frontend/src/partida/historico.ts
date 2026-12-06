import type { Assento, Evento } from '../api/contratos'
import { descreverDeclaracao, nomeAssento, personagens } from './apresentacao'

export type CategoriaEvento = 'acao' | 'moedas' | 'desafio' | 'bloqueio' | 'revelacao' | 'eliminacao' | 'troca' | 'resultado' | 'andamento'

type Dados<T extends Evento['tipo']> = Extract<Evento, { tipo: T }>['dados']

const referenciasAcao = {
  RENDA: 'a ação de Renda', AJUDA_EXTERNA: 'o pedido de Ajuda externa', IMPOSTO: 'a cobrança de Imposto',
  GOLPE: 'o Golpe', ASSASSINAR: 'a tentativa de assassinato', EXTORQUIR: 'a tentativa de extorsão', TROCAR: 'a tentativa de troca',
} satisfies Record<Dados<'acao_declarada'>['acao'], string>

export function formatarHistorico(eventos: Evento[], jogadores: Assento[], ultimaSequencia: number) {
  const ordenados = eventos.filter((e) => e.sequencia <= ultimaSequencia)
    .sort((a, b) => a.sequencia - b.sequencia)
  const ultimasPerdas = new Set<number>()
  if (ordenados.length === ultimaSequencia && ordenados.every((e, i) => e.sequencia === i + 1)) {
    for (const jogador of jogadores.filter((j) => !j.vivo)) {
      const perdas = ordenados.filter((e) => e.tipo === 'influencia_perdida' && e.dados.jogador === jogador.id)
      if (perdas.length > 0 && perdas.length === jogador.cartas_reveladas.length) {
        ultimasPerdas.add(perdas[perdas.length - 1].sequencia)
      }
    }
  }

  const nome = (id: string) => nomeAssento(jogadores, id)
  let acao: Dados<'acao_declarada'> | undefined
  let bloqueio: Dados<'bloqueio_declarado'> | undefined
  let desafio: Dados<'desafio_declarado'> | undefined
  let resultado: Dados<'desafio_resultado'> | undefined
  let anterior = 0

  function limparContexto() {
    acao = bloqueio = desafio = resultado = undefined
  }

  function descrever(evento: Evento): [string, CategoriaEvento] {
    const { tipo, dados } = evento
    switch (tipo) {
      case 'acao_declarada':
        limparContexto()
        acao = dados
        return [descreverDeclaracao(dados.acao, nome(dados.jogador), dados.alvo ? nome(dados.alvo) : undefined), 'acao']
      case 'reacao_passada': return [`${nome(dados.jogador)} optou por passar.`, 'andamento']
      case 'bloqueio_declarado': {
        bloqueio = dados
        const descricao = acao ? referenciasAcao[acao.acao] : 'a ação'
        return [`${nome(dados.jogador)} declarou um bloqueio contra ${descricao}, alegando ter ${personagens[dados.influencia].nome}.`, 'bloqueio']
      }
      case 'desafio_declarado': {
        desafio = dados
        const contestacao = bloqueio?.jogador === dados.desafiado ? 'o bloqueio' : 'a declaração'
        return [`${nome(dados.jogador)} desafiou ${contestacao} de ${nome(dados.desafiado)}.`, 'desafio']
      }
      case 'desafio_resultado': {
        resultado = dados
        const desafiado = nome(dados.desafiado)
        const carta = personagens[dados.influencia].nome
        if (!dados.sucesso) return [`${desafiado} mostrou ${carta} e venceu o desafio.`, 'desafio']
        const contestou = desafio?.desafiado === dados.desafiado && desafio.influencia === dados.influencia
          ? `${nome(desafio.jogador)} venceu o desafio` : 'O desafio foi bem-sucedido'
        return [`${contestou}. ${desafiado} não tinha ${carta}.`, 'desafio']
      }
      case 'influencia_perdida': {
        const jogador = nome(dados.jogador)
        const texto = `${jogador} perdeu uma influência: ${personagens[dados.influencia].nome}.`
        return ultimasPerdas.has(evento.sequencia)
          ? [`${texto} ${jogador} foi eliminado da partida.`, 'eliminacao'] : [texto, 'revelacao']
      }
      case 'acao_resolvida': {
        const autor = nome(dados.jogador)
        const declaracao = acao?.jogador === dados.jogador && acao.acao === dados.acao ? acao : undefined
        const alvo = declaracao?.alvo ? nome(declaracao.alvo) : undefined
        if (!dados.teve_efeito) {
          const descricao = referenciasAcao[dados.acao] ?? 'a ação'
          const nomeAcao = `${descricao.charAt(0).toUpperCase()}${descricao.slice(1)} de ${autor}`
          if (declaracao && bloqueio && !resultado?.sucesso) {
            return [`${nomeAcao} não teve efeito. O bloqueio de ${nome(bloqueio.jogador)} prevaleceu.`, 'bloqueio']
          }
          if (declaracao && !bloqueio && resultado?.sucesso && resultado.desafiado === dados.jogador) {
            return [`${nomeAcao} não teve efeito após o desafio bem-sucedido.`, 'desafio']
          }
          return [`${nomeAcao} não teve efeito.`, 'acao']
        }
        switch (dados.acao) {
          case 'RENDA': return [`${autor} recebeu 1 moeda usando Renda.`, 'moedas']
          case 'AJUDA_EXTERNA': return [`${autor} recebeu 2 moedas de Ajuda externa.`, 'moedas']
          case 'IMPOSTO': return [`${autor} recebeu 3 moedas de Imposto.`, 'moedas']
          case 'GOLPE': return [`${autor} aplicou um Golpe${alvo ? ` contra ${alvo}` : ''}.`, 'acao']
          case 'ASSASSINAR': return [`${autor} executou o assassinato${alvo ? ` contra ${alvo}` : ''}.`, 'acao']
          case 'EXTORQUIR': return [`${autor} executou a extorsão${alvo ? ` contra ${alvo}` : ''}.`, 'moedas']
          case 'TROCAR': return [`${autor} pôde prosseguir com a troca.`, 'troca']
          default: return [`${autor} concluiu a ação.`, 'acao']
        }
      }
      case 'troca_iniciada': return [`${nome(dados.jogador)} comprou cartas e está escolhendo quais manter.`, 'troca']
      case 'troca_concluida': return [`${nome(dados.jogador)} concluiu a troca de cartas.`, 'troca']
      case 'turno_finalizado':
        limparContexto()
        return [`O turno de ${nome(dados.jogador)} terminou.`, 'andamento']
      case 'partida_finalizada': return [dados.vencedor
        ? `${nome(dados.vencedor)} venceu a partida em ${dados.turnos} ${dados.turnos === 1 ? 'turno' : 'turnos'}.`
        : 'A partida terminou sem vencedor.', 'resultado']
      case 'partida_interrompida': return ['A partida foi interrompida.', 'resultado']
      default: return ['O jogo registrou uma atualização.', 'andamento']
    }
  }

  return ordenados.map((evento) => {
    if (evento.sequencia !== anterior + 1) limparContexto()
    anterior = evento.sequencia
    const [texto, categoria] = descrever(evento)
    return { sequencia: evento.sequencia, texto, categoria }
  })
}
