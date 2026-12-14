
import pytest

from models.clientes import Clientes
from conexion import mi_cursor, mi_db


@pytest.fixture
def modelo_clientes():
    return Clientes()


@pytest.fixture
def cliente_prueba():
    identificacion = "CLI-PYTEST-01"

    # Limpieza preventiva
    mi_cursor.execute(
        "DELETE FROM clientes WHERE id_cliente = %s",
        (identificacion,)
    )
    mi_db.commit()

    # Crear cliente de prueba
    mi_cursor.execute(
        """
        INSERT INTO clientes
        (id_cliente, nombre, cupo_credito, saldo, activo)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (identificacion, "Cliente de prueba", 50000, 5000, 1)
    )
    mi_db.commit()

    yield identificacion

    # Limpieza posterior
    mi_cursor.execute(
        "DELETE FROM clientes WHERE id_cliente = %s",
        (identificacion,)
    )
    mi_db.commit()


def test_registrar_cliente_valido(modelo_clientes):
    identificacion = "CLI-PYTEST-02"

    try:
        modelo_clientes.agregar([
            identificacion,
            "Nuevo cliente",
            60000,
            0
        ])

        resultado = modelo_clientes.consultar_id(identificacion)

        assert len(resultado) == 1
        assert resultado[0][1] == "Nuevo cliente"
        assert int(resultado[0][2]) == 60000
        assert int(resultado[0][3]) == 0
        assert int(resultado[0][4]) == 1

    finally:
        mi_cursor.execute(
            "DELETE FROM clientes WHERE id_cliente = %s",
            (identificacion,)
        )
        mi_db.commit()


def test_consultar_clientes_activos(modelo_clientes, cliente_prueba):
    resultado = modelo_clientes.consultar()

    identificaciones = [cliente[0] for cliente in resultado]

    assert cliente_prueba in identificaciones


def test_consultar_cliente_por_identificacion(
    modelo_clientes,
    cliente_prueba
):
    resultado = modelo_clientes.consultar_id(cliente_prueba)

    assert len(resultado) == 1
    assert resultado[0][0] == cliente_prueba


def test_consultar_cliente_inexistente(modelo_clientes):
    resultado = modelo_clientes.consultar_id("CLI-NO-EXISTE")

    assert resultado == []


def test_modificar_cliente(modelo_clientes, cliente_prueba):
    modelo_clientes.modificar([
        cliente_prueba,
        "Nombre actualizado",
        80000,
        10000
    ])

    resultado = modelo_clientes.consultar_id(cliente_prueba)

    assert resultado[0][1] == "Nombre actualizado"
    assert int(resultado[0][2]) == 80000
    assert int(resultado[0][3]) == 10000


def test_eliminar_cliente_logicamente(modelo_clientes, cliente_prueba):
    modelo_clientes.eliminar(cliente_prueba)

    resultado = modelo_clientes.consultar_id(cliente_prueba)

    assert len(resultado) == 1
    assert int(resultado[0][4]) == 0
