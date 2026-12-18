import { useState } from 'react'
import Hero from './components/Hero'
import Sobre from './components/Sobre'
import FormularioContacto from './features/contactos/FormularioContacto'
import BuscadorContactos from './features/contactos/BuscadorContactos'
import FormularioAuth from './features/auth/FormularioAuth'
import { obtenerToken, cerrarSesion } from './features/auth/authApi'

function App() {
  const [haySesion, setHaySesion] = useState(Boolean(obtenerToken()))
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

  return (
    <>
      <Hero />
      <Sobre />
      {haySesion ? (
        <>
          <button onClick={manejarSalida}>Cerrar sesión</button>
          <FormularioContacto
            contactoEnEdicion={contactoEnEdicion}
            alGuardar={manejarGuardado}
          />
          <BuscadorContactos alEditar={setContactoEnEdicion} version={version} />
        </>
      ) : (
        <FormularioAuth alEntrar={() => setHaySesion(true)} />
      )}
    </>
  )
}

export default App
