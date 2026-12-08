import sqlite3
from pathlib import Path

DB_PATH = Path("instance/calzados.db")
OUT_MD = Path("diagrama_bd.md")


def generar_mermaid():
    if not DB_PATH.exists():
        print(f"No se encontró la base de datos en: {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type='table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    )
    tablas = [fila[0] for fila in cursor.fetchall()]

    lineas = ["erDiagram"]
    relaciones = []

    for tabla in tablas:
        lineas.append(f"    {tabla} {{")
        cursor.execute(f"PRAGMA table_info({tabla})")
        columnas = cursor.fetchall()

        for col in columnas:
            # col: (cid, name, type, notnull, dflt_value, pk)
            nombre_col = col[1]
            tipo_col = (col[2] or "TEXT").upper().split("(")[0].strip()
            es_pk = col[5] > 0

            # Mermaid no admite espacios ni paréntesis complejos en tipos dentro de erDiagram
            tipo_limpio = "".join(c if c.isalnum() or c == "_" else "_" for c in tipo_col) or "TEXT"
            marca_pk = " PK" if es_pk else ""
            lineas.append(f"        {tipo_limpio} {nombre_col}{marca_pk}")

        lineas.append("    }")

        cursor.execute(f"PRAGMA foreign_key_list({tabla})")
        fks = cursor.fetchall()
        for fk in fks:
            # fk: (id, seq, table, from, to, on_update, on_delete, match)
            tabla_padre = fk[2]
            col_hija = fk[3]
            col_padre = fk[4]
            relaciones.append(
                f'    {tabla_padre} ||--o{{ {tabla} : "{col_hija} -> {col_padre}"'
            )

    if relaciones:
        lineas.append("")
        lineas.extend(sorted(set(relaciones)))

    conn.close()

    contenido_md = (
        "# Diagrama Entidad-Relación (`calzados.db`)\n\n"
        "```mermaid\n"
        + "\n".join(lineas)
        + "\n```\n"
    )

    OUT_MD.write_text(contenido_md, encoding="utf-8")
    print(f"Diagrama Mermaid generado correctamente en: {OUT_MD}")


if __name__ == "__main__":
    generar_mermaid()