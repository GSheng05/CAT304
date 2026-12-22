-- Run once using psql as a database administrator in a fresh local installation.
-- Supply the OS users with matching names for local peer authentication.
\set ON_ERROR_STOP on
CREATE ROLE cg_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE ROLE cg_service LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE classguard OWNER cg_owner;
\connect classguard
REVOKE ALL ON DATABASE classguard FROM PUBLIC;
GRANT CONNECT ON DATABASE classguard TO cg_owner, cg_service;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE,CREATE ON SCHEMA public TO cg_owner;
