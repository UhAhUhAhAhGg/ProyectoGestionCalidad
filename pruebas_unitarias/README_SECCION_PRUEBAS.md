
---

# 🧪 Entregable: Pruebas Unitarias con TDD

Pruebas unitarias del backend de **TicketGo** (microservicios Django) escritas con el patrón **AAA**
(Arrange – Act – Assert). Viven en la carpeta [`pruebas_unitarias/`](pruebas_unitarias/).

## 1. Lenguaje(s) de programación del software

| Capa | Lenguaje / tecnología | Dónde |
|---|---|---|
| **Backend (capa que se prueba)** | **Python 3** (≥ 3.10) con **Django 4.2** y **Django REST Framework** | `service-auth/`, `service-events/`, `service-queue/`, `service-profiles/` |
| Frontend (no se prueba en este entregable) | JavaScript / React (Next.js 16) | `frontend/` |

Las pruebas unitarias se implementan sobre la **capa de backend en Python**, donde se concentra la lógica
de negocio (validaciones, permisos, reglas de expiración, control de la cola virtual).

## 2 y 3. Clases/archivos y métodos/funciones con pruebas unitarias, y su objetivo

### Integrante 1 — `service-auth`: validaciones de datos de usuario
| Archivo | Clase / método | Objetivo |
|---|---|---|
| `service-auth/users/serializers.py` | `UserProfileSerializer.validate_phone()` | Valida el teléfono: quita espacios, acepta solo dígitos o `+` inicial y exige mínimo 8 dígitos. |
| `service-auth/users/serializers.py` | `AdminCreateUserSerializer.validate()` | Valida la contraseña (≥ 8 caracteres, 1 mayúscula, 1 número) y exige empresa, NIT y cuenta bancaria si el rol es Promotor. |
| `service-auth/users/models.py` | `UserProfile.full_name` | Devuelve el nombre completo concatenando nombre y apellido. |
| `service-auth/users/models.py` | `UserManager.create_user()` | Crea usuarios y rechaza emails vacíos. |

### Integrante 2 — `service-queue` y `service-events`: cola virtual y generación de entradas
| Archivo | Clase / método | Objetivo |
|---|---|---|
| `service-queue/queue_app/active_users.py` | `register_user_activity()`, `remove_user_activity()`, `clear_event_activity()`, `get_active_users_count()`, `is_user_active()` | Registra, elimina y limpia la actividad de los usuarios en la cola de un evento, y excluye a los que superan el tiempo de inactividad (predeterminado o personalizado). |
| `service-queue/queue_app/serializers.py` | `QueueConfigWriteSerializer` | Valida la configuración de la cola: acepta valores positivos y rechaza un umbral de cola cero o negativo y un timeout de pago cero. |
| `service-events/events/services.py` | `TicketGenerationService.generate_alphanumeric_code()` | Genera el código de emergencia alfanumérico (8 caracteres por defecto o la longitud solicitada). |
| `service-events/events/services.py` | `generate_qr_base64()` | Genera el código QR de la entrada como imagen PNG en Base64. |
| `service-events/events/services.py` | `TicketGenerationService.generate_digital_ticket()` | Genera la entrada digital con código, QR y documento PDF válido. |

### Integrante 3 — `service-queue`: control de usuarios activos de la cola virtual
| Archivo | Clase / método | Objetivo |
|---|---|---|
| `service-queue/queue_app/active_users.py` | `register_user_activity()` | Registra o actualiza la actividad de un usuario en la cola de un evento (sin duplicarlo y sin mezclar eventos). |
| `service-queue/queue_app/active_users.py` | `remove_user_activity()` | Quita a un usuario de la cola (p. ej. al completar la compra); no falla si el usuario no existe. |
| `service-queue/queue_app/active_users.py` | `get_active_users_count()` | Devuelve la cantidad de usuarios activos de un evento, descartando antes a los inactivos por más de 2 minutos. |
| `service-queue/queue_app/active_users.py` | `is_user_active()` | Indica si un usuario está activo en un evento; retorna `False` si el evento no existe o si el usuario expiró. |
| `service-queue/queue_app/active_users.py` | `clear_event_activity()` | Vacía la cola de un evento (p. ej. cuando el promotor lo reconfigura) sin afectar a otros eventos. |
| `service-queue/queue_app/models.py` | `SeatReservation.is_expired` | Indica si una reserva temporal de asiento expiró: solo si sigue `active` y ya pasó su `expires_at`. |

### Integrante 4 — `service-events`: gestión de eventos, zonas y tipos de entrada
| Archivo | Clase / método | Objetivo |
|---|---|---|
| `service-events/events/models.py` | `Event.is_upcoming` | Indica si el evento es próximo: verdadero si su fecha es hoy o futura, falso si ya pasó. |
| `service-events/events/models.py` | `Event.is_full` | Indica si el evento está lleno: verdadero cuando las ventas igualan la capacidad. |
| `service-events/events/models.py` | `TicketType.configured_seats` | Calcula los asientos de una zona (filas × asientos por fila); retorna `None` si la distribución está incompleta. |
| `service-events/events/models.py` | `TicketType.available_capacity` | Calcula los cupos libres de una zona descontando las compras activas y pendientes. |
| `service-events/events/models.py` | `TicketType.is_available` | Indica si una zona puede venderse: debe estar activa y tener cupo. |
| `service-events/events/serializers.py` | `EventSerializer.get_disponibilidad` | Informa la disponibilidad de un evento respetando su estado y su capacidad. |
| `service-events/events/serializers.py` | `TicketTypeCreateSerializer.validate()` y validadores de campos | Valida la zona: filas × asientos debe coincidir con la capacidad, exige filas y asientos juntos, no permite bajar la capacidad por debajo de lo vendido y rechaza precio 0. |

### Integrante 5 — `service-queue`: cola virtual y concurrencia
| Archivo | Clase / método | Objetivo |
|---|---|---|
| `service-queue/queue_app/active_users.py` | `register_user_activity()`, `remove_user_activity()` | Registra o renueva la actividad de un usuario en la cola de un evento y lo quita cuando sale. |
| `service-queue/queue_app/active_users.py` | `get_active_users_count()`, `is_user_active()` | Cuentan los usuarios activos de cada evento por separado e indican si un usuario sigue activo, descartando a los que superaron el tiempo de inactividad (2 minutos). |
| `service-queue/queue_app/active_users.py` | `clear_event_activity()`, `_cleanup_expired()` | Vacían la cola de un evento sin afectar a otros y eliminan solo a los usuarios vencidos. |
| `service-queue/queue_app/serializers.py` | `QueueConfigWriteSerializer.validate_max_concurrent_users()` | Acepta un umbral de usuarios concurrentes mayor a 0 y rechaza el valor 0. |
| `service-queue/queue_app/serializers.py` | `QueueConfigWriteSerializer.validate_payment_timeout_minutes()` | Acepta un tiempo de pago mayor a 0 minutos y rechaza el valor 0. |
| `service-queue/queue_app/models.py` | `SeatReservation.is_expired` | Indica si una reserva activa ya pasó su fecha de expiración. |


> *(Si el equipo es de 5 integrantes, agregar la tabla del Integrante 6: `service-events/events/services.py` y
> `models.py` — generación de códigos/QR, `Event.is_upcoming`, `TicketType.configured_seats`,
> `Purchase.check_expiration()` y `Purchase.get_user_email()`.)*

## 4. Framework de pruebas unitarias

**[pytest](https://docs.pytest.org/)** (familia *xUnit*) junto con **pytest-django**.

| Herramienta | Para qué se usa |
|---|---|
| `pytest` | Descubre y ejecuta las pruebas; reporta resultados y fallos con detalle. Usa `assert` simple y `pytest.raises` para verificar excepciones. |
| `pytest-django` | Integra pytest con Django (carga los settings y los modelos de cada microservicio). |
| `unittest.mock` (`Mock`, `patch`) y `monkeypatch` | Reemplazan dependencias externas (HTTP a otros servicios, guardado en BD, correo, reloj) para que cada prueba sea **aislada, rápida y determinista**. |
| `pytest.ini` + `pruebas_unitarias/settings_pruebas.py` | Configuración exclusiva de pruebas: SQLite en memoria, **sin Docker ni PostgreSQL**. |

Dependencias: [`pruebas_unitarias/requirements-test.txt`](pruebas_unitarias/requirements-test.txt).

### Estructura de cada prueba (patrón AAA) y nombres
Cada prueba tiene las 3 partes exigidas y su verificación explícita:

```python
def cuandoTelefonoTieneEspacios_debeQuitarlosYRetornarNumeroLimpio():
    # 1) PREPARACIÓN (Arrange): objetos y datos de entrada
    serializador = UserProfileSerializer()
    telefono = "712 345 67"

    # 2) LÓGICA (Act): se ejecuta el método bajo prueba
    resultado = serializador.validate_phone(telefono)

    # 3) VERIFICACIÓN (Assert): resultado esperado
    assert resultado == "71234567"
```

Convención de nombres: `cuando<Condición>_<método>Debe<ResultadoEsperado>` (nunca `test1`, `prueba`, etc.).

### TDD (Test-Driven Development)
Ciclo **Red → Green → Refactor**: 1) escribir una prueba que falle (*Red*), 2) escribir el mínimo código para que
pase (*Green*), 3) mejorar el código manteniendo las pruebas en verde (*Refactor*). Las pruebas de este
repositorio fijan las reglas de negocio ya implementadas y protegen cada regla frente a cambios futuros.

## ▶️ Cómo ejecutar las pruebas unitarias

```bash
# Desde la raíz del repositorio
python -m venv venv

# Activar el entorno:
#   Windows (PowerShell):  venv\Scripts\Activate.ps1
#   Windows (CMD):         venv\Scripts\activate.bat
#   Linux / macOS:         source venv/bin/activate

pip install -r pruebas_unitarias/requirements-test.txt
pytest
```

Resultado esperado: **`75 passed`** (todas en verde en teoría 75). No requiere Docker, PostgreSQL ni variables de entorno.

Para ejecutar el archivo completo de Ariana con un resumen de cuántas pruebas aprobaron y cuántas fallaron:

```bash
venv\Scripts\python.exe -m pytest -v pruebas_unitarias\test_Ariana_1_auth_serializers.py
```

Cada prueba muestra su resultado individual con `RESULTADO: ... -> APROBADA/FALLIDA`, seguido de un resumen con
`TOTAL EJECUTADAS`, `APROBADAS`, `FALLIDAS` y `OMITIDAS`.

Para ejecutar una sola prueba por su nombre completo:

```bash
venv\Scripts\python.exe -m pytest -v ^
  "pruebas_unitarias\test_Ariana_1_auth_serializers.py::cuandoTelefonoTieneEspacios_debeQuitarlosYRetornarNumeroLimpio"
```

## 5. Distribución 

| Integrante | Archivo | Pruebas |
|---|---|:---:|
| **[Ariana Kremsberger]** | `pruebas_unitarias/test_Ariana_1_auth_serializers.py` | 15 |
| **[Marcia]** | `pruebas_unitarias/test_Marcia_2_events_queue.py` | 15 |
| **[Luciana]** | `pruebas_unitarias/test_Luciana_3_queue_active_users.py` | 15 |
| **[Laura]** | `pruebas_unitarias/test_Laura_4_eventos_zonas.py` | 15 |
| **[Carlos]** | `pruebas_unitarias/test_Carlos_5_queue_concurrencia.py` | 15 |

## 6. Listado de pruebas unitarias por integrante

Cada integrante trabaja en su propia rama; el archivo de pruebas de cada uno está en la rama indicada.

### Integrante 1 — Ariana · `test_Ariana_1_auth_serializers.py` (rama `ariana/pruebas-unitarias`)
1. `cuandoTelefonoSoloTieneDigitos_debeRetornarElMismoNumero`
2. `cuandoTelefonoTieneEspacios_debeQuitarlosYRetornarNumeroLimpio`
3. `cuandoTelefonoEmpiezaConMasYLuegoDigitos_debeAceptarloComoValido`
4. `cuandoTelefonoContieneLetras_debeLanzarValidationError`
5. `cuandoTelefonoTieneMenosDeOchoDigitos_debeLanzarValidationErrorPorMuyCorto`
6. `cuandoPasswordTieneMenosDeOchoCaracteres_debeLanzarErrorEnCampoPassword`
7. `cuandoPasswordNoTieneMayuscula_debeLanzarErrorEnCampoPassword`
8. `cuandoPasswordNoTieneNumero_debeLanzarErrorEnCampoPassword`
9. `cuandoDatosDeCompradorSonValidos_debeRetornarLosDatosSinErrores`
10. `cuandoPromotorNoTieneNombreDeEmpresa_debeLanzarErrorEnCompanyName`
11. `cuandoPromotorNoTieneNitComercial_debeLanzarErrorEnComercialNit`
12. `cuandoPromotorNoTieneCuentaBancaria_debeLanzarErrorEnBankAccount`
13. `cuandoDatosDePromotorEstanCompletos_debeRetornarLosDatosSinErrores`
14. `cuandoPerfilTieneNombreYApellido_fullNameDebeConcatenarlosConUnEspacio`
15. `cuandoEmailEstaVacio_createUserDebeLanzarValueError`

### Integrante 2 — Marcia · `test_Marcia_2_events_queue.py` (rama `Marciapruebas`)
1. `cuandoSeRegistraActividad_debeMarcarUsuarioActivo`
2. `cuandoSeRegistraActividadDosVeces_debeActualizarSinDuplicar`
3. `cuandoSeEliminaActividad_debeQuitarAlUsuario`
4. `cuandoSeEliminaUsuarioInexistente_debeMantenerLaColaSinCambios`
5. `cuandoSeLimpiaUnEvento_debeConservarActividadDeOtrosEventos`
6. `cuandoLaActividadSuperaElTiempoPredeterminado_debeExcluirAlUsuario`
7. `cuandoSeUsaUnTimeoutPersonalizado_debeRespetarEseLimite`
8. `cuandoLaConfiguracionDeColaEsValida_debeAceptarAmbosValores`
9. `cuandoElUmbralDeColaEsCero_debeRechazarLaConfiguracion`
10. `cuandoElUmbralDeColaEsNegativo_debeRechazarLaConfiguracion`
11. `cuandoElTimeoutDePagoEsCero_debeRechazarLaConfiguracion`
12. `cuandoSeGeneraCodigoDeEmergencia_debeTenerOchoCaracteresAlfanumericos`
13. `cuandoSeSolicitaLongitudPersonalizada_debeGenerarCodigoConEsaLongitud`
14. `cuandoSeGeneraUnQrBase64_debeDecodificarComoImagenPng`
15. `cuandoSeGeneraUnaEntradaDigital_debeIncluirQrCodigoYDocumentoPdf`

### Integrante 3 — Luciana · `test_Luciana_3_queue_active_users.py` (rama `feature/luciana-pruebas`)
1. `cuandoSeRegistraUsuarioEnEventoNuevo_debeCrearElEventoConEseUsuario`
2. `cuandoSeRegistraElMismoUsuarioDosVeces_debeContarseUnaSolaVez`
3. `cuandoSeRegistranUsuariosEnEventosDistintos_cadaEventoDebeTenerSoloSusUsuarios`
4. `cuandoSeRemueveUsuarioRegistrado_debeDejarDeEstarActivo`
5. `cuandoSeRemueveUsuarioQueNoExiste_noDebeLanzarError`
6. `cuandoEventoNoTieneUsuarios_getActiveUsersCountDebeRetornarCero`
7. `cuandoHayVariosUsuariosRegistrados_getActiveUsersCountDebeRetornarLaCantidad`
8. `cuandoSeRemueveUnoDeVariosUsuarios_getActiveUsersCountDebeDisminuirEnUno`
9. `cuandoUsuarioEstaRegistrado_isUserActiveDebeRetornarTrue`
10. `cuandoEventoNoExiste_isUserActiveDebeRetornarFalse`
11. `cuandoUsuarioExpiro_isUserActiveDebeRetornarFalse`
12. `cuandoSeLimpiaUnEvento_clearEventActivityDebeDejarloSinUsuarios`
13. `cuandoSeLimpiaUnEvento_clearEventActivityNoDebeAfectarAOtrosEventos`
14. `cuandoReservaActivaPasoSuFechaDeExpiracion_isExpiredDebeRetornarTrue`
15. `cuandoReservaYaFueConfirmada_isExpiredDebeRetornarFalse`

### Integrante 4 — Laura · `test_Laura_4_eventos_zonas.py` (rama `laura/pruebas-unitarias`)
1. `cuandoEventoEsHoy_isUpcomingDebeRetornarVerdadero`
2. `cuandoFechaDelEventoYaPaso_isUpcomingDebeRetornarFalso`
3. `cuandoVentasIgualanLaCapacidad_isFullDebeRetornarVerdadero`
4. `cuandoVentasNoAlcanzanLaCapacidad_isFullDebeRetornarFalso`
5. `cuandoSeConsultaDisponibilidad_eventSerializerDebeRespetarElEstadoYCapacidad`
6. `cuandoZonaTieneFilasYAsientos_configuredSeatsDebeMultiplicarlos`
7. `cuandoZonaNoTieneDistribucionCompleta_configuredSeatsDebeRetornarNinguno`
8. `cuandoHayComprasActivasYPendientes_availableCapacityDebeRestarlas`
9. `cuandoZonaActivaTieneCupo_isAvailableDebeRetornarVerdadero`
10. `cuandoZonaEstaInactivaAunqueTengaCupo_isAvailableDebeRetornarFalso`
11. `cuandoFilasPorAsientosCoincidenConCapacidad_validateDebeAceptarDistribucion`
12. `cuandoDistribucionNoCoincideConCapacidad_validateDebeLanzarError`
13. `cuandoSoloSeEnviaCantidadDeFilas_validateDebeExigirAmbosCampos`
14. `cuandoCapacidadNuevaEsMenorQueVentas_validateDebeProtegerAsientosVendidos`
15. `cuandoPrecioEsCero_validatePriceDebeRechazarlo`

### Integrante 5 — Carlos · `test_Carlos_5_queue_concurrencia.py`
1. `cuandoUsuarioNuevoRegistraActividad_isUserActiveDebeRetornarTrue`
2. `cuandoUsuarioRegistraActividadDeNuevoAntesDelTimeout_debeRenovarSuMarcaDeTiempo`
3. `cuandoUsuarioActivoEsRemovido_removeUserActivityDebeDejarloInactivo`
4. `cuandoEventoNoTieneUsuariosRegistrados_getActiveUsersCountDebeRetornarCero`
5. `cuandoHayUsuariosEnDosEventos_getActiveUsersCountDebeContarSoloLosDelEventoConsultado`
6. `cuandoUsuarioNuncaRegistroActividad_isUserActiveDebeRetornarFalse`
7. `cuandoUsuarioSuperaElTimeout_isUserActiveDebeRetornarFalse`
8. `cuandoSeLimpiaLaActividadDelEvento_clearEventActivityDebeDejarElConteoEnCero`
9. `cuandoHayUsuariosVencidosYRecientes_cleanupExpiredDebeEliminarSoloLosVencidos`
10. `cuandoUmbralEsMayorACero_validateMaxConcurrentUsersDebeRetornarElMismoValor`
11. `cuandoUmbralEsCero_validateMaxConcurrentUsersDebeLanzarValidationError`
12. `cuandoTiempoDePagoEsMayorACero_validatePaymentTimeoutMinutesDebeRetornarElMismoValor`
13. `cuandoTiempoDePagoEsCero_validatePaymentTimeoutMinutesDebeLanzarValidationError`
14. `cuandoReservaActivaYaPasoSuFechaDeExpiracion_isExpiredDebeRetornarTrue`
15. `cuandoReservaActivaAunNoLlegaASuFechaDeExpiracion_isExpiredDebeRetornarFalse`

**Total implementado: 75 de 75 pruebas.**

