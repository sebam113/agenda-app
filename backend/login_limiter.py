"""Limitador de intentos de login en memoria, por email normalizado.

La clave es el email tal como lo normaliza el login (strip + lower), así que
variantes de mayúsculas/espacios comparten contador y un email inexistente se
comporta igual que uno existente.
"""
import math
import threading
import time

MAX_INTENTOS = 5
VENTANA_SEGUNDOS = 15 * 60
MAX_CLAVES = 10_000


class LimitadorLogin:
    def __init__(
        self,
        max_intentos: int = MAX_INTENTOS,
        ventana_segundos: float = VENTANA_SEGUNDOS,
        max_claves: int = MAX_CLAVES,
        reloj=time.monotonic,
    ):
        self.max_intentos = max_intentos
        self.ventana_segundos = ventana_segundos
        self.max_claves = max_claves
        self._reloj = reloj
        self._fallos: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _vigentes(self, clave: str, ahora: float) -> list[float]:
        limite = ahora - self.ventana_segundos
        fallos = [t for t in self._fallos.get(clave, []) if t > limite]
        if fallos:
            self._fallos[clave] = fallos
        else:
            self._fallos.pop(clave, None)
        return fallos

    def segundos_de_bloqueo(self, clave: str) -> int | None:
        """Segundos que falta esperar para reintentar, o None si no está bloqueado."""
        with self._lock:
            ahora = self._reloj()
            fallos = self._vigentes(clave, ahora)
            if len(fallos) < self.max_intentos:
                return None
            vence = fallos[0] + self.ventana_segundos
            return max(1, math.ceil(vence - ahora))

    def registrar_fallo(self, clave: str) -> None:
        with self._lock:
            ahora = self._reloj()
            fallos = self._vigentes(clave, ahora)
            fallos.append(ahora)
            self._fallos[clave] = fallos[-self.max_intentos:]
            if len(self._fallos) > self.max_claves:
                self._podar(ahora)

    def limpiar(self, clave: str) -> None:
        with self._lock:
            self._fallos.pop(clave, None)

    def reiniciar(self) -> None:
        with self._lock:
            self._fallos.clear()

    @property
    def claves_activas(self) -> int:
        with self._lock:
            return len(self._fallos)

    def _podar(self, ahora: float) -> None:
        """Descarta claves vencidas; si sigue sobrando, las menos activas."""
        limite = ahora - self.ventana_segundos
        vencidas = [
            clave
            for clave, fallos in self._fallos.items()
            if not any(t > limite for t in fallos)
        ]
        for clave in vencidas:
            del self._fallos[clave]
        if len(self._fallos) <= self.max_claves:
            return
        por_actividad = sorted(self._fallos, key=lambda c: self._fallos[c][-1])
        for clave in por_actividad[: len(self._fallos) - self.max_claves]:
            del self._fallos[clave]
