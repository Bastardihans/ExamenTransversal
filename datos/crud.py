"""Demuestra operaciones CRUD sobre las colecciones de mercabox.

Uso:
    python crud.py

Usa MONGO_URI si está definida; de lo contrario, solicita la URI de Atlas.
"""
import os
import uuid
from datetime import datetime
from getpass import getpass
from numbers import Real

from pymongo import MongoClient


def main():
    uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
    client = MongoClient(uri, serverSelectionTimeoutMS=10_000)
    db = client["mercabox"]

    cliente_id = f"cli_crud_{uuid.uuid4().hex[:12]}"
    producto_id = "prod_1"
    cliente_insertado = False
    precio_original = None
    precio_actualizado = False

    try:
        cliente = {
            "_id": cliente_id,
            "nombre": "Cliente de prueba CRUD",
            "email": f"{cliente_id}@correo-ejemplo.com",
            "region": "Metropolitana",
            "fecha_registro": datetime.now().isoformat(timespec="seconds"),
        }

        resultado_insert = db["clientes"].insert_one(cliente)
        cliente_insertado = True
        print(f"CREATE: cliente creado con _id={resultado_insert.inserted_id}")

        cliente_leido = db["clientes"].find_one({"_id": cliente_id})
        if cliente_leido is None:
            raise RuntimeError("READ: no se encontró el cliente recién creado.")
        print(f"READ: cliente encontrado: {cliente_leido}")

        producto = db["productos"].find_one({"_id": producto_id})
        if producto is None:
            raise RuntimeError(f"UPDATE: no se encontró el producto {producto_id}.")

        precio_original = producto.get("precio")
        if isinstance(precio_original, bool) or not isinstance(precio_original, Real):
            raise TypeError(
                f"El precio de {producto_id} no es numérico: {precio_original!r}"
            )

        precio_prueba = precio_original + 1
        resultado_update = db["productos"].update_one(
            {"_id": producto_id},
            {"$set": {"precio": precio_prueba}},
        )
        if resultado_update.matched_count != 1 or resultado_update.modified_count != 1:
            raise RuntimeError(f"UPDATE: no se pudo modificar el precio de {producto_id}.")
        precio_actualizado = True
        print(
            f"UPDATE: precio de {producto_id} actualizado temporalmente "
            f"de {precio_original} a {precio_prueba}"
        )

        resultado_delete = db["clientes"].delete_one({"_id": cliente_id})
        if resultado_delete.deleted_count != 1:
            raise RuntimeError(f"DELETE: no se pudo eliminar el cliente {cliente_id}.")
        cliente_insertado = False
        print(f"DELETE: cliente de prueba {cliente_id} eliminado")
    finally:
        try:
            if precio_actualizado:
                resultado_restore = db["productos"].update_one(
                    {"_id": producto_id},
                    {"$set": {"precio": precio_original}},
                )
                if resultado_restore.matched_count != 1:
                    raise RuntimeError(
                        f"No se pudo restaurar el precio original de {producto_id}."
                    )
                print(f"LIMPIEZA: precio original de {producto_id} restaurado")

            if cliente_insertado:
                resultado_cleanup = db["clientes"].delete_one({"_id": cliente_id})
                if resultado_cleanup.deleted_count != 1:
                    raise RuntimeError(
                        f"No se pudo limpiar el cliente de prueba {cliente_id}."
                    )
                print(f"LIMPIEZA: cliente de prueba {cliente_id} eliminado")
        finally:
            client.close()


if __name__ == "__main__":
    main()
