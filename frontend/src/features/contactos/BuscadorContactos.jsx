import { useState, useEffect } from 'react'
import { buscarContactos, eliminarContacto } from './contactosApi'

const CRITERIOS_INICIALES = {
  nombre: '',
  orden: 'nombre',
  direccion: 'asc',
  pagina: 1,
}

function BuscadorContactos({ alEditar, alEliminar, version }) {
  const [nombre, setNombre] = useState('')
  const [criterios, setCriterios] = useState(CRITERIOS_INICIALES)
  const [resultado, setResultado] = useState(null)
  const [recarga, setRecarga] = useState(0)
  const [error, setError] = useState('')

  const clave = JSON.stringify({ ...criterios, version, recarga })

  useEffect(() => {
    let cancelado = false
    const { nombre: filtro, orden, direccion, pagina } = criterios
    const claveDeEstaPeticion = JSON.stringify({ ...criterios, version, recarga })

    buscarContactos({ nombre: filtro, orden, direccion, pagina })
      .then((datos) => {
        if (cancelado) return
        if (datos.total > 0 && pagina > datos.total_paginas) {
          setCriterios((previos) => ({ ...previos, pagina: datos.total_paginas }))
          return
        }
        if (datos.total === 0 && pagina > 1) {
          setCriterios((previos) => ({ ...previos, pagina: 1 }))
          return
        }
        setError('')
        setResultado({ ...datos, clave: claveDeEstaPeticion })
      })
      .catch((fallo) => {
        if (cancelado) return
        setError(fallo?.message || 'No se pudieron cargar los contactos')
        setResultado({
          items: [],
          total: 0,
          pagina,
          por_pagina: 20,
          total_paginas: 0,
          clave: claveDeEstaPeticion,
        })
      })

    return () => {
      cancelado = true
    }
  }, [criterios, version, recarga])

  function manejarBusqueda(evento) {
    evento.preventDefault()
    setError('')
    setCriterios((previos) => ({ ...previos, nombre, pagina: 1 }))
  }

  function manejarOrden(evento) {
    const nuevoOrden = evento.target.value
    setCriterios((previos) => {
      let direccion = previos.direccion
      if (nuevoOrden === 'reciente' && direccion === 'asc') direccion = 'desc'
      if (nuevoOrden !== 'reciente' && previos.orden === 'reciente' && direccion === 'desc') {
        direccion = 'asc'
      }
      return { ...previos, orden: nuevoOrden, direccion, pagina: 1 }
    })
  }

  function manejarDireccion(evento) {
    setCriterios((previos) => ({ ...previos, direccion: evento.target.value, pagina: 1 }))
  }

  function manejarPagina(nuevaPagina) {
    setCriterios((previos) => ({ ...previos, pagina: nuevaPagina }))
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
      if (resultado?.items.length === 1 && criterios.pagina > 1) {
        setCriterios((previos) => ({ ...previos, pagina: previos.pagina - 1 }))
      }
      if (alEliminar) {
        alEliminar(contacto.id)
      } else {
        setRecarga((valor) => valor + 1)
      }
    } catch (err) {
      setError(err?.message || 'No se pudo eliminar el contacto')
    }
  }

  function manejarEditar(contacto) {
    alEditar(contacto)
    document
      .getElementById('formulario-contacto')
      ?.scrollIntoView({ behavior: 'smooth' })
  }

  const contactos = resultado?.items ?? []
  const cargando = resultado?.clave !== clave
  const pagina = resultado?.pagina ?? criterios.pagina
  const totalPaginas = resultado?.total_paginas ?? 0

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

      <div>
        <label>
          Ordenar por
          <select value={criterios.orden} onChange={manejarOrden}>
            <option value="nombre">Nombre</option>
            <option value="email">Email</option>
            <option value="reciente">Más recientes</option>
          </select>
        </label>
        <label>
          Dirección
          <select value={criterios.direccion} onChange={manejarDireccion}>
            <option value="asc">Ascendente</option>
            <option value="desc">Descendente</option>
          </select>
        </label>
      </div>

      {error && (
        <p className="mensaje mensaje-error" role="alert">
          {error}
        </p>
      )}

      {cargando && <p>Cargando...</p>}
      {!cargando && !error && resultado && <p>{resultado.total} contactos</p>}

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

      {resultado && totalPaginas > 1 && (
        <div>
          <button disabled={pagina <= 1} onClick={() => manejarPagina(pagina - 1)}>
            Anterior
          </button>
          <span>
            Página {pagina} de {totalPaginas}
          </span>
          <button disabled={pagina >= totalPaginas} onClick={() => manejarPagina(pagina + 1)}>
            Siguiente
          </button>
        </div>
      )}
    </section>
  )
}

export default BuscadorContactos
