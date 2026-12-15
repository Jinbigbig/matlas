# 运行一次：把 _site 的静态资源联接到 public，供 Next.js 提供队徽/旗帜/赔率快照。
# 数据实时性：public/assets、public/data 都指向 _site（Python build 产出），无需复制。
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$site = Join-Path (Split-Path -Parent (Split-Path -Parent $root)) '_site'
$links = @(
  @{ Name = 'assets'; Target = (Join-Path $site 'assets') },
  @{ Name = 'data';   Target = (Join-Path $site 'data') }
)
foreach ($l in $links) {
  $dst = Join-Path (Join-Path $root 'public') $l.Name
  if (-not (Test-Path $dst)) {
    New-Item -ItemType Junction -Path $dst -Target $l.Target | Out-Null
    Write-Host "已联接 $dst -> $($l.Target)"
  } else {
    Write-Host "已存在 $dst"
  }
}
