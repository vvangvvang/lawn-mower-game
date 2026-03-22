# 合并两个文件并启动游戏
$ErrorActionPreference = "Stop"
$base = $PSScriptRoot
try {
    $c1 = Get-Content "$base\game_core.py" -Raw -Encoding UTF8
    $c2 = Get-Content "$base\game_rest.py" -Raw -Encoding UTF8
    $combined = $c1 + "`n" + $c2
    Set-Content "$base\game.py" -Value $combined -Encoding UTF8 -NoNewline
    Write-Host "合并完成 ($($combined.Length) 字符)"
    Write-Host "启动游戏..."
    & python "$base\game.py"
} catch {
    Write-Host "错误: $_"
    Read-Host "按回车退出"
}
