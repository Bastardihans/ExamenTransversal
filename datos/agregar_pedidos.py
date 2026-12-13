"""Prueba de actualización: agrega 10 pedidos nuevos (completados) a mercabox.pedidos.

Uso:
    python agregar_pedidos.py

Si lo ejecutas dos veces no duplica los pedidos (usa _id fijos).
"""
import os
from getpass import getpass

from pymongo import MongoClient

uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
db = MongoClient(uri)["mercabox"]

nuevos = []
for i in range(1, 11):
    nuevos.append({
        "_id": f"ped_nuevo_{i}",
        "cliente_id": f"cli_{i * 7}",
        "fecha": f"2025-06-{20 + (i % 10):02d}T19:30:00",
        "estado": "Completado",
        "campana": None,
        "items": [{"producto_id": "prod_12", "cantidad": 1, "precio_unitario": 158380}],
    })

for p in nuevos:
    db.pedidos.replace_one({"_id": p["_id"]}, p, upsert=True)
print("pedidos:", db.pedidos.count_documents({}), "documentos")
