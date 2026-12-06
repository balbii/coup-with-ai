import type { CSSProperties } from 'react'
import { Anchor, Crown, Crosshair, Handshake, LockKeyhole, Shield } from 'lucide-react'
import type { Personagem } from '../api/contratos'
import { personagens } from '../partida/apresentacao'

export const iconesPersonagens = {
  DUQUE: Crown, ASSASSINO: Crosshair, CAPITAO: Anchor, EMBAIXADOR: Handshake, CONDESSA: Shield,
}

export function Carta({ personagem, revelada = false }: { personagem?: Personagem; revelada?: boolean }) {
  if (!personagem) {
    return <span className="carta carta-verso" role="img" aria-label="Carta oculta"><LockKeyhole aria-hidden="true" /></span>
  }
  const arte = personagens[personagem]
  const Icone = iconesPersonagens[personagem]
  return (
    <span className={`carta carta-face${revelada ? ' carta-revelada' : ''}`}
      style={{ '--personagem': arte.cor } as CSSProperties}>
      <span className="carta-arte" aria-hidden="true"><Icone strokeWidth={1.75} /></span>
      <span className="carta-nome">{arte.nome}</span>
      {revelada && <span className="carta-legenda">Revelada</span>}
    </span>
  )
}
