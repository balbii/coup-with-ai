import type { Atualizacao, EntradaAssento, PartidaCriada, PerfisHeuristicos, RespostaDecisao } from './contratos'

export class ErroApi extends Error {
  constructor(public status: number, mensagem: string) {
    super(mensagem)
  }
}

async function requisicao<T>(url: string, init: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(init.headers)
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (init.body) headers.set('Content-Type', 'application/json')
  const limite = AbortSignal.timeout(10_000)
  const signal = init.signal ? AbortSignal.any([init.signal, limite]) : limite
  const resposta = await fetch(url, { ...init, headers, signal, cache: 'no-store' })
  if (!resposta.ok) {
    const erro = await resposta.json().catch(() => null)
    const mensagem = erro?.mensagem ?? (Array.isArray(erro?.detail) ? erro.detail[0]?.msg : erro?.detail)
    throw new ErroApi(resposta.status,
      typeof mensagem === 'string' ? mensagem : `A API respondeu com erro (${resposta.status}).`)
  }
  return resposta.json() as Promise<T>
}

export function criarPartida(jogadores: EntradaAssento[], intervalo_turno?: number) {
  return requisicao<PartidaCriada>('/partidas', {
    method: 'POST', body: JSON.stringify({ jogadores, intervalo_turno }),
  })
}

export function consultarPerfisHeuristicos(signal: AbortSignal) {
  return requisicao<PerfisHeuristicos>('/agentes/heuristico/perfis', { signal })
}

export function consultarPartida(id: string, token: string, desde: number, signal: AbortSignal) {
  return requisicao<Atualizacao>(`/partidas/${encodeURIComponent(id)}?desde=${desde}`, { signal }, token)
}

export function enviarDecisao(id: string, token: string, decisao_id: string,
  resposta: RespostaDecisao, signal: AbortSignal) {
  return requisicao<Atualizacao>(`/partidas/${encodeURIComponent(id)}/decisoes`, {
    method: 'POST', body: JSON.stringify({ decisao_id, ...resposta }), signal,
  }, token)
}
