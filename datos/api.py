"""API Flask para consultar los KPI y productos de mercabox_analitica."""
import os
from getpass import getpass

from flask import Flask, jsonify
from pymongo import MongoClient


def create_app(uri):
    client = MongoClient(uri, serverSelectionTimeoutMS=10_000)
    client.admin.command("ping")
    db = client["mercabox_analitica"]
    app = Flask(__name__)
    app.extensions["mongo_client"] = client

    @app.get("/kpis")
    def kpis():
        pipeline = [
            {
                "$group": {
                    "_id": None,
                    "ventas_totales": {
                        "$sum": {
                            "$cond": [
                                {"$eq": ["$completado", 1]},
                                "$total",
                                0,
                            ]
                        }
                    },
                    "ticket_promedio": {
                        "$avg": {
                            "$cond": [
                                {"$eq": ["$completado", 1]},
                                "$total",
                                None,
                            ]
                        }
                    },
                    "tasa_conversion_pct": {
                        "$avg": {"$multiply": ["$completado", 100]}
                    },
                    "clientes_nuevos_pct": {
                        "$avg": {"$multiply": ["$cliente_nuevo", 100]}
                    },
                }
            }
        ]
        resultado = next(db["pedidos_limpios"].aggregate(pipeline), None)
        if resultado is None:
            return jsonify({"error": "No hay pedidos analíticos disponibles."}), 503

        resultado.pop("_id", None)
        return jsonify(resultado)

    @app.get("/top-productos")
    def top_productos():
        pipeline = [
            {
                "$group": {
                    "_id": "$producto",
                    "categoria": {"$first": "$categoria"},
                    "monto_vendido": {"$sum": "$monto"},
                }
            },
            {"$sort": {"monto_vendido": -1, "_id": 1}},
            {"$limit": 5},
            {
                "$project": {
                    "_id": 0,
                    "producto": "$_id",
                    "categoria": 1,
                    "monto_vendido": 1,
                }
            },
        ]
        return jsonify(list(db["detalle_ventas"].aggregate(pipeline)))

    return app


if __name__ == "__main__":
    uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
    create_app(uri).run(host="127.0.0.1", port=5000, debug=False)
