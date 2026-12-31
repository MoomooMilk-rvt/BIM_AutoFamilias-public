#requires -Version 5.1
$ErrorActionPreference = 'Stop'
$motor = Join-Path $PSScriptRoot 'BIM_AutoFamilias\motor_py3'
$entorno = Join-Path $PSScriptRoot '.venv'
$python = Join-Path $entorno 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    py -3.13 -E -s -m venv $entorno
    if ($LASTEXITCODE) { throw 'Se requiere Python 3.13 de 64 bits con py.exe.' }
}
& $python -E -s -c "import sys,struct; sys.exit(0 if sys.version_info[:2]==(3,13) and struct.calcsize('P')==8 else 1)"
if ($LASTEXITCODE) { throw 'El entorno .venv no funciona con Python 3.13 de 64 bits. Conserva la carpeta y prepara una copia nueva del proyecto sin copiar .venv.' }
& $python -E -s -X utf8 -m pip install --only-binary=:all: -r "$motor\requirements.txt" -r "$motor\requirements-dev.txt"
if ($LASTEXITCODE) { throw 'No se completaron las dependencias del motor.' }
& $python -E -s -X utf8 -m pip check
if ($LASTEXITCODE) { throw 'Revisa las dependencias antes de abrir Revit.' }
& $python -E -s -X utf8 "$motor\extraer_ficha.py" --diagnostico
if ($LASTEXITCODE) { throw 'Fallo el diagnostico local.' }
& $python -E -s -X utf8 -m pytest -q "$motor\tests"
if ($LASTEXITCODE) { throw 'Fallaron las pruebas locales.' }
Write-Output "En pyRevit agrega este directorio de extensiones: $PSScriptRoot\BIM_AutoFamilias"
