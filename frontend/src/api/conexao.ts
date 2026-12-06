import type { Atualizacao } from './contratos'

interface Conexao {
  atualizar: (atualizacao: Atualizacao) => void
  desconectar: (codigo: number) => void
}

export function conectarPartida(id: string, token: string, callbacks: Conexao) {
  const url = new URL(`/partidas/${encodeURIComponent(id)}/eventos`, window.location.href)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  const socket = new WebSocket(url)
  const timeout = window.setTimeout(() => socket.close(4000), 8000)

  socket.onopen = () => socket.send(JSON.stringify({ token }))
  socket.onmessage = (mensagem) => {
    let atualizacao: Atualizacao
    try {
      atualizacao = JSON.parse(mensagem.data) as Atualizacao
      if (atualizacao.partida_id !== id || !Number.isInteger(atualizacao.versao)
          || !Array.isArray(atualizacao.eventos)) throw new Error('Atualização inválida')
    } catch {
      socket.close(4000)
      return
    }
    window.clearTimeout(timeout)
    callbacks.atualizar(atualizacao)
  }
  socket.onclose = ({ code }) => {
    window.clearTimeout(timeout)
    callbacks.desconectar(code)
  }

  return () => {
    window.clearTimeout(timeout)
    socket.onopen = socket.onmessage = socket.onclose = null
    socket.close()
  }
}
