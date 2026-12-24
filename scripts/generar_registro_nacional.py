"""Genera data/registro_nacional.csv con personas INVENTADAS (cédulas con dígito verificador válido).

Uso:  python -m scripts.generar_registro_nacional [cantidad] [semilla]
"""
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.identificacion import PROVINCIAS, Cedula

NOMBRES = ["Luis", "María", "Carlos", "Ana", "José", "Lucía", "Andrés", "Daniela", "Mateo", "Valeria",
           "Diego", "Camila", "Jorge", "Paula", "Kevin", "Génesis", "Bryan", "Michelle", "Josué", "Nayeli",
           "Pedro", "Karla", "Sebastián", "Fernanda", "Joel", "Doménica", "Ismael", "Ariana"]
APELLIDOS = ["Zambrano", "Mero", "Loor", "Cedeño", "Vera", "Delgado", "Intriago", "Alcívar", "Macías",
             "Párraga", "Moreira", "Pincay", "Cevallos", "Bravo", "Mendoza", "Chávez", "Solórzano",
             "Villavicencio", "Quijije", "Anchundia", "Giler", "Zamora", "Palma", "Napa"]
EXTRANJEROS = [("Colombia", "Colombiana"), ("Venezuela", "Venezolana"), ("Perú", "Peruana"),
               ("España", "Española"), ("Cuba", "Cubana")]
PROB = {  # probabilidad de cada bandera (valor 1)
    AccionAfirmativa.CONDICION_SOCIOECONOMICA: 0.30, AccionAfirmativa.RURALIDAD: 0.20,
    AccionAfirmativa.TERRITORIALIDAD: 0.12, AccionAfirmativa.PUEBLOS_NACIONALIDADES: 0.06,
    AccionAfirmativa.DISCAPACIDAD: 0.04, AccionAfirmativa.BONO_JGL: 0.02,
    AccionAfirmativa.VICTIMA_VIOLENCIA: 0.02, AccionAfirmativa.MIGRANTE_RETORNADO: 0.03,
    AccionAfirmativa.FEMICIDIO: 0.01, AccionAfirmativa.ENFERMEDAD_CATASTROFICA: 0.02,
    AccionAfirmativa.CASA_ACOGIDA: 0.01,
}


def cedula_valida(rng) -> str:
    provincia = rng.choice([p for p in PROVINCIAS if p != 30])
    base = f"{provincia:02d}{rng.randint(0, 5)}{rng.randint(0, 999999):06d}"
    return base + str(Cedula.digito_verificador(base))


def generar(cantidad=300, semilla=2026):
    rng = random.Random(semilla)
    usadas, filas = set(), []
    while len(filas) < cantidad:
        extranjero = rng.random() < 0.05
        if extranjero:
            pais, nac = rng.choice(EXTRANJEROS)
            ident = rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ") + "".join(rng.choice("0123456789") for _ in range(8))
        else:
            pais, nac, ident = "Ecuador", "Ecuatoriana", cedula_valida(rng)
        if ident in usadas:
            continue
        usadas.add(ident)
        nacimiento = date(2005, 1, 1) + timedelta(days=rng.randint(0, 365 * 3))
        fila = {
            "identificacion": ident, "nombres": rng.choice(NOMBRES),
            "apellidos": f"{rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)}",
            "fecha_nacimiento": nacimiento.isoformat(), "pais": pais, "nacionalidad": nac,
            "nota_grado": f"{min(10, max(6.5, rng.gauss(8.6, 0.8))):.2f}",
        }
        for c in AccionAfirmativa:
            fila[c.columna] = 1 if rng.random() < PROB[c] else 0
        filas.append(fila)
    return filas


def main():
    cantidad = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    semilla = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
    filas = generar(cantidad, semilla)
    destino = Path(__file__).resolve().parents[1] / "data" / "registro_nacional.csv"
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} registros inventados escritos en {destino}")


if __name__ == "__main__":
    main()
