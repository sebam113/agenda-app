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

function App() {
  const [haySesion, setHaySesion] = useState(Boolean(obtenerToken()))
  const [tokenRestablecer, setTokenRestablecer] = useState(leerTokenRestablecer)
  const [avisoAuth, setAvisoAuth] = useState('')
  const [contactoEnEdicion, setContactoEnEdicion] = useState(null)
  const [version, setVersion] = useState(0)

  function manejarGuardado() {
    setVersion(version + 1)
    setContactoEnEdicion(null)
  }

  function manejarSalida() {
    cerrarSesion()
    setContactoEnEdicion(null)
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
            contactoEnEdicion={contactoEnEdicion}
            alGuardar={manejarGuardado}
          />
          <BuscadorContactos alEditar={setContactoEnEdicion} version={version} />
        </>
      ) : (
        <FormularioAuth alEntrar={() => setHaySesion(true)} aviso={avisoAuth} />
      )}
    </>
  )
}

export default App
