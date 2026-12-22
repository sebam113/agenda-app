const ETIQUETAS_CAMPO = {
  nombre: 'nombre',
  email: 'email',
  telefono: 'teléfono',
  nota: 'nota',
  password: 'contraseña',
}

function mensajeDeCampo(error) {
  const campo = Array.isArray(error?.loc)
    ? error.loc[error.loc.length - 1]
    : undefined
  return ETIQUETAS_CAMPO[campo] || (typeof campo === 'string' ? campo : '')
}

function mensajeDeItem(error) {
  const campo = mensajeDeCampo(error)
  const tipo = error?.type || ''
  const texto = typeof error?.msg === 'string' ? error.msg : ''

  if (tipo === 'missing') {
    return campo
      ? `El campo ${campo} es obligatorio.`
      : 'Faltan datos obligatorios.'
  }
  if (tipo === 'string_too_long') {
    return campo
      ? `El campo ${campo} es demasiado largo.`
      : 'Uno de los campos es demasiado largo.'
  }
  if (tipo === 'string_too_short') {
    return campo
      ? `El campo ${campo} es demasiado corto.`
      : 'Uno de los campos es demasiado corto.'
  }
  if (texto.toLowerCase().includes('email')) {
    return 'El email no es válido.'
  }
  if (texto.startsWith('Value error, ')) {
    return texto.slice('Value error, '.length)
  }
  if (campo) {
    return `Revisá el campo ${campo}.`
  }
  return ''
}

function mensajeDeDetalle(detail) {
  if (typeof detail === 'string') {
    return detail
  }
  if (!Array.isArray(detail)) {
    return ''
  }
  for (const item of detail) {
    const mensaje = mensajeDeItem(item)
    if (mensaje) {
      return mensaje
    }
  }
  return ''
}

export function mensajeDeRespuesta(respuesta, cuerpo, mensajePorDefecto) {
  if (respuesta.status === 429) {
    const espera = Number(respuesta.headers.get('Retry-After'))
    if (Number.isFinite(espera) && espera > 0) {
      const minutos = Math.ceil(espera / 60)
      return `Demasiados intentos. Probá de nuevo en ${minutos} ${minutos === 1 ? 'minuto' : 'minutos'}.`
    }
  }

  const detalle = mensajeDeDetalle(cuerpo?.detail)
  if (detalle) {
    return detalle
  }

  if (cuerpo === null) {
    return `El servidor no respondió correctamente (código ${respuesta.status}).`
  }
  return mensajePorDefecto
}

export async function leerCuerpo(respuesta) {
  try {
    return await respuesta.json()
  } catch {
    return null
  }
}

export const MENSAJE_SIN_CONEXION =
  'No se pudo conectar con el servidor. Revisá tu conexión e intentá de nuevo.'
