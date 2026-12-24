from datetime import date

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.ciudadano import RegistroCiudadano
from sasfu.dominio.identificacion import Cedula, crear_identificacion
from sasfu.persistencia.repositorio_registro import RepositorioRegistroSQL
from sasfu.servicios.importador_registro import ImportadorRegistroCSV
from tests.ayudas import CSV, identificacion


def test_importar_csv_y_buscar(bd):
    repo = RepositorioRegistroSQL(bd)
    res = ImportadorRegistroCSV(repo).importar(CSV)
    assert res.registradas == 300 == repo.contar() and not res.errores
    r = repo.buscar(crear_identificacion(identificacion(1)))
    assert r is not None and 0 <= r.nota_grado <= 10 and r.edad() >= 15
    assert ImportadorRegistroCSV(repo).importar(CSV).actualizadas == 300       # recargar actualiza, no duplica


def test_importar_reporta_filas_malas_sin_detener_la_carga(bd, tmp_path):
    lineas = CSV.read_text(encoding="utf-8").splitlines()
    cab, buenas = lineas[0], lineas[1:4]
    malas = ["1713175072," + buenas[0].split(",", 1)[1],                         # dígito verificador incorrecto
             buenas[0].replace(buenas[0].split(",")[0], "0102030405", 1)]        # cédula inválida
    archivo = tmp_path / "reg.csv"
    archivo.write_text("\n".join([cab] + buenas[:2] + malas + buenas[2:]) + "\n", encoding="utf-8")
    res = ImportadorRegistroCSV(RepositorioRegistroSQL(bd)).importar(archivo)
    assert res.registradas == 3 and len(res.errores) == 2


def test_guardar_actualiza_y_banderas_1_0(bd):
    repo = RepositorioRegistroSQL(bd)
    ident = Cedula("1713175071")
    base = dict(identificacion=ident, nombres="Prueba", apellidos="Inventada",
                fecha_nacimiento=date(2007, 5, 20), pais="Ecuador", nacionalidad="Ecuatoriana", nota_grado=9.03)
    repo.guardar(RegistroCiudadano(**base, banderas={AccionAfirmativa.RURALIDAD: 1}))
    repo.guardar(RegistroCiudadano(**{**base, "nota_grado": 8.5},
                                   banderas={AccionAfirmativa.RURALIDAD: 1, AccionAfirmativa.DISCAPACIDAD: 1}))
    r = repo.buscar(ident)
    assert repo.contar() == 1 and r.nota_grado == 8.5
    assert r.condiciones() == [AccionAfirmativa.RURALIDAD, AccionAfirmativa.DISCAPACIDAD]
    assert r.edad(date(2026, 5, 19)) == 18 and r.edad(date(2026, 5, 20)) == 19
