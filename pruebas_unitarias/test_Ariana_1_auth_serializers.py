"""
INTEGRANTE 1 — service-auth: validaciones de datos de usuario (15 pruebas unitarias)

Código bajo prueba (service-auth/users/):
  - serializers.py -> UserProfileSerializer.validate_phone()
  - serializers.py -> AdminCreateUserSerializer.validate()
  - models.py      -> UserProfile.full_name  y  UserManager.create_user()

Todas las pruebas siguen el patrón AAA:
  1) PREPARACIÓN (Arrange)  2) LÓGICA (Act)  3) VERIFICACIÓN (Assert)
"""
import pytest
from rest_framework import serializers

from users.models import User, UserProfile
from users.serializers import AdminCreateUserSerializer, UserProfileSerializer


# ──────────────────────────────────────────────────────────────────────────────
# Datos base reutilizables
# ──────────────────────────────────────────────────────────────────────────────
def _datos_comprador_validos():
    return {
        "email": "comprador@ticketgo.com",
        "password": "Segura123",
        "role_name": "Comprador",
        "first_name": "Ana",
    }


def _datos_promotor_validos():
    datos = _datos_comprador_validos()
    datos.update(
        {
            "email": "promotor@ticketgo.com",
            "role_name": "Promotor",
            "company_name": "Eventos Andinos SRL",
            "comercial_nit": "1023456022",
            "bank_account": "10000123456",
        }
    )
    return datos


# ══════════════════════════════════════════════════════════════════════════════
# UserProfileSerializer.validate_phone  (pruebas 1 a 5)
# ══════════════════════════════════════════════════════════════════════════════
# 1) Prueba que al ingresar un teléfono compuesto solo por dígitos, el serializador valida los datos y devuelve el mismo número.
def cuandoTelefonoSoloTieneDigitos_debeRetornarElMismoNumero():
    # Esta prueba verifica que el serializador conserve un teléfono compuesto solo por dígitos.
    # 1) PREPARACIÓN
    serializador = UserProfileSerializer()
    telefono = "71234567"

    # 2) LÓGICA
    resultado = serializador.validate_phone(telefono)

    # 3) VERIFICACIÓN
    assert resultado == "71234567"


# 2) Prueba que al ingresar un teléfono con espacios, el serializador los elimina y devuelve el número limpio.
def cuandoTelefonoTieneEspacios_debeQuitarlosYRetornarNumeroLimpio():
    # Esta prueba verifica que los espacios dentro del teléfono se eliminen antes de devolverlo.
    # 1) PREPARACIÓN
    serializador = UserProfileSerializer()
    telefono = "712 345 67"

    # 2) LÓGICA
    resultado = serializador.validate_phone(telefono)

    # 3) VERIFICACIÓN
    assert resultado == "71234567"


# 3) Prueba que al validar un teléfono que empieza con "+" y continúa con dígitos, sea aceptado como válido.
def cuandoTelefonoEmpiezaConMasYLuegoDigitos_debeAceptarloComoValido():
    # Esta prueba verifica que se acepte el prefijo internacional + cuando le siguen dígitos.
    # 1) PREPARACIÓN
    serializador = UserProfileSerializer()
    telefono = "+59171234567"

    # 2) LÓGICA
    resultado = serializador.validate_phone(telefono)

    # 3) VERIFICACIÓN
    assert resultado == "+59171234567"


# 4) Prueba que al validar un teléfono que contiene letras, el serializador lance ValidationError.
def cuandoTelefonoContieneLetras_debeLanzarValidationError():
    # Esta prueba verifica que un teléfono con caracteres no numéricos sea rechazado.
    # 1) PREPARACIÓN
    serializador = UserProfileSerializer()
    telefono = "7123abcd"

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate_phone(telefono)

    # 3) VERIFICACIÓN
    assert "solo debe contener números" in str(error.value.detail[0])


# 5) Prueba que al validar un teléfono con menos de ocho dígitos, el serializador rechace el número por ser muy corto.
def cuandoTelefonoTieneMenosDeOchoDigitos_debeLanzarValidationErrorPorMuyCorto():
    # Esta prueba verifica que la validación rechace teléfonos con menos de ocho dígitos.
    # 1) PREPARACIÓN
    serializador = UserProfileSerializer()
    telefono = "1234567"  # 7 dígitos

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate_phone(telefono)

    # 3) VERIFICACIÓN
    assert "muy corto" in str(error.value.detail[0])


# ══════════════════════════════════════════════════════════════════════════════
# AdminCreateUserSerializer.validate  (pruebas 6 a 13)
# ══════════════════════════════════════════════════════════════════════════════
# 6) Prueba que una contraseña con menos de ocho caracteres genere un error específico en el campo password.
def cuandoPasswordTieneMenosDeOchoCaracteres_debeLanzarErrorEnCampoPassword():
    # Esta prueba verifica que una contraseña demasiado corta genere un error en password.
    # 1) PREPARACIÓN
    serializador = AdminCreateUserSerializer()
    datos = _datos_comprador_validos()
    datos["password"] = "Ab1"

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate(datos)

    # 3) VERIFICACIÓN
    assert "al menos 8 caracteres" in str(error.value.detail["password"])


# 7) Prueba que una contraseña sin mayúscula genere un error específico en el campo password.
def cuandoPasswordNoTieneMayuscula_debeLanzarErrorEnCampoPassword():
    # Esta prueba verifica que una contraseña sin mayúscula genere un error en password.
    # 1) PREPARACIÓN
    serializador = AdminCreateUserSerializer()
    datos = _datos_comprador_validos()
    datos["password"] = "segura1234"

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate(datos)

    # 3) VERIFICACIÓN
    assert "mayúscula" in str(error.value.detail["password"])


# 8) Prueba que una contraseña sin número genere un error específico en el campo password.
def cuandoPasswordNoTieneNumero_debeLanzarErrorEnCampoPassword():
    # Esta prueba verifica que una contraseña sin número genere un error en password.
    # 1) PREPARACIÓN
    serializador = AdminCreateUserSerializer()
    datos = _datos_comprador_validos()
    datos["password"] = "SoloLetras"

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate(datos)

    # 3) VERIFICACIÓN
    assert "número" in str(error.value.detail["password"])


# 9) Prueba que los datos válidos de un comprador sean retornados por el serializador sin errores.
def cuandoDatosDeCompradorSonValidos_debeRetornarLosDatosSinErrores():
    # Esta prueba verifica que los datos válidos de un comprador sean devueltos sin errores.
    # 1) PREPARACIÓN
    serializador = AdminCreateUserSerializer()
    datos = _datos_comprador_validos()

    # 2) LÓGICA
    resultado = serializador.validate(datos)

    # 3) VERIFICACIÓN
    assert resultado["email"] == "comprador@ticketgo.com"
    assert resultado["role_name"] == "Comprador"


# 10) Prueba que un promotor sin nombre de empresa genere un error en el campo company_name.
def cuandoPromotorNoTieneNombreDeEmpresa_debeLanzarErrorEnCompanyName():
    # Esta prueba verifica que un promotor sin nombre de empresa sea rechazado en company_name.
    # 1) PREPARACIÓN
    serializador = AdminCreateUserSerializer()
    datos = _datos_promotor_validos()
    datos["company_name"] = ""

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate(datos)

    # 3) VERIFICACIÓN
    assert "company_name" in error.value.detail


# 11) Prueba que un promotor sin NIT comercial genere un error en el campo comercial_nit.
def cuandoPromotorNoTieneNitComercial_debeLanzarErrorEnComercialNit():
    # Esta prueba verifica que un promotor sin NIT comercial sea rechazado en comercial_nit.
    # 1) PREPARACIÓN
    serializador = AdminCreateUserSerializer()
    datos = _datos_promotor_validos()
    datos["comercial_nit"] = ""

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate(datos)

    # 3) VERIFICACIÓN
    assert "comercial_nit" in error.value.detail


# 12) Prueba que un promotor sin cuenta bancaria genere un error en el campo bank_account.
def cuandoPromotorNoTieneCuentaBancaria_debeLanzarErrorEnBankAccount():
    # Esta prueba verifica que un promotor sin cuenta bancaria sea rechazado en bank_account.
    # 1) PREPARACIÓN
    serializador = AdminCreateUserSerializer()
    datos = _datos_promotor_validos()
    datos.pop("bank_account")

    # 2) LÓGICA
    with pytest.raises(serializers.ValidationError) as error:
        serializador.validate(datos)

    # 3) VERIFICACIÓN
    assert "bank_account" in error.value.detail


# 13) Prueba que los datos completos de un promotor sean retornados por el serializador sin errores.
def cuandoDatosDePromotorEstanCompletos_debeRetornarLosDatosSinErrores():
    # Esta prueba verifica que los datos completos de un promotor sean devueltos sin errores.
    # 1) PREPARACIÓN
    serializador = AdminCreateUserSerializer()
    datos = _datos_promotor_validos()

    # 2) LÓGICA
    resultado = serializador.validate(datos)

    # 3) VERIFICACIÓN
    assert resultado["company_name"] == "Eventos Andinos SRL"
    assert resultado["comercial_nit"] == "1023456022"


# ══════════════════════════════════════════════════════════════════════════════
# Modelos de usuario  (pruebas 14 y 15)
# ══════════════════════════════════════════════════════════════════════════════
# 14) Prueba que full_name concatene el nombre y el apellido de un perfil separados por un espacio.
def cuandoPerfilTieneNombreYApellido_fullNameDebeConcatenarlosConUnEspacio():
    # Esta prueba verifica que full_name combine nombre y apellido separados por un espacio.
    # 1) PREPARACIÓN
    perfil = UserProfile(first_name="Ana", last_name="Pérez")

    # 2) LÓGICA
    nombre_completo = perfil.full_name

    # 3) VERIFICACIÓN
    assert nombre_completo == "Ana Pérez"


# 15) Prueba que al intentar crear un usuario con el email vacío, UserManager lance ValueError.
def cuandoEmailEstaVacio_createUserDebeLanzarValueError():
    # Esta prueba verifica que create_user rechace una creación de usuario cuyo email esté vacío.
    # 1) PREPARACIÓN
    email_vacio = ""

    # 2) LÓGICA
    with pytest.raises(ValueError) as error:
        User.objects.create_user(email=email_vacio, password="Segura123")

    # 3) VERIFICACIÓN
    assert "email es requerido" in str(error.value)
