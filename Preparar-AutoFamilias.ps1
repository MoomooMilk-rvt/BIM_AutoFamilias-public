#requires -Version 5.1
$ErrorActionPreference = 'Stop'
$motor = Join-Path $PSScriptRoot 'BIM_AutoFamilias\motor_py3'
$entorno = Join-Path $PSScriptRoot '.venv'
$python = Join-Path $entorno 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    py -3.13 -m venv $entorno
    if ($LASTEXITCODE) { throw 'Se requiere Python 3.13 de 64 bits con py.exe.' }
}
& $python -m pip install --only-binary=:all: -r "$motor\requirements.txt" -r "$motor\requirements-dev.txt"
if ($LASTEXITCODE) { throw 'No se completaron las dependencias del motor.' }
& $python -m pip check
if ($LASTEXITCODE) { throw 'Revisa las dependencias antes de abrir Revit.' }
& $python "$motor\extraer_ficha.py" --diagnostico
if ($LASTEXITCODE) { throw 'Fallo el diagnostico local.' }
& $python -m pytest -q "$motor\tests"
if ($LASTEXITCODE) { throw 'Fallaron las pruebas locales.' }
Write-Output "En pyRevit agrega este directorio de extensiones: $PSScriptRoot\BIM_AutoFamilias"
