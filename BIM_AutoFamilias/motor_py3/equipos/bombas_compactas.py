"""Envolventes horizontales. X va de la aspiración al ventilador, Z desde el piso."""
from math import isfinite


def construir_horizontal(info, autocebante):
    c = info["cotas"]
    a, largo, alto, eje, salida, ancho, dn1, dn2 = (
        float(c[k]) for k in ("a", "f", "h", "h1", "h3", "t", "succion_mm", "descarga_mm"))
    if not (all(isfinite(x) and x > 0 for x in (a, largo, alto, eje, salida, ancho, dn1, dn2))
            and dn1 * .75 < min(eje, salida - eje, ancho/2)
            and dn2 * .75 < min(a, ancho/2, salida - eje)
            and salida <= alto and a < largo * .42 and ancho < largo):
        raise ValueError("Revisa las bocas y la envolvente de la bomba horizontal.")
    grupo = "JSW" if autocebante else "PK"
    piezas = []

    def caja(nombre, x, y, z, dx, dy, dz):
        piezas.append(dict(id=nombre, tipo="caja", origen=[x, y, z],
                           dimensiones=[dx, dy, dz], material="Hierro Fundido"))

    def cilindro(nombre, x, z, radio, longitud, direccion="X"):
        piezas.append(dict(id=nombre, tipo="cilindro", origen=[x, 0, z],
                           eje=direccion, radio=radio, longitud=longitud, material="Hierro Fundido"))

    # El plano JSW acota f desde el saliente inferior, a desde la cara de aspiración.
    frente = .035*largo if autocebante else 0
    x2 = frente + a
    union = largo * (.45 if autocebante else .31)
    if "h2" in c and abs(eje + c["h2"] - salida) > .01:
        raise ValueError("Revisa la diferencia de altura h2.")
    rotor = salida * .51 if autocebante else eje
    radio = min(ancho*.49, rotor*.95, (salida-rotor)*.96)
    if radio <= 0 or x2 + dn2*.65 >= union:
        raise ValueError("Las dimensiones no dejan espacio para la cámara hidráulica.")
    inicio = .085*largo
    cilindro("camara", (inicio+union)/2, rotor, radio, union-inicio)
    cilindro("aro_cierre", union-.015*largo, rotor, radio*1.03, .03*largo)
    cilindro("tapa_frontal", (inicio+frente)/2+.01*largo, rotor, radio*.86, inicio-frente-.02*largo)
    if autocebante:
        cilindro("deposito_cebado", (union+frente)/2+.01*largo, eje-.08*alto, .205*alto, union-frente-.02*largo)
        caja("apoyo_frontal", .11*largo, 0, .075*alto, .22*largo, ancho*.49, .15*alto)
    # Caras terminales en los ejes de la tabla. La envolvente del manguito es aproximada.
    cilindro("entrada", frente + .06*largo, eje, .72*dn1, .12*largo)
    cilindro("salida", x2, (eje+salida)/2, .72*dn2, salida-eje, "Z")
    cilindro("collar_salida", x2, salida-.22*dn2, .84*dn2, .44*dn2, "Z")
    motor = union+.065*largo
    fin = .85*largo
    rm = min(ancho*.40, rotor*.84, (alto-rotor)*.73)
    cilindro("linterna", (union+motor)/2, rotor, .81*rm, motor-union)
    cilindro("motor", (motor+fin)/2, rotor, rm, fin-motor)
    cilindro("ventilador", (fin+.975*largo)/2, rotor, rm*1.055, .975*largo-fin)
    cilindro("rejilla", .9875*largo, rotor, rm*.92, .025*largo)
    pie = x2 + c.get("w", .19*largo)
    largo_pie = c.get("m", .09*largo)
    centro = pie + (0 if autocebante else largo_pie/2)
    if largo_pie <= 0 or centro-largo_pie/2 < 0 or centro+largo_pie/2 > largo:
        raise ValueError("Revisa la posición del apoyo de la bomba.")
    for lado in (-1, 1):
        for n in range(-2, 3):
            z = n*.24*rm
            borde = (rm**2-z**2)**.5
            caja("aleta_{}_{}".format(lado, n), (motor+fin)/2, lado*(borde+.025*rm),
                 rotor+z, (fin-motor)*.95, .095*rm, .045*rm)
        caja("pie_{}".format(lado), centro, lado*.33*ancho, .03*alto,
             largo_pie, .34*ancho, .06*alto)
        caja("nervio_{}".format(lado), centro, lado*.265*ancho, rotor/2,
             largo_pie*.8, .11*ancho, rotor)
    inicio_caja = rotor+.69*rm
    caja("caja_bornes", (motor+fin)/2, 0, (inicio_caja+alto)/2,
         .82*(fin-motor), .53*ancho, alto-inicio_caja)
    puertos = [
        dict(id="succion", origen=[frente, 0, eje], direccion=[-1, 0, 0], diametro_mm=dn1),
        dict(id="descarga", origen=[x2, 0, salida], direccion=[0, 0, 1], diametro_mm=dn2),
    ]
    for puerto in puertos:
        puerto.update(disciplina="Piping", sistema="Global")
    aviso = ("Supuesto de forma. Carcasa, motor, aletas, apoyos y manguitos aproximados. "
             "Verifica anclajes y sistema de tubería.")
    if autocebante:
        aviso += " Retranqueo supuesto de la aspiración de 3.5 % del largo."
    return dict(metadata=dict(nombre_familia="Bomba_"+grupo, categoria="Mechanical Equipment",
                              plantilla_rft="Metric Mechanical Equipment.rft", unidades="mm",
                              modo_geometria="cad_step", advertencias=[aviso], cotas_por_defecto=[]),
                tipos=[dict(nombre=info.get("modelo") or grupo, parametros={
                    "Modelo": info.get("modelo") or "", "Fabricante": info.get("fabricante") or ""})],
                geometria=piezas, conectores=puertos)
