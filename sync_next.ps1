$ErrorActionPreference = 'Stop'
$ROOT = 'C:\Users\Jin\matlas'
$APP  = "$ROOT\prototype\next-match\.next-live-final\server\app"
$PUB  = "$ROOT\.publish\matlas-site"
$SITE = "$ROOT\_site"

function Clear-Dir($p) {
  if (Test-Path -LiteralPath $p) {
    # 发布目录是构建产物（非个人数据），直接批量删除
    Remove-Item -LiteralPath $p -Recurse -Force
  }
}

Write-Output "[1/5] 清空 $PUB"
Clear-Dir $PUB
New-Item -ItemType Directory -Path $PUB -Force | Out-Null

Write-Output "[2/5] 预渲染 HTML -> 路径化 index.html"
$n = 0
Get-ChildItem -LiteralPath $APP -Recurse -Filter '*.html' -File | ForEach-Object {
  $rel = $_.FullName.Substring($APP.Length).TrimStart('\')
  if ($_.Name -eq 'index.html') {
    $dst = Join-Path $PUB $rel
  } else {
    $dirPart = Split-Path $rel -Parent
    $stem = $_.BaseName
    $dst = Join-Path (Join-Path (Join-Path $PUB $dirPart) $stem) 'index.html'
  }
  $dd = Split-Path $dst -Parent
  if (-not (Test-Path -LiteralPath $dd)) { New-Item -ItemType Directory -Path $dd -Force | Out-Null }
  Copy-Item -LiteralPath $_.FullName -Destination $dst -Force
  $n++
}
Write-Output "       $n 页"

Write-Output "[3/5] _next/static"
# 必须先删目标再复制：robocopy 默认不删目标里的旧 chunk，会残留上次构建的文件导致 404
$nextStatic = "$PUB\_next\static"
if (Test-Path -LiteralPath $nextStatic) { Remove-Item -LiteralPath $nextStatic -Recurse -Force }
robocopy "$ROOT\prototype\next-match\.next-live-final\static" "$nextStatic" /E /NFL /NDL /NJH /NJS /NP | Out-Null

Write-Output "[4/5] assets（队徽/字体/style.css）"
robocopy "$SITE\assets" "$PUB\assets" /E /NFL /NDL /NJH /NJS /NP | Out-Null

Write-Output "[5/5] data/odds + search_index + 404"
robocopy "$SITE\data\odds" "$PUB\data\odds" /E /NFL /NDL /NJH /NJS /NP | Out-Null
if (Test-Path -LiteralPath "$ROOT\prototype\next-match\public\search_index.json") {
  Copy-Item -LiteralPath "$ROOT\prototype\next-match\public\search_index.json" -Destination "$PUB\search_index.json" -Force
}
# GH Pages 自定义 404：旧版 /matches/ID 自动重定向到 /match/ID
if (Test-Path -LiteralPath "$ROOT\prototype\next-match\public\404.html") {
  Copy-Item -LiteralPath "$ROOT\prototype\next-match\public\404.html" -Destination "$PUB\404.html" -Force
}

Write-Output "[√] 完成：$PUB ($n 页)"
