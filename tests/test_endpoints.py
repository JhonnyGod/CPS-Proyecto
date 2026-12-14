
import pytest
from io import BytesIO

from app import app
import app as modulo_app


@pytest.fixture
def cliente_http():
    app.config["TESTING"] = True

    with app.test_client() as cliente:
        yield cliente


@pytest.fixture
def cliente_autenticado(cliente_http):
    with cliente_http.session_transaction() as sesion:
        sesion["login"] = True
        sesion["usuario"] = "pytest"
        sesion["nombre"] = "Usuario Prueba"
        sesion["rol"] = "a"

    return cliente_http


def simular_render(monkeypatch, modulo):
    monkeypatch.setattr(
        modulo,
        "render_template",
        lambda plantilla, **contexto: "OK"
    )


# ============================================================
# ENDPOINTS GENERALES
# ============================================================

def test_raiz(cliente_http):
    respuesta = cliente_http.get("/")

    assert respuesta.status_code == 200


def test_principal_sin_sesion(cliente_http):
    respuesta = cliente_http.get("/principal")

    assert respuesta.status_code == 302
    assert respuesta.location == "/"


def test_principal_con_sesion(cliente_autenticado, monkeypatch):
    simular_render(monkeypatch, modulo_app)

    respuesta = cliente_autenticado.get("/principal")

    assert respuesta.status_code == 200


def test_uploads(cliente_http, monkeypatch):
    monkeypatch.setattr(
        modulo_app,
        "send_from_directory",
        lambda carpeta, nombre: "archivo encontrado"
    )

    respuesta = cliente_http.get("/uploads/prueba.jpg")

    assert respuesta.status_code == 200
    assert respuesta.data == b"archivo encontrado"


# ============================================================
# ENDPOINTS DE CLIENTES
# ============================================================

def test_listar_clientes_sin_sesion(cliente_http):
    respuesta = cliente_http.get("/clientes")

    assert respuesta.status_code == 302
    assert respuesta.location == "/"


def test_listar_clientes_con_sesion(
    cliente_autenticado, monkeypatch
):
    from routes import clientes

    simular_render(monkeypatch, clientes)

    monkeypatch.setattr(
        clientes.mis_clientes,
        "consultar",
        lambda: []
    )

    respuesta = cliente_autenticado.get("/clientes")

    assert respuesta.status_code == 200


def test_formulario_agregar_cliente(cliente_http, monkeypatch):
    from routes import clientes

    simular_render(monkeypatch, clientes)

    respuesta = cliente_http.get("/agregacliente")

    assert respuesta.status_code == 200


def test_guardar_cliente_nuevo(cliente_http, monkeypatch):
    from routes import clientes

    monkeypatch.setattr(
        clientes.mis_clientes,
        "consultar_id",
        lambda id: []
    )

    monkeypatch.setattr(
        clientes.mis_clientes,
        "agregar",
        lambda datos: None
    )

    respuesta = cliente_http.post(
        "/guardacliente",
        data={
            "id": "CLI-TEST",
            "nombre": "Cliente Prueba",
            "cupo": "500000",
            "saldo": "0"
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/clientes"


def test_guardar_cliente_duplicado(cliente_http, monkeypatch):
    from routes import clientes

    simular_render(monkeypatch, clientes)

    monkeypatch.setattr(
        clientes.mis_clientes,
        "consultar_id",
        lambda id: [("CLI-TEST", "Cliente", 500000, 0, 1)]
    )

    respuesta = cliente_http.post(
        "/guardacliente",
        data={
            "id": "CLI-TEST",
            "nombre": "Cliente Prueba",
            "cupo": "500000",
            "saldo": "0"
        }
    )

    assert respuesta.status_code == 200


def test_formulario_modificar_cliente(cliente_http, monkeypatch):
    from routes import clientes

    simular_render(monkeypatch, clientes)

    monkeypatch.setattr(
        clientes.mis_clientes,
        "consultar_id",
        lambda id: [("123", "Cliente", 500000, 0, 1)]
    )

    respuesta = cliente_http.get("/modificacliente/123")

    assert respuesta.status_code == 200


def test_actualizar_cliente(cliente_http, monkeypatch):
    from routes import clientes

    monkeypatch.setattr(
        clientes.mis_clientes,
        "modificar",
        lambda datos: None
    )

    respuesta = cliente_http.post(
        "/actualizacliente",
        data={
            "id": "123",
            "nombre": "Cliente Actualizado",
            "cupo": "600000",
            "saldo": "10000"
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/clientes"


def test_eliminar_cliente(cliente_http, monkeypatch):
    from routes import clientes

    monkeypatch.setattr(
        clientes.mis_clientes,
        "eliminar",
        lambda id: None
    )

    respuesta = cliente_http.get("/eliminacliente/123")

    assert respuesta.status_code == 302
    assert respuesta.location == "/clientes"


def test_consultar_id_cliente_existente(cliente_http, monkeypatch):
    from routes import clientes

    monkeypatch.setattr(
        clientes.mis_clientes,
        "consultar_id",
        lambda id: [("123", "Cliente Prueba", 500000, 0, 1)]
    )

    respuesta = cliente_http.get("/consulta_id/123")

    assert respuesta.status_code == 200
    assert respuesta.json == {
        "mensaje": "Existe",
        "nombre": "Cliente Prueba",
        "cupo": 500000
    }


def test_consultar_id_cliente_inexistente(cliente_http, monkeypatch):
    from routes import clientes

    monkeypatch.setattr(
        clientes.mis_clientes,
        "consultar_id",
        lambda id: []
    )

    respuesta = cliente_http.get("/consulta_id/999")

    assert respuesta.status_code == 200
    assert respuesta.json == {"mensaje": "No Existe"}


# ============================================================
# ENDPOINTS DE PRODUCTOS
# ============================================================

def test_listar_productos_sin_sesion(cliente_http):
    respuesta = cliente_http.get("/productos")

    assert respuesta.status_code == 302
    assert respuesta.location == "/"


def test_listar_productos_con_sesion(
    cliente_autenticado, monkeypatch
):
    from routes import productos

    simular_render(monkeypatch, productos)

    monkeypatch.setattr(
        productos.mis_productos,
        "consultar",
        lambda: []
    )

    respuesta = cliente_autenticado.get("/productos")

    assert respuesta.status_code == 200


def test_formulario_agregar_producto(cliente_http, monkeypatch):
    from routes import productos

    simular_render(monkeypatch, productos)

    respuesta = cliente_http.get("/agregaproducto")

    assert respuesta.status_code == 200


def test_guardar_producto_nuevo(cliente_http, monkeypatch):
    from routes import productos

    monkeypatch.setattr(
        productos.mis_productos,
        "consultar_id",
        lambda id: []
    )

    monkeypatch.setattr(
        productos.mis_productos,
        "agregar",
        lambda datos: None
    )

    respuesta = cliente_http.post(
        "/guardaproducto",
        data={
            "id": "PRO-TEST",
            "nombre": "Producto Prueba",
            "precio": "10000",
            "stock": "10",
            "foto": (BytesIO(b""), "")
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/productos"


def test_guardar_producto_duplicado(cliente_http, monkeypatch):
    from routes import productos

    simular_render(monkeypatch, productos)

    monkeypatch.setattr(
        productos.mis_productos,
        "consultar_id",
        lambda id: [("PRO-TEST", "Producto", 10000, 10, "", 1)]
    )

    respuesta = cliente_http.post(
        "/guardaproducto",
        data={
            "id": "PRO-TEST",
            "nombre": "Producto Prueba",
            "precio": "10000",
            "stock": "10",
            "foto": (BytesIO(b""), "")
        }
    )

    assert respuesta.status_code == 200


def test_formulario_modificar_producto(cliente_http, monkeypatch):
    from routes import productos

    simular_render(monkeypatch, productos)

    monkeypatch.setattr(
        productos.mis_productos,
        "consultar_id",
        lambda id: [("123", "Producto", 10000, 10, "", 1)]
    )

    respuesta = cliente_http.get("/modificaproducto/123")

    assert respuesta.status_code == 200


def test_actualizar_producto(cliente_http, monkeypatch):
    from routes import productos

    monkeypatch.setattr(
        productos.mis_productos,
        "modificar",
        lambda datos: None
    )

    respuesta = cliente_http.post(
        "/actualizaproducto",
        data={
            "id": "123",
            "nombre": "Producto Actualizado",
            "precio": "15000",
            "stock": "20",
            "foto": (BytesIO(b""), "")
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/productos"


def test_eliminar_producto(cliente_http, monkeypatch):
    from routes import productos

    monkeypatch.setattr(
        productos.mis_productos,
        "eliminar",
        lambda id: None
    )

    respuesta = cliente_http.get("/eliminaproducto/123")

    assert respuesta.status_code == 302
    assert respuesta.location == "/productos"


# ============================================================
# ENDPOINTS DE USUARIOS
# ============================================================

def test_login_correcto(cliente_http, monkeypatch):
    from routes import usuarios

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "login",
        lambda usuario, contrasena: [
            True, "pytest", "Usuario Prueba", "a"
        ]
    )

    respuesta = cliente_http.post(
        "/login",
        data={
            "usuario": "pytest",
            "contrasena": "1234"
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/principal"

    with cliente_http.session_transaction() as sesion:
        assert sesion["login"] is True
        assert sesion["usuario"] == "pytest"


def test_login_incorrecto(cliente_http, monkeypatch):
    from routes import usuarios

    simular_render(monkeypatch, usuarios)

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "login",
        lambda usuario, contrasena: [
            False, "Credenciales incorrectas"
        ]
    )

    respuesta = cliente_http.post(
        "/login",
        data={
            "usuario": "incorrecto",
            "contrasena": "incorrecta"
        }
    )

    assert respuesta.status_code == 200


def test_listar_usuarios_sin_sesion(cliente_http):
    respuesta = cliente_http.get("/usuarios")

    assert respuesta.status_code == 302
    assert respuesta.location == "/"


def test_listar_usuarios_con_sesion(
    cliente_autenticado, monkeypatch
):
    from routes import usuarios

    simular_render(monkeypatch, usuarios)

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "consultar",
        lambda: []
    )

    respuesta = cliente_autenticado.get("/usuarios")

    assert respuesta.status_code == 200


def test_formulario_agregar_usuario(cliente_http, monkeypatch):
    from routes import usuarios

    simular_render(monkeypatch, usuarios)

    respuesta = cliente_http.get("/agregausuario")

    assert respuesta.status_code == 200


def test_guardar_usuario_nuevo(cliente_http, monkeypatch):
    from routes import usuarios

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "consultar_id",
        lambda usuario: []
    )

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "agregar",
        lambda datos: None
    )

    respuesta = cliente_http.post(
        "/guardausuario",
        data={
            "usuario": "pytest",
            "nombre": "Usuario Prueba",
            "contrasena": "1234",
            "rol": "o"
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/usuarios"


def test_guardar_usuario_duplicado(cliente_http, monkeypatch):
    from routes import usuarios

    simular_render(monkeypatch, usuarios)

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "consultar_id",
        lambda usuario: [("pytest", "Usuario", "hash", "o", 1)]
    )

    respuesta = cliente_http.post(
        "/guardausuario",
        data={
            "usuario": "pytest",
            "nombre": "Usuario Prueba",
            "contrasena": "1234",
            "rol": "o"
        }
    )

    assert respuesta.status_code == 200


def test_formulario_modificar_usuario(cliente_http, monkeypatch):
    from routes import usuarios

    simular_render(monkeypatch, usuarios)

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "consultar_id",
        lambda usuario: [("pytest", "Usuario", "hash", "o", 1)]
    )

    respuesta = cliente_http.get("/modificausuario/pytest")

    assert respuesta.status_code == 200


def test_actualizar_usuario(cliente_http, monkeypatch):
    from routes import usuarios

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "modificar",
        lambda datos: None
    )

    respuesta = cliente_http.post(
        "/actualizausuario",
        data={
            "usuario": "pytest",
            "nombre": "Usuario Actualizado",
            "contrasena": "1234",
            "rol": "a"
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/usuarios"


def test_eliminar_usuario(cliente_http, monkeypatch):
    from routes import usuarios

    monkeypatch.setattr(
        usuarios.mis_usuarios,
        "eliminar",
        lambda usuario: None
    )

    respuesta = cliente_http.get("/eliminausuario/pytest")

    assert respuesta.status_code == 302
    assert respuesta.location == "/usuarios"


# ============================================================
# ENDPOINTS DE VENTAS
# ============================================================

def test_listar_ventas_sin_sesion(cliente_http):
    respuesta = cliente_http.get("/ventas")

    assert respuesta.status_code == 302
    assert respuesta.location == "/"


def test_listar_ventas_con_sesion(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    simular_render(monkeypatch, ventas)

    monkeypatch.setattr(
        ventas.mis_ventas,
        "consultar",
        lambda: []
    )

    respuesta = cliente_autenticado.get("/ventas")

    assert respuesta.status_code == 200


def test_formulario_agregar_venta(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    simular_render(monkeypatch, ventas)

    monkeypatch.setattr(
        ventas.mis_clientes,
        "consultar",
        lambda: []
    )

    monkeypatch.setattr(
        ventas.mis_ventas,
        "obtener_siguiente_numero",
        lambda: 1
    )

    respuesta = cliente_autenticado.get("/agregaventa")

    assert respuesta.status_code == 200


def test_guardar_venta_correctamente(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    monkeypatch.setattr(
        ventas.mis_ventas,
        "registrar_cabecera",
        lambda id_cliente, fecha, credito: None
    )

    respuesta = cliente_autenticado.post(
        "/guardaventa",
        data={
            "id_cliente": "123",
            "fecha": "2026-12-13",
            "credito": "0"
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/ventas"


def test_guardar_venta_con_error(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    simular_render(monkeypatch, ventas)

    def registrar_error(id_cliente, fecha, credito):
        raise ValueError("Cliente no válido")

    monkeypatch.setattr(
        ventas.mis_ventas,
        "registrar_cabecera",
        registrar_error
    )

    monkeypatch.setattr(
        ventas.mis_clientes,
        "consultar",
        lambda: []
    )

    monkeypatch.setattr(
        ventas.mis_ventas,
        "obtener_siguiente_numero",
        lambda: 1
    )

    respuesta = cliente_autenticado.post(
        "/guardaventa",
        data={
            "id_cliente": "999",
            "fecha": "2026-12-13",
            "credito": "0"
        }
    )

    assert respuesta.status_code == 200


def test_formulario_modificar_venta(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    simular_render(monkeypatch, ventas)

    monkeypatch.setattr(
        ventas.mis_ventas,
        "consultar_venta_id",
        lambda numero: [(1, "123", "2026-12-13", 0, 0)]
    )

    monkeypatch.setattr(
        ventas.mis_ventas,
        "consultar_detalle",
        lambda numero: []
    )

    monkeypatch.setattr(
        ventas.mis_clientes,
        "consultar",
        lambda: []
    )

    monkeypatch.setattr(
        ventas.mis_productos,
        "consultar",
        lambda: []
    )

    respuesta = cliente_autenticado.get("/modificaventa/1")

    assert respuesta.status_code == 200


def test_actualizar_venta_sin_productos(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    simular_render(monkeypatch, ventas)

    monkeypatch.setattr(
        ventas.mis_ventas,
        "consultar_venta_id",
        lambda numero: [(1, "123", "2026-12-13", 0, 0)]
    )

    monkeypatch.setattr(
        ventas.mis_clientes,
        "consultar",
        lambda: []
    )

    monkeypatch.setattr(
        ventas.mis_productos,
        "consultar",
        lambda: []
    )

    respuesta = cliente_autenticado.post(
        "/actualizaventa",
        data={
            "num_venta": "1",
            "id_cliente": "123",
            "fecha": "2026-12-13",
            "items_json": ""
        }
    )

    assert respuesta.status_code == 200


def test_actualizar_venta_correctamente(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    monkeypatch.setattr(
        ventas.mis_ventas,
        "modificar",
        lambda *args: None
    )

    respuesta = cliente_autenticado.post(
        "/actualizaventa",
        data={
            "num_venta": "1",
            "id_cliente": "123",
            "fecha": "2026-12-13",
            "credito": "0",
            "valor_pagado": "10000",
            "items_json": '[{"id_producto":"101","cantidad":1,"precio":10000}]'
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/ventas"


def test_eliminar_venta(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    monkeypatch.setattr(
        ventas.mis_ventas,
        "eliminar",
        lambda numero: None
    )

    respuesta = cliente_autenticado.get("/eliminaventa/1")

    assert respuesta.status_code == 302
    assert respuesta.location == "/ventas"


def test_ver_detalle_venta(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    simular_render(monkeypatch, ventas)

    monkeypatch.setattr(
        ventas.mis_ventas,
        "consultar_venta_id",
        lambda numero: [(1, "123", "2026-12-13", 0, 0)]
    )

    monkeypatch.setattr(
        ventas.mis_ventas,
        "consultar_detalle",
        lambda numero: []
    )

    monkeypatch.setattr(
        ventas.mis_productos,
        "consultar",
        lambda: []
    )

    respuesta = cliente_autenticado.get("/detalleventa/1")

    assert respuesta.status_code == 200


def test_agregar_producto_detalle(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    monkeypatch.setattr(
        ventas.mis_ventas,
        "agregar_item_detalle",
        lambda numero, producto, cantidad: None
    )

    respuesta = cliente_autenticado.post(
        "/detalleventa/1/agregar",
        data={
            "id_producto": "101",
            "cantidad": "2"
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/detalleventa/1"


def test_agregar_producto_detalle_con_error(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    def agregar_error(numero, producto, cantidad):
        raise ValueError("Stock insuficiente")

    monkeypatch.setattr(
        ventas.mis_ventas,
        "agregar_item_detalle",
        agregar_error
    )

    respuesta = cliente_autenticado.post(
        "/detalleventa/1/agregar",
        data={
            "id_producto": "101",
            "cantidad": "2"
        }
    )

    assert respuesta.status_code == 302
    assert "error=Stock" in respuesta.location


def test_modificar_producto_detalle(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    monkeypatch.setattr(
        ventas.mis_ventas,
        "modificar_item_detalle",
        lambda numero, producto, cantidad: None
    )

    respuesta = cliente_autenticado.post(
        "/detalleventa/1/modificar",
        data={
            "id_producto": "101",
            "cantidad": "3"
        }
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/detalleventa/1"


def test_modificar_producto_detalle_con_error(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    def modificar_error(numero, producto, cantidad):
        raise ValueError("Cantidad inválida")

    monkeypatch.setattr(
        ventas.mis_ventas,
        "modificar_item_detalle",
        modificar_error
    )

    respuesta = cliente_autenticado.post(
        "/detalleventa/1/modificar",
        data={
            "id_producto": "101",
            "cantidad": "0"
        }
    )

    assert respuesta.status_code == 302
    assert "error=" in respuesta.location


def test_eliminar_producto_detalle(
    cliente_autenticado, monkeypatch
):
    from routes import ventas

    monkeypatch.setattr(
        ventas.mis_ventas,
        "eliminar_item_detalle",
        lambda numero, producto: None
    )

    respuesta = cliente_autenticado.get(
        "/detalleventa/1/eliminar/101"
    )

    assert respuesta.status_code == 302
    assert respuesta.location == "/detalleventa/1"
