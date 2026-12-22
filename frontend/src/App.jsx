import { useState } from 'react'
import Hero from './components/Hero'
import Sobre from './components/Sobre'
import FormularioContacto from './features/contactos/FormularioContacto'
import BuscadorContactos from './features/contactos/BuscadorContactos'
import FormularioAuth from './features/auth/FormularioAuth'
import FormularioRestablecer from './features/auth/FormularioRestablecer'
import { obtenerToken, cerrarSesion } from './features/auth/authApi'

function leerTokenRestablecer() {
  const params = new URLSearchParams(window.location.search)
  return params.get('restablecer')
}

const MENSAJE_VACIO = { texto: '', tipo: '' }

function App() {
  const [haySesion, setHaySesion] = useState(Boolean(obtenerToken()))
  const [tokenRestablecer, setTokenRestablecer] = useState(leerTokenRestablecer)
  const [avisoAuth, setAvisoAuth] = useState('')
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

  function manejarRestablecida() {
    const url = new URL(window.location.href)
    url.searchParams.delete('restablecer')
    window.history.replaceState(null, '', url.toString())
    setTokenRestablecer(null)
    setAvisoAuth('Contraseña actualizada. Ya podés iniciar sesión')
  }

  return (
    <>
      <Hero />
      <Sobre />
      {tokenRestablecer ? (
        <FormularioRestablecer token={tokenRestablecer} alRestablecer={manejarRestablecida} />
      ) : haySesion ? (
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
        <FormularioAuth alEntrar={() => setHaySesion(true)} aviso={avisoAuth} />
      )}
    </>
  )
}

export default App
