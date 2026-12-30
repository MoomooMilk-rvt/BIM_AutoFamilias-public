# Only local Windows OCR. The input is a rendered PNG in a temporary directory.
param([string]$Imagen)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$metodo = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1
} | Select-Object -First 1
function Esperar-OperacionLocal($operacion, [Type]$tipo) {
    $tarea = $metodo.MakeGenericMethod($tipo).Invoke($null, @($operacion))
    $tarea.GetAwaiter().GetResult()
}
$motor = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]::TryCreateFromUserProfileLanguages()
if (-not $motor) { exit 2 }
$fichero = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$lectura = [Windows.Storage.FileAccessMode,Windows.Storage,ContentType=WindowsRuntime]::Read
$archivo = Esperar-OperacionLocal ($fichero::GetFileFromPathAsync($Imagen)) $fichero
$flujo = Esperar-OperacionLocal ($archivo.OpenAsync($lectura)) ([Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime])
try {
    $decoder = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
    $datos = Esperar-OperacionLocal ($decoder::CreateAsync($flujo)) $decoder
    $bmp = Esperar-OperacionLocal ($datos.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
    $resultado = Esperar-OperacionLocal ($motor.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
    $resultado.Lines | ForEach-Object { $_.Text }
} finally {
    $flujo.Dispose()
}
