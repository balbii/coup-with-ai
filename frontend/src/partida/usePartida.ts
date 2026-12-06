import { useCallback, useEffect, useReducer, useRef, useState } from 'react'
import { conectarPartida } from '../api/conexao'
import type { Atualizacao, EstadoVisivel, Evento, RespostaDecisao } from '../api/contratos'
import { consultarPartida, enviarDecisao, ErroApi } from '../api/http'

interface Sessao {
  estado: EstadoVisivel
  eventos: Evento[]
  cursor: number
}

function aplicar(sessao: Sessao, { eventos, ...estado }: Atualizacao): Sessao {
  if (estado.partida_id !== sessao.estado.partida_id) return sessao
  const porSequencia = new Map(sessao.eventos.map((evento) => [evento.sequencia, evento]))
  for (const evento of eventos) porSequencia.set(evento.sequencia, evento)
  let cursor = sessao.cursor
  while (porSequencia.has(cursor + 1)) cursor++
  return {
    estado: estado.versao >= sessao.estado.versao ? estado : sessao.estado,
    eventos: [...porSequencia.values()].sort((a, b) => a.sequencia - b.sequencia),
    cursor,
  }
}

function iniciar({ eventos, ...estado }: Atualizacao) {
  return aplicar({ estado, eventos: [], cursor: 0 }, { ...estado, eventos })
}

type Conexao = 'conectando' | 'conectado' | 'reconectando' | 'desconectado' | 'indisponivel'

function sessaoInvalida(erro: unknown) {
  return erro instanceof ErroApi && [401, 403, 404].includes(erro.status)
}

export function usePartida(inicial: Atualizacao, token: string) {
  const id = inicial.partida_id
  const [sessao, atualizar] = useReducer(aplicar, inicial, iniciar)
  const [conexao, setConexao] = useState<Conexao>('conectando')
  const [erro, setErro] = useState<string | null>(null)
  const [tentativa, setTentativa] = useState(0)
  const [enviando, setEnviando] = useState(false)
  const [perdida, setPerdida] = useState(false)
  const cursor = useRef(sessao.cursor)
  const envio = useRef<AbortController | null>(null)

  useEffect(() => { cursor.current = sessao.cursor }, [sessao.cursor])
  useEffect(() => () => envio.current?.abort(), [])

  const recuperar = useCallback(async (signal: AbortSignal) => {
    try {
      atualizar(await consultarPartida(id, token, cursor.current, signal))
      return 'ok'
    } catch (falha) {
      if (signal.aborted) return 'cancelado'
      if (sessaoInvalida(falha)) {
        setPerdida(true)
        setConexao('indisponivel')
        setErro('Esta sessão não está mais disponível. Você pode iniciar outra partida.')
        return 'indisponivel'
      }
      return 'falha'
    }
  }, [id, token])

  const emJogo = sessao.estado.status === 'em_andamento'
  useEffect(() => {
    if (!emJogo || perdida) return
    const controle = new AbortController()
    let fechar: (() => void) | undefined
    let timer: number | undefined
    let falhas = 0

    async function reconectar(codigo: number) {
      if (controle.signal.aborted) return
      setConexao('reconectando')
      if (falhas === 0 || codigo === 1008) {
        const resultado = await recuperar(controle.signal)
        if (resultado === 'cancelado' || resultado === 'indisponivel') return
      }
      if (controle.signal.aborted) return
      if (falhas >= 5) {
        setConexao('desconectado')
        return
      }
      timer = window.setTimeout(abrir, Math.min(500 * 2 ** falhas++, 5000))
    }

    function abrir() {
      fechar = conectarPartida(id, token, {
        atualizar: (dados) => {
          falhas = 0
          atualizar(dados)
          setConexao('conectado')
        },
        desconectar: (codigo) => { void reconectar(codigo) },
      })
    }

    abrir()
    return () => {
      controle.abort()
      window.clearTimeout(timer)
      fechar?.()
    }
  }, [id, token, emJogo, perdida, recuperar, tentativa])

  const lacuna = sessao.cursor < sessao.estado.ultima_sequencia
  useEffect(() => {
    if (!lacuna || perdida) return
    const controle = new AbortController()
    void recuperar(controle.signal)
    return () => controle.abort()
  }, [lacuna, perdida, recuperar, sessao.cursor])

  const habilitada = 'meu_assento' in sessao.estado && emJogo && conexao === 'conectado' && !enviando && !perdida

  function tentarNovamente() {
    setConexao('reconectando')
    setTentativa((n) => n + 1)
  }

  async function decidir(resposta: RespostaDecisao) {
    const pedido = 'decisao_pendente' in sessao.estado ? sessao.estado.decisao_pendente : null
    if (!habilitada || envio.current || !pedido || pedido.tipo !== resposta.tipo) return
    const controle = new AbortController()
    envio.current = controle
    setEnviando(true)
    setErro(null)
    try {
      atualizar(await enviarDecisao(id, token, pedido.id, resposta, controle.signal))
    } catch (falha) {
      if (controle.signal.aborted) return
      if (sessaoInvalida(falha)) {
        setPerdida(true)
        setConexao('indisponivel')
        setErro('Esta sessão não está mais disponível. Você pode iniciar outra partida.')
      } else if (falha instanceof ErroApi && falha.status === 422) {
        setErro(falha.message)
      } else {
        setErro(falha instanceof ErroApi && falha.status === 409
          ? 'A decisão mudou. Confira a opção atual.'
          : 'Não foi possível confirmar o envio. Confira a decisão atual antes de tentar novamente.')
        if (await recuperar(controle.signal) === 'falha') tentarNovamente()
      }
    } finally {
      envio.current = null
      if (!controle.signal.aborted) setEnviando(false)
    }
  }

  return { ...sessao, conexao, erro, habilitada, enviando, perdida, decidir, tentarNovamente }
}
