import json

import pytest

from sasfu.errores import ErrorSASFU, PermisoDenegado
from tests.ayudas import DIA_EVAL, aspirante_listo, identificacion, preparar_app


@pytest.fixture
def mundo(bd):
    app, reloj, admin = preparar_app(bd)
    a1, a2 = aspirante_listo(app, 1), aspirante_listo(app, 2, "Artes")
    reloj.t = DIA_EVAL
    return app, admin, a1, a2


def test_importar_csv_registra_y_reporta_errores(mundo, tmp_path):
    app, admin, a1, a2 = mundo
    f = tmp_path / "moodle.csv"
    f.write_text("Cédula,Calificación\n" f"{a1.usuario},812.5\n" f"{a2.usuario},640,5\n".replace("640,5", '"640,5"')
                 + f"{identificacion(9)},700\n" "1713175072,500\n" f"{a1.usuario}x,abc\n", encoding="utf-8")
    res = app.notas.importar(admin, f)
    assert res.registradas == 2 and len(res.errores) == 3
    assert any("no está inscrito" in e for e in res.errores) and any("verificador" in e for e in res.errores)
    assert app.notas.nota_de(a1) == 812.5 and app.notas.nota_de(a2) == 640.5       # coma decimal aceptada


def test_importar_json_y_reemplazo_de_notas(mundo, tmp_path):
    app, admin, a1, _ = mundo
    f = tmp_path / "notas.json"
    f.write_text(json.dumps({"notas": [{"identificacion": a1.usuario, "nota": 500}]}), encoding="utf-8")
    assert app.notas.importar(admin, f).registradas == 1
    f.write_text(json.dumps([{"identificacion": a1.usuario, "nota": 900}]), encoding="utf-8")
    res = app.notas.importar(admin, f)
    assert (res.registradas, res.actualizadas) == (0, 1) and app.notas.nota_de(a1) == 900


def test_importar_excel(mundo, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    app, admin, a1, _ = mundo
    libro = openpyxl.Workbook()
    libro.active.append(["identificacion", "nota"])
    libro.active.append([a1.usuario, 777])
    f = tmp_path / "notas.xlsx"
    libro.save(f)
    assert app.notas.importar(admin, f).registradas == 1 and app.notas.nota_de(a1) == 777


def test_archivo_invalido_y_permisos(mundo, tmp_path):
    app, admin, a1, _ = mundo
    f = tmp_path / "malo.csv"
    f.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ErrorSASFU, match="columnas"):
        app.notas.importar(admin, f)
    with pytest.raises(ErrorSASFU, match="Formato no soportado"):
        app.notas.importar(admin, tmp_path / "notas.txt")
    with pytest.raises(PermisoDenegado):
        app.notas.importar(a1, f)
    with pytest.raises(ErrorSASFU, match="entre 0 y 1000"):
        app.notas.registrar(a1.usuario, 1001, "IMPORTACION")


def test_nota_visible_al_registrarse_y_publicacion_usa_notas_importadas(mundo, tmp_path):
    app, admin, a1, a2 = mundo
    assert app.notas.nota_de(a1) is None
    f = tmp_path / "n.csv"
    f.write_text(f"identificacion,nota\n{a1.usuario},667\n", encoding="utf-8")
    app.notas.importar(admin, f)
    assert app.notas.nota_de(a1) == 667
    app.resultados.cerrar_evaluacion(admin)
    assert app.resultados.publicar(admin) == 1                          # a2 no tiene nota: sin resultado
    assert app.resultados.mi_resultado(a2) is None
    r = app.resultados.mi_resultado(a1)
    assert r.nota_examen == 667 and r.nota_grado == pytest.approx(a1.registro.nota_grado * 100)
    with pytest.raises(ErrorSASFU, match="ya fueron publicados"):
        app.notas.registrar(a1.usuario, 100, "IMPORTACION")             # nada cambia tras publicar
