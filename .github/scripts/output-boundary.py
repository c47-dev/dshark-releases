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
# Exact public PyPI CA bundles. Each path and complete file hash is required.
PUBLIC_CERTIFICATES = {
    # Debian python3-certifi 2022.9.24-1, independently extracted from the official package.
    'usr/lib/python3/dist-packages/certifi/cacert.pem': {'de5f02716b7fa8be36d37d2b1a2783dd22ee7c80855f46d8b4684397f11754f2'},
    'pip/_vendor/certifi/cacert.pem': {'bbc7e9c01d7551bb8a159b5dedd989b8ee3ce105aff522b68eb1b01bf854cab0', '94edeb66e91774fcae93a05650914e29096259a5c7e871a1f65d461ab5201b47', '2c11c3ce08ffc40d390319c72bc10d4f908e9c634494d65ed2cbc550731fd524'},
    'certifi/cacert.pem': {'bb92c6ac31c92f4f553bffd6bf093db02c858c23e111b0b4df9bafa3fdbe00d1'},
}

def public_certificates(name):
    # The longer pip path must not accidentally select the standalone certifi hash.
    normalized=name.replace('\\','/').lower()
    for path,hashes in PUBLIC_CERTIFICATES.items():
        if normalized==path or normalized.endswith('/'+path):return hashes
    return None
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
            if lower=='cacert.pem' and public_certificates(normalized):continue
            fail('private-file-name')

# This exact public npm package file contains an upstream browser-devtools public
# identifier. Verify the entire file hash and exact package-relative path; no
# generic credential-pattern exemption, no personal identifier or value stored.
PUBLIC_UPSTREAM = {
    # npm 0.3.0-rc.1, same public DevTools identifier as the prior chunk.
    'node_modules/@deepseek-ai/dsh-experimental-inspector/lib/devtools/chunks/common-CGxODWla.js':
        '1f02840148a390038588b899f763ebda3dbceb03f36953d845c9fac34783b1de',
    'node_modules/@deepseek-ai/dsh-experimental-inspector/lib/devtools/chunks/common-Bs7hSOUj.js':
        '1a0ce8e6c898767544356dbed6c1b06e86c9b85f1fa5330eff9777a66953b3e4',
    # Official pinned node base image (01d566e8...), Debian Chromium 156.0.8078.129-1~deb12u1,
    # PyPI av 16.0.1, gallery-dl 1.32.21, yt-dlp 2026.11.23; whole-file digests.
    'usr/lib/aarch64-linux-gnu/libgnutls.so.30.34.3': 'a28310df0a36465608473face05bf89b87759804bd0df83b161d564b9804b3fc',
    'usr/lib/x86_64-linux-gnu/libgnutls.so.30.34.3': '779b25d20249988bea2c1aa6bbeb218f5ae7ea8a9d30ce4f54ea37372965cc4b',
    'etc/chromium.d/apikeys': '61b46c4001c557d3e7ccd3cca67391edd550b3af4827720a093f84353bcb35d8',
    'av.libs/libgnutls-93c5c5db.so.30.40.3': 'a76713f4684908fec1b8e1d84d5d2d337cd21f838127b7203ff5882a965f2dd3',
    'av.libs/libgnutls-cd598300.so.30.40.3': '31e889e0ba9ead833b4bc4c0f0b66e172e2ecc479f2fad2240779fade582e810',
    'gallery_dl/extractor/blogger.py': '4355dd19604a21084d77c0af238f2f2dfd97ccbd57e3cee5a7339a893cd3a884',
    'gallery_dl/extractor/tenor.py': '5f3e4eac6272012c5e3eeaa92b9c1767bf6c31c6202fb8777351df05ea6924a6',
    'yt_dlp/extractor/cybrary.py': 'a12957ab0d90ce1bb75b2eeeb73127f86ade083e61eca27f283718cac31399aa',
    'yt_dlp/extractor/googledrive.py': '79891e046443ca05c02fe73516e7a3e658584f372d54a96dfad6ec0c908e91c5',
    'yt_dlp/extractor/shahid.py': 'f82c1f065f6aa3dd5ce8ee3491d4c49f245d1e7ba921b8cc0cc9c8658a634fbd',
    'yt_dlp/extractor/stacommu.py': 'e8defd529946c9dc13804cec33b42e58f52feaf8b33c9cf2f0662fddf2706a5b',
    'yt_dlp/extractor/wrestleuniverse.py': '1b1377fa93c211f4a9a32871a0047827ca6fb787e20fd63f06043e72a1e26f8c',
    # Official npm Codex 0.174.0, Qwen 0.29.4, and AWS nested-clients 3.997.54/3.998.6 documentation.
    'node_modules/@openai/codex-linux-arm64/vendor/aarch64-unknown-linux-musl/bin/codex': '33a9518a5c8a23bb9e6706f57dae81db0dd48c2f7defd024edb3e060411806f7',
    'node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex': '3ad531ae35b6619a9a6545d8d337aefb6efe9a63c7595da813a2c1e837944c1f',
    'node_modules/@qwen-code/qwen-code/bundled/qc-helper/docs/configuration/model-providers.md': '863449bbaa29ec6067256af8231a6811dbc2638f59d993b67863e983c430d1b7',
    'node_modules/@aws-sdk/nested-clients/dist-types/submodules/sts/commands/AssumeRoleCommand.d.ts': (
        'd6b5f96e31cdfcf6955ca63778db40cbf392b87934b6c0db399b5b71206ff609', '3d7ab66995737862524d4d9d43da48e60a915fc673042f644dc24db5b0cd03fe'),
    'node_modules/@aws-sdk/nested-clients/dist-types/submodules/sts/commands/AssumeRoleWithWebIdentityCommand.d.ts': (
        '93271217ff1125ad4250d78a14941f3cc59aa477eb10207bc72c709e82790bbe', 'fcd637ca89b240cc3a7271fcffdbf58c33c87489d92348135d8147649f3bc0b7'),
    # Official Devin 3000.13.4 public archives, both lockfile SHA256 verified.
    'opt/dshark/native-clis/devin/bin/devin': ('9846ceaa4da6c9f9db708a17f1ba2165cdc3c171356de4e01452c45aa9ea91df', '49a17f93c9cbc14ae0dcfdecdd825f6d85b2d832d5f62bbbf4d9bf94bb00f8a8'),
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

# Exact driver-matched Chrome for Testing 158.0.8127.88 upstream archive files.
# Windows/Linux require complete file hash; the signed macOS framework uses exact public fingerprints at its exact versioned path.
PUBLIC_DRIVER_BROWSER_FILES={
    'browser/chrome/linux-158.0.8127.88/chrome-linux64/chrome': ('1ce7865c612bd8a55b4a07b2df89350e408d603a52763b5902b48143b8033903', True, {'1b3835891a6cecc54d6d28a1b3e1513cc001ad7bddbb1c1521c36f7763e1ffc5', '34d464f64a851dff50696150faadf8b8f09acc1699317da6a4985119be6d11dc', '98c0108cb5187b9e0d2fe2b058fff45e3af45ddfe72b3e6df59ab1fafa8bd722', '76d0a2783815b7cc504688d7507d922871d8bd77ed7fdaa9af78340b8549ecf1'}),
    'browser/chrome/mac_arm-158.0.8127.88/chrome-mac-arm64/Google Chrome for Testing.app/Contents/Frameworks/Google Chrome for Testing Framework.framework/Versions/158.0.8127.88/Google Chrome for Testing Framework': ('bcd72e130baede29e66b60f6fcdad5b69aeafa8432ab410f61edb51b138acde1', False, {'1b3835891a6cecc54d6d28a1b3e1513cc001ad7bddbb1c1521c36f7763e1ffc5', '53fe277c7b4839401f5491687cdc9d02e79c3ef4f6b438c29f2f408739c65ed0', '76d0a2783815b7cc504688d7507d922871d8bd77ed7fdaa9af78340b8549ecf1', '3ad816e16b77c277be31ff3389409f80ba6ab4c2337e3a7021918fe952032e00'}),
    'browser/chrome/win64-158.0.8127.88/chrome-win64/chrome.dll': ('45fd0b011490e9ee53e93ec3ff5185ca6e1d37c8272d5e37d76c1093ddcb7393', True, {'a6a72fb29e3985c65d8214b80df43fae091c38197a7abb2965f68a78e0f8894b', '1b3835891a6cecc54d6d28a1b3e1513cc001ad7bddbb1c1521c36f7763e1ffc5', '362c42863a1256dd85b7babbc7a1e18545c0e4bfe8033dd32280f5f6921fb1e1', '76d0a2783815b7cc504688d7507d922871d8bd77ed7fdaa9af78340b8549ecf1'}),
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
    certificates=public_certificates(name)
    if certificates is not None and digest.hexdigest() not in certificates: fail('private-file-name')
    normalized=name.replace('\\','/')
    browser_hits = PUBLIC_BROWSER_HITS.get(pathlib.PurePosixPath(normalized).name,set()) if '/chromium-1255/' in '/'+normalized else set()
    driver_browser_hits = next((hits for path,(sha,strict,hits) in PUBLIC_DRIVER_BROWSER_FILES.items() if (normalized==path or normalized.endswith('/'+path)) and (not strict or digest.hexdigest()==sha)), set())
    if matches and not (matches<=browser_hits or matches<=driver_browser_hits) and not any((normalized==path or normalized.endswith('/'+path)) and digest.hexdigest() in ((values,) if isinstance(values,str) else values) for path,values in PUBLIC_UPSTREAM.items()):fail('credential-pattern')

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
        elif path.suffix=='.deb': run(['dpkg-deb','-R',str(path),dest])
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


if __name__=='__main__':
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
        category = str(error) if str(error) in {'private-file-name','credential-pattern','invalid-output'} else 'tool-or-format'
        print('OUTPUT_BOUNDARY_REASON='+category,file=sys.stderr)
        print('OUTPUT_BOUNDARY_BLOCKED',file=sys.stderr)
        sys.exit(1)
