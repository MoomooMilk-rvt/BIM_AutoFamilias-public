"""Control local de Git y paquetes de AutoFamilias. Solo imprime categorías y cantidades."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import zipfile
from collections import Counter


MAXIMO = 8 * 1024 * 1024
PRIVADOS = {
    "config.json", "prefs.json", "secrets.json", "credentials.json", ".netrc", ".npmrc",
    ".pypirc", "id_rsa", "id_ed25519", "respuesta.json", "extraccion.json", "malla.json",
    "familyspec.json", "ultimo_modelo.json", "pendientes.json", "variantes.json", "revision.json",
    "preview_hoja.png", "modelo_cad.json", "estado.txt", "desktop.ini", "thumbs.db",
}
CARPETAS = {".git", ".venv", "venv", "__pycache__", "salidas", ".deska-artifacts", ".ssh",
            ".aws", ".azure", "node_modules", ".idea", ".vs", ".vscode"}
EXTENSIONES = set((".pem .key .p12 .pfx .jks .crt .cer .kdbx .ovpn .bak .old .tmp .log .pyc "
                   ".sqlite .sqlite3 .db .rvt .rfa .rft .rte .dwg .dxf .ifc .step .stl .stp "
                   ".pdf .xls .xlsx .xlsm .csv .docx .zip .7z .rar .tar .gz .exe .dll").split())
# Solo las cadenas de ejemplo preexistentes, nunca el archivo completo.
EJEMPLOS = {
    "8d8f8edcd0c1039612ebff30ddfc6992f0299a788317acf416793787fd1f8691",
    "b965dd9d7f45ffd76d961c969428c08ec5504f1020cbd64b74459ec2729812f5",
    "f38e8bf54926278bfef2081ae2f8f300399eeeaee167a08d19e3b262fcfed036",
    "750e5d2616fac78a4e41e6607b1b33098533f6b86a84cf33f94e846e15aa542a",
}
PATRONES = {
    "clave de proveedor": r"(?:AIza[\w-]{30,}|(?:sk-|gsk_|sk_|hf_|xai-|rk-)[a-zA-Z0-9_-]{18,})",
    "token": r"(?:gh[pousr]_|github_pat_|glpat-|xox[baprs]-|npm_)[\w-]{16,}|(?:AKIA|ASIA)[A-Z0-9]{16}\b|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}",
    "material privado": r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    "autorizacion": r"(?i)\b(?:bearer|basic)\s+[a-z0-9._~+/=-]{12,}",
    "credencial en URL": r"(?i)\b[a-z][\w+.-]{1,24}://[^\s/@]+@[^\s/]+|[?&](?:key|sig|token|access_token|api[_-]?key)=[^&\s'\x22]{6,}",
    "ruta personal": r"(?i)\b[a-z]:[\\/]+(?:users|03_trabajos|windowstemp|documentos)[\\/]+|/(?:home|Users)/[\w.-]+/",
    "correo personal": r"(?i)\b[\w.+-]+@(?!(?:[\w.-]+\.)?(?:invalid|example|localhost)\b|(?:[\w.-]+\.)?noreply\.github\.com\b)[\w.-]+\.[a-z]{2,}\b",
    "red privada": r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b",
}
REGLAS = {k: re.compile(v) for k, v in PATRONES.items()}
ASIGNACION = re.compile(
    r"""(?ix)(?:^|[\s'"\[{,;])(?:[\w.-]+[_-])?(?:api[_-]?key|token|secret|clave|password|passwd|access[_-]?key|credential|client_secret)
    ['"]?\s*[:=]\s*(?:['"]([^'"\r\n]{8,})['"]|([a-z0-9_.+/-]{12,})(?=\s*$))""", re.M)
OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")


def clasificar(ruta):
    partes = ruta.replace("\\", "/").casefold().split("/")
    nombre = partes[-1]
    if (set(partes) & CARPETAS or nombre in PRIVADOS or nombre.startswith(".env")
            or nombre.endswith((".env", ".local.json", ".qa.json", ".rfa.control.json"))
            or PurePosixPath(nombre).suffix in EXTENSIONES):
        return "archivo privado o generado"
    if any(x in ("", ".", "..") or ":" in x for x in partes):
        return "ruta no admitida"
    return None


def revisar_texto(texto):
    texto = texto.replace("noreply" + "@anthropic.com", "")
    texto = texto.replace("https://:demo" + "@example.invalid/api", "")
    hallazgos = {n for n, patron in REGLAS.items() if patron.search(texto)}
    for match in ASIGNACION.finditer(texto):
        valor = match[1] or match[2]
        if hashlib.sha256(valor.encode()).hexdigest() not in EJEMPLOS:
            hallazgos.add("posible secreto asignado")
    return hallazgos


def analizar(datos, png=False):
    if png:
        if not datos.startswith(b"\x89PNG\r\n\x1a\n"):
            return {"imagen no valida"}
        i = 8
        while i + 12 <= len(datos):
            tam = int.from_bytes(datos[i:i+4], "big")
            tipo = datos[i+4:i+8]
            i += 12 + tam
            if tipo in (b"iTXt", b"tEXt", b"zTXt", b"eXIf"):
                return {"imagen con metadatos"}
            if tipo == b"IEND" and i == len(datos):
                return set()
        return {"imagen no valida"}
    try:
        texto = datos.decode("utf-16" if datos.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    except UnicodeError:
        return {"binario sin revisar"}
    return {"binario sin revisar"} if "\0" in texto else revisar_texto(texto)


def git(*args, entrada=None):
    return subprocess.run(["git", "--no-replace-objects", *args], input=entrada or b"",
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout


def revisar_git(modo, referencias=()):
    problemas = Counter()
    objetos = {}
    omitidos = set()
    commits = []
    if modo == "indice":
        filas = git("ls-files", "--stage", "-z").split(b"\0")[:-1]
        entradas = []
        for fila in filas:
            meta, ruta = fila.split(b"\t", 1)
            modo_archivo, sha, etapa = meta.split()
            if etapa != b"0":
                problemas["conflicto sin resolver"] += 1
            entradas.append((modo_archivo, sha, ruta))
    else:
        if git("rev-parse", "--is-shallow-repository").strip() != b"false":
            raise ValueError("historial parcial")
        commits = git("rev-list", *referencias).splitlines()
        for ref in referencias:
            if OID.fullmatch(ref):
                tipo = git("cat-file", "-t", ref).strip()
                if tipo == b"tag":
                    objetos[ref.encode()] = False
                git("rev-parse", "--verify", ref + "^{commit}")
        if commits:
            raw = git("diff-tree", "--stdin", "--root", "--no-commit-id", "--no-renames", "-m",
                      "-r", "--raw", "-z", entrada=b"\n".join(commits)+b"\n")
            filas = raw.split(b"\0")[:-1]
            if len(filas) % 2:
                raise ValueError("diff incompleto")
            entradas = []
            for i in range(0, len(filas), 2):
                _, modo_archivo, _, sha, cambio = filas[i].split()
                if cambio != b"D":
                    entradas.append((modo_archivo, sha, filas[i+1]))
            objetos.update(dict.fromkeys(commits, False))
        else:
            entradas = []
    for modo_archivo, sha, ruta in entradas:
        nombre = ruta.decode("utf-8")
        motivo = clasificar(nombre)
        if motivo or modo_archivo not in (b"100644", b"100755"):
            problemas[motivo or "enlace o submodulo"] += 1
            omitidos.add(sha)
            continue
        problemas.update(revisar_texto(nombre))
        objetos[sha] = nombre.lower().endswith(".png")
    for sha in omitidos:
        objetos.pop(sha, None)
    if objetos:
        datos = b"\n".join(objetos) + b"\n"
        tamanos = git("cat-file", "--batch-check=%(objectsize)", entrada=datos).splitlines()
        if len(tamanos) != len(objetos):
            raise ValueError("faltan objetos")
        if any(int(n) > MAXIMO for n in tamanos) or sum(map(int, tamanos)) > MAXIMO * 32:
            raise ValueError("limite de revision")
        from io import BytesIO
        flujo = BytesIO(git("cat-file", "--batch", entrada=datos))
        for sha, png in objetos.items():
            oid, tipo, tam = flujo.readline().split()
            bloque = flujo.read(int(tam))
            if oid != sha or len(bloque) != int(tam) or flujo.read(1) != b"\n":
                raise ValueError("lectura incompleta")
            if tipo == b"commit":
                # Los datos de identidad propios de Git no forman parte del mensaje.
                bloque = bloque.partition(b"\n\n")[2]
            problemas.update(analizar(bloque, png))
    print(f"Commits {len(commits)} · objetos revisados {len(objetos)} · excluidos por ruta {len(omitidos)}")
    return problemas


def revisar_zip(ruta):
    problemas = Counter()
    nombres = set()
    with zipfile.ZipFile(ruta) as z:
        if z.comment or sum(x.file_size for x in z.infolist()) > MAXIMO * 32:
            raise ValueError("ZIP con comentario o demasiado grande")
        for info in z.infolist():
            nombre = info.filename.rstrip("/")
            motivo = clasificar(nombre)
            if (motivo or info.comment or info.file_size > MAXIMO or info.flag_bits & 1
                    or nombre.casefold() in nombres or info.external_attr >> 28 == 10):
                problemas[motivo or "entrada ZIP no admitida"] += 1
                continue
            nombres.add(nombre.casefold())
            problemas.update(revisar_texto(nombre))
            if not info.is_dir():
                problemas.update(analizar(z.read(info), nombre.lower().endswith(".png")))
    print(f"Entradas del ZIP revisadas {len(nombres)}")
    return problemas


def revisar_envio(lineas):
    referencias = []
    for linea in lineas:
        local, nuevo, remoto, anterior = linea.split()
        if not OID.fullmatch(nuevo) or not OID.fullmatch(anterior):
            raise ValueError("referencia no valida")
        if not nuevo.strip("0"):
            continue
        if local.startswith("refs/deska/") or not remoto.startswith(("refs/heads/", "refs/tags/")):
            return Counter({"referencia privada o no admitida": 1})
        if revisar_texto(remoto):
            return Counter({"nombre de referencia sensible": 1})
        referencias.append(nuevo)
    return revisar_git("historial", referencias) if referencias else Counter()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=("indice", "historial", "todas", "mensaje", "envio", "zip"))
    parser.add_argument("ruta", nargs="?")
    args = parser.parse_args()
    if args.modo == "envio":
        problemas = revisar_envio(sys.stdin)
    elif args.modo == "mensaje":
        problemas = Counter(analizar(Path(args.ruta).read_bytes()))
    elif args.modo == "zip":
        problemas = revisar_zip(args.ruta)
    else:
        problemas = revisar_git(args.modo, ("--all",) if args.modo == "todas" else ("HEAD",))
    if problemas:
        print("BLOQUEADO · " + ", ".join(f"{k} ({v})" for k, v in sorted(problemas.items())), file=sys.stderr)
        return 1
    print("Sin coincidencias en los controles ejecutados.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        print("BLOQUEADO · No se pudo completar la revision local.", file=sys.stderr)
        sys.exit(2)
