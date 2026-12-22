import { useState, useEffect } from 'react'
import {
  iniciarSesion,
  registrarse,
  leerAvisoSesion,
  limpiarAvisoSesion,
} from './authApi'
import './FormularioAuth.css'

function FormularioAuth({ alEntrar }) {
  const [esRegistro, setEsRegistro] = useState(false)
  const [nombre, setNombre] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(leerAvisoSesion)
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    limpiarAvisoSesion()
  }, [])

  const manejarEnvio = async (e) => {
    e.preventDefault()
    setError('')
    setEnviando(true)
    try {
      if (esRegistro) {
        await registrarse(nombre, email, password)
      } else {
        await iniciarSesion(email, password)
      }
      alEntrar()
    } catch (err) {
      setError(err.message)
      setEnviando(false)
    }
  }

  const cambiarModo = () => {
    setEsRegistro(!esRegistro)
    setError('')
  }

  return (
    <form className="auth-form" onSubmit={manejarEnvio}>
      <h2>{esRegistro ? 'Crear cuenta' : 'Iniciar sesión'}</h2>

      <p className="aviso-demora">
        ⚠️ El servidor gratuito se duerme si no se usa. El primer ingreso puede tardar alrededor de un minuto.
      </p>

      {esRegistro && (
        <input placeholder="Nombre" value={nombre} onChange={(e) => setNombre(e.target.value)} required />
      )}
      <input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
      <input
        type="password"
        placeholder="Contraseña"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        minLength={esRegistro ? 8 : undefined}
        required
      />

      {error && <p className="auth-error" role="alert">{error}</p>}

      <button type="submit" disabled={enviando}>
        {enviando ? 'Enviando...' : esRegistro ? 'Registrarme' : 'Entrar'}
      </button>
      <button type="button" className="boton-secundario" onClick={cambiarModo}>
        {esRegistro ? 'Ya tengo cuenta' : 'Quiero registrarme'}
      </button>
    </form>
  )
}

export default FormularioAuth
