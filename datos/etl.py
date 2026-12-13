"""Transforma mercabox y reemplaza las colecciones de mercabox_analitica."""
import os
from getpass import getpass

import numpy as np
import pandas as pd
from pymongo import MongoClient


def convertir_valor(valor):
    if pd.isna(valor):
        return None
    if isinstance(valor, pd.Timestamp):
        return valor.to_pydatetime()
    if isinstance(valor, np.generic):
        return valor.item()
    return valor


def documentos(df):
    return [
        {clave: convertir_valor(valor) for clave, valor in fila.items()}
        for fila in df.to_dict(orient="records")
    ]


def transformar(clientes_raw, productos_raw, pedidos_raw):
    clientes = pd.DataFrame(clientes_raw)
    productos = pd.DataFrame(productos_raw)
    pedidos = pd.DataFrame(pedidos_raw)

    clientes["region"] = clientes["region"].astype("string").str.strip().str.title()
    regiones = clientes["region"].nunique()
    if regiones != 7:
        raise ValueError(f"Se esperaban 7 regiones normalizadas; se encontraron {regiones}.")
    clientes["fecha_registro"] = pd.to_datetime(
        clientes["fecha_registro"], errors="raise"
    )

    pedidos["fecha"] = pd.to_datetime(pedidos["fecha"], errors="raise")
    pedidos = pedidos.drop_duplicates(
        subset=["cliente_id", "fecha"], keep="first"
    ).copy()
    pedidos["mes"] = pedidos["fecha"].dt.strftime("%Y-%m")
    pedidos["campana"] = (
        pedidos["campana"].fillna("").astype(str).str.strip().replace("", "Sin campaña")
    )

    clientes = clientes.rename(
        columns={"_id": "cliente_ref", "nombre": "cliente_nombre"}
    )
    pedidos = pedidos.merge(
        clientes[["cliente_ref", "cliente_nombre", "region", "fecha_registro"]],
        left_on="cliente_id",
        right_on="cliente_ref",
        how="left",
        validate="many_to_one",
    )
    if pedidos["cliente_nombre"].isna().any():
        raise ValueError("Hay pedidos con cliente_id que no existe en clientes.")

    items = pedidos[
        ["_id", "mes", "estado", "region", "campana", "items"]
    ].explode("items")
    items = items[items["items"].notna()].copy()
    campos_item = pd.json_normalize(items.pop("items").tolist())
    items = items.reset_index(drop=True).join(campos_item)
    items["cantidad"] = pd.to_numeric(items["cantidad"], errors="raise")
    items["precio_unitario"] = pd.to_numeric(
        items["precio_unitario"], errors="raise"
    )
    items["monto"] = items["cantidad"] * items["precio_unitario"]

    productos = productos.rename(
        columns={
            "_id": "producto_ref",
            "nombre": "producto",
        }
    )
    items = items.merge(
        productos[["producto_ref", "producto", "categoria"]],
        left_on="producto_id",
        right_on="producto_ref",
        how="left",
        validate="many_to_one",
    )
    if items["producto"].isna().any():
        raise ValueError("Hay items con producto_id que no existe en productos.")

    totales = items.groupby("_id")["monto"].sum()
    pedidos["total"] = pedidos["_id"].map(totales).fillna(0)
    pedidos["completado"] = pedidos["estado"].eq("Completado").astype(int)
    pedidos["cliente_nuevo"] = pedidos["fecha_registro"].dt.year.eq(2025).astype(int)

    pedidos_limpios = pedidos.rename(columns={"_id": "pedido_id"})[
        [
            "pedido_id",
            "cliente_id",
            "cliente_nombre",
            "region",
            "fecha",
            "mes",
            "estado",
            "campana",
            "total",
            "completado",
            "cliente_nuevo",
        ]
    ]

    detalle_ventas = items.loc[items["estado"].eq("Completado")].rename(
        columns={"_id": "pedido_id"}
    )[
        [
            "pedido_id",
            "mes",
            "region",
            "campana",
            "producto",
            "categoria",
            "cantidad",
            "precio_unitario",
            "monto",
        ]
    ]

    return documentos(pedidos_limpios), documentos(detalle_ventas), {
        "pedidos_entrada": len(pedidos_raw),
        "pedidos_duplicados_eliminados": len(pedidos_raw) - len(pedidos),
        "pedidos_limpios": len(pedidos_limpios),
        "items_completados": len(detalle_ventas),
        "regiones": regiones,
    }


def reemplazar_coleccion(coleccion, filas):
    coleccion.drop()
    if filas:
        coleccion.insert_many(filas)


def main():
    uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
    client = MongoClient(uri, serverSelectionTimeoutMS=10_000)
    try:
        client.admin.command("ping")
        origen = client["mercabox"]
        pedidos_limpios, detalle_ventas, resumen = transformar(
            list(origen["clientes"].find()),
            list(origen["productos"].find()),
            list(origen["pedidos"].find()),
        )

        destino = client["mercabox_analitica"]
        reemplazar_coleccion(destino["pedidos_limpios"], pedidos_limpios)
        reemplazar_coleccion(destino["detalle_ventas"], detalle_ventas)

        print("ETL terminado.")
        for nombre, cantidad in resumen.items():
            print(f"{nombre}: {cantidad}")
        print(f"mercabox_analitica.pedidos_limpios: {len(pedidos_limpios)} documentos")
        print(f"mercabox_analitica.detalle_ventas: {len(detalle_ventas)} documentos")
    finally:
        client.close()


if __name__ == "__main__":
    main()
