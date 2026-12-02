export class InputError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'InputError'
  }
}

export function assertRange(value: number, min: number, max: number, label: string): number {
  if (!Number.isFinite(value)) throw new InputError(`${label} doit être un nombre.`)
  if (value < min || value > max) throw new InputError(`${label} doit être compris entre ${min} et ${max}.`)
  return value
}
