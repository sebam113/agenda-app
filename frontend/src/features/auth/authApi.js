const API_URL = import.meta.env.VITE_API_URL
const CLAVE = 'token'

export const obtenerToken = () => localStorage.getItem(CLAVE)
export const cerrarSesion = () => localStorage.removeItem(CLAVE)

async function pedirToken(ruta, datos) {
  const respuesta = await fetch(`${API_URL}/auth/${ruta}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(datos),
  })
  const cuerpo = await respuesta.json().catch(() => null)

  if (!respuesta.ok) {
    const mensaje =
      typeof cuerpo?.detail === 'string' ? cuerpo.detail : 'Revisá los datos ingresados'
    throw new Error(mensaje)
  }

  localStorage.setItem(CLAVE, cuerpo.access_token)
}

export const iniciarSesion = (email, password) => pedirToken('login', { email, password })
export const registrarse = (nombre, email, password) => pedirToken('registro', { nombre, email, password })
export const iniciarSesionGoogle = (credential) => pedirToken('google', { credential })
