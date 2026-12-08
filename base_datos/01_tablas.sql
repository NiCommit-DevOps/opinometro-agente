-- Tablas del proyecto: un esquema por servicio.
-- Se puede ejecutar varias veces: solo crea lo que falta.

\set ON_ERROR_STOP on
\encoding UTF8
SET client_min_messages = warning;

BEGIN;

-- ===================================================================== --
-- Esquema backend: usuarios, casos y compensaciones
-- ===================================================================== --
CREATE SCHEMA IF NOT EXISTS backend;

CREATE TABLE IF NOT EXISTS backend.usuario (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre      VARCHAR(100) NOT NULL,
    correo      VARCHAR(150) NOT NULL UNIQUE CHECK (correo = lower(correo)),
    clave_hash  VARCHAR(255) NOT NULL,
    rol         VARCHAR(20)  NOT NULL CHECK (rol IN ('ADMIN', 'RECEPCIONISTA'))
);

CREATE TABLE IF NOT EXISTS backend.caso (
    id              INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo_reserva  VARCHAR(20)   NOT NULL CHECK (codigo_reserva ~ '^R-[0-9]+$'),
    resena          VARCHAR(2000) NOT NULL,
    sentimiento     VARCHAR(10)   NOT NULL CHECK (sentimiento IN ('Positivo', 'Negativo')),
    probabilidad    NUMERIC(5, 4) NOT NULL CHECK (probabilidad BETWEEN 0 AND 1),
    resumen         VARCHAR(500)  NOT NULL,
    creado_por      INTEGER       NOT NULL REFERENCES backend.usuario (id),
    creado_en       TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS backend.compensacion (
    id            INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- UNIQUE: un caso no puede recibir dos descuentos.
    caso_id       INTEGER      NOT NULL UNIQUE REFERENCES backend.caso (id),
    porcentaje    INTEGER      NOT NULL CHECK (porcentaje BETWEEN 5 AND 20),
    motivo        VARCHAR(500) NOT NULL,
    aprobado_por  INTEGER      NOT NULL REFERENCES backend.usuario (id),
    creado_en     TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ===================================================================== --
-- Esquema agente: conversaciones, trazas y aprobaciones
-- usuario_id, decidido_por y caso_id no son claves foráneas: pertenecen
-- al backend, y el agente solo accede a esos datos por su API.
-- ===================================================================== --
CREATE SCHEMA IF NOT EXISTS agente;

CREATE TABLE IF NOT EXISTS agente.conversacion (
    id             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id     INTEGER     NOT NULL,
    historial      JSONB       NOT NULL DEFAULT '[]',
    clasificacion  JSONB,
    caso_id        INTEGER,
    creada_en      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agente.ejecucion (
    id               INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversacion_id  INTEGER        NOT NULL REFERENCES agente.conversacion (id),
    mensaje          TEXT           NOT NULL,
    ruta             VARCHAR(30),
    confianza_ruta   NUMERIC(4, 3),
    estado           VARCHAR(30)    NOT NULL DEFAULT 'EN_PROCESO' CHECK (estado IN (
                         'EN_PROCESO', 'RESPONDIDO', 'FALTA_INFORMACION', 'FUERA_DE_ALCANCE',
                         'REVISION_HUMANA', 'PENDIENTE_APROBACION', 'ERROR_PREDICCION', 'ERROR_AGENTE')),
    respuesta        TEXT,
    tokens_entrada   INTEGER        NOT NULL DEFAULT 0,
    tokens_salida    INTEGER        NOT NULL DEFAULT 0,
    costo_usd        NUMERIC(10, 6) NOT NULL DEFAULT 0,
    creada_en        TIMESTAMPTZ    NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_ejecucion_conversacion ON agente.ejecucion (conversacion_id);

CREATE TABLE IF NOT EXISTS agente.paso (
    id            INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ejecucion_id  INTEGER     NOT NULL REFERENCES agente.ejecucion (id),
    orden         INTEGER     NOT NULL,
    tipo          VARCHAR(20) NOT NULL CHECK (tipo IN (
                      'RUTA', 'HERRAMIENTA', 'PAUSA', 'DECISION_HUMANA', 'ERROR')),
    nombre        VARCHAR(60) NOT NULL,
    nivel         VARCHAR(15) CHECK (nivel IN ('AUTOMATICO', 'NOTIFICAR', 'APROBAR')),
    entrada       JSONB,
    resultado     JSONB,
    duracion_ms   INTEGER,
    creado_en     TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (ejecucion_id, orden)
);

CREATE TABLE IF NOT EXISTS agente.aprobacion (
    id                INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversacion_id   INTEGER     NOT NULL REFERENCES agente.conversacion (id),
    ejecucion_id      INTEGER     NOT NULL REFERENCES agente.ejecucion (id),
    caso_id           INTEGER     NOT NULL,
    accion            JSONB       NOT NULL,
    contexto          JSONB       NOT NULL,
    punto_de_control  JSONB       NOT NULL,
    estado            VARCHAR(15) NOT NULL DEFAULT 'PENDIENTE' CHECK (estado IN (
                          'PENDIENTE', 'APROBADA', 'CORREGIDA', 'RECHAZADA')),
    decidido_por      INTEGER,
    motivo            VARCHAR(500),
    decidido_en       TIMESTAMPTZ,
    -- Si está decidida, debe saberse quién y cuándo; si está pendiente, no.
    CHECK ((estado = 'PENDIENTE') = (decidido_por IS NULL)),
    CHECK ((estado = 'PENDIENTE') = (decidido_en IS NULL))
);

-- Una conversación no puede tener dos aprobaciones pendientes a la vez.
CREATE UNIQUE INDEX IF NOT EXISTS ux_aprobacion_pendiente
    ON agente.aprobacion (conversacion_id) WHERE estado = 'PENDIENTE';

COMMIT;
