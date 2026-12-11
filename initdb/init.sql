-- =====================================================================
--  init.sql · Inventario informático Averiax
--  MariaDB lo ejecuta automáticamente SOLO la primera vez que arranca
--  (cuando el volumen db_data está vacío), dentro de la BD MARIADB_DATABASE.
-- =====================================================================

CREATE TABLE IF NOT EXISTS equipos (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    nombre      VARCHAR(100)  NOT NULL,
    tipo        VARCHAR(30)   NOT NULL,
    ubicacion   VARCHAR(100)  NOT NULL DEFAULT '',
    estado      VARCHAR(30)   NOT NULL DEFAULT 'Operativo',
    fecha_alta  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Datos de prueba
INSERT INTO equipos (nombre, tipo, ubicacion, estado) VALUES
    ('PC-Aula1-01',    'Sobremesa', 'Aula 1',      'Operativo'),
    ('PC-Aula1-02',    'Sobremesa', 'Aula 1',      'En reparación'),
    ('Portátil-Prof',  'Portátil',  'Departamento','Operativo'),
    ('SRV-Sauron',     'Servidor',  'OVHcloud',    'Operativo'),
    ('Switch-Planta1', 'Red',       'Rack planta 1','Operativo'),
    ('HP-LaserJet',    'Impresora', 'Secretaría',  'Baja');
