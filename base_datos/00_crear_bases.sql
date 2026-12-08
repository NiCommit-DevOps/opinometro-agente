-- Crea el usuario y las dos bases de datos, y luego sus tablas.
-- Se ejecuta una vez, con la cuenta administradora de PostgreSQL:
--
--   psql -h 127.0.0.1 -U postgres -f base_datos/00_crear_bases.sql
--
-- Pide primero la clave de postgres y después la que tendrá el usuario
-- "opinometro" (dos veces). Las claves no quedan escritas en ningún archivo.

\set ON_ERROR_STOP on
\encoding UTF8

SELECT 'CREATE ROLE opinometro LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'opinometro') \gexec

\echo 'Elige la clave del usuario "opinometro":'
\password opinometro

SELECT 'CREATE DATABASE opinometro OWNER opinometro'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'opinometro') \gexec

SELECT 'CREATE DATABASE opinometro_pruebas OWNER opinometro'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'opinometro_pruebas') \gexec

-- SET ROLE hace que las tablas pertenezcan a "opinometro" y no a "postgres".
\connect opinometro
SET ROLE opinometro;
\ir 01_tablas.sql

\connect opinometro_pruebas
SET ROLE opinometro;
\ir 01_tablas.sql

\echo 'Listo: bases opinometro y opinometro_pruebas creadas.'
