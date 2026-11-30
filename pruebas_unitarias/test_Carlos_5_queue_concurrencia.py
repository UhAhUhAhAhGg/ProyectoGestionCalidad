"""
INTEGRANTE 5 (Carlos) — service-queue: cola virtual y concurrencia (15 pruebas unitarias)

Código bajo prueba (service-queue/queue_app/):
  - active_users.py -> register_user_activity(), remove_user_activity(),
                       get_active_users_count(), is_user_active(),
                       clear_event_activity(), _cleanup_expired()
  - serializers.py  -> QueueConfigWriteSerializer.validate_max_concurrent_users()
                       QueueConfigWriteSerializer.validate_payment_timeout_minutes()
  - models.py       -> SeatReservation.is_expired

Todas las pruebas siguen el patrón AAA:
  1) PREPARACIÓN (Arrange)  2) LÓGICA (Act)  3) VERIFICACIÓN (Assert)

Las pruebas NO usan base de datos: los objetos se crean sin guardarse y el reloj se
reemplaza por uno falso para controlar el paso del tiempo de forma determinista.
"""

from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.utils import timezone
from rest_framework import serializers

from queue_app import active_users
from queue_app.models import SeatReservation
from queue_app.serializers import QueueConfigWriteSerializer


# ──────────────────────────────────────────────────────────────────────────────
# Herramientas reutilizables
# ──────────────────────────────────────────────────────────────────────────────
class RelojFalso:
    """Reloj controlable: permite 'avanzar' minutos sin esperar tiempo real."""

    def __init__(self, inicio=1_000_000.0):
        self.ahora = inicio

    def __call__(self):
        return self.ahora

    def avanzar_minutos(self, minutos):
        self.ahora += minutos * 60


@pytest.fixture(autouse=True)
def limpiar_sesiones_activas():
    """Cada prueba empieza y termina con el registro de usuarios activos vacío."""
    active_users._active_sessions.clear()
    yield
    active_users._active_sessions.clear()


@pytest.fixture
def reloj(monkeypatch):
    """Reemplaza el reloj de active_users por uno falso controlable."""
    reloj_falso = RelojFalso()
    monkeypatch.setattr(active_users, "time", SimpleNamespace(time=reloj_falso))
    return reloj_falso


EVENTO = "evento-1"
OTRO_EVENTO = "evento-2"


# ══════════════════════════════════════════════════════════════════════════════
# active_users: register_user_activity / remove_user_activity  (pruebas 1 a 3)
# ══════════════════════════════════════════════════════════════════════════════
def cuandoUsuarioNuevoRegistraActividad_isUserActiveDebeRetornarTrue():
    # 1) PREPARACIÓN
    usuario = "usuario-1"

    # 2) LÓGICA
    active_users.register_user_activity(EVENTO, usuario)
    resultado = active_users.is_user_active(EVENTO, usuario)

    # 3) VERIFICACIÓN
    assert resultado is True


def cuandoUsuarioRegistraActividadDeNuevoAntesDelTimeout_debeRenovarSuMarcaDeTiempo(
    reloj,
):
    # 1) PREPARACIÓN: timeout por defecto = 2 minutos
    usuario = "usuario-1"
    active_users.register_user_activity(EVENTO, usuario)
    reloj.avanzar_minutos(1.5)

    # 2) LÓGICA: renueva a los 1.5 min y espera otros 1.5 min (3 min desde el primer registro)
    active_users.register_user_activity(EVENTO, usuario)
    reloj.avanzar_minutos(1.5)
    resultado = active_users.is_user_active(EVENTO, usuario)

    # 3) VERIFICACIÓN: sigue activo porque solo pasaron 1.5 min desde la última actividad
    assert resultado is True


def cuandoUsuarioActivoEsRemovido_removeUserActivityDebeDejarloInactivo():
    # 1) PREPARACIÓN
    usuario = "usuario-1"
    active_users.register_user_activity(EVENTO, usuario)

    # 2) LÓGICA
    active_users.remove_user_activity(EVENTO, usuario)
    resultado = active_users.is_user_active(EVENTO, usuario)

    # 3) VERIFICACIÓN
    assert resultado is False


# ══════════════════════════════════════════════════════════════════════════════
# active_users: get_active_users_count / is_user_active  (pruebas 4 a 7)
# ══════════════════════════════════════════════════════════════════════════════
def cuandoEventoNoTieneUsuariosRegistrados_getActiveUsersCountDebeRetornarCero():
    # 1) PREPARACIÓN: no se registra ninguna actividad
    evento_sin_actividad = "evento-sin-actividad"

    # 2) LÓGICA
    cantidad = active_users.get_active_users_count(evento_sin_actividad)

    # 3) VERIFICACIÓN
    assert cantidad == 0


def cuandoHayUsuariosEnDosEventos_getActiveUsersCountDebeContarSoloLosDelEventoConsultado():
    # 1) PREPARACIÓN: 2 usuarios en el evento 1 y 1 usuario en el evento 2
    active_users.register_user_activity(EVENTO, "usuario-1")
    active_users.register_user_activity(EVENTO, "usuario-2")
    active_users.register_user_activity(OTRO_EVENTO, "usuario-3")

    # 2) LÓGICA
    cantidad_evento_1 = active_users.get_active_users_count(EVENTO)
    cantidad_evento_2 = active_users.get_active_users_count(OTRO_EVENTO)

    # 3) VERIFICACIÓN
    assert cantidad_evento_1 == 2
    assert cantidad_evento_2 == 1


def cuandoUsuarioNuncaRegistroActividad_isUserActiveDebeRetornarFalse():
    # 1) PREPARACIÓN: el evento existe porque otro usuario sí registró actividad
    active_users.register_user_activity(EVENTO, "usuario-1")

    # 2) LÓGICA
    resultado = active_users.is_user_active(EVENTO, "usuario-desconocido")

    # 3) VERIFICACIÓN
    assert resultado is False


def cuandoUsuarioSuperaElTimeout_isUserActiveDebeRetornarFalse(reloj):
    # 1) PREPARACIÓN: el usuario registra actividad y luego pasan 3 minutos (timeout = 2)
    active_users.register_user_activity(EVENTO, "usuario-1")
    reloj.avanzar_minutos(3)

    # 2) LÓGICA
    resultado = active_users.is_user_active(EVENTO, "usuario-1")

    # 3) VERIFICACIÓN
    assert resultado is False


# ══════════════════════════════════════════════════════════════════════════════
# active_users: clear_event_activity / _cleanup_expired  (pruebas 8 y 9)
# ══════════════════════════════════════════════════════════════════════════════
def cuandoSeLimpiaLaActividadDelEvento_clearEventActivityDebeDejarElConteoEnCero():
    # 1) PREPARACIÓN: 3 usuarios en el evento 1 y 1 usuario en el evento 2
    for numero in range(3):
        active_users.register_user_activity(EVENTO, f"usuario-{numero}")
    active_users.register_user_activity(OTRO_EVENTO, "usuario-externo")

    # 2) LÓGICA
    active_users.clear_event_activity(EVENTO)

    # 3) VERIFICACIÓN: el evento limpiado queda en 0 y el otro evento no se afecta
    assert active_users.get_active_users_count(EVENTO) == 0
    assert active_users.get_active_users_count(OTRO_EVENTO) == 1


def cuandoHayUsuariosVencidosYRecientes_cleanupExpiredDebeEliminarSoloLosVencidos(
    reloj,
):
    # 1) PREPARACIÓN: un usuario antiguo (vencido) y uno reciente
    active_users.register_user_activity(EVENTO, "usuario-viejo")
    reloj.avanzar_minutos(3)
    active_users.register_user_activity(EVENTO, "usuario-reciente")

    # 2) LÓGICA
    active_users._cleanup_expired(EVENTO)

    # 3) VERIFICACIÓN: solo queda el usuario reciente
    assert set(active_users._active_sessions[EVENTO].keys()) == {"usuario-reciente"}


# ══════════════════════════════════════════════════════════════════════════════
# QueueConfigWriteSerializer: validadores de umbral y tiempo de pago  (pruebas 10 a 13)
# ══════════════════════════════════════════════════════════════════════════════
def cuandoUmbralEsMayorACero_validateMaxConcurrentUsersDebeRetornarElMismoValor():
    # 1) PREPARACIÓN
    serializador = QueueConfigWriteSerializer()
    umbral = 50

    # 2) LÓGICA
    resultado = serializador.validate_max_concurrent_users(umbral)

    # 3) VERIFICACIÓN
    assert resultado == 50


def cuandoUmbralEsCero_validateMaxConcurrentUsersDebeLanzarValidationError():
    # 1) PREPARACIÓN
    serializador = QueueConfigWriteSerializer()
    umbral = 0

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate_max_concurrent_users(umbral)

    # 3) VERIFICACIÓN
    assert "El umbral debe ser mayor a 0" in str(error.value.detail[0])


def cuandoTiempoDePagoEsMayorACero_validatePaymentTimeoutMinutesDebeRetornarElMismoValor():
    # 1) PREPARACIÓN
    serializador = QueueConfigWriteSerializer()
    minutos = 15

    # 2) LÓGICA
    resultado = serializador.validate_payment_timeout_minutes(minutos)

    # 3) VERIFICACIÓN
    assert resultado == 15


def cuandoTiempoDePagoEsCero_validatePaymentTimeoutMinutesDebeLanzarValidationError():
    # 1) PREPARACIÓN
    serializador = QueueConfigWriteSerializer()
    minutos = 0

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate_payment_timeout_minutes(minutos)

    # 3) VERIFICACIÓN
    assert "mayor a 0 minutos" in str(error.value.detail[0])


# ══════════════════════════════════════════════════════════════════════════════
# SeatReservation.is_expired  (pruebas 14 y 15)
# ══════════════════════════════════════════════════════════════════════════════
def cuandoReservaActivaYaPasoSuFechaDeExpiracion_isExpiredDebeRetornarTrue():
    # 1) PREPARACIÓN: reserva activa que expiró hace 1 minuto (objeto sin guardar en BD)
    reserva = SeatReservation(
        status="active",
        expires_at=timezone.now() - timedelta(minutes=1),
    )

    # 2) LÓGICA
    resultado = reserva.is_expired

    # 3) VERIFICACIÓN
    assert resultado is True


def cuandoReservaActivaAunNoLlegaASuFechaDeExpiracion_isExpiredDebeRetornarFalse():
    # 1) PREPARACIÓN: reserva activa que expira dentro de 10 minutos
    reserva = SeatReservation(
        status="active",
        expires_at=timezone.now() + timedelta(minutes=10),
    )

    # 2) LÓGICA
    resultado = reserva.is_expired

    # 3) VERIFICACIÓN
    assert resultado is False
