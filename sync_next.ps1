$ErrorActionPreference = 'Stop'
$ROOT = 'D:\matlas'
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
# 必须先移走目标再复制：robocopy 默认不删目标里的旧 chunk，残留会导致 HTML 新/旧 chunk 错配 → webpack 404 → React #423 白屏。
# 2026-12-16 踩坑：原用 Remove-Item -Recurse -Force 清目录，被安全删除机制拦截后脚本中断，
# HTML 已更新但 static 仍是上一版，整站客户端 404。改为移出到系统临时目录（不删除），保证脚本继续。
$nextStatic = "$PUB\_next\static"
if (Test-Path -LiteralPath $nextStatic) {
  $stale = Join-Path $env:TEMP ("matlas-static-stale-" + (Get-Date -Format yyyyMMdd-HHmmss))
  Move-Item -LiteralPath $nextStatic -Destination $stale
  Write-Output "       旧 static 已移出: $stale"
}
robocopy "$ROOT\prototype\next-match\.next-live-final\static" "$nextStatic" /E /NFL /NDL /NJH /NJS /NP | Out-Null
# 红线：至少确认单场页 chunk 已同步，否则禁止继续发布
$srcMatchChunk = Get-ChildItem -LiteralPath "$ROOT\prototype\next-match\.next-live-final\static\chunks\app\match\[id]" -Filter 'page-*.js' -File | Select-Object -First 1
if ($srcMatchChunk -and -not (Test-Path -LiteralPath (Join-Path $nextStatic "chunks\app\match\[id]\$($srcMatchChunk.Name)"))) {
  throw "static 同步失败：缺少 $($srcMatchChunk.Name)，已阻止发布"
}

Write-Output "[4/5] assets（队徽/字体/style.css）"
robocopy "$SITE\assets" "$PUB\assets" /E /NFL /NDL /NJH /NJS /NP | Out-Null

Write-Output "[5/5] data/odds + data/dayfrag + search_index + 404"
robocopy "$SITE\data\odds" "$PUB\data\odds" /E /NFL /NDL /NJH /NJS /NP | Out-Null
if (Test-Path -LiteralPath "$SITE\version.json") {
  Copy-Item -LiteralPath "$SITE\version.json" -Destination "$PUB\version.json" -Force
} else {
  throw "站点版本清单缺失：$SITE\version.json，已阻止发布"
}
node "$ROOT\prototype\next-match\scripts\make_dayfrag.mjs" "$APP\days" "$PUB\data\dayfrag"
if (Test-Path -LiteralPath "$SITE\data\search_index.json") {
  Copy-Item -LiteralPath "$SITE\data\search_index.json" -Destination "$PUB\search_index.json" -Force
} elseif (Test-Path -LiteralPath "$ROOT\prototype\next-match\public\search_index.json") {
  Copy-Item -LiteralPath "$ROOT\prototype\next-match\public\search_index.json" -Destination "$PUB\search_index.json" -Force
}
# GH Pages 自定义 404：旧版 /matches/ID 自动重定向到 /match/ID
if (Test-Path -LiteralPath "$ROOT\prototype\next-match\public\404.html") {
  Copy-Item -LiteralPath "$ROOT\prototype\next-match\public\404.html" -Destination "$PUB\404.html" -Force
}

Write-Output "[√] 完成：$PUB ($n 页)"
