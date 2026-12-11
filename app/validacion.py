"""Validación de entradas del formulario (lista blanca + longitudes)."""

TIPOS = ("Portátil", "Sobremesa", "Servidor", "Impresora", "Red", "Otro")
ESTADOS = ("Operativo", "En reparación", "Baja")


def validar_equipo(form):
    datos = {
        "nombre": (form.get("nombre") or "").strip(),
        "tipo": (form.get("tipo") or "").strip(),
        "ubicacion": (form.get("ubicacion") or "").strip(),
        "estado": (form.get("estado") or "").strip(),
    }
    errores = []
    if not 1 <= len(datos["nombre"]) <= 100:
        errores.append("El nombre es obligatorio (máximo 100 caracteres).")
    if datos["tipo"] not in TIPOS:
        errores.append("Tipo no válido.")
    if len(datos["ubicacion"]) > 100:
        errores.append("La ubicación no puede superar 100 caracteres.")
    if datos["estado"] not in ESTADOS:
        errores.append("Estado no válido.")
    return datos, errores
