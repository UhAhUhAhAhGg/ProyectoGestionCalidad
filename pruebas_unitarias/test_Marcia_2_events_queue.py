# base64 permite inspeccionar los bytes reales del QR y del PDF devueltos por los servicios.
import base64
# date y SimpleNamespace construyen datos de prueba sin crear modelos ni usar la base de datos.
from datetime import date
from types import SimpleNamespace

import pytest

# Servicio bajo prueba: genera códigos de emergencia, QR y entradas digitales.
from events.services import TicketGenerationService, generate_qr_base64
# Módulos bajo prueba: seguimiento de usuarios y validación de configuración de la cola.
from queue_app import active_users
from queue_app.serializers import QueueConfigWriteSerializer


@pytest.fixture(autouse=True)
def aislar_usuarios_activos(monkeypatch):
    # active_users conserva sesiones en un diccionario global; se sustituye por uno vacío
    # para que una prueba no herede usuarios de otra. pytest restaura el original al finalizar.
    monkeypatch.setattr(active_users, "_active_sessions", {})


# PRUEBA UNITARIA 1
# Módulo: service-queue/queue_app/active_users.py
# Función probada: register_user_activity() e is_user_active()
# Objetivo: verificar que registrar actividad marque al usuario como activo.
def cuandoSeRegistraActividad_debeMarcarUsuarioActivo():
    # 1. PREPARACIÓN (Arrange): el fixture autouse deja el registro de sesiones vacío.
    # 2. ACCIÓN (Act): se registra al usuario dentro del evento indicado.
    active_users.register_user_activity("evento-1", "usuario-1")

    # 3. VERIFICACIÓN (Assert): el usuario debe reconocerse como activo en ese evento.
    assert active_users.is_user_active("evento-1", "usuario-1")


# PRUEBA UNITARIA 2
# Módulo: service-queue/queue_app/active_users.py
# Funciones probadas: register_user_activity() y get_active_users_count()
# Objetivo: actualizar la hora de actividad sin duplicar al usuario en el conteo.
def cuandoSeRegistraActividadDosVeces_debeActualizarSinDuplicar(monkeypatch):
    # 1. PREPARACIÓN (Arrange): se reemplaza el reloj real por un reloj controlado.
    reloj = [1000]
    monkeypatch.setattr(active_users.time, "time", lambda: reloj[0])

    # 2. ACCIÓN (Act): se registra a los 1000 segundos y luego a los 1010 segundos.
    active_users.register_user_activity("evento-1", "usuario-1")
    reloj[0] = 1010
    active_users.register_user_activity("evento-1", "usuario-1")

    # 3. VERIFICACIÓN (Assert): solo debe existir una actividad y usar la hora más reciente.
    assert active_users.get_active_users_count("evento-1") == 1
    assert active_users._active_sessions["evento-1"]["usuario-1"] == 1010


# PRUEBA UNITARIA 3
# Módulo: service-queue/queue_app/active_users.py
# Funciones probadas: remove_user_activity() e is_user_active()
# Objetivo: comprobar que retirar al usuario termine su actividad registrada.
def cuandoSeEliminaActividad_debeQuitarAlUsuario():
    # 1. PREPARACIÓN (Arrange): se crea una sesión activa que pueda eliminarse.
    active_users.register_user_activity("evento-1", "usuario-1")

    # 2. ACCIÓN (Act): se simula que el usuario abandona el evento.
    active_users.remove_user_activity("evento-1", "usuario-1")

    # 3. VERIFICACIÓN (Assert): el usuario ya no debe reconocerse como activo.
    assert not active_users.is_user_active("evento-1", "usuario-1")


# PRUEBA UNITARIA 4
# Módulo: service-queue/queue_app/active_users.py
# Funciones probadas: remove_user_activity() y get_active_users_count()
# Objetivo: verificar que eliminar un usuario desconocido no altere la cola.
def cuandoSeEliminaUsuarioInexistente_debeMantenerLaColaSinCambios():
    # 1. PREPARACIÓN (Arrange): se conserva un usuario válido dentro del evento.
    active_users.register_user_activity("evento-1", "usuario-1")

    # 2. ACCIÓN (Act): se intenta retirar a un usuario que no fue registrado.
    active_users.remove_user_activity("evento-1", "usuario-inexistente")

    # 3. VERIFICACIÓN (Assert): el usuario registrado debe seguir contabilizado.
    assert active_users.get_active_users_count("evento-1") == 1


# PRUEBA UNITARIA 5
# Módulo: service-queue/queue_app/active_users.py
# Funciones probadas: clear_event_activity() y get_active_users_count()
# Objetivo: comprobar que limpiar un evento no borre la actividad de otros eventos.
def cuandoSeLimpiaUnEvento_debeConservarActividadDeOtrosEventos():
    # 1. PREPARACIÓN (Arrange): se crean usuarios activos en dos eventos distintos.
    active_users.register_user_activity("evento-1", "usuario-1")
    active_users.register_user_activity("evento-2", "usuario-2")

    # 2. ACCIÓN (Act): se limpia exclusivamente el primer evento.
    active_users.clear_event_activity("evento-1")

    # 3. VERIFICACIÓN (Assert): evento-1 queda vacío y evento-2 conserva su usuario.
    assert active_users.get_active_users_count("evento-1") == 0
    assert active_users.get_active_users_count("evento-2") == 1


# PRUEBA UNITARIA 6
# Módulo: service-queue/queue_app/active_users.py
# Función probada: get_active_users_count()
# Objetivo: excluir del conteo una actividad vencida por el timeout predeterminado.
def cuandoLaActividadSuperaElTiempoPredeterminado_debeExcluirAlUsuario(monkeypatch):
    # 1. PREPARACIÓN (Arrange): el reloj inicia en 1000; el límite predeterminado es 2 minutos.
    reloj = [1000]
    monkeypatch.setattr(active_users.time, "time", lambda: reloj[0])

    # 2. ACCIÓN (Act): se registra actividad y luego pasan 121 segundos.
    active_users.register_user_activity("evento-1", "usuario-1")
    reloj[0] = 1121

    # 3. VERIFICACIÓN (Assert): la sesión vencida debe eliminarse del conteo.
    assert active_users.get_active_users_count("evento-1") == 0


# PRUEBA UNITARIA 7
# Módulo: service-queue/queue_app/active_users.py
# Función probada: is_user_active(timeout_minutes)
# Objetivo: comprobar que un timeout personalizado de un minuto se respete correctamente.
def cuandoSeUsaUnTimeoutPersonalizado_debeRespetarEseLimite(monkeypatch):
    # 1. PREPARACIÓN (Arrange): se usa un reloj controlado y un límite de 60 segundos.
    reloj = [1000]
    monkeypatch.setattr(active_users.time, "time", lambda: reloj[0])

    # 2. ACCIÓN (Act): se verifica la actividad a los 59 segundos y a los 61 segundos.
    active_users.register_user_activity("evento-1", "usuario-1")
    reloj[0] = 1059
    assert active_users.is_user_active("evento-1", "usuario-1", timeout_minutes=1)

    reloj[0] = 1061

    # 3. VERIFICACIÓN (Assert): al superar el límite, la actividad debe considerarse vencida.
    assert not active_users.is_user_active("evento-1", "usuario-1", timeout_minutes=1)


# PRUEBA UNITARIA 8
# Módulo: service-queue/queue_app/serializers.py
# Función probada: QueueConfigWriteSerializer.is_valid()
# Objetivo: aceptar valores positivos y conservarlos en los datos validados.
def cuandoLaConfiguracionDeColaEsValida_debeAceptarAmbosValores():
    # 1. PREPARACIÓN (Arrange): se crean datos válidos como los recibidos por una API.
    serializer = QueueConfigWriteSerializer(
        data={"max_concurrent_users": 25, "payment_timeout_minutes": 10}
    )

    # 2. ACCIÓN (Act): se ejecuta is_valid(); no se guarda información en la base de datos.
    assert serializer.is_valid()

    # 3. VERIFICACIÓN (Assert): los valores validados deben coincidir con los enviados.
    assert serializer.validated_data == {
        "max_concurrent_users": 25,
        "payment_timeout_minutes": 10,
    }


# PRUEBA UNITARIA 9
# Módulo: service-queue/queue_app/serializers.py
# Función probada: QueueConfigWriteSerializer.is_valid()
# Objetivo: rechazar un límite de usuarios concurrentes igual a cero.
def cuandoElUmbralDeColaEsCero_debeRechazarLaConfiguracion():
    # 1. PREPARACIÓN (Arrange): el campo del límite recibe el valor inválido cero.
    serializer = QueueConfigWriteSerializer(
        data={"max_concurrent_users": 0, "payment_timeout_minutes": 10}
    )

    # 2. ACCIÓN (Act): se ejecuta la validación de configuración.
    assert not serializer.is_valid()

    # 3. VERIFICACIÓN (Assert): el error debe pertenecer al campo del límite.
    assert "max_concurrent_users" in serializer.errors


# PRUEBA UNITARIA 10
# Módulo: service-queue/queue_app/serializers.py
# Función probada: QueueConfigWriteSerializer.is_valid()
# Objetivo: rechazar un límite negativo de usuarios concurrentes.
def cuandoElUmbralDeColaEsNegativo_debeRechazarLaConfiguracion():
    # 1. PREPARACIÓN (Arrange): se proporciona un límite menor que cero.
    serializer = QueueConfigWriteSerializer(
        data={"max_concurrent_users": -1, "payment_timeout_minutes": 10}
    )

    # 2. ACCIÓN (Act): se ejecuta la validación de configuración.
    assert not serializer.is_valid()

    # 3. VERIFICACIÓN (Assert): el campo negativo debe producir su error de validación.
    assert "max_concurrent_users" in serializer.errors


# PRUEBA UNITARIA 11
# Módulo: service-queue/queue_app/serializers.py
# Función probada: QueueConfigWriteSerializer.is_valid()
# Objetivo: rechazar un timeout de pago igual a cero minutos.
def cuandoElTimeoutDePagoEsCero_debeRechazarLaConfiguracion():
    # 1. PREPARACIÓN (Arrange): payment_timeout_minutes recibe el valor cero.
    serializer = QueueConfigWriteSerializer(
        data={"max_concurrent_users": 25, "payment_timeout_minutes": 0}
    )

    # 2. ACCIÓN (Act): se ejecuta la validación de ambos parámetros.
    assert not serializer.is_valid()

    # 3. VERIFICACIÓN (Assert): el error debe indicar payment_timeout_minutes.
    assert "payment_timeout_minutes" in serializer.errors


# PRUEBA UNITARIA 12
# Módulo: service-events/events/services.py
# Función probada: TicketGenerationService.generate_alphanumeric_code()
# Objetivo: verificar el formato predeterminado de ocho caracteres alfanuméricos.
def cuandoSeGeneraCodigoDeEmergencia_debeTenerOchoCaracteresAlfanumericos():
    # 1. PREPARACIÓN (Arrange): no se proporciona una longitud personalizada.
    # 2. ACCIÓN (Act): se genera el código con la longitud predeterminada.
    codigo = TicketGenerationService.generate_alphanumeric_code()

    # 3. VERIFICACIÓN (Assert): deben existir ocho caracteres pertenecientes a A-Z o 0-9.
    assert len(codigo) == 8
    assert all(caracter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" for caracter in codigo)


# PRUEBA UNITARIA 13
# Módulo: service-events/events/services.py
# Función probada: TicketGenerationService.generate_alphanumeric_code(length)
# Objetivo: comprobar que el servicio respete una longitud personalizada.
def cuandoSeSolicitaLongitudPersonalizada_debeGenerarCodigoConEsaLongitud():
    # 1. PREPARACIÓN (Arrange): se solicita expresamente una longitud de 14 caracteres.
    # 2. ACCIÓN (Act): se genera el código con el parámetro personalizado.
    codigo = TicketGenerationService.generate_alphanumeric_code(length=14)

    # 3. VERIFICACIÓN (Assert): el código debe medir 14 y usar solo A-Z o 0-9.
    assert len(codigo) == 14
    assert all(caracter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" for caracter in codigo)


# PRUEBA UNITARIA 14
# Módulo: service-events/events/services.py
# Función probada: generate_qr_base64()
# Objetivo: comprobar que el contenido generado sea una imagen PNG válida.
def cuandoSeGeneraUnQrBase64_debeDecodificarComoImagenPng():
    # 1. PREPARACIÓN (Arrange): se utiliza un identificador simple para el contenido del QR.
    # 2. ACCIÓN (Act): se genera el texto Base64 y se decodifica en bytes reales.
    imagen = base64.b64decode(generate_qr_base64("ticket-de-prueba"))

    # 3. VERIFICACIÓN (Assert): los primeros bytes deben coincidir con la firma PNG.
    assert imagen.startswith(b"\x89PNG\r\n\x1a\n")


# PRUEBA UNITARIA 15
# Módulo: service-events/events/services.py
# Función probada: TicketGenerationService.generate_digital_ticket()
# Objetivo: verificar el código, el QR y el PDF incluidos en una entrada digital.
def cuandoSeGeneraUnaEntradaDigital_debeIncluirQrCodigoYDocumentoPdf():
    # 1. PREPARACIÓN (Arrange): se crean objetos simples sin guardar datos en la base.
    evento = SimpleNamespace(
        name="Concierto de prueba",
        event_date=date(2026, 12, 1),
        location="La Paz",
    )
    tipo_entrada = SimpleNamespace(name="General", price="50.00")

    # 2. ACCIÓN (Act): se genera la entrada con compra, evento, tipo de entrada y comprador.
    resultado = TicketGenerationService.generate_digital_ticket(
        purchase_id="compra-123",
        event=evento,
        ticket_type=tipo_entrada,
        buyer_id="usuario-456",
    )

    # 3. VERIFICACIÓN (Assert): deben entregarse exactamente los tres componentes esperados.
    assert set(resultado) == {
        "emergency_code",
        "qr_image_base64",
        "pdf_document_base64",
    }
    assert len(resultado["emergency_code"]) == 8
    # El QR se entrega como URI de datos para poder incrustarlo directamente como imagen.
    assert resultado["qr_image_base64"].startswith("data:image/png;base64,")
    # Se decodifica el documento Base64 y se valida su firma binaria (%PDF-).
    pdf = base64.b64decode(resultado["pdf_document_base64"])
    assert pdf.startswith(b"%PDF-")
