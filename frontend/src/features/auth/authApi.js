import {
  MENSAJE_SIN_CONEXION,
  leerCuerpo,
  mensajeDeRespuesta,
} from '../../lib/erroresApi'

const API_URL = import.meta.env.VITE_API_URL
const CLAVE = 'token'
const CLAVE_AVISO = 'aviso-sesion'

export const obtenerToken = () => localStorage.getItem(CLAVE)
export const cerrarSesion = () => localStorage.removeItem(CLAVE)

export function guardarAvisoSesion(mensaje) {
  try {
    sessionStorage.setItem(CLAVE_AVISO, mensaje)
  } catch {
    // Sin sessionStorage el aviso simplemente no se muestra
  }
}

export function leerAvisoSesion() {
  try {
    return sessionStorage.getItem(CLAVE_AVISO) || ''
  } catch {
    return ''
  }
}

export function limpiarAvisoSesion() {
  try {
    sessionStorage.removeItem(CLAVE_AVISO)
  } catch {
    // Sin sessionStorage no hay nada que limpiar
  }
}

async function pedir(ruta, datos) {
  let respuesta
  try {
    respuesta = await fetch(`${API_URL}/auth/${ruta}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(datos),
    })
  } catch {
    throw new Error(MENSAJE_SIN_CONEXION)
  }
  const cuerpo = await leerCuerpo(respuesta)

  if (!respuesta.ok) {
    throw new Error(
      mensajeDeRespuesta(respuesta, cuerpo, 'Revisá los datos ingresados'),
    )
  }
  return cuerpo
}

async function pedirToken(ruta, datos) {
  const cuerpo = await pedir(ruta, datos)
  localStorage.setItem(CLAVE, cuerpo.access_token)
}

export const iniciarSesion = (email, password) => pedirToken('login', { email, password })
export const registrarse = (nombre, email, password) => pedirToken('registro', { nombre, email, password })
export const iniciarSesionGoogle = (credential) => pedirToken('google', { credential })
export const recuperarPassword = (email) => pedir('recuperar', { email })
export const restablecerPassword = (token, password) => pedir('restablecer', { token, password })
