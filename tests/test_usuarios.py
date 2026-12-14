
import hashlib

import pytest

from conexion import mi_cursor, mi_db
from models.usuarios import mis_usuarios


@pytest.fixture
def usuarios_prueba():
    usuario_base = "ptubase"
    usuario_inactivo = "ptuinac"
    usuario_nuevo = "ptunuevo"

    usuarios = [usuario_base, usuario_inactivo, usuario_nuevo]

    # Limpieza preventiva de registros de pruebas anteriores.
    for usuario in usuarios:
        mi_cursor.execute(
            "DELETE FROM usuarios WHERE usuario = %s",
            (usuario,)
        )
    mi_db.commit()

    contrasena = hashlib.sha512(
        "Clave123".encode("UTF-8")
    ).hexdigest()

    # Crear usuario activo para las pruebas.
    mi_cursor.execute(
        """
        INSERT INTO usuarios (usuario, nombre, contrasena, rol, activo)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (usuario_base, "Usuario de prueba", contrasena, "o", 1)
    )

    # Crear usuario inactivo para verificar las consultas.
    mi_cursor.execute(
        """
        INSERT INTO usuarios (usuario, nombre, contrasena, rol, activo)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (usuario_inactivo, "Usuario inactivo", contrasena, "a", 0)
    )

    mi_db.commit()

    yield {
        "usuario": usuario_base,
        "contrasena": "Clave123",
        "usuario_inactivo": usuario_inactivo,
        "usuario_nuevo": usuario_nuevo
    }

    # Limpieza posterior de los registros de prueba.
    mi_db.rollback()

    for usuario in usuarios:
        mi_cursor.execute(
            "DELETE FROM usuarios WHERE usuario = %s",
            (usuario,)
        )

    mi_db.commit()


def test_login_credenciales_correctas(usuarios_prueba):
    resultado = mis_usuarios.login(
        usuarios_prueba["usuario"],
        usuarios_prueba["contrasena"]
    )

    assert resultado == [
        True,
        usuarios_prueba["usuario"],
        "Usuario de prueba",
        "o"
    ]


def test_login_usuario_inexistente(usuarios_prueba):
    resultado = mis_usuarios.login(
        "ptunone",
        "Clave123"
    )

    assert resultado == [False, "Credenciales incorrectas"]


def test_login_contrasena_incorrecta(usuarios_prueba):
    resultado = mis_usuarios.login(
        usuarios_prueba["usuario"],
        "ClaveIncorrecta"
    )

    assert resultado == [False, "Credenciales incorrectas"]


def test_consultar_usuarios_activos(usuarios_prueba):
    resultado = mis_usuarios.consultar()

    usuarios_encontrados = [fila[0] for fila in resultado]

    assert usuarios_prueba["usuario"] in usuarios_encontrados
    assert usuarios_prueba["usuario_inactivo"] not in usuarios_encontrados


def test_consultar_usuario_por_identificacion(usuarios_prueba):
    resultado = mis_usuarios.consultar_id(
        usuarios_prueba["usuario"]
    )

    assert len(resultado) == 1
    assert resultado[0][0] == usuarios_prueba["usuario"]
    assert resultado[0][1] == "Usuario de prueba"


def test_consultar_usuario_inexistente(usuarios_prueba):
    resultado = mis_usuarios.consultar_id("ptunone")

    assert resultado == []


def test_agregar_usuario_y_verificar_contrasena_cifrada(usuarios_prueba):
    usuario = usuarios_prueba["usuario_nuevo"]
    contrasena = "NuevaClave123"

    mis_usuarios.agregar([
        usuario,
        "Usuario nuevo",
        contrasena,
        "o"
    ])

    resultado = mis_usuarios.consultar_id(usuario)

    contrasena_cifrada = hashlib.sha512(
        contrasena.encode("UTF-8")
    ).hexdigest()

    assert len(resultado) == 1
    assert resultado[0][0] == usuario
    assert resultado[0][1] == "Usuario nuevo"
    assert resultado[0][2] == contrasena_cifrada
    assert resultado[0][2] != contrasena
    assert resultado[0][3] == "o"
    assert resultado[0][4] == 1


def test_modificar_usuario_y_verificar_contrasena_cifrada(usuarios_prueba):
    usuario = usuarios_prueba["usuario"]
    nueva_contrasena = "NuevaClave456"

    mis_usuarios.modificar([
        usuario,
        "Nombre actualizado",
        nueva_contrasena,
        "a"
    ])

    resultado = mis_usuarios.consultar_id(usuario)

    contrasena_cifrada = hashlib.sha512(
        nueva_contrasena.encode("UTF-8")
    ).hexdigest()

    assert len(resultado) == 1
    assert resultado[0][1] == "Nombre actualizado"
    assert resultado[0][2] == contrasena_cifrada
    assert resultado[0][2] != nueva_contrasena
    assert resultado[0][3] == "a"


def test_eliminar_usuario_logicamente(usuarios_prueba):
    usuario = usuarios_prueba["usuario"]

    mis_usuarios.eliminar(usuario)

    resultado = mis_usuarios.consultar_id(usuario)
    usuarios_activos = mis_usuarios.consultar()

    usuarios_encontrados = [fila[0] for fila in usuarios_activos]

    assert len(resultado) == 1
    assert resultado[0][0] == usuario
    assert resultado[0][4] == 0
    assert usuario not in usuarios_encontrados
