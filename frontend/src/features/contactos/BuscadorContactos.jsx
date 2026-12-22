import { useState, useEffect } from 'react'
import { buscarContactos, eliminarContacto } from './contactosApi'

function BuscadorContactos({ alEditar, alEliminar, version }) {
  const [nombre, setNombre] = useState('')
  const [consulta, setConsulta] = useState({ filtro: '', orden: 0 })
  const [contactos, setContactos] = useState([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelado = false
    async function cargar() {
      try {
        const datos = await buscarContactos(consulta.filtro)
        if (!cancelado) {
          setContactos(datos)
          setError('')
        }
      } catch (err) {
        if (!cancelado) {
          setContactos([])
          setError(err?.message || 'No se pudieron buscar los contactos')
        }
      } finally {
        if (!cancelado) {
          setCargando(false)
        }
      }
    }
    cargar()
    return () => {
      cancelado = true
    }
  }, [consulta, version])

  function manejarBusqueda(evento) {
    evento.preventDefault()
    setCargando(true)
    setError('')
    setConsulta((actual) => ({ filtro: nombre.trim(), orden: actual.orden + 1 }))
  }

  async function manejarEliminar(contacto) {
    const confirmado = window.confirm(
      `¿Borrar a ${contacto.nombre}? Esta acción no se puede deshacer.`,
    )
    if (!confirmado) {
      return
    }
    setError('')
    try {
      await eliminarContacto(contacto.id)
      setCargando(true)
      alEliminar(contacto.id)
    } catch (err) {
      setError(err?.message || 'No se pudo eliminar el contacto')
    }
  }

  function manejarEditar(contacto) {
    alEditar(contacto)
    document
      .getElementById('formulario-contacto')
      .scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <section className="buscador-contactos">
      <h2>Buscar contactos</h2>
      <form onSubmit={manejarBusqueda}>
        <input
          placeholder="Buscar por nombre..."
          value={nombre}
          onChange={(e) => setNombre(e.target.value)}
        />
        <button type="submit">Buscar</button>
      </form>

      {error && (
        <p className="mensaje mensaje-error" role="alert">
          {error}
        </p>
      )}

      {cargando && <p>Cargando...</p>}

      {!cargando && !error && contactos.length === 0 && (
        <p>No se encontraron contactos.</p>
      )}

      <ul>
        {contactos.map((contacto) => (
          <li key={contacto.id}>
            <strong>{contacto.nombre}</strong> — {contacto.email}
            {contacto.telefono && ` — ${contacto.telefono}`}
            <button onClick={() => manejarEditar(contacto)}>Editar</button>
            <button onClick={() => manejarEliminar(contacto)}>Borrar</button>
          </li>
        ))}
      </ul>
    </section>
  )
}

export default BuscadorContactos
