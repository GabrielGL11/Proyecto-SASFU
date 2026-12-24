-- Esquema de SASFU. {ID} lo reemplaza cada motor (SERIAL en PostgreSQL, AUTOINCREMENT en SQLite).
-- Las banderas de acción afirmativa son 1/0 (0 = no, 1 = sí).

CREATE TABLE IF NOT EXISTS registro_nacional (
    identificacion          VARCHAR(20) PRIMARY KEY,
    tipo                    VARCHAR(10) NOT NULL CHECK (tipo IN ('CEDULA', 'PASAPORTE')),
    nombres                 VARCHAR(100) NOT NULL,
    apellidos               VARCHAR(100) NOT NULL,
    fecha_nacimiento        DATE NOT NULL,
    pais                    VARCHAR(60) NOT NULL,
    nacionalidad            VARCHAR(60) NOT NULL,
    nota_grado              NUMERIC(4,2) NOT NULL CHECK (nota_grado BETWEEN 0 AND 10),
    condicion_socioeconomica SMALLINT NOT NULL DEFAULT 0 CHECK (condicion_socioeconomica IN (0,1)),
    ruralidad               SMALLINT NOT NULL DEFAULT 0 CHECK (ruralidad IN (0,1)),
    territorialidad         SMALLINT NOT NULL DEFAULT 0 CHECK (territorialidad IN (0,1)),
    pueblos_nacionalidades  SMALLINT NOT NULL DEFAULT 0 CHECK (pueblos_nacionalidades IN (0,1)),
    discapacidad            SMALLINT NOT NULL DEFAULT 0 CHECK (discapacidad IN (0,1)),
    bono_jgl                SMALLINT NOT NULL DEFAULT 0 CHECK (bono_jgl IN (0,1)),
    victima_violencia       SMALLINT NOT NULL DEFAULT 0 CHECK (victima_violencia IN (0,1)),
    migrante_retornado      SMALLINT NOT NULL DEFAULT 0 CHECK (migrante_retornado IN (0,1)),
    femicidio               SMALLINT NOT NULL DEFAULT 0 CHECK (femicidio IN (0,1)),
    enfermedad_catastrofica SMALLINT NOT NULL DEFAULT 0 CHECK (enfermedad_catastrofica IN (0,1)),
    casa_acogida            SMALLINT NOT NULL DEFAULT 0 CHECK (casa_acogida IN (0,1))
);

CREATE TABLE IF NOT EXISTS proceso (
    codigo                  VARCHAR(10) PRIMARY KEY,          -- p. ej. 2026-2
    inscripcion_inicio      DATE NOT NULL,
    inscripcion_fin         DATE NOT NULL,
    evaluacion_inicio       DATE NOT NULL,
    evaluacion_fin          DATE NOT NULL,
    resultados_publicados   SMALLINT NOT NULL DEFAULT 0 CHECK (resultados_publicados IN (0,1)),
    habilitado              SMALLINT NOT NULL DEFAULT 0 CHECK (habilitado IN (0,1)),         -- el admin abre el proceso a los aspirantes
    simulador_activo        SMALLINT NOT NULL DEFAULT 0 CHECK (simulador_activo IN (0,1))    -- examen simulado dentro de la app (opcional)
);

CREATE TABLE IF NOT EXISTS cuenta (
    usuario                 VARCHAR(30) PRIMARY KEY,          -- identificación del aspirante o nombre del admin
    rol                     VARCHAR(15) NOT NULL CHECK (rol IN ('ASPIRANTE', 'ADMINISTRADOR')),
    hash_contrasena         VARCHAR(200) NOT NULL,
    debe_cambiar            SMALLINT NOT NULL DEFAULT 1 CHECK (debe_cambiar IN (0,1)),
    creada                  TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS inscripcion (
    id                      {ID},
    identificacion          VARCHAR(20) NOT NULL REFERENCES registro_nacional(identificacion),
    proceso                 VARCHAR(10) NOT NULL REFERENCES proceso(codigo),
    facultad                VARCHAR(100) NOT NULL,
    carrera                 VARCHAR(100) NOT NULL,
    sede                    VARCHAR(60) NOT NULL,
    fecha                   TIMESTAMP NOT NULL,
    UNIQUE (identificacion, proceso)
);

CREATE TABLE IF NOT EXISTS pregunta (
    id                      {ID},
    materia                 VARCHAR(15) NOT NULL,
    enunciado               VARCHAR(600) NOT NULL,
    opcion_a                VARCHAR(300) NOT NULL,
    opcion_b                VARCHAR(300) NOT NULL,
    opcion_c                VARCHAR(300) NOT NULL,
    opcion_d                VARCHAR(300) NOT NULL,
    correcta                SMALLINT NOT NULL CHECK (correcta BETWEEN 0 AND 3),
    activa                  SMALLINT NOT NULL DEFAULT 1 CHECK (activa IN (0,1)),
    UNIQUE (materia, enunciado)
);

CREATE TABLE IF NOT EXISTS intento_examen (
    id                      {ID},
    identificacion          VARCHAR(20) NOT NULL REFERENCES registro_nacional(identificacion),
    proceso                 VARCHAR(10) NOT NULL REFERENCES proceso(codigo),
    area                    VARCHAR(30) NOT NULL,
    estado                  VARCHAR(10) NOT NULL CHECK (estado IN ('EN_CURSO', 'RENDIDO')),
    iniciado                TIMESTAMP NOT NULL,
    finalizado              TIMESTAMP,
    nota                    NUMERIC(6,2),                      -- sobre 1000, se guarda al terminar
    UNIQUE (identificacion, proceso)
);

CREATE TABLE IF NOT EXISTS intento_pregunta (
    id                      {ID},
    intento_id              INTEGER NOT NULL REFERENCES intento_examen(id),
    pregunta_id             INTEGER NOT NULL REFERENCES pregunta(id),
    orden                   SMALLINT NOT NULL,
    orden_opciones          VARCHAR(7) NOT NULL,               -- permutación de las 4 opciones, p. ej. 2,0,3,1
    puntos                  NUMERIC(5,2) NOT NULL,
    respuesta               SMALLINT CHECK (respuesta BETWEEN 0 AND 3),   -- opción mostrada elegida
    UNIQUE (intento_id, orden)
);

CREATE TABLE IF NOT EXISTS config_puntaje (
    proceso                 VARCHAR(10) PRIMARY KEY REFERENCES proceso(codigo),
    peso_examen             NUMERIC(4,3) NOT NULL CHECK (peso_examen BETWEEN 0 AND 1),
    peso_grado              NUMERIC(4,3) NOT NULL CHECK (peso_grado BETWEEN 0 AND 1),
    tope_vulnerabilidad     NUMERIC(5,2) NOT NULL CHECK (tope_vulnerabilidad >= 0)
);

CREATE TABLE IF NOT EXISTS config_puntos (
    proceso                 VARCHAR(10) NOT NULL REFERENCES proceso(codigo),
    condicion               VARCHAR(30) NOT NULL,
    puntos                  NUMERIC(5,2) NOT NULL CHECK (puntos >= 0),
    PRIMARY KEY (proceso, condicion)
);

CREATE TABLE IF NOT EXISTS config_auditoria (
    id                      {ID},
    proceso                 VARCHAR(10) NOT NULL,
    usuario                 VARCHAR(30) NOT NULL,
    campo                   VARCHAR(50) NOT NULL,
    anterior                VARCHAR(30),
    nuevo                   VARCHAR(30) NOT NULL,
    fecha                   TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS resultado_final (
    identificacion          VARCHAR(20) NOT NULL REFERENCES registro_nacional(identificacion),
    proceso                 VARCHAR(10) NOT NULL REFERENCES proceso(codigo),
    nota_examen             NUMERIC(6,2) NOT NULL,
    nota_grado              NUMERIC(6,2) NOT NULL,             -- nota de grado llevada a escala 1000
    puntos_accion_afirmativa NUMERIC(6,2) NOT NULL,
    nota_final              NUMERIC(7,2) NOT NULL,
    condiciones             VARCHAR(400) NOT NULL DEFAULT '',
    publicada               TIMESTAMP NOT NULL,
    PRIMARY KEY (identificacion, proceso)
);

-- Nota del examen registrada (viene de un archivo de la plataforma de evaluación o del simulador)
CREATE TABLE IF NOT EXISTS nota_examen (
    identificacion          VARCHAR(20) NOT NULL REFERENCES registro_nacional(identificacion),
    proceso                 VARCHAR(10) NOT NULL REFERENCES proceso(codigo),
    nota                    NUMERIC(6,2) NOT NULL CHECK (nota BETWEEN 0 AND 1000),
    origen                  VARCHAR(12) NOT NULL CHECK (origen IN ('IMPORTACION', 'SIMULADOR')),
    registrada              TIMESTAMP NOT NULL,
    PRIMARY KEY (identificacion, proceso)
);

-- Datos que el aspirante puede corregir/completar; el registro original no se modifica
CREATE TABLE IF NOT EXISTS perfil_aspirante (
    identificacion          VARCHAR(20) PRIMARY KEY REFERENCES registro_nacional(identificacion),
    nombres                 VARCHAR(100),
    apellidos               VARCHAR(100),
    correo                  VARCHAR(120),
    telefono                VARCHAR(10),
    actualizado             TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS perfil_cambio (
    id                      {ID},
    identificacion          VARCHAR(20) NOT NULL,
    campo                   VARCHAR(20) NOT NULL,
    anterior                VARCHAR(120),
    nuevo                   VARCHAR(120),
    fecha                   TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS reporte_dato (
    id                      {ID},
    identificacion          VARCHAR(20) NOT NULL REFERENCES registro_nacional(identificacion),
    campo                   VARCHAR(30) NOT NULL,
    detalle                 VARCHAR(400) NOT NULL,
    fecha                   TIMESTAMP NOT NULL,
    atendido                SMALLINT NOT NULL DEFAULT 0 CHECK (atendido IN (0,1))
);
