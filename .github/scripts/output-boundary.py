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
PUBLIC_CERTIFICATE = 'site-packages/pip/_vendor/certifi/cacert.pem'
PUBLIC_CERTIFICATE_SHA = 'bbc7e9c01d7551bb8a159b5dedd989b8ee3ce105aff522b68eb1b01bf854cab0'
PRIVATE_NAMES = {'credentials.json','auth.json','cookies.sqlite','cookies','login data','local state','web data','oauth-token.json','id_rsa','id_ed25519'}

def fail(reason='invalid-output'): raise ValueError(reason)
def safe_name(name):
    parts=pathlib.PurePosixPath(name.replace('\\','/')).parts
    normalized=name.replace('\\','/').lower()
    if not parts or '..' in parts or name.startswith(('/', '\\')): fail()
    if any(x in '/'+normalized+'/' for x in ('/.config/gcloud/','/.config/gh/','/.config/claude/','/.local/share/dshark/')): fail('private-file-name')
    if normalized.endswith('.map') and (normalized.startswith('src/') or any('/'+x in '/'+normalized for x in ('node_modules/dshark/','node_modules/dshark-engine/','opt/dshark/app/src/','opt/dshark/web/','resources/app/src/'))): fail('private-file-name')
    for p in parts:
        lower=p.lower()
        if lower in PRIVATE_COMPONENTS or lower in PRIVATE_NAMES or lower.startswith('.env.') or lower.endswith(PRIVATE_SUFFIXES):
            if lower=='cacert.pem' and name.replace('\\','/').endswith(PUBLIC_CERTIFICATE): continue
            fail('private-file-name')

# This exact public npm package file contains an upstream browser-devtools public
# identifier. Verify the entire file hash and exact package-relative path; no
# generic credential-pattern exemption, no personal identifier or value stored.
PUBLIC_UPSTREAM = {
    'node_modules/@deepseek-ai/dsh-experimental-inspector/lib/devtools/chunks/common-Bs7hSOUj.js':
        '1a0ce8e6c898767544356dbed6c1b06e86c9b85f1fa5330eff9777a66953b3e4',
}
def scan_stream(f, name=''):
    tail=b''; matched=False; digest=hashlib.sha256()
    while True:
        chunk=f.read(1024*1024)
        if not chunk: break
        window=tail+chunk
        digest.update(chunk)
        matched = matched or any(p.search(window) for p in TOKENS)
        tail=window[-512:]
    if name.replace('\\','/').endswith(PUBLIC_CERTIFICATE) and digest.hexdigest()!=PUBLIC_CERTIFICATE_SHA: fail('private-file-name')
    if matched and not any(name.replace('\\','/').endswith(path) and digest.hexdigest()==value for path,value in PUBLIC_UPSTREAM.items()): fail('credential-pattern')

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
                for member in archive.infolist():safe_name(member.filename)
                archive.extractall(dest)
        elif name.endswith(('.tar','.tgz','.tar.gz','.tar.xz','.tar.bz2')):
            with tarfile.open(path,'r:*') as archive:
                for member in archive.getmembers():safe_name(member.name)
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
        safe_name(rel)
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
                        if name.startswith(('app/','opt/dshark/','root/','home/','data/','workspace/')): safe_name(name)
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
