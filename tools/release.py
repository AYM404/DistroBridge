"""Create the portable project from an explicit list. Do not include unrelated workspace files."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
for tool in ('distrobridge-web/build.py', 'tools/build.py', 'tools/coverage_report.py'):
    subprocess.run([sys.executable, str(root / tool)], check=True, cwd=root)
dist = root / 'dist'
dist.mkdir(exist_ok=True)
sys.path.insert(0, str(root))
from distrobridge import __version__

archive = dist / "DistroBridge.zip"
manual = 'DISTROBRIDGE.md' if (root / 'DISTROBRIDGE.md').exists() else 'README.md'
wheel = f'distrobridge-{__version__}-py3-none-any.whl'
with ZipFile(archive, 'w', ZIP_DEFLATED) as z:
    z.write(root / manual, 'README.md')
    z.writestr('pyproject.toml', (root / 'pyproject.toml').read_text().replace('DISTROBRIDGE.md','README.md'))
    for path in ['CODE_OF_CONDUCT.md','SECURITY.md','.github/PULL_REQUEST_TEMPLATE.md','START-HERE.txt','DistroBridge-coverage.csv','DistroBridge-fresh.csv','CHANGELOG.md','DistroBridge.html','dist/distrobridge.pyz','LICENSE','LICENSE-APACHE','CONTRIBUTING.md']:
        z.write(root / path, path)
    for folder in ['assets','.github/ISSUE_TEMPLATE','distrobridge','distrobridge-web','screens','examples','tests','tools','.github/workflows']:
        for f in sorted((root / folder).rglob('*')):
            if not f.is_file() or {'node_modules','__pycache__','.venv'}.intersection(f.parts):
                continue
            if folder == '.github/workflows' and not (f.name.startswith('distrobridge-') or f.name=='pages.yml'):
                continue
            if f.name=='LICENSE' or f.suffix in ('.svg','.gif','.py','.csv','.json','.woff2','.png','.js','.css','.html','.mjs','.yml','.cjs','.jsonl','.sha256','.patch','.rs','.sh'):
                z.write(f, f.relative_to(root))
    docs = root/"docs"
    if (docs/"distrobridge").is_dir():
        docs = docs/"distrobridge"
    for name in ("RULES","REVIEW-95","V2-GAPS","AUR-BUILDS","CORPUS","LIMITATIONS","DISTRIBUTIONS","DECISIONS","KNOWN-UNSUPPORTED","USAGE","INVENTORY"):
        z.write(docs/(name+".md"),"docs/"+name+".md")

source = dist / f"distrobridge-{__version__}.tar.gz"
with TemporaryDirectory() as work:
    with ZipFile(archive) as z:
        z.extractall(work)
    subprocess.run([sys.executable,"-m","build","--no-isolation","--outdir",str(dist)],check=True,cwd=work)
    subprocess.run([sys.executable,"-m","twine","check","--strict",str(dist/wheel),str(source)],check=True,cwd=work)
    with ZipFile(dist/wheel) as package, ZipFile(archive) as z:
        for name in z.namelist():
            if name.startswith("distrobridge/") and package.read(name)!=z.read(name):
                raise ValueError("Wheel mismatch for "+name)
    subprocess.run([sys.executable,"-B","dist/distrobridge.pyz","translate","--to","arch","--","apt install git"],cwd=work,check=True)
with ZipFile(archive,"a",ZIP_DEFLATED) as z:
    z.write(dist/wheel,'dist/'+wheel)
    z.write(source,'dist/'+source.name)
with ZipFile(archive) as z:
    assert z.testzip() is None
    assert "docs/PROGRESS.md" not in z.namelist()
    assert all(path.startswith("dist/") for path in z.namelist() if path.endswith((".pyz",".whl",".tar.gz")))
    print(archive,len(z.namelist()),"files")
