"""Acceso a la base de datos: MySQL y, si no responde, SQLite para poder probar.

Todas las consultas usan %s como marcador; para SQLite se cambia a ?.
"""
import datetime as dt
import os
import re
import sqlite3
import threading

import config

AQUI = os.path.dirname(os.path.abspath(__file__))


def _sqlite_ddl():
    """Convierte schema.sql (MySQL) a sentencias que entiende SQLite."""
    texto = open(os.path.join(AQUI, "schema.sql"), encoding="utf-8").read()
    texto = re.sub(r"--[^\n]*", "", texto)
    salida = []
    for st in texto.split(";"):
        st = st.strip()
        if not st.upper().startswith("CREATE TABLE"):
            continue
        st = st.replace("BIGINT AUTO_INCREMENT PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
        st = re.sub(r",\s*INDEX [^\n]*?\([^)]*\)", "", st)
        salida.append(st)
    return salida


def _a_fecha(b):
    s = b.decode()
    for f in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(s, f)
        except ValueError:
            pass
    return s


sqlite3.register_adapter(dt.datetime, lambda d: d.strftime("%Y-%m-%d %H:%M:%S"))
sqlite3.register_converter("DATETIME", _a_fecha)


class BD:
    def __init__(self):
        self.lock = threading.RLock()
        self.tipo = None
        self.cx = None
        self._conectar()

    def _conectar(self):
        try:
            import mysql.connector
            self.cx = mysql.connector.connect(**config.MYSQL, autocommit=True)
            self.tipo = "mysql"
        except Exception as e:  # noqa: BLE001
            if not config.SQLITE_SI_FALLA_MYSQL:
                raise
            self.error_mysql = str(e)
            ruta = os.path.join(AQUI, config.SQLITE_ARCHIVO)
            self.cx = sqlite3.connect(ruta, check_same_thread=False, detect_types=sqlite3.PARSE_DECLTYPES,
                                      isolation_level=None)
            self.cx.row_factory = sqlite3.Row
            for st in _sqlite_ddl():
                self.cx.execute(st)
            self.tipo = "sqlite"
            # columnas nuevas en archivos de prueba viejos (en MySQL lo hace schema.sql)
            if not self.tiene_columna("lecturas", "ntu_t1"):
                self.cx.execute("ALTER TABLE lecturas ADD COLUMN ntu_t1 FLOAT NULL")

    def tiene_columna(self, tabla, columna):
        if self.tipo == "sqlite":
            return any(r["name"] == columna for r in self.filas(f"PRAGMA table_info({tabla})"))
        return bool(self.fila("SELECT COUNT(*) AS n FROM information_schema.COLUMNS"
                              " WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s",
                              (config.MYSQL["database"], tabla, columna))["n"])

    def descripcion(self):
        if self.tipo == "mysql":
            return f"MySQL · base {config.MYSQL['database']}"
        return f"SQLite de prueba ({config.SQLITE_ARCHIVO}) · MySQL no respondió: {self.error_mysql}"

    def corta(self):
        return f"MySQL · database {config.MYSQL['database']}" if self.tipo == "mysql" else "Test database (SQLite) · MySQL not connected yet"

    def _sql(self, sql):
        return sql.replace("%s", "?") if self.tipo == "sqlite" else sql

    def ejecutar(self, sql, params=()):
        """INSERT/UPDATE/DELETE. Devuelve el id insertado (o filas afectadas)."""
        with self.lock:
            if self.tipo == "mysql":
                try:
                    self.cx.ping(reconnect=True, attempts=2, delay=1)
                except Exception:  # noqa: BLE001
                    pass
                cur = self.cx.cursor()
                cur.execute(sql, params)
                rid = cur.lastrowid or cur.rowcount
                cur.close()
                return rid
            cur = self.cx.execute(self._sql(sql), params)
            return cur.lastrowid or cur.rowcount

    def filas(self, sql, params=()):
        with self.lock:
            if self.tipo == "mysql":
                try:
                    self.cx.ping(reconnect=True, attempts=2, delay=1)
                except Exception:  # noqa: BLE001
                    pass
                cur = self.cx.cursor(dictionary=True)
                cur.execute(sql, params)
                r = cur.fetchall()
                cur.close()
                return r
            return [dict(x) for x in self.cx.execute(self._sql(sql), params).fetchall()]

    def fila(self, sql, params=()):
        r = self.filas(sql, params)
        return r[0] if r else None

    # ---- ajustes (clave/valor) ----
    def ajuste(self, clave, defecto=None):
        r = self.fila("SELECT valor FROM ajustes WHERE clave=%s", (clave,))
        return r["valor"] if r else defecto

    def guardar_ajuste(self, clave, valor):
        # No usar lo que devuelve ejecutar(): en SQLite un UPDATE sin filas devuelve el último id insertado
        if self.fila("SELECT clave FROM ajustes WHERE clave=%s", (clave,)):
            self.ejecutar("UPDATE ajustes SET valor=%s WHERE clave=%s", (str(valor), clave))
        else:
            self.ejecutar("INSERT INTO ajustes (clave, valor) VALUES (%s, %s)", (clave, str(valor)))
