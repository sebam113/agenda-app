import { useEffect, useRef, useState } from 'react'
import {
  iniciarSesion,
  iniciarSesionGoogle,
  recuperarPassword,
  registrarse,
  leerAvisoSesion,
  limpiarAvisoSesion,
} from './authApi'
import './FormularioAuth.css'

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID

function FormularioAuth({ alEntrar, aviso = '' }) {
  const [modo, setModo] = useState('login')
  const [nombre, setNombre] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(leerAvisoSesion)
  const [mensaje, setMensaje] = useState(aviso)
  const [enviando, setEnviando] = useState(false)
  const [errorGoogle, setErrorGoogle] = useState('')
  const botonGoogle = useRef(null)
  const alEntrarRef = useRef(alEntrar)
  const esRegistro = modo === 'registro'
  const esRecuperar = modo === 'recuperar'

  useEffect(() => {
    alEntrarRef.current = alEntrar
  })

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return
    let cancelado = false
    const script = document.getElementById('google-gsi')

    const montarBoton = () => {
      if (cancelado || !botonGoogle.current || !window.google?.accounts?.id) return
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: async (respuesta) => {
          setError('')
          setMensaje('')
          setErrorGoogle('')
          setEnviando(true)
          try {
            await iniciarSesionGoogle(respuesta.credential)
            alEntrarRef.current()
          } catch (err) {
            setErrorGoogle(err.message)
            setEnviando(false)
          }
        },
      })
      window.google.accounts.id.renderButton(botonGoogle.current, {
        theme: 'outline',
        size: 'large',
        text: 'continue_with',
      })
    }

    if (window.google?.accounts?.id) {
      montarBoton()
    } else if (script) {
      script.addEventListener('load', montarBoton)
      if (script.dataset.loaded === 'true') montarBoton()
    }

    return () => {
      cancelado = true
      script?.removeEventListener('load', montarBoton)
    }
  }, [])

  useEffect(() => {
    limpiarAvisoSesion()
  }, [])

  const manejarEnvio = async (e) => {
    e.preventDefault()
    setError('')
    setErrorGoogle('')
    setMensaje('')
    setEnviando(true)
    try {
      if (esRecuperar) {
        const respuesta = await recuperarPassword(email)
        setMensaje(respuesta.detail)
        setEnviando(false)
        return
      }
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

  const cambiarModo = (nuevoModo) => {
    setModo(nuevoModo)
    setError('')
    setErrorGoogle('')
    setMensaje('')
  }

  return (
    <form className="auth-form" onSubmit={manejarEnvio}>
      <h2>
        {esRecuperar ? 'Recuperar contraseña' : esRegistro ? 'Crear cuenta' : 'Iniciar sesión'}
      </h2>

      {esRecuperar && (
        <p>
          Ingresá tu email y te enviamos un enlace para elegir una nueva contraseña.
        </p>
      )}

      <p className="aviso-demora">
        ⚠️ El servidor gratuito se duerme si no se usa. El primer ingreso puede tardar alrededor de un minuto.
      </p>

      {esRegistro && (
        <input placeholder="Nombre" value={nombre} onChange={(e) => setNombre(e.target.value)} required />
      )}
      <input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
      {!esRecuperar && (
        <input
          type="password"
          placeholder="Contraseña"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          minLength={esRegistro ? 8 : undefined}
          required
        />
      )}

      {mensaje && <p className="auth-aviso" role="status">{mensaje}</p>}
      {error && <p className="auth-error" role="alert">{error}</p>}

      <button type="submit" disabled={enviando}>
        {enviando
          ? 'Enviando...'
          : esRecuperar
            ? 'Enviar enlace'
            : esRegistro
              ? 'Registrarme'
              : 'Entrar'}
      </button>

      {!esRecuperar && (
        <button type="button" className="boton-secundario" onClick={() => cambiarModo('recuperar')}>
          ¿Olvidaste tu contraseña?
        </button>
      )}

      {esRecuperar ? (
        <button type="button" className="boton-secundario" onClick={() => cambiarModo('login')}>
          Volver a iniciar sesión
        </button>
      ) : (
        <button
          type="button"
          className="boton-secundario"
          onClick={() => cambiarModo(esRegistro ? 'login' : 'registro')}
        >
          {esRegistro ? 'Ya tengo cuenta' : 'Quiero registrarme'}
        </button>
      )}

      {GOOGLE_CLIENT_ID && (
        <div className="google-login" hidden={esRecuperar}>
          <div ref={botonGoogle} />
          {errorGoogle && (
            <p className="auth-error" role="alert">
              {errorGoogle}
            </p>
          )}
        </div>
      )}
    </form>
  )
}

export default FormularioAuth
