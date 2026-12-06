export type Acao = 'RENDA' | 'AJUDA_EXTERNA' | 'IMPOSTO' | 'GOLPE' | 'ASSASSINAR' | 'EXTORQUIR' | 'TROCAR'
export type Personagem = 'DUQUE' | 'ASSASSINO' | 'CAPITAO' | 'EMBAIXADOR' | 'CONDESSA'

export type Reacao =
  | { tipo: 'PASSAR'; influencia: null }
  | { tipo: 'DESAFIO'; influencia: null }
  | { tipo: 'BLOQUEIO'; influencia: Personagem }

export type Pedido = { id: string } & (
  | { tipo: 'acao'; opcoes: { acoes: Acao[]; acoes_com_alvo: Acao[]; alvos: string[] } }
  | { tipo: 'reacao'; opcoes: { reacoes: Reacao[] } }
  | { tipo: 'carta_perdida'; opcoes: { cartas: Personagem[] } }
  | { tipo: 'troca'; opcoes: { cartas: Personagem[]; quantidade: number } }
)

export type RespostaDecisao =
  | { tipo: 'acao'; acao: Acao; alvo_id?: string }
  | { tipo: 'reacao'; reacao: 'PASSAR' | 'DESAFIO' }
  | { tipo: 'reacao'; reacao: 'BLOQUEIO'; influencia: Personagem }
  | { tipo: 'carta_perdida'; indice: number }
  | { tipo: 'troca'; indices: number[] }

export interface Assento {
  id: string
  nome: string
  controlador: 'humano' | 'agente'
  moedas: number
  influencias: number
  cartas_reveladas: Personagem[]
  vivo: boolean
}

type DadosPorEvento = {
  acao_declarada: { jogador: string; acao: Acao; alvo: string | null }
  reacao_passada: { jogador: string }
  bloqueio_declarado: { jogador: string; influencia: Personagem }
  desafio_declarado: { jogador: string; desafiado: string; influencia: Personagem }
  desafio_resultado: { sucesso: boolean; desafiado: string; influencia: Personagem }
  influencia_perdida: { jogador: string; influencia: Personagem }
  acao_resolvida: { jogador: string; acao: Acao; teve_efeito: boolean }
  troca_iniciada: { jogador: string }
  troca_concluida: { jogador: string }
  turno_finalizado: { jogador: string; proximo: string | null; vencedor: string | null }
  partida_finalizada: { vencedor: string | null; turnos: number }
  partida_interrompida: Record<string, never>
}

export type Evento = {
  [T in keyof DadosPorEvento]: { sequencia: number; tipo: T; dados: DadosPorEvento[T] }
}[keyof DadosPorEvento]

export interface EstadoPublico {
  partida_id: string
  status: 'em_andamento' | 'finalizada' | 'erro'
  versao: number
  ultima_sequencia: number
  jogadores: Assento[]
  jogador_da_vez: string
  acao_pendente: Acao | null
  alvo: string | null
  bloqueio: string | null
  desafio: string | null
  fase: Pedido['tipo'] | null
  aguardando: string | null
  vencedor: string | null
  intervalo_turno?: number
}

export interface EstadoJogador extends EstadoPublico {
  meu_assento: string
  minhas_cartas: Personagem[]
  decisao_pendente: Pedido | null
}

export type EstadoVisivel = EstadoPublico | EstadoJogador
export type Atualizacao = EstadoVisivel & { eventos: Evento[] }

export interface PartidaCriada {
  partida_id: string
  token_jogador: string | null
  token_observador: string
  estado: Atualizacao
}

export interface PesosHeuristicos {
  agressividade: number
  economia: number
  sobrevivencia: number
  tolerancia_risco: number
}

export type PerfilPredefinido = 'ofensivo' | 'equilibrado' | 'defensivo'
export type PerfisHeuristicos = Record<PerfilPredefinido, PesosHeuristicos>
export interface ConfiguracaoHeuristica {
  perfil: PerfilPredefinido | 'personalizado'
  pesos: PesosHeuristicos
}

export type EntradaAssento =
  | { nome: string; controlador: 'humano' }
  | { nome: string; controlador: 'agente'; agente_id: string; config_heuristica?: ConfiguracaoHeuristica }
