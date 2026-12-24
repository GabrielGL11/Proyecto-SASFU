from datetime import date

class Inscripcion:
    def __init__(self, facultad, carrera):
        self.facultad = facultad
        self.carrera = carrera
        self.fecha_inicio = None
        self.fecha_fin = None
        self.activa = False

    def iniciar(self, fecha_inicio, fecha_fin):
        self.fecha_inicio = fecha_inicio
        self.fecha_fin = fecha_fin
        self.activa = True
        print(f"Inscripciones abiertas para {self.facultad} - {self.carrera}")

    def finalizar(self):
        self.activa = False
        print("Inscripciones cerradas")

    def esta_abierta(self):
        hoy = date.today()
        return self.activa and self.fecha_inicio <= hoy <= self.fecha_fin
