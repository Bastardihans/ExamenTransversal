import os
from getpass import getpass

import pandas as pd
from pymongo import MongoClient


def q1(pedidos, cliente_id="cli_3"):
    """Retorna fecha y estado de los pedidos completados de un cliente."""
    return list(
        pedidos.find(
            {"cliente_id": cliente_id, "estado": "Completado"},
            {"_id": 0, "fecha": 1, "estado": 1},
        ).sort("fecha", 1)
    )


def q2(pedidos):
    pipeline = [
        {"$unwind": "$items"},
        {"$group": {"_id": "$items.producto_id",
                    "unidades": {"$sum": "$items.cantidad"}}},
        {"$sort": {"unidades": -1}},
        {"$limit": 5},
        {"$lookup": {"from": "productos", "localField": "_id",
                     "foreignField": "_id", "as": "producto"}},
        {"$unwind": "$producto"},
        {"$project": {"_id": 0, "producto": "$producto.nombre",
                      "unidades": 1}},
    ]
    return list(pedidos.aggregate(pipeline))


def q3(pedidos):
    pipeline = [
        {"$match": {"estado": "Completado"}},
        {"$unwind": "$items"},
        {"$group": {
            "_id": {"$substrBytes": ["$fecha", 0, 7]},
            "total_vendido": {"$sum": {"$multiply": [
                "$items.cantidad",
                {"$convert": {"input": "$items.precio_unitario",
                              "to": "double", "onError": 0, "onNull": 0}},
            ]}},
        }},
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "mes": "$_id", "total_vendido": 1}},
    ]
    return list(pedidos.aggregate(pipeline))


def q4(pedidos):
    pipeline = [
        {"$lookup": {"from": "clientes", "localField": "cliente_id",
                     "foreignField": "_id", "as": "cliente"}},
        {"$unwind": "$cliente"},
        {"$group": {"_id": "$cliente.region", "pedidos": {"$sum": 1}}},
        {"$sort": {"pedidos": -1}},
        {"$project": {"_id": 0, "region": "$_id", "pedidos": 1}},
    ]
    return list(pedidos.aggregate(pipeline))


def mostrar(titulo, resultados):
    print(f"\n{titulo}")
    print(pd.DataFrame(resultados).to_string(index=False))


def main():
    uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
    client = MongoClient(uri, serverSelectionTimeoutMS=10_000)
    try:
        pedidos = client["mercabox"]["pedidos"]
        cliente_q1 = "cli_3"
        mostrar(
            f"Q1 — Pedidos completados de {cliente_q1}",
            q1(pedidos, cliente_q1),
        )
        mostrar("Q2 — Top 5 productos por unidades", q2(pedidos))
        mostrar("Q3 — Total vendido por mes", q3(pedidos))
        mostrar("Q4 — Pedidos por región", q4(pedidos))
    finally:
        client.close()


if __name__ == "__main__":
    main()
