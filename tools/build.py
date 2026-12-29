"""Build only public material, independent of private input files."""
from pathlib import Path
import shutil
import re
root=Path(__file__).resolve().parents[1]
out=root/'_site'
out.mkdir(exist_ok=True)
for file in ('index.html','CHATGPT.md'):
    shutil.copyfile(root/file,out/file)
parts=[]
for path in ['CHATGPT.md','docs/EGL.md','docs/SOURCE.md','docs/DIAGNOSTICS.md','examples/notice.egl','examples/amend.egl','examples/claims.egl']:
    parts.append((root/path).read_text(encoding='utf8'))
(out/'LOGICA.txt').write_text('\n\n'.join(parts),encoding='utf8')
for doc in [root/'README.md',*root.glob('docs/*.md')]:
    for link in re.findall(r'\]\(([^)]+)\)',doc.read_text(encoding='utf8')):
        if not link.startswith(('https://','http://','#')) and not (doc.parent/link).is_file():
            raise ValueError(link)
