import { useState } from 'react'
import Hero from './components/Hero'
import Sobre from './components/Sobre'
import FormularioContacto from './features/contactos/FormularioContacto'
import BuscadorContactos from './features/contactos/BuscadorContactos'
import FormularioAuth from './features/auth/FormularioAuth'
import { obtenerToken, cerrarSesion } from './features/auth/authApi'

const MENSAJE_VACIO = { texto: '', tipo: '' }

function App() {
  const [haySesion, setHaySesion] = useState(Boolean(obtenerToken()))
  const [contactoEnEdicion, setContactoEnEdicion] = useState(null)
  const [version, setVersion] = useState(0)
  const [mensajeContacto, setMensajeContacto] = useState(MENSAJE_VACIO)

  function manejarGuardado(mensaje) {
    setVersion((actual) => actual + 1)
    setContactoEnEdicion(null)
    if (mensaje) {
      setMensajeContacto(mensaje)
    }
  }

  function manejarEliminado(id) {
    setVersion((actual) => actual + 1)
    setContactoEnEdicion((actual) => (actual?.id === id ? null : actual))
    setMensajeContacto(MENSAJE_VACIO)
  }

  function manejarEdicion(contacto) {
    setMensajeContacto(MENSAJE_VACIO)
    setContactoEnEdicion(contacto)
  }

  function manejarCancelar() {
    setMensajeContacto(MENSAJE_VACIO)
    setContactoEnEdicion(null)
  }

  function manejarSalida() {
    cerrarSesion()
    setContactoEnEdicion(null)
    setMensajeContacto(MENSAJE_VACIO)
    setHaySesion(false)
  }

  return (
    <>
      <Hero />
      <Sobre />
      {haySesion ? (
        <>
          <button onClick={manejarSalida}>Cerrar sesión</button>
          <FormularioContacto
            key={contactoEnEdicion ? `edicion-${contactoEnEdicion.id}` : 'nuevo'}
            contactoEnEdicion={contactoEnEdicion}
            alGuardar={manejarGuardado}
            alCancelar={manejarCancelar}
            alCambiarMensaje={setMensajeContacto}
            mensaje={mensajeContacto}
          />
          <BuscadorContactos
            alEditar={manejarEdicion}
            alEliminar={manejarEliminado}
            version={version}
          />
        </>
      ) : (
        <FormularioAuth alEntrar={() => setHaySesion(true)} />
      )}
    </>
  )
}

export default App
