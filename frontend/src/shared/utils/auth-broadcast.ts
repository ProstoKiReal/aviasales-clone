export type AuthBroadcastMessage = 'login' | 'logout'

const CHANNEL_NAME = 'aerotrip-auth'
let channel: BroadcastChannel | null = null

function getChannel(): BroadcastChannel | null {
  if (typeof BroadcastChannel === 'undefined') return null
  channel ??= new BroadcastChannel(CHANNEL_NAME)
  return channel
}

export function broadcastAuth(message: AuthBroadcastMessage): void {
  getChannel()?.postMessage(message)
}

export function onAuthBroadcast(handler: (message: AuthBroadcastMessage) => void): () => void {
  const current = getChannel()
  if (!current) return () => undefined

  const listener = (event: MessageEvent<AuthBroadcastMessage>) => {
    if (event.data === 'login' || event.data === 'logout') handler(event.data)
  }
  current.addEventListener('message', listener)

  return () => current.removeEventListener('message', listener)
}
