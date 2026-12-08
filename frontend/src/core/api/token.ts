// Suficiente para una demostración local; en producción convendría una cookie HttpOnly.
const CLAVE = 'opinometro.sesion'

export const leerToken = () => sessionStorage.getItem(CLAVE)
export const guardarToken = (token: string) => sessionStorage.setItem(CLAVE, token)
export const borrarToken = () => sessionStorage.removeItem(CLAVE)
