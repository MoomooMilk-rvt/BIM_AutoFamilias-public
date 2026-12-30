"""Gabinetes de la V2. Sólo se crean conexiones hidráulicas documentadas."""
import math

ALIAS = {
    "Ancho_mm": ("W", "ANCHO", "ANCHO_MM", "WIDTH", "WIDTH_MM", "A"),
    "Fondo_mm": ("D", "FONDO", "FONDO_MM", "PROFUNDIDAD", "DEPTH", "DEPTH_MM", "B"),
    "Alto_mm": ("H", "ALTO", "ALTO_MM", "ALTURA", "ALTURA_MM", "HEIGHT", "HEIGHT_MM", "C"),
}
CANONICAS = {k.lower(): nombre for nombre, claves in ALIAS.items() for k in claves}
CANONICAS.update(min_hp="Min_HP", max_hp="Max_HP", voltaje_v="Voltaje_V")
PROHIBIDOS = {"descarga_mm", "succion_mm", "tamano", "tamaño"}


def medida(cotas, *claves):
    for clave in claves:
        valor = cotas.get(clave)
        if valor is not None:
            if isinstance(valor, bool) or not math.isfinite(float(valor)) or float(valor) <= 0:
                raise ValueError(f"Revisa la medida {clave}. Debe ser positiva y finita.")
            return float(valor)


def construir_tablero_control(info):
    cotas = {k.upper(): v for k, v in (info.get("cotas") or {}).items()}
    params = {k: medida(cotas, *claves) for k, claves in ALIAS.items()}
    faltan = [k for k, v in params.items() if v is None]
    if faltan:
        raise ValueError("NeedsInput · Completa " + ", ".join(faltan))
    ancho, fondo, alto = params.values()
    fab = str(info.get("fabricante") or "").strip()
    mod = str(info.get("modelo") or "").strip()
    montaje = str(info.get("montaje") or "").lower()
    avisos = ["Supuesto de la receta V2. Revisa accesorios, materiales y posición de conexiones."]
    if montaje not in ("pared", "piso"):
        compacto = "jplt" in mod.lower() or "jockey" in mod.lower() or ancho <= 450 or alto <= 800
        montaje = "pared" if compacto else "piso"
        avisos.append("Montaje supuesto por modelo o medidas. Verifica " + montaje + ".")
    es_compacto = montaje == "pared"
    if ancho <= 8 or alto <= 8 or (not es_compacto and (alto <= 207 or ancho <= 60)):
        raise ValueError("Las medidas no admiten la puerta de la receta seleccionada.")
    if es_compacto:
        # Gabinete compacto de pared (ej. Tornatech JPLT: 241 x 170 x 305 mm)
        z_centro = round(alto / 2.0, 2)
        y_frente = round(fondo / 2.0, 2)

        piezas = [
            # Cuerpo principal del gabinete
            {"id": "gabinete_principal", "tipo": "caja", "origen": [0.0, 0.0, z_centro], "dimensiones": [ancho, fondo, alto], "material": "Rojo PCI"},
            # Puerta frontal
            {"id": "puerta_frontal", "tipo": "caja", "origen": [0.0, round(y_frente + 5.0, 2), z_centro], "dimensiones": [round(ancho - 8.0, 2), 10.0, round(alto - 8.0, 2)], "material": "Rojo PCI"},
            # 4 orejas de montaje en pared (2 arriba, 2 abajo)
            {"id": "oreja_sup_izq", "tipo": "caja", "origen": [round(-ancho * 0.42, 2), round(-y_frente + 4.0, 2), round(alto + 9.0, 2)], "dimensiones": [22.0, 8.0, 18.0], "material": "Rojo PCI"},
            {"id": "oreja_sup_der", "tipo": "caja", "origen": [round(ancho * 0.42, 2), round(-y_frente + 4.0, 2), round(alto + 9.0, 2)], "dimensiones": [22.0, 8.0, 18.0], "material": "Rojo PCI"},
            {"id": "oreja_inf_izq", "tipo": "caja", "origen": [round(-ancho * 0.42, 2), round(-y_frente + 4.0, 2), -9.0], "dimensiones": [22.0, 8.0, 18.0], "material": "Rojo PCI"},
            {"id": "oreja_inf_der", "tipo": "caja", "origen": [round(ancho * 0.42, 2), round(-y_frente + 4.0, 2), -9.0], "dimensiones": [22.0, 8.0, 18.0], "material": "Rojo PCI"},
            # Módulo de display / teclado frontal (lado izquierdo)
            {"id": "modulo_display", "tipo": "caja", "origen": [round(-ancho * 0.16, 2), round(y_frente + 13.0, 2), round(alto * 0.60, 2)], "dimensiones": [round(ancho * 0.40, 2), 8.0, round(alto * 0.40, 2)], "material": "Hierro Fundido"},
            # Selector / desconectador rotativo (lado derecho)
            {"id": "selector_rotativo", "tipo": "caja", "origen": [round(ancho * 0.25, 2), round(y_frente + 20.0, 2), round(alto * 0.60, 2)], "dimensiones": [48.0, 22.0, 52.0], "material": "Hierro Fundido"},
            # Conexión inferior de agua 1/2" M.NPT
            {"id": "boquilla_agua_inf", "tipo": "cilindro", "eje": "Z", "origen": [0.0, round(-y_frente + min(100.0, fondo * 0.59), 2), -10.0], "radio": 12.0, "longitud": 20.0, "material": "Acero Galvanizado"},
        ]
        conectores = [
            {"id": "conexion_agua", "disciplina": "Piping", "sistema": "DomesticColdWater", "origen": [0.0, round(-y_frente + min(100.0, fondo * 0.59), 2), -20.0], "direccion": [0.0, 0.0, -1.0]},
        ]
    else:
        # Gabinete de piso (ej. Tornatech GPA/GPY: 762 x 457 x 1727 mm)
        alt_pantalla = min(alto - 140.0, medida(cotas, "H_PANTALLA", "SCREEN_H") or 1564.0)
        piezas = [
            {"id": "gabinete_principal", "tipo": "caja", "origen": [0.0, 0.0, round(alto / 2.0 + 12.5, 2)], "dimensiones": [ancho, fondo, round(alto - 25.0, 2)], "material": "Rojo PCI"},
            {"id": "base_flange_izq", "tipo": "caja", "origen": [round(-ancho / 2.0 - 12.5, 2), 0.0, 12.5], "dimensiones": [50.0, fondo, 25.0], "material": "Rojo PCI"},
            {"id": "base_flange_der", "tipo": "caja", "origen": [round(ancho / 2.0 + 12.5, 2), 0.0, 12.5], "dimensiones": [50.0, fondo, 25.0], "material": "Rojo PCI"},
            {"id": "puerta_frontal", "tipo": "caja", "origen": [0.0, round(fondo / 2.0 + 9.0, 2), round(alto * 0.52, 2)], "dimensiones": [round(ancho - 60.0, 2), 18.0, round(alto - 207.0, 2)], "material": "Rojo PCI"},
            {"id": "pantalla_vizitouch", "tipo": "caja", "origen": [0.0, round(fondo / 2.0 + 22.0, 2), round(alt_pantalla, 2)], "dimensiones": [220.0, 20.0, 160.0], "material": "Hierro Fundido"},
            {"id": "manija_desconectador", "tipo": "caja", "origen": [round(ancho / 2.0 - 26.0, 2), round(fondo / 2.0 + 26.0, 2), round(alto * 0.80, 2)], "dimensiones": [38.0, 35.0, 240.0], "material": "Hierro Fundido"},
            {"id": "campana_alarma_izq", "tipo": "cilindro", "eje": "X", "origen": [round(-ancho / 2.0 - 24.0, 2), 0.0, round(alto - 152.0, 2)], "radio": 76.0, "longitud": 52.0, "material": "Rojo PCI"},
            {"id": "oreja_izaje_izq", "tipo": "caja", "origen": [round(-ancho / 2.0 + 41.0, 2), 0.0, round(alto + 14.0, 2)], "dimensiones": [45.0, 12.0, 28.0], "material": "Acero Estructural"},
            {"id": "oreja_izaje_der", "tipo": "caja", "origen": [round(ancho / 2.0 - 41.0, 2), 0.0, round(alto + 14.0, 2)], "dimensiones": [45.0, 12.0, 28.0], "material": "Acero Estructural"},
            {"id": "caja_conexion_agua_drenaje", "tipo": "caja", "origen": [round(-ancho / 2.0 - 34.0, 2), 0.0, 649.0], "dimensiones": [68.0, 110.0, 142.0], "material": "Acero Estructural"},
        ]
        conectores = [
            {"id": "conexion_agua", "disciplina": "Piping", "sistema": "DomesticColdWater", "origen": [round(-ancho / 2.0 - 34.0, 2), -25.0, 578.0], "direccion": [0.0, 0.0, -1.0]},
            {"id": "drenaje_tablero", "disciplina": "Piping", "sistema": "Sanitary", "origen": [round(-ancho / 2.0 - 34.0, 2), 25.0, 578.0], "direccion": [0.0, 0.0, -1.0]},
        ]


    confirmados = []
    for con in conectores:
        clave = "AGUA_MM" if con["id"] == "conexion_agua" else "DRENAJE_MM"
        diametro = medida(cotas, clave)
        if diametro is not None:
            con["diametro_mm"] = diametro
            confirmados.append(con)
        else:
            avisos.append(f"Sin {clave}. Se omite {con['id']}.")
    nombre = "_".join(filter(None, (fab, "Tablero", mod))).replace(" ", "_").replace("/", "-")
    params.update({k: v for k, v in (("Fabricante", fab), ("Modelo", mod)) if v})
    return {
        "metadata": {"nombre_familia": nombre, "fabricante": fab or None, "modelo": mod or None,
                     "categoria": "Electrical Equipment", "arquetipo": "TABLERO_CONTROL",
                     "unidades": "mm", "advertencias": avisos, "montaje": montaje},
        "tipos": [{"nombre": mod or "Base", "parametros": params}],
        "geometria": piezas, "conectores": confirmados,
    }
