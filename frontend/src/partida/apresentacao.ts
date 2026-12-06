import type { Acao, Assento, Evento, EstadoPublico, Personagem } from '../api/contratos'

export const nomesAcoes: Record<Acao, string> = {
  RENDA: 'Renda', AJUDA_EXTERNA: 'Ajuda externa', IMPOSTO: 'Imposto', GOLPE: 'Golpe de Estado',
  ASSASSINAR: 'Assassinar', EXTORQUIR: 'Extorquir', TROCAR: 'Trocar',
}

export const personagens: Record<Personagem, { nome: string; cor: string; habilidade: string }> = {
  DUQUE: { nome: 'Duque', cor: '#715582', habilidade: 'Cobra Imposto e bloqueia Ajuda externa.' },
  ASSASSINO: { nome: 'Assassino', cor: '#9e4e55', habilidade: 'Pode assassinar por 3 moedas.' },
  CAPITAO: { nome: 'Capitão', cor: '#39667a', habilidade: 'Pode extorquir e bloquear uma extorsão contra si.' },
  EMBAIXADOR: { nome: 'Embaixador', cor: '#39735b', habilidade: 'Pode trocar cartas e bloquear uma extorsão contra si.' },
  CONDESSA: { nome: 'Condessa', cor: '#966434', habilidade: 'Bloqueia uma tentativa de assassinato contra si.' },
}

export const detalhesAcoes: Record<Acao, { efeito: string; custo: number; influencia?: Personagem; bloqueios?: Personagem[] }> = {
  RENDA: { efeito: 'Receber 1 moeda do tesouro.', custo: 0 },
  AJUDA_EXTERNA: { efeito: 'Receber 2 moedas do tesouro.', custo: 0, bloqueios: ['DUQUE'] },
  IMPOSTO: { efeito: 'Receber 3 moedas do tesouro.', custo: 0, influencia: 'DUQUE' },
  GOLPE: { efeito: 'Fazer o alvo perder 1 influência.', custo: 7 },
  ASSASSINAR: { efeito: 'Fazer o alvo perder 1 influência.', custo: 3, influencia: 'ASSASSINO', bloqueios: ['CONDESSA'] },
  EXTORQUIR: { efeito: 'Tomar até 2 moedas do alvo.', custo: 0, influencia: 'CAPITAO', bloqueios: ['CAPITAO', 'EMBAIXADOR'] },
  TROCAR: { efeito: 'Comprar 2 cartas, escolher quais manter e devolver 2 ao baralho.', custo: 0, influencia: 'EMBAIXADOR' },
}

export function nomeAssento(jogadores: Assento[], id: string | null) {
  return jogadores.find((jogador) => jogador.id === id)?.nome ?? '—'
}

export function descreverDeclaracao(acao: Acao, autor: string, alvo?: string) {
  const influencia = detalhesAcoes[acao].influencia
  const alegacao = influencia ? `, alegando ter ${personagens[influencia].nome}` : ''
  switch (acao) {
    case 'RENDA': return `${autor} escolheu Renda para receber 1 moeda.`
    case 'AJUDA_EXTERNA': return `${autor} pediu Ajuda externa para receber 2 moedas.`
    case 'ASSASSINAR': return `${autor} tentou assassinar ${alvo ?? 'um adversário'}${alegacao}.`
    case 'EXTORQUIR': return `${autor} tentou tomar até 2 moedas de ${alvo ?? 'um adversário'}${alegacao}.`
    case 'GOLPE': return `${autor} declarou um Golpe${alvo ? ` contra ${alvo}` : ''}.`
    case 'TROCAR': return `${autor} declarou uma troca de cartas${alegacao}.`
    case 'IMPOSTO': return `${autor} declarou Imposto${alegacao}.`
    default: return `${autor} declarou uma ação.`
  }
}

export function bloqueioAtual(estado: EstadoPublico, eventos: Evento[]) {
  if (!estado.bloqueio) return undefined
  const acao = eventos.findLast((evento) => evento.tipo === 'acao_declarada'
    && evento.sequencia <= estado.ultima_sequencia)
  if (!acao || acao.tipo !== 'acao_declarada' || acao.dados.jogador !== estado.jogador_da_vez
      || acao.dados.acao !== estado.acao_pendente || acao.dados.alvo !== estado.alvo) return undefined
  const turno = eventos.filter((evento) => evento.sequencia > acao.sequencia && evento.sequencia <= estado.ultima_sequencia)
  if (turno.length !== estado.ultima_sequencia - acao.sequencia
      || turno.some((evento) => evento.tipo === 'turno_finalizado')) return undefined
  const bloqueio = turno.findLast((evento) => evento.tipo === 'bloqueio_declarado' && evento.dados.jogador === estado.bloqueio)
  return bloqueio?.tipo === 'bloqueio_declarado' ? bloqueio.dados.influencia : undefined
}
