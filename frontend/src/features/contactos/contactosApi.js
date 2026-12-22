import {
  obtenerToken,
  cerrarSesion,
  guardarAvisoSesion,
} from '../auth/authApi'
import {
  MENSAJE_SIN_CONEXION,
  leerCuerpo,
  mensajeDeRespuesta,
} from '../../lib/erroresApi'

const API_URL = import.meta.env.VITE_API_URL
const MENSAJE_SESION_VENCIDA = 'La sesión venció. Volvé a iniciar sesión.'

async function pedir(ruta, mensajeError, opciones = {}) {
  let respuesta
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, {
      ...opciones,
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${obtenerToken()}`,
      },
    })
  } catch {
    throw new Error(MENSAJE_SIN_CONEXION)
  }

  // Token vencido o inválido: se cierra la sesión y se recarga la página
  if (respuesta.status === 401) {
    cerrarSesion()
    guardarAvisoSesion(MENSAJE_SESION_VENCIDA)
    window.location.reload()
    throw new Error(MENSAJE_SESION_VENCIDA)
  }

  const cuerpo = await leerCuerpo(respuesta)
  if (!respuesta.ok) {
    throw new Error(mensajeDeRespuesta(respuesta, cuerpo, mensajeError))
  }
  return cuerpo
}

export function crearContacto(contacto) {
  return pedir('/contactos', 'No se pudo crear el contacto', {
    method: 'POST',
    body: JSON.stringify(contacto),
  })
}

export function buscarContactos({
  nombre = '',
  orden = 'nombre',
  direccion,
  pagina = 1,
  porPagina = 20,
} = {}) {
  const params = new URLSearchParams({
    orden,
    pagina: String(pagina),
    por_pagina: String(porPagina),
  })
  if (nombre.trim()) params.set('nombre', nombre.trim())
  if (direccion) params.set('direccion', direccion)
  return pedir(`/contactos?${params}`, 'No se pudieron buscar los contactos')
}

export function eliminarContacto(id) {
  return pedir(`/contactos/${id}`, 'No se pudo eliminar el contacto', { method: 'DELETE' })
}

export function editarContacto(id, cambios) {
  return pedir(`/contactos/${id}`, 'No se pudo editar el contacto', {
    method: 'PATCH',
    body: JSON.stringify(cambios),
  })
}
