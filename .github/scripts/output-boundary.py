"""Release-only gate. Runs before any public asset or image upload, reports fixed codes only."""
import os, re, sys, pathlib, subprocess, tempfile, tarfile, hashlib, zipfile, gzip, bz2, lzma, shutil

TOKEN_PATTERNS = [
    rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})\b',
    rb'\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{32,}|AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16}|xox[baprs]-[0-9A-Za-z-]{20,})\b',
    rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----[ \t]*(?:\r?\n|\\n)[A-Za-z0-9+/=]{32,}',
]
TOKENS = [re.compile(p) for p in TOKEN_PATTERNS]
PRIVATE_COMPONENTS = {'.git','.ssh','.codex','.claude','.dsh','.dshark','.dsh-home','.dshark-local','.ds-bot-local','.aws','.config/gcloud'}
PRIVATE_SUFFIXES = ('.pem','.p12','.pfx','.key','.sqlite','.sqlite3','.db','.env')
PUBLIC_CERTIFICATE = 'pip/_vendor/certifi/cacert.pem'
# Exact public PyPI pip 26.2.1 and 25.0.1 CA bundles, independently verified.
PUBLIC_CERTIFICATE_SHA = {'bbc7e9c01d7551bb8a159b5dedd989b8ee3ce105aff522b68eb1b01bf854cab0', '94edeb66e91774fcae93a05650914e29096259a5c7e871a1f65d461ab5201b47'}
PRIVATE_NAMES = {'credentials.json','auth.json','cookies.sqlite','cookies','login data','local state','web data','oauth-token.json','id_rsa','id_ed25519'}

def fail(reason='invalid-output'): raise ValueError(reason)
def safe_name(name,is_dir=False):
    parts=pathlib.PurePosixPath(name.replace('\\','/')).parts
    normalized=name.replace('\\','/').lower()
    if not parts or '..' in parts or name.startswith(('/', '\\')): fail()
    if any(x in '/'+normalized+'/' for x in ('/.config/gcloud/','/.config/gh/','/.config/claude/','/.local/share/dshark/')): fail('private-file-name')
    package = normalized.split('/node_modules/')[-1] if '/node_modules/' in normalized else normalized.removeprefix('node_modules/') if normalized.startswith('node_modules/') else ''
    first_party = package.startswith(('dshark/','dshark-engine/')) or (not package and (normalized.startswith(('src/','opt/dshark/app/src/','opt/dshark/web/')) or '/resources/app/src/' in '/'+normalized))
    if normalized.endswith('.map') and first_party:fail('private-file-name')
    for index,p in enumerate(parts):
        lower=p.lower()
        private_file=lower in PRIVATE_NAMES and index==len(parts)-1 and not is_dir
        if lower in PRIVATE_COMPONENTS or private_file or lower.startswith('.env.') or lower.endswith(PRIVATE_SUFFIXES):
            if lower=='cacert.pem' and normalized.endswith(PUBLIC_CERTIFICATE):continue
            fail('private-file-name')

# This exact public npm package file contains an upstream browser-devtools public
# identifier. Verify the entire file hash and exact package-relative path; no
# generic credential-pattern exemption, no personal identifier or value stored.
PUBLIC_UPSTREAM = {
    'node_modules/@deepseek-ai/dsh-experimental-inspector/lib/devtools/chunks/common-Bs7hSOUj.js':
        '1a0ce8e6c898767544356dbed6c1b06e86c9b85f1fa5330eff9777a66953b3e4',
}
# Chrome for Testing 159.0.8154.6 public upstream binary identifiers. Approved
# fingerprints are exact known public content, not a general vendor exception.
# Verified against official mac-arm64, linux64 and win64 downloads and the pinned Playwright runtime.
PUBLIC_BROWSER_HITS={
    'Google Chrome for Testing Framework':{
        '1b3835891a6cecc54d6d28a1b3e1513cc001ad7bddbb1c1521c36f7763e1ffc5',
        '3ad816e16b77c277be31ff3389409f80ba6ab4c2337e3a7021918fe952032e00',
        '53fe277c7b4839401f5491687cdc9d02e79c3ef4f6b438c29f2f408739c65ed0',
        '76d0a2783815b7cc504688d7507d922871d8bd77ed7fdaa9af78340b8549ecf1'},
    'chrome':{
        '1b3835891a6cecc54d6d28a1b3e1513cc001ad7bddbb1c1521c36f7763e1ffc5',
        '34d464f64a851dff50696150faadf8b8f09acc1699317da6a4985119be6d11dc',
        '76d0a2783815b7cc504688d7507d922871d8bd77ed7fdaa9af78340b8549ecf1',
        '98c0108cb5187b9e0d2fe2b058fff45e3af45ddfe72b3e6df59ab1fafa8bd722'},
    'chrome.dll':{
        '1b3835891a6cecc54d6d28a1b3e1513cc001ad7bddbb1c1521c36f7763e1ffc5',
        '362c42863a1256dd85b7babbc7a1e18545c0e4bfe8033dd32280f5f6921fb1e1',
        '76d0a2783815b7cc504688d7507d922871d8bd77ed7fdaa9af78340b8549ecf1',
        'a6a72fb29e3985c65d8214b80df43fae091c38197a7abb2965f68a78e0f8894b'},
}

def scan_stream(f, name=''):
    tail=b''; matches=set(); digest=hashlib.sha256()
    while True:
        chunk=f.read(1024*1024)
        if not chunk: break
        window=tail+chunk
        digest.update(chunk)
        for pattern in TOKENS:
            matches.update(hashlib.sha256(m.group()).hexdigest() for m in pattern.finditer(window) if m.end()!=len(window) or len(chunk)<1024*1024)
        tail=window[-512:]
    for pattern in TOKENS:
        matches.update(hashlib.sha256(m.group()).hexdigest() for m in pattern.finditer(tail))
    if name.replace('\\','/').endswith(PUBLIC_CERTIFICATE) and digest.hexdigest() not in PUBLIC_CERTIFICATE_SHA: fail('private-file-name')
    normalized=name.replace('\\','/')
    browser_hits = PUBLIC_BROWSER_HITS.get(pathlib.PurePosixPath(normalized).name,set()) if '/chromium-1255/' in '/'+normalized else set()
    if matches and not (matches<=browser_hits) and not any(normalized.endswith(path) and digest.hexdigest()==value for path,value in PUBLIC_UPSTREAM.items()):fail('credential-pattern')

def run(args,cwd=None):
    subprocess.run(args,cwd=cwd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=600)

ARCHIVE_SUFFIXES=('.zip','.jar','.whl','.tar','.tgz','.tar.gz','.tar.xz','.tar.bz2','.gz','.xz','.bz2','.7z','.asar')
def archive_name(path):return str(path).lower().endswith(ARCHIVE_SUFFIXES)

def scan_archive(path, asar_module=None, depth=0):
    if depth>8:fail()
    name=path.name.lower()
    with tempfile.TemporaryDirectory() as dest:
        target=pathlib.Path(dest)
        if name.endswith('.asar'):
            if not asar_module: fail()
            run(['node','-e','require(process.argv[1]).extractAll(process.argv[2],process.argv[3])',asar_module,str(path),dest])
        elif name.endswith('.7z'):
            run(['7z','x','-y','-o'+dest,str(path)])
        elif name.endswith(('.zip','.jar','.whl')):
            with zipfile.ZipFile(path) as archive:
                for member in archive.infolist():safe_name(member.filename,member.is_dir())
                archive.extractall(dest)
        elif name.endswith(('.tar','.tgz','.tar.gz','.tar.xz','.tar.bz2')):
            with tarfile.open(path,'r:*') as archive:
                for member in archive.getmembers():safe_name(member.name,member.isdir())
                archive.extractall(dest,filter='data')
        else:
            codec=gzip.open if name.endswith('.gz') else lzma.open if name.endswith('.xz') else bz2.open
            with codec(path,'rb') as contents, (target/path.stem).open('wb') as output:shutil.copyfileobj(contents,output)
        if not any(target.iterdir()):fail()
        scan_tree(target,asar_module,depth+1)

def scan_tree(root, asar_module=None, depth=0):
    root=root.resolve()
    for path in root.rglob('*'):
        rel=path.relative_to(root).as_posix()
        safe_name(rel,path.is_dir() and not path.is_symlink())
        if path.is_symlink():
            try: path.resolve(strict=True).relative_to(root)
            except (ValueError,FileNotFoundError): fail()
        elif path.is_file():
            if archive_name(path):scan_archive(path,asar_module,depth)
            else:
                with path.open('rb') as f: scan_stream(f,rel)
        elif not path.is_dir(): fail()

def installer(path, asar_module):
    with path.open('rb') as f: scan_stream(f)
    with tempfile.TemporaryDirectory() as dest:
        root=pathlib.Path(dest)
        if path.suffix=='.zip': run(['ditto','-x','-k',str(path),dest])
        elif path.suffix=='.exe': run(['7z','x','-y','-o'+dest,str(path)])
        elif path.suffix=='.deb': run(['dpkg-deb','-x',str(path),dest])
        elif path.suffix=='.AppImage': run([str(path),'--appimage-extract'],cwd=dest)
        else: fail()
        if not any(root.iterdir()): fail()
        scan_tree(root,asar_module)

def scan_image(path):
    # Every layer, including deleted files from lower layers, is checked before registry push.
    import json
    with tarfile.open(path,'r:*') as outer:
        manifest=json.load(outer.extractfile('manifest.json'))
        if len(manifest)!=1 or not manifest[0]['Layers']: fail()
        for entry in manifest:
            config=outer.extractfile(entry['Config'])
            scan_stream(config)
            for layer in entry['Layers']:
                with tarfile.open(fileobj=outer.extractfile(layer),mode='r|*') as archive:
                    for item in archive:
                        name=item.name.removeprefix('./')
                        if name in ('','.'): continue
                        # OS base layers legitimately contain public certificate/key examples and databases;
                        # the credential-name policy applies to all application and profile paths.
                        if name.startswith(('app/','opt/dshark/','root/','home/','data/','workspace/')): safe_name(name,item.isdir())
                        if item.isfile():
                            if archive_name(name) and name.startswith(('app/','opt/dshark/','root/','home/','data/','workspace/')):
                                with tempfile.TemporaryDirectory() as temp:
                                    nested=pathlib.Path(temp)/pathlib.PurePosixPath(name).name
                                    with nested.open('wb') as output:shutil.copyfileobj(archive.extractfile(item),output)
                                    scan_archive(nested)
                            else:scan_stream(archive.extractfile(item),name)


try:
    mode=sys.argv[1]
    if mode=='image': scan_image(pathlib.Path(sys.argv[2]))
    elif mode=='installer':
        asar_module=str(pathlib.Path(sys.argv[2]).resolve())
        for name in sys.argv[3:]: installer(pathlib.Path(name).resolve(),asar_module)
    elif mode=='tree': scan_tree(pathlib.Path(sys.argv[2]),str(pathlib.Path(sys.argv[3]).resolve()) if len(sys.argv)>3 else None)
    else: fail()
    print('OUTPUT_BOUNDARY_PASS')
except (Exception,KeyboardInterrupt) as error:
    if os.environ.get('DSHARK_GATE_LOCAL_DIAGNOSTIC') == '1' and os.environ.get('GITHUB_ACTIONS') != 'true':
        print('LOCAL_GATE_REASON='+str(error) if str(error) in {'private-file-name','credential-pattern','invalid-output'} else 'LOCAL_GATE_REASON=tool-or-format',file=sys.stderr)
    print('OUTPUT_BOUNDARY_BLOCKED',file=sys.stderr)
    sys.exit(1)
