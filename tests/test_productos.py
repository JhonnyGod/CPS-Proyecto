
from io import BytesIO

import pytest
from werkzeug.datastructures import FileStorage

from models.productos import Productos
from conexion import mi_cursor, mi_db


@pytest.fixture
def modelo_productos():
    return Productos()


@pytest.fixture
def productos_prueba():
    identificacion_activo = "PRO-PYTEST-01"
    identificacion_inactivo = "PRO-PYTEST-02"

    # Limpieza preventiva
    for identificacion in (
        identificacion_activo,
        identificacion_inactivo
    ):
        mi_cursor.execute(
            "DELETE FROM productos WHERE id_producto = %s",
            (identificacion,)
        )

    mi_db.commit()

    # Crear producto activo
    mi_cursor.execute(
        """
        INSERT INTO productos
        (id_producto, nombre, precio, stock, foto, activo)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            identificacion_activo,
            "Producto de prueba",
            15000,
            20,
            "pytest.jpg",
            1
        )
    )

    # Crear producto inactivo
    mi_cursor.execute(
        """
        INSERT INTO productos
        (id_producto, nombre, precio, stock, foto, activo)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            identificacion_inactivo,
            "Producto inactivo",
            10000,
            10,
            "pytest.jpg",
            0
        )
    )

    mi_db.commit()

    yield identificacion_activo

    # Limpieza posterior
    for identificacion in (
        identificacion_activo,
        identificacion_inactivo
    ):
        mi_cursor.execute(
            "DELETE FROM productos WHERE id_producto = %s",
            (identificacion,)
        )

    mi_db.commit()


def test_consultar_productos_activos(modelo_productos, productos_prueba):
    resultado = modelo_productos.consultar()

    identificaciones = [producto[0] for producto in resultado]

    assert productos_prueba in identificaciones
    assert "PRO-PYTEST-02" not in identificaciones


def test_consultar_producto_por_identificacion(
    modelo_productos,
    productos_prueba
):
    resultado = modelo_productos.consultar_id(productos_prueba)

    assert len(resultado) == 1
    assert resultado[0][0] == productos_prueba
    assert resultado[0][1] == "Producto de prueba"


def test_consultar_producto_inexistente(modelo_productos):
    resultado = modelo_productos.consultar_id("PRO-NO-EXISTE")

    assert resultado == []


def test_registrar_producto_valido(modelo_productos):
    identificacion = "PRO-PYTEST-03"

    # Archivo vacío: permite probar el registro sin cargar fotografía
    foto = FileStorage(
        stream=BytesIO(),
        filename=""
    )

    try:
        modelo_productos.agregar([
            identificacion,
            "Nuevo producto",
            25000,
            15,
            foto
        ])

        resultado = modelo_productos.consultar_id(identificacion)

        assert len(resultado) == 1
        assert resultado[0][1] == "Nuevo producto"
        assert int(resultado[0][2]) == 25000
        assert int(resultado[0][3]) == 15
        assert resultado[0][4] == ""
        assert int(resultado[0][5]) == 1

    finally:
        mi_cursor.execute(
            "DELETE FROM productos WHERE id_producto = %s",
            (identificacion,)
        )
        mi_db.commit()


def test_modificar_producto(modelo_productos, productos_prueba):
    # No se reemplaza la fotografía
    foto = FileStorage(
        stream=BytesIO(),
        filename=""
    )

    modelo_productos.modificar([
        productos_prueba,
        "Producto actualizado",
        20000,
        30,
        foto
    ])

    resultado = modelo_productos.consultar_id(productos_prueba)

    assert resultado[0][1] == "Producto actualizado"
    assert int(resultado[0][2]) == 20000
    assert int(resultado[0][3]) == 30


def test_eliminar_producto_logicamente(modelo_productos, productos_prueba):
    modelo_productos.eliminar(productos_prueba)

    resultado = modelo_productos.consultar_id(productos_prueba)

    assert len(resultado) == 1
    assert int(resultado[0][5]) == 0
