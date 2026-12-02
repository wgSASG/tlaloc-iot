-- Base de datos de Tlaloc.
-- Se corre UNA vez desde MySQL Workbench (File > Open SQL Script > rayito) con el usuario root.
-- Se puede volver a correr sin borrar datos.

CREATE DATABASE IF NOT EXISTS tlaloc CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE tlaloc;

-- Una fila cada ~10 s con todo lo que mide el ESP32 (más lo que calcula el servidor).
CREATE TABLE IF NOT EXISTS lecturas (
  id          BIGINT AUTO_INCREMENT PRIMARY KEY,
  ts          DATETIME NOT NULL,
  t1_pct      FLOAT NULL, t2_pct FLOAT NULL, t3_pct FLOAT NULL,     -- nivel en %
  t1_l        FLOAT NULL, t2_l   FLOAT NULL, t3_l   FLOAT NULL,     -- litros (calculado)
  t1_cm       FLOAT NULL, t2_cm  FLOAT NULL, t3_cm  FLOAT NULL,     -- distancia HC-SR04
  ph_t1       FLOAT NULL, ph_t3  FLOAT NULL, ntu_t3 FLOAT NULL,
  f1_lmin     FLOAT NULL, f2_lmin FLOAT NULL,                        -- caudal: F1 = caída de T3 (lluvia), F2 = caída de T1 (servicio)
  f1_total_l  DOUBLE NULL, f2_total_l DOUBLE NULL,                   -- litros acumulados (no se reinician)
  p1 TINYINT NOT NULL DEFAULT 0, p2 TINYINT NOT NULL DEFAULT 0, p3 TINYINT NOT NULL DEFAULT 0,
  ntu_t1      FLOAT NULL,                                            -- turbidez SIMULADA de T1 (potenciómetro)
  INDEX idx_lecturas_ts (ts)
);

-- Migración 2026-11-27: si la tabla ya existía, agregar ntu_t1 (se puede correr varias veces)
SET @falta := (SELECT COUNT(*) = 0 FROM information_schema.COLUMNS
               WHERE TABLE_SCHEMA = 'tlaloc' AND TABLE_NAME = 'lecturas' AND COLUMN_NAME = 'ntu_t1');
SET @sql := IF(@falta, 'ALTER TABLE lecturas ADD COLUMN ntu_t1 FLOAT NULL', 'SELECT 1');
PREPARE paso FROM @sql; EXECUTE paso; DEALLOCATE PREPARE paso;

-- Cada vez que corre una bomba
CREATE TABLE IF NOT EXISTS bombeos (
  id           BIGINT AUTO_INCREMENT PRIMARY KEY,
  bomba        VARCHAR(4) NOT NULL,           -- p1 | p2 | p3
  inicio       DATETIME NOT NULL,
  fin          DATETIME NULL,
  litros       FLOAT NULL,
  origen       VARCHAR(20) NOT NULL,          -- manual | assisted | automatic | telegram | tap-<modo> (llave del jardín)
  motivo_fin   VARCHAR(40) NULL,              -- user | dry_run | full | max_time | interlock | ...
  INDEX idx_bombeos_inicio (inicio)
);

-- Evaluación de cada lote filtrado en T3
CREATE TABLE IF NOT EXISTS evaluaciones (
  id        BIGINT AUTO_INCREMENT PRIMARY KEY,
  ts        DATETIME NOT NULL,
  estado    VARCHAR(20) NOT NULL,             -- pending | meets | treatment | out | nodata
  ph        FLOAT NULL,
  ntu       FLOAT NULL,
  muestras  INT NOT NULL DEFAULT 0,
  INDEX idx_eval_ts (ts)
);

-- Bitácora de tratamiento (transferencias, evaluaciones, lluvias, lotes retenidos)
CREATE TABLE IF NOT EXISTS eventos (
  id      BIGINT AUTO_INCREMENT PRIMARY KEY,
  ts      DATETIME NOT NULL,
  tipo    VARCHAR(20) NOT NULL,               -- transfer | evaluation | rain | held | pump | mode | system | tap
  texto   VARCHAR(255) NOT NULL,
  fuente  VARCHAR(40) NOT NULL,               -- Rules | Control system | Level sensor | You | ...
  INDEX idx_eventos_ts (ts)
);

-- Alertas (sistema de control) y sugerencias (Lalo)
CREATE TABLE IF NOT EXISTS alertas (
  id          BIGINT AUTO_INCREMENT PRIMARY KEY,
  ts          DATETIME NOT NULL,
  clase       VARCHAR(12) NOT NULL,           -- alert | suggestion
  clave       VARCHAR(60) NOT NULL,           -- para no repetir la misma alerta
  prioridad   VARCHAR(8) NOT NULL,            -- high | low
  titulo      VARCHAR(120) NOT NULL,
  detalle     VARCHAR(400) NULL,
  que_paso    VARCHAR(200) NULL,
  variable    VARCHAR(80) NULL,
  revisar     VARCHAR(200) NULL,
  fuente      VARCHAR(12) NOT NULL,           -- control | lalo
  etiqueta    VARCHAR(12) NULL,               -- suspected | estimate
  estado      VARCHAR(12) NOT NULL DEFAULT 'active',   -- active | resolved | dismissed | accepted
  resuelta_ts DATETIME NULL,
  INDEX idx_alertas_estado (estado, ts)
);

-- Solicitudes que esperan tu OK (modo Assisted)
CREATE TABLE IF NOT EXISTS solicitudes (
  id       BIGINT AUTO_INCREMENT PRIMARY KEY,
  ts       DATETIME NOT NULL,
  bomba    VARCHAR(4) NOT NULL,
  litros   FLOAT NULL,
  titulo   VARCHAR(160) NOT NULL,
  detalle  VARCHAR(400) NOT NULL,
  expira   DATETIME NOT NULL,
  estado   VARCHAR(12) NOT NULL DEFAULT 'pending'    -- pending | authorized | declined | expired
);

-- Ajustes (modo, umbrales, metas, notificaciones)
CREATE TABLE IF NOT EXISTS ajustes (
  clave VARCHAR(40) PRIMARY KEY,
  valor VARCHAR(200) NOT NULL
);

-- Conversaciones con Lalo
CREATE TABLE IF NOT EXISTS chats (
  id     BIGINT AUTO_INCREMENT PRIMARY KEY,
  ts     DATETIME NOT NULL,
  titulo VARCHAR(120) NOT NULL
);
CREATE TABLE IF NOT EXISTS mensajes (
  id        BIGINT AUTO_INCREMENT PRIMARY KEY,
  chat_id   BIGINT NOT NULL,
  ts        DATETIME NOT NULL,
  rol       VARCHAR(8) NOT NULL,              -- user | lalo
  contenido TEXT NOT NULL,                    -- JSON de la respuesta
  INDEX idx_mensajes_chat (chat_id)
);

-- Chats de Telegram vinculados con el código de 6 dígitos
CREATE TABLE IF NOT EXISTS telegram (
  chat_id   BIGINT PRIMARY KEY,
  nombre    VARCHAR(80) NULL,
  ts        DATETIME NOT NULL
);

-- Vista rápida para revisar en Workbench: SELECT * FROM vista_ultimas LIMIT 30;
CREATE OR REPLACE VIEW vista_ultimas AS
SELECT ts, t1_pct, t2_pct, t3_pct, t1_l, t2_l, t3_l, ph_t1, ph_t3, ntu_t3, ntu_t1, f1_lmin, f2_lmin, p1, p2, p3
FROM lecturas ORDER BY ts DESC;

-- Usuario propio para el servidor (así no se usa root). La contraseña está también en servidor/config.py.
CREATE USER IF NOT EXISTS 'tlaloc'@'localhost' IDENTIFIED BY 'tlaloc_2026';
ALTER USER 'tlaloc'@'localhost' IDENTIFIED BY 'tlaloc_2026';   -- por si ya existía con otra contraseña
GRANT SELECT, INSERT, UPDATE, DELETE ON tlaloc.* TO 'tlaloc'@'localhost';
FLUSH PRIVILEGES;
