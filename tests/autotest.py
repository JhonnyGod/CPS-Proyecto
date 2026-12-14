
import pytest

if __name__ == "__main__":
    resultado = pytest.main([
        "tests/test_clientes.py",
        "tests/test_productos.py",
        "tests/test_usuarios.py",
        "tests/test_ventas.py",
        "tests/test_endpoints.py",
        "tests/test_integracion.py",
        "-v",
        "--cov=app",
        "--cov=routes",
        "--cov=models",
        "--cov=conexion",
        "--cov-report=term-missing",
        "--cov-report=html"
    ])

    exit(resultado)
