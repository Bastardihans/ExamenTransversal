"""Carga el dataset de MercaBox en la base "mercabox" de MongoDB Atlas.

Uso (desde la carpeta datos/):
    pip install pymongo
    python cargar.py

El script pide la cadena de conexión de Atlas (mongodb+srv://usuario:clave@host/).
También puedes dejarla en la variable de entorno MONGO_URI para no escribirla cada vez.
No subas tu cadena de conexión al repositorio.
"""
import json
import os
from getpass import getpass
from pathlib import Path

from pymongo import MongoClient

uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
db = MongoClient(uri)["mercabox"]
carpeta = Path(__file__).parent

for nombre in ["clientes", "productos", "pedidos"]:
    documentos = json.loads((carpeta / f"{nombre}.json").read_text(encoding="utf-8"))
    db[nombre].drop()
    db[nombre].insert_many(documentos)
    print(f"{nombre}: {db[nombre].count_documents({})} documentos")
