import { useState } from 'react'
import { crearContacto, editarContacto } from './contactosApi'

function valoresIniciales(contacto) {
  return {
    nombre: contacto?.nombre ?? '',
    email: contacto?.email ?? '',
    telefono: contacto?.telefono ?? '',
    nota: contacto?.nota ?? '',
  }
}

function FormularioContacto({
  contactoEnEdicion,
  alGuardar,
  alCancelar,
  alCambiarMensaje,
  mensaje,
}) {
  const [formulario, setFormulario] = useState(() => valoresIniciales(contactoEnEdicion))
  const [enviando, setEnviando] = useState(false)

  function manejarCambio(evento) {
    const { name, value } = evento.target
    setFormulario((actual) => ({ ...actual, [name]: value }))
  }

  async function manejarEnvio(evento) {
    evento.preventDefault()
    setEnviando(true)
    alCambiarMensaje({ texto: '', tipo: '' })
    try {
      if (contactoEnEdicion) {
        await editarContacto(contactoEnEdicion.id, formulario)
        setFormulario(valoresIniciales(null))
        alGuardar({ texto: 'Contacto editado correctamente', tipo: 'exito' })
      } else {
        await crearContacto(formulario)
        setFormulario(valoresIniciales(null))
        alGuardar({ texto: 'Contacto guardado correctamente', tipo: 'exito' })
      }
    } catch (error) {
      alCambiarMensaje({
        texto: error?.message || 'Error al guardar el contacto',
        tipo: 'error',
      })
    } finally {
      setEnviando(false)
    }
  }

  const editando = Boolean(contactoEnEdicion)

  return (
    <section className="formulario-contacto" id="formulario-contacto">
      <h2>{editando ? 'Editar contacto' : 'Agregar contacto'}</h2>
      <form onSubmit={manejarEnvio}>
        <input
          name="nombre"
          placeholder="Nombre"
          value={formulario.nombre}
          onChange={manejarCambio}
          required
        />
        <input
          name="email"
          placeholder="Email"
          value={formulario.email}
          onChange={manejarCambio}
          required
        />
        <input
          name="telefono"
          placeholder="Teléfono"
          value={formulario.telefono}
          onChange={manejarCambio}
        />
        <textarea
          name="nota"
          placeholder="Nota"
          value={formulario.nota}
          onChange={manejarCambio}
        />
        <button type="submit" disabled={enviando}>
          {enviando ? 'Guardando...' : 'Guardar'}
        </button>
        {editando && (
          <button
            type="button"
            className="boton-secundario"
            onClick={alCancelar}
            disabled={enviando}
          >
            Cancelar
          </button>
        )}
      </form>
      {mensaje.texto && (
        <p
          className={`mensaje ${mensaje.tipo === 'error' ? 'mensaje-error' : 'mensaje-exito'}`}
          role={mensaje.tipo === 'error' ? 'alert' : 'status'}
        >
          {mensaje.texto}
        </p>
      )}
    </section>
  )
}

export default FormularioContacto
