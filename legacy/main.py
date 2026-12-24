"""
Sistema SASFU - Sistema de Inscripción Universitaria
Punto de entrada principal del sistema
"""
from menus.menu_admin import menu_admin
from menus.menu_aspirante import menu_aspirante
from menus.menu_soporte import menu_soporte


def main():
    """Función principal del sistema"""
    while True:
        print("\n" + "=" * 50)
        print("    SISTEMA SASFU - Sistema de Inscripción")
        print("=" * 50)
        print("1. Administrador")
        print("2. Soporte")
        print("3. Aspirante")
        print("4. Salir")
        print("=" * 50)
        
        opcion = input("Seleccione una opción: ").strip()
        
        if opcion == "1":
            menu_admin()
        elif opcion == "2":
            menu_soporte()
        elif opcion == "3":
            menu_aspirante()
        elif opcion == "4":
            print("\nSaliendo del sistema...")
            print("¡Hasta luego!")
            break
        else:
            print("\n❌ Opción inválida. Por favor, seleccione una opción válida.")


if __name__ == "__main__":
    main()
