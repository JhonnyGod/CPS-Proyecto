
import pytest
from datetime import date

from app import app
import json
from conexion import mi_db, mi_cursor
from models.ventas import mis_ventas


@pytest.fixture
def datos_integracion():
    id_cliente = "CLI-INT-001"
    id_producto = "PRO-INT-001"

    # Crear cliente de prueba
    mi_cursor.execute(
        """
        INSERT INTO clientes
        (id_cliente, nombre, cupo_credito, saldo, activo)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (id_cliente, "Cliente Integracion", 500000, 0, 1)
    )

    # Crear producto de prueba
    mi_cursor.execute(
        """
        INSERT INTO productos
        (id_producto, nombre, precio, stock, foto, activo)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (id_producto, "Producto Integracion", 20000, 10, "", 1)
    )

    mi_db.commit()

    # Identificar el número que utilizará la siguiente venta
    num_venta = mis_ventas.obtener_siguiente_numero()

    yield {
        "id_cliente": id_cliente,
        "id_producto": id_producto,
        "num_venta": num_venta
    }

    # Limpieza de los registros creados
    mi_cursor.execute(
        "DELETE FROM detalle_venta WHERE num_venta = %s",
        (num_venta,)
    )

    mi_cursor.execute(
        "DELETE FROM venta WHERE num_venta = %s",
        (num_venta,)
    )

    mi_cursor.execute(
        "DELETE FROM productos WHERE id_producto = %s",
        (id_producto,)
    )

    mi_cursor.execute(
        "DELETE FROM clientes WHERE id_cliente = %s",
        (id_cliente,)
    )

    mi_db.commit()


def test_PI_001_registrar_venta_contado(datos_integracion):
    app.config["TESTING"] = True

    with app.test_client() as cliente:

        # Iniciar sesión
        with cliente.session_transaction() as sesion:
            sesion["login"] = True
            sesion["usuario"] = "pytest"
            sesion["nombre"] = "Usuario Integracion"
            sesion["rol"] = "a"

        id_cliente = datos_integracion["id_cliente"]
        id_producto = datos_integracion["id_producto"]
        num_venta = datos_integracion["num_venta"]

        # 1. Registrar cabecera de la venta
        respuesta = cliente.post(
            "/guardaventa",
            data={
                "id_cliente": id_cliente,
                "fecha": date.today().strftime("%Y-%m-%d"),
                "credito": "0"
            }
        )

        assert respuesta.status_code == 302
        assert respuesta.location == "/ventas"

        # 2. Agregar producto al detalle
        respuesta = cliente.post(
            f"/detalleventa/{num_venta}/agregar",
            data={
                "id_producto": id_producto,
                "cantidad": "2"
            }
        )

        assert respuesta.status_code == 302
        assert respuesta.location == f"/detalleventa/{num_venta}"

        # 3. Verificar cabecera en la tabla venta
        mi_cursor.execute(
            """
            SELECT id_cliente, credito, total, valor_pagado
            FROM venta
            WHERE num_venta = %s
            """,
            (num_venta,)
        )

        venta = mi_cursor.fetchone()

        assert venta is not None
        assert venta[0] == id_cliente
        assert int(venta[1]) == 0
        assert int(venta[2]) == 40000
        assert int(venta[3]) == 40000

        # 4. Verificar detalle de la venta
        mi_cursor.execute(
            """
            SELECT id_producto, cantidad, precio
            FROM detalle_venta
            WHERE num_venta = %s
            """,
            (num_venta,)
        )

        detalle = mi_cursor.fetchone()

        assert detalle is not None
        assert detalle[0] == id_producto
        assert int(detalle[1]) == 2
        assert int(detalle[2]) == 20000

        # 5. Verificar actualización del stock
        mi_cursor.execute(
            "SELECT stock FROM productos WHERE id_producto = %s",
            (id_producto,)
        )

        stock = mi_cursor.fetchone()[0]

        assert int(stock) == 8

        # 6. Verificar que el saldo del cliente no cambió
        mi_cursor.execute(
            "SELECT saldo FROM clientes WHERE id_cliente = %s",
            (id_cliente,)
        )

        saldo = mi_cursor.fetchone()[0]

        assert int(saldo) == 0


def test_PI_002_registrar_venta_credito(datos_integracion):
    app.config["TESTING"] = True

    with app.test_client() as cliente:

        # Iniciar sesión
        with cliente.session_transaction() as sesion:
            sesion["login"] = True
            sesion["usuario"] = "pytest"
            sesion["nombre"] = "Usuario Integracion"
            sesion["rol"] = "a"

        id_cliente = datos_integracion["id_cliente"]
        id_producto = datos_integracion["id_producto"]
        num_venta = datos_integracion["num_venta"]

        # 1. Registrar cabecera de la venta a crédito
        respuesta = cliente.post(
            "/guardaventa",
            data={
                "id_cliente": id_cliente,
                "fecha": date.today().strftime("%Y-%m-%d"),
                "credito": "1"
            }
        )

        assert respuesta.status_code == 302
        assert respuesta.location == "/ventas"

        # 2. Agregar producto al detalle
        respuesta = cliente.post(
            f"/detalleventa/{num_venta}/agregar",
            data={
                "id_producto": id_producto,
                "cantidad": "2"
            }
        )

        assert respuesta.status_code == 302
        assert respuesta.location == f"/detalleventa/{num_venta}"

        # 3. Verificar cabecera de la venta
        mi_cursor.execute(
            """
            SELECT id_cliente, credito, total, valor_pagado
            FROM venta
            WHERE num_venta = %s
            """,
            (num_venta,)
        )

        venta = mi_cursor.fetchone()

        assert venta is not None
        assert venta[0] == id_cliente
        assert int(venta[1]) == 1
        assert int(venta[2]) == 40000
        assert int(venta[3]) == 0

        # 4. Verificar detalle de la venta
        mi_cursor.execute(
            """
            SELECT id_producto, cantidad, precio
            FROM detalle_venta
            WHERE num_venta = %s
            """,
            (num_venta,)
        )

        detalle = mi_cursor.fetchone()

        assert detalle is not None
        assert detalle[0] == id_producto
        assert int(detalle[1]) == 2
        assert int(detalle[2]) == 20000

        # 5. Verificar descuento del inventario
        mi_cursor.execute(
            "SELECT stock FROM productos WHERE id_producto = %s",
            (id_producto,)
        )

        stock = mi_cursor.fetchone()[0]

        assert int(stock) == 8

        # 6. Verificar aumento del saldo del cliente
        mi_cursor.execute(
            "SELECT saldo FROM clientes WHERE id_cliente = %s",
            (id_cliente,)
        )

        saldo = mi_cursor.fetchone()[0]

        assert int(saldo) == 40000


def test_PI_003_modificar_venta(datos_integracion):
    app.config["TESTING"] = True

    with app.test_client() as cliente:

        # Iniciar sesión
        with cliente.session_transaction() as sesion:
            sesion["login"] = True
            sesion["usuario"] = "pytest"
            sesion["nombre"] = "Usuario Integracion"
            sesion["rol"] = "a"

        id_cliente = datos_integracion["id_cliente"]
        id_producto = datos_integracion["id_producto"]
        num_venta = datos_integracion["num_venta"]

        # 1. Registrar cabecera de la venta a crédito
        respuesta = cliente.post(
            "/guardaventa",
            data={
                "id_cliente": id_cliente,
                "fecha": date.today().strftime("%Y-%m-%d"),
                "credito": "1"
            }
        )

        assert respuesta.status_code == 302

        # 2. Agregar dos unidades inicialmente
        respuesta = cliente.post(
            f"/detalleventa/{num_venta}/agregar",
            data={
                "id_producto": id_producto,
                "cantidad": "2"
            }
        )

        assert respuesta.status_code == 302

        # 3. Modificar la venta para aumentar a tres unidades
        respuesta = cliente.post(
            "/actualizaventa",
            data={
                "num_venta": str(num_venta),
                "id_cliente": id_cliente,
                "fecha": date.today().strftime("%Y-%m-%d"),
                "credito": "1",
                "valor_pagado": "0",
                "items_json": json.dumps([
                    {
                        "id_producto": id_producto,
                        "cantidad": 3
                    }
                ])
            }
        )

        assert respuesta.status_code == 302
        assert respuesta.location == "/ventas"

        # 4. Verificar cabecera actualizada
        mi_cursor.execute(
            """
            SELECT id_cliente, credito, total, valor_pagado
            FROM venta
            WHERE num_venta = %s
            """,
            (num_venta,)
        )

        venta = mi_cursor.fetchone()

        assert venta is not None
        assert venta[0] == id_cliente
        assert int(venta[1]) == 1
        assert int(venta[2]) == 60000
        assert int(venta[3]) == 0

        # 5. Verificar detalle actualizado
        mi_cursor.execute(
            """
            SELECT id_producto, cantidad, precio
            FROM detalle_venta
            WHERE num_venta = %s
            """,
            (num_venta,)
        )

        detalle = mi_cursor.fetchone()

        assert detalle is not None
        assert detalle[0] == id_producto
        assert int(detalle[1]) == 3
        assert int(detalle[2]) == 20000

        # 6. Verificar stock después de la modificación
        mi_cursor.execute(
            "SELECT stock FROM productos WHERE id_producto = %s",
            (id_producto,)
        )

        stock = mi_cursor.fetchone()[0]

        assert int(stock) == 7

        # 7. Verificar saldo actualizado del cliente
        mi_cursor.execute(
            "SELECT saldo FROM clientes WHERE id_cliente = %s",
            (id_cliente,)
        )

        saldo = mi_cursor.fetchone()[0]

        assert int(saldo) == 60000


def test_PI_004_eliminar_venta(datos_integracion):
    app.config["TESTING"] = True

    with app.test_client() as cliente:

        # Iniciar sesión
        with cliente.session_transaction() as sesion:
            sesion["login"] = True
            sesion["usuario"] = "pytest"
            sesion["nombre"] = "Usuario Integracion"
            sesion["rol"] = "a"

        id_cliente = datos_integracion["id_cliente"]
        id_producto = datos_integracion["id_producto"]
        num_venta = datos_integracion["num_venta"]

        # 1. Registrar cabecera de la venta a crédito
        respuesta = cliente.post(
            "/guardaventa",
            data={
                "id_cliente": id_cliente,
                "fecha": date.today().strftime("%Y-%m-%d"),
                "credito": "1"
            }
        )

        assert respuesta.status_code == 302

        # 2. Agregar dos unidades al detalle
        respuesta = cliente.post(
            f"/detalleventa/{num_venta}/agregar",
            data={
                "id_producto": id_producto,
                "cantidad": "2"
            }
        )

        assert respuesta.status_code == 302

        # 3. Eliminar la venta
        respuesta = cliente.get(
            f"/eliminaventa/{num_venta}"
        )

        assert respuesta.status_code == 302
        assert respuesta.location == "/ventas"

        # 4. Verificar eliminación de la cabecera
        mi_cursor.execute(
            "SELECT * FROM venta WHERE num_venta = %s",
            (num_venta,)
        )

        assert mi_cursor.fetchone() is None

        # 5. Verificar eliminación de los detalles
        mi_cursor.execute(
            "SELECT * FROM detalle_venta WHERE num_venta = %s",
            (num_venta,)
        )

        assert mi_cursor.fetchone() is None

        # 6. Verificar restitución del inventario
        mi_cursor.execute(
            "SELECT stock FROM productos WHERE id_producto = %s",
            (id_producto,)
        )

        stock = mi_cursor.fetchone()[0]

        assert int(stock) == 10

        # 7. Verificar reversión del saldo del cliente
        mi_cursor.execute(
            "SELECT saldo FROM clientes WHERE id_cliente = %s",
            (id_cliente,)
        )

        saldo = mi_cursor.fetchone()[0]

        assert int(saldo) == 0

def test_PI_005_gestionar_productos_detalle(datos_integracion):
    app.config["TESTING"] = True

    with app.test_client() as cliente:

        # Iniciar sesión
        with cliente.session_transaction() as sesion:
            sesion["login"] = True
            sesion["usuario"] = "pytest"
            sesion["nombre"] = "Usuario Integracion"
            sesion["rol"] = "a"

        id_cliente = datos_integracion["id_cliente"]
        id_producto = datos_integracion["id_producto"]
        num_venta = datos_integracion["num_venta"]

        # 1. Registrar cabecera de la venta de contado
        respuesta = cliente.post(
            "/guardaventa",
            data={
                "id_cliente": id_cliente,
                "fecha": date.today().strftime("%Y-%m-%d"),
                "credito": "0"
            }
        )

        assert respuesta.status_code == 302

        # 2. Agregar dos unidades al detalle
        respuesta = cliente.post(
            f"/detalleventa/{num_venta}/agregar",
            data={
                "id_producto": id_producto,
                "cantidad": "2"
            }
        )

        assert respuesta.status_code == 302

        mi_cursor.execute(
            "SELECT stock FROM productos WHERE id_producto = %s",
            (id_producto,)
        )
        assert int(mi_cursor.fetchone()[0]) == 8

        mi_cursor.execute(
            "SELECT total, valor_pagado FROM venta WHERE num_venta = %s",
            (num_venta,)
        )
        venta = mi_cursor.fetchone()

        assert int(venta[0]) == 40000
        assert int(venta[1]) == 40000

        # 3. Modificar la cantidad de dos a tres unidades
        respuesta = cliente.post(
            f"/detalleventa/{num_venta}/modificar",
            data={
                "id_producto": id_producto,
                "cantidad": "3"
            }
        )

        assert respuesta.status_code == 302

        mi_cursor.execute(
            """
            SELECT cantidad, precio
            FROM detalle_venta
            WHERE num_venta = %s AND id_producto = %s
            """,
            (num_venta, id_producto)
        )
        detalle = mi_cursor.fetchone()

        assert int(detalle[0]) == 3
        assert int(detalle[1]) == 20000

        mi_cursor.execute(
            "SELECT stock FROM productos WHERE id_producto = %s",
            (id_producto,)
        )
        assert int(mi_cursor.fetchone()[0]) == 7

        mi_cursor.execute(
            "SELECT total, valor_pagado FROM venta WHERE num_venta = %s",
            (num_venta,)
        )
        venta = mi_cursor.fetchone()

        assert int(venta[0]) == 60000
        assert int(venta[1]) == 60000

        # 4. Eliminar el producto del detalle
        respuesta = cliente.get(
            f"/detalleventa/{num_venta}/eliminar/{id_producto}"
        )

        assert respuesta.status_code == 302

        # 5. Verificar que el detalle quedó vacío
        mi_cursor.execute(
            "SELECT * FROM detalle_venta WHERE num_venta = %s",
            (num_venta,)
        )
        assert mi_cursor.fetchone() is None

        # 6. Verificar restitución completa del inventario
        mi_cursor.execute(
            "SELECT stock FROM productos WHERE id_producto = %s",
            (id_producto,)
        )
        assert int(mi_cursor.fetchone()[0]) == 10

        # 7. Verificar recalculo de la venta
        mi_cursor.execute(
            "SELECT total, valor_pagado FROM venta WHERE num_venta = %s",
            (num_venta,)
        )
        venta = mi_cursor.fetchone()

        assert int(venta[0]) == 0
        assert int(venta[1]) == 0
