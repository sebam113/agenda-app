import { useState } from 'react'
import { restablecerPassword } from './authApi'
import './FormularioAuth.css'

function FormularioRestablecer({ token, alRestablecer }) {
  const [password, setPassword] = useState('')
  const [confirmacion, setConfirmacion] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  const manejarEnvio = async (e) => {
    e.preventDefault()
    setError('')
    if (password !== confirmacion) {
      setError('Las contraseñas no coinciden')
      return
    }
    setEnviando(true)
    try {
      await restablecerPassword(token, password)
      alRestablecer()
    } catch (err) {
      setError(err.message)
      setEnviando(false)
    }
  }

  return (
    <form className="auth-form" onSubmit={manejarEnvio}>
      <h2>Restablecer contraseña</h2>
      <input
        type="password"
        placeholder="Nueva contraseña"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        minLength={8}
        required
      />
      <input
        type="password"
        placeholder="Repetí la nueva contraseña"
        value={confirmacion}
        onChange={(e) => setConfirmacion(e.target.value)}
        minLength={8}
        required
      />
      {error && <p className="auth-error" role="alert">{error}</p>}
      <button type="submit" disabled={enviando}>
        {enviando ? 'Guardando...' : 'Guardar nueva contraseña'}
      </button>
    </form>
  )
}

export default FormularioRestablecer
