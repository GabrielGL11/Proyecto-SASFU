# SASFU — Sistema de inscripción y evaluación de aspirantes (proceso tipo ULEAM)

Proyecto de **Programación Orientada a Objetos** (Python). Modela la parte del proceso de admisión que llega hasta la **nota**:
Registro Nacional → ingreso del aspirante → inscripción → nota del examen → nota final.
No asigna cupos ni maneja rondas de postulación (eso queda fuera del alcance).

## Qué hace

| Paso | Descripción |
|---|---|
| Registro Nacional (simulado) | Tabla **interna** con 300 personas **inventadas** (`data/registro_nacional.csv`): cédula o pasaporte, fecha de nacimiento, país, nacionalidad, nota de grado y 11 banderas de acción afirmativa en 1/0. La carga el administrador; el aspirante nunca ve esa tabla. |
| Preparación (administrador) | Lista de pasos: cargar registro → cronograma → (revisar porcentajes) → (simulador opcional) → **habilitar el proceso**. Mientras no se habilite, ningún aspirante puede entrar. |
| Cuentas | **No se crean cuentas por carga masiva.** Si la persona consta en el registro, la cuenta se **activa sola en su primer ingreso** (usuario = contraseña = identificación) y se obliga a cambiar la contraseña. Si no consta, no entra. Contraseñas con PBKDF2 y sal. |
| Mis datos | El aspirante puede corregir solo **nombres, apellidos, correo y teléfono** (cada cambio queda auditado). Debe dejar **al menos un contacto** (correo o teléfono). Para lo demás (identificación, nacimiento, nacionalidad, nota de grado, acciones afirmativas) usa **"Reportar dato incorrecto"**, que llega al administrador. |
| Cédula | `Cedula` valida 10 dígitos, provincia 01–24 o 30, tercer dígito 0–5 y dígito verificador (módulo 10). `Pasaporte` para extranjeros. |
| Inscripción | Facultad, carrera y sede; solo en fase de inscripción, con el proceso habilitado y con contacto registrado. |
| Nota del examen | En el proceso real el examen se toma en otra plataforma (Moodle). **El administrador carga las notas desde un archivo CSV, JSON o Excel** (`identificacion`, `nota` sobre 1000); el sistema valida que la persona esté inscrita y reporta fila por fila los errores. El aspirante ve su nota al registrarse. |
| Simulador de examen (opcional) | Módulo que el administrador puede **activar** si quiere: 80 preguntas sorteadas del banco (10 verbal + 10 numérico + 2 materias de 30 según el área), 120 min. Si está apagado, el aspirante ni ve la pestaña Examen. |
| Nota final | `(nota de grado ×100) × peso_grado + examen × peso_examen + puntos de acción afirmativa`. El administrador **edita** pesos, puntos y tope; cada cambio queda auditado y todo se **bloquea al publicar**. El aspirante ve su nota final solo tras la publicación. |

## Cómo ejecutarlo

```bash
pip install -r requirements.txt
python -m scripts.preparar_demo        # crea la base vacía (SQLite por defecto) y la cuenta del administrador
python main.py                          # consola
python main.py grafica                  # interfaz Tkinter
python -m pytest -q                     # pruebas
```

- **Administrador de la demo:** usuario `admin`, contraseña inicial `Admin2026` (el sistema obliga a cambiarla). Es solo para demostración.
- **Flujo de demostración:**
  1. Ingrese como `admin` y siga la pestaña **Proceso**: cargue `data/registro_nacional.csv`, defina el cronograma (p. ej. código `2026-2`) y pulse **Habilitar**.
  2. Ingrese como aspirante con una identificación del registro (p. ej. `1746786365`, o `0334913209` que tiene 3 acciones afirmativas): usuario y contraseña = la identificación; cambie la contraseña y registre un contacto.
  3. El aspirante se inscribe. Para el examen: el admin carga un archivo de notas (por ejemplo `identificacion,nota` con `800`) o activa el simulador (y carga `data/banco_preguntas.csv`).
  4. El admin **cierra la evaluación** (con la fecha dentro de la fase de evaluación o después) y **publica**; el aspirante ve su nota final.
- Formato del archivo de notas: columnas `identificacion` y `nota` (acepta coma decimal). JSON: lista de objetos con esas claves. Excel (`.xlsx`) requiere `openpyxl`.
- Si ya tenía un `sasfu.db` de la versión anterior, **bórrelo**: el esquema cambió y no se migra solo.

### PostgreSQL

```bash
createdb sasfu
export SASFU_DB=postgres
export SASFU_PG_DSN="dbname=sasfu user=postgres password=SU_CLAVE host=localhost"   # PowerShell: $env:SASFU_DB="postgres"
python -m scripts.preparar_demo && python main.py grafica
```
Con `SASFU_DB=sqlite` (por defecto) se usa el archivo `sasfu.db`. El esquema está en `sql/schema.sql`. Para correr las pruebas también en PostgreSQL defina `SASFU_PG_DSN` (borra y recrea el esquema `public` de esa base; use una base de pruebas).

## Arquitectura (por capas, con MVC)

```
Vista (consola | Tkinter)  →  Controlador  →  Servicios  →  Dominio
                                                   ↓
                                    Repositorios (interfaces) → BaseDatos (SQLite | PostgreSQL)
```
La raíz de composición (`sasfu/aplicacion.py`) es el único lugar donde se eligen las clases concretas y se inyectan.

Diagramas: `docs/uml_dominio.png`, `docs/uml_capas.png` (fuentes `.mmd`) y `docs/er_base_datos.png`.

## Temas de POO aplicados

| Tema | Dónde |
|---|---|
| Clases, objetos, encapsulación, propiedades | `RegistroCiudadano.edad()` (calculada, no guardada), `Identificacion` inmutable con `__slots__` |
| Constructores y "sobrecarga" | `crear_identificacion` con `functools.singledispatch` (str, int, Identificacion) |
| Herencia y polimorfismo | `Identificacion → Cedula/Pasaporte`; `Usuario → Aspirante/Administrador` (cada rol define sus permisos) |
| Clases abstractas e interfaces (ABC) | `Identificacion`, `Usuario`, `Hasheador`, `EstructuraExamen`, `LectorNotas`, `EstadoIntento`, `Vista`, `BaseDatos` y todas las interfaces `Repositorio*` |
| Inyección de dependencias / DIP | Los servicios reciben repositorios y `Hasheador` por constructor; `Aplicacion` los ensambla |
| SOLID | S: un servicio por responsabilidad · O: nuevas estructuras de examen, motores de BD o vistas sin tocar lo existente · L: toda subclase respeta el contrato de su base · I: interfaces pequeñas por repositorio · D: dominio y servicios no conocen SQL |
| Patrones creacionales | Factory Method (`FabricaBaseDatos`, `FabricaEstructura`, `FabricaLectorNotas`, `crear_identificacion`) |
| Patrones estructurales | Repository; Composition Root (`Aplicacion`) |
| Patrones de comportamiento | Strategy (`EstructuraExamen`, `LectorNotas` CSV/JSON/Excel), State (`IntentoExamen`: EN_CURSO/RENDIDO), Chain of Responsibility (`Validador` en la inscripción: proceso abierto → contacto completo → carrera y sede → no inscrito) |
| UML de clases | `docs/` |
| Arquitectura por capas y MVC | `vistas/`, `controladores/`, `servicios/`, `dominio/`, `persistencia/` |

## Estructura

```
sasfu/dominio  sasfu/persistencia  sasfu/servicios  sasfu/controladores  sasfu/vistas
sql/schema.sql  data/ (registro, banco, catálogo)  scripts/  tests/  docs/
legacy/   código y ejercicios de las versiones anteriores, conservados solo como referencia
```

## Decisiones y supuestos a revisar

- **Puntos y topes** por defecto: socioeconómica 15, ruralidad 5, territorialidad 10, pueblos y nacionalidades 10, 5 por cada condición de vulnerabilidad (tope 35 en ese bloque). Son editables por el administrador y salen del instructivo y el Acuerdo SENESCYT 2024-0055-AC. No se aplica un tope a la nota total.
- **Área de cada facultad** (`data/areas_facultad.json`): Artes y Formación Técnica y Tecnológica se asignaron a Lengua/Historia por no tener fila propia en la tabla de materias; confirmar con la normativa y editar el archivo si corresponde.
- **Banco de preguntas:** 300 preguntas de ejemplo, redactadas para este proyecto (no son de ninguna prueba oficial). Se pueden cargar más desde CSV. Si una materia tiene menos preguntas que las pedidas, el examen usa las disponibles y la nota se reescala a 1000.
- **Examen:** el camino principal es cargar las notas desde archivo; el simulador es opcional y no se necesita para el flujo completo.
- **Reportes de datos:** el aviso del aspirante queda en una lista para el administrador; el sistema no modifica por sí solo datos del registro.
- Los datos del Registro Nacional son **inventados**; cualquier coincidencia con una persona real es casual.
- Fuera de alcance: asignación de cupos, rondas, aceptación de cupo, matrícula, asignación de aulas y horarios, rol de Soporte.
