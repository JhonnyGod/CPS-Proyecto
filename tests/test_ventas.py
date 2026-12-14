
import pytest

from models.ventas import Ventas
from conexion import mi_cursor, mi_db


@pytest.fixture
def contexto_ventas():
    modelo = Ventas()

    id_cliente = "CLI-VEN-01"
    id_producto = "PRO-VEN-01"
    id_producto_2 = "PRO-VEN-02"

    # Limpieza preventiva
    mi_cursor.execute(
        "DELETE FROM detalle_venta WHERE num_venta IN "
        "(SELECT num_venta FROM venta WHERE id_cliente = %s)",
        (id_cliente,)
    )
    mi_cursor.execute(
        "DELETE FROM venta WHERE id_cliente = %s",
        (id_cliente,)
    )
    mi_cursor.execute(
        "DELETE FROM productos WHERE id_producto IN (%s, %s)",
        (id_producto, id_producto_2)
    )
    mi_cursor.execute(
        "DELETE FROM clientes WHERE id_cliente = %s",
        (id_cliente,)
    )
    mi_db.commit()

    # Cliente de prueba
    mi_cursor.execute(
        """
        INSERT INTO clientes
        (id_cliente, nombre, cupo_credito, saldo, activo)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (id_cliente, "Cliente ventas", 100000, 10000, 1)
    )

    # Productos de prueba
    mi_cursor.execute(
        """
        INSERT INTO productos
        (id_producto, nombre, precio, stock, foto, activo)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (id_producto, "Producto ventas", 10000, 20, "pytest.jpg", 1)
    )

    mi_cursor.execute(
        """
        INSERT INTO productos
        (id_producto, nombre, precio, stock, foto, activo)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (id_producto_2, "Segundo producto", 5000, 20, "pytest.jpg", 1)
    )

    mi_db.commit()

    def crear_venta(
        credito=0,
        items=None,
        valor_pagado=0
    ):
        if items is None:
            items = [
                {
                    "id_producto": id_producto,
                    "cantidad": 2
                }
            ]

        return modelo.registrar(
            id_cliente,
            "2026-12-13",
            credito,
            valor_pagado,
            items
        )

    yield {
        "modelo": modelo,
        "cliente": id_cliente,
        "producto": id_producto,
        "producto_2": id_producto_2,
        "crear_venta": crear_venta
    }

    # Revertir cualquier transacción pendiente
    mi_db.rollback()

    # Limpieza posterior
    mi_cursor.execute(
        "DELETE FROM detalle_venta WHERE num_venta IN "
        "(SELECT num_venta FROM venta WHERE id_cliente = %s)",
        (id_cliente,)
    )
    mi_cursor.execute(
        "DELETE FROM venta WHERE id_cliente = %s",
        (id_cliente,)
    )
    mi_cursor.execute(
        "DELETE FROM productos WHERE id_producto IN (%s, %s)",
        (id_producto, id_producto_2)
    )
    mi_cursor.execute(
        "DELETE FROM clientes WHERE id_cliente = %s",
        (id_cliente,)
    )
    mi_db.commit()


# ---------------------------------------------------------
# PRUEBAS DE CONSULTA
# ---------------------------------------------------------

def test_consultar_ventas(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    crear_venta = contexto_ventas["crear_venta"]

    numero = crear_venta()

    resultado = modelo.consultar()

    numeros = [venta[0] for venta in resultado]

    assert numero in numeros


def test_consultar_detalle_venta(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    crear_venta = contexto_ventas["crear_venta"]

    numero = crear_venta()

    resultado = modelo.consultar_detalle(numero)

    assert len(resultado) == 1
    assert resultado[0][0] == contexto_ventas["producto"]
    assert int(resultado[0][2]) == 2
    assert int(resultado[0][3]) == 10000
    assert int(resultado[0][4]) == 20000


def test_consultar_item_detalle(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    crear_venta = contexto_ventas["crear_venta"]

    numero = crear_venta()

    resultado = modelo.consultar_item_detalle(
        numero,
        contexto_ventas["producto"]
    )

    assert resultado is not None
    assert int(resultado[2]) == 2


def test_consultar_venta_por_numero(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    crear_venta = contexto_ventas["crear_venta"]

    numero = crear_venta()

    resultado = modelo.consultar_venta_id(numero)

    assert len(resultado) == 1
    assert int(resultado[0][0]) == numero


def test_obtener_siguiente_numero(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    numero = modelo.obtener_siguiente_numero()

    assert numero > 0

    numero_venta = contexto_ventas["crear_venta"]()

    assert numero_venta == numero


# ---------------------------------------------------------
# PRUEBAS DE VALIDACIONES
# ---------------------------------------------------------

def test_obtener_precio_y_stock_bd(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    precio, stock, nombre = modelo._obtener_precio_y_stock_bd(
        contexto_ventas["producto"]
    )

    assert precio == 10000
    assert stock == 20
    assert nombre == "Producto ventas"


def test_rechazar_producto_inactivo(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    identificacion = contexto_ventas["producto"]

    mi_cursor.execute(
        "UPDATE productos SET activo = 0 WHERE id_producto = %s",
        (identificacion,)
    )
    mi_db.commit()

    with pytest.raises(ValueError):
        modelo._obtener_precio_y_stock_bd(identificacion)


def test_verificar_cupo_disponible(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    resultado = modelo._verificar_cupo_cliente(
        contexto_ventas["cliente"],
        50000
    )

    assert resultado is None


def test_rechazar_cupo_insuficiente(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    with pytest.raises(ValueError, match="Cupo insuficiente"):
        modelo._verificar_cupo_cliente(
            contexto_ventas["cliente"],
            200000
        )


# ---------------------------------------------------------
# PRUEBAS DE REGISTRO DE VENTAS
# ---------------------------------------------------------

def test_registrar_venta_contado(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    numero = contexto_ventas["crear_venta"]()

    venta = modelo.consultar_venta_id(numero)[0]

    assert int(venta[5]) == 20000
    assert int(venta[6]) == 20000

    mi_cursor.execute(
        "SELECT stock FROM productos WHERE id_producto = %s",
        (contexto_ventas["producto"],)
    )

    assert int(mi_cursor.fetchone()[0]) == 18


def test_registrar_venta_credito(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    numero = contexto_ventas["crear_venta"](
        credito=1,
        valor_pagado=5000
    )

    venta = modelo.consultar_venta_id(numero)[0]

    assert int(venta[5]) == 20000
    assert int(venta[6]) == 5000

    mi_cursor.execute(
        "SELECT saldo FROM clientes WHERE id_cliente = %s",
        (contexto_ventas["cliente"],)
    )

    assert int(mi_cursor.fetchone()[0]) == 25000


def test_rechazar_cantidad_cero(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    with pytest.raises(ValueError, match="mayor a cero"):
        contexto_ventas["crear_venta"](
            items=[
                {
                    "id_producto": contexto_ventas["producto"],
                    "cantidad": 0
                }
            ]
        )


def test_rechazar_stock_insuficiente(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    with pytest.raises(ValueError, match="Stock insuficiente"):
        contexto_ventas["crear_venta"](
            items=[
                {
                    "id_producto": contexto_ventas["producto"],
                    "cantidad": 25
                }
            ]
        )


def test_rechazar_venta_por_cupo_insuficiente(contexto_ventas):
    with pytest.raises(ValueError, match="Cupo insuficiente"):
        contexto_ventas["crear_venta"](
            credito=1,
            items=[
                {
                    "id_producto": contexto_ventas["producto"],
                    "cantidad": 20
                }
            ]
        )


# ---------------------------------------------------------
# PRUEBAS DE MODIFICACIÓN Y ELIMINACIÓN DE VENTAS
# ---------------------------------------------------------

def test_modificar_venta(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    numero = contexto_ventas["crear_venta"]()

    modelo.modificar(
        numero,
        contexto_ventas["cliente"],
        "2026-12-14",
        0,
        0,
        [
            {
                "id_producto": contexto_ventas["producto"],
                "cantidad": 4
            }
        ]
    )

    venta = modelo.consultar_venta_id(numero)[0]

    assert int(venta[5]) == 40000
    assert int(venta[6]) == 40000

    mi_cursor.execute(
        "SELECT stock FROM productos WHERE id_producto = %s",
        (contexto_ventas["producto"],)
    )

    assert int(mi_cursor.fetchone()[0]) == 16


def test_rechazar_modificacion_con_cantidad_invalida(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    numero = contexto_ventas["crear_venta"]()

    with pytest.raises(ValueError, match="mayor a cero"):
        modelo.modificar(
            numero,
            contexto_ventas["cliente"],
            "2026-12-14",
            0,
            0,
            [
                {
                    "id_producto": contexto_ventas["producto"],
                    "cantidad": -1
                }
            ]
        )


def test_eliminar_venta_y_revertir_efectos(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    numero = contexto_ventas["crear_venta"](
        credito=1,
        valor_pagado=5000
    )

    modelo.eliminar(numero)

    assert modelo.consultar_venta_id(numero) == []

    mi_cursor.execute(
        "SELECT stock FROM productos WHERE id_producto = %s",
        (contexto_ventas["producto"],)
    )

    assert int(mi_cursor.fetchone()[0]) == 20

    mi_cursor.execute(
        "SELECT saldo FROM clientes WHERE id_cliente = %s",
        (contexto_ventas["cliente"],)
    )

    assert int(mi_cursor.fetchone()[0]) == 10000


# ---------------------------------------------------------
# PRUEBAS DE DETALLES DE VENTA
# ---------------------------------------------------------

def test_agregar_producto_al_detalle(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    numero = contexto_ventas["crear_venta"]()

    modelo.agregar_item_detalle(
        numero,
        contexto_ventas["producto_2"],
        3
    )

    detalle = modelo.consultar_item_detalle(
        numero,
        contexto_ventas["producto_2"]
    )

    assert detalle is not None
    assert int(detalle[2]) == 3

    venta = modelo.consultar_venta_id(numero)[0]

    assert int(venta[5]) == 35000


def test_agregar_producto_existente_al_detalle(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    numero = contexto_ventas["crear_venta"]()

    modelo.agregar_item_detalle(
        numero,
        contexto_ventas["producto"],
        3
    )

    detalle = modelo.consultar_item_detalle(
        numero,
        contexto_ventas["producto"]
    )

    assert int(detalle[2]) == 5

    venta = modelo.consultar_venta_id(numero)[0]

    assert int(venta[5]) == 50000


def test_rechazar_agregar_cantidad_invalida(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    numero = contexto_ventas["crear_venta"]()

    with pytest.raises(ValueError, match="mayor a cero"):
        modelo.agregar_item_detalle(
            numero,
            contexto_ventas["producto_2"],
            0
        )


def test_modificar_cantidad_detalle(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    numero = contexto_ventas["crear_venta"]()

    modelo.modificar_item_detalle(
        numero,
        contexto_ventas["producto"],
        4
    )

    detalle = modelo.consultar_item_detalle(
        numero,
        contexto_ventas["producto"]
    )

    assert int(detalle[2]) == 4

    venta = modelo.consultar_venta_id(numero)[0]

    assert int(venta[5]) == 40000


def test_rechazar_modificar_producto_que_no_pertenece(
    contexto_ventas
):
    modelo = contexto_ventas["modelo"]
    numero = contexto_ventas["crear_venta"]()

    with pytest.raises(ValueError, match="no pertenece"):
        modelo.modificar_item_detalle(
            numero,
            contexto_ventas["producto_2"],
            3
        )


def test_eliminar_producto_del_detalle(contexto_ventas):
    modelo = contexto_ventas["modelo"]
    numero = contexto_ventas["crear_venta"]()

    modelo.eliminar_item_detalle(
        numero,
        contexto_ventas["producto"]
    )

    detalle = modelo.consultar_item_detalle(
        numero,
        contexto_ventas["producto"]
    )

    assert detalle is None

    venta = modelo.consultar_venta_id(numero)[0]

    assert int(venta[5]) == 0


# ---------------------------------------------------------
# PRUEBAS DE CABECERA Y RECÁLCULO
# ---------------------------------------------------------

def test_registrar_cabecera_venta_vacia(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    numero = modelo.registrar_cabecera(
        contexto_ventas["cliente"],
        "2026-12-13",
        0
    )

    venta = modelo.consultar_venta_id(numero)[0]

    assert int(venta[5]) == 0
    assert int(venta[6]) == 0
    assert modelo.consultar_detalle(numero) == []


def test_rechazar_cabecera_cliente_inexistente(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    with pytest.raises(ValueError, match="no existe o está inactivo"):
        modelo.registrar_cabecera(
            "CLI-NO-EXISTE",
            "2026-12-13",
            1
        )


def test_rechazar_cabecera_sin_cupo(contexto_ventas):
    modelo = contexto_ventas["modelo"]

    mi_cursor.execute(
        """
        UPDATE clientes
        SET saldo = cupo_credito
        WHERE id_cliente = %s
        """,
        (contexto_ventas["cliente"],)
    )
    mi_db.commit()

    with pytest.raises(ValueError, match="no tiene cupo"):
        modelo.registrar_cabecera(
            contexto_ventas["cliente"],
            "2026-12-13",
            1
        )
