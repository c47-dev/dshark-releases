import hashlib,json,pathlib,re,shutil,sys,os

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def fail(): raise ValueError()
try:
    root=pathlib.Path(sys.argv[1]);dst=pathlib.Path(sys.argv[2]);dst.mkdir()
    expected={'installers-windows-2025','installers-macos-26','installers-ubuntu-24.04','updates-windows-2025','updates-ubuntu-24.04','candidate-record','image-receipt-amd64','image-receipt-arm64'}
    if {p.name for p in root.iterdir()}!=expected:fail()
    rec=root/'candidate-record';c=json.loads((rec/'candidate.json').read_text())
    for key,env in [('version','VERSION'),('revision','REVISION'),('run','BUILD_RUN_ID'),('workflow','BUILD_WORKFLOW_REVISION'),('sourceTree','SOURCE_TREE')]:
        if c[key]!=os.environ[env]:fail()
    if c['schema']!=1:fail()
    version=c['version'];needed={f'DSHark-{version}-{x}' for x in ['win-x64.exe','win-x64.exe.blockmap','mac-arm64.zip','linux-x86_64.AppImage','linux-amd64.deb']}
    needed|={'latest.yml','latest-linux.yml','dshark-release.json','SHA256SUMS.txt','notes.md'}
    aliases={f'DSHark-{suffix}':f'DSHark-{version}-{suffix}' for suffix in ['win-x64.exe','mac-arm64.zip','linux-x86_64.AppImage','linux-amd64.deb']}
    needed|=set(aliases)
    entries={f['name']:f for f in c['files']}
    if set(entries)!=needed or len(entries)!=len(c['files']):fail()
    groups={'installers-windows-2025':{f'DSHark-{version}-win-x64.exe','native-artifact.json'},'installers-macos-26':{f'DSHark-{version}-mac-arm64.zip','native-artifact.json'},'installers-ubuntu-24.04':{f'DSHark-{version}-linux-x86_64.AppImage',f'DSHark-{version}-linux-amd64.deb','native-artifact.json'},'updates-windows-2025':{f'DSHark-{version}-win-x64.exe.blockmap','latest.yml'},'updates-ubuntu-24.04':{'latest-linux.yml'},'candidate-record':{'candidate.json','dshark-release.json','SHA256SUMS.txt','notes.md'},'image-receipt-amd64':{'amd64.txt'},'image-receipt-arm64':{'arm64.txt'}}
    for group,names in groups.items():
        paths=list((root/group).iterdir())
        if {p.name for p in paths}!=names or any(not p.is_file() or p.is_symlink() for p in paths):fail()
    sources = c['imageSources']
    if set(sources) != {'amd64','arm64'} or sources['amd64'] == sources['arm64']: fail()
    for arch, digest_ref in sources.items():
        if not re.fullmatch(r'ghcr\.io/c47-dev/dshark@sha256:[a-f0-9]{64}', digest_ref): fail()
        if (root/f'image-receipt-{arch}'/f'{arch}.txt').read_text().strip() != digest_ref: fail()
    package_files={}
    for d in root.iterdir():
        if d.name in {'candidate-record','image-receipt-amd64','image-receipt-arm64'}:continue
        for p in d.iterdir():
            if p.name=='native-artifact.json':continue
            if p.name in package_files:fail()
            package_files[p.name]=p
    for name,f in entries.items():
        if name in aliases:src=package_files[aliases[name]]
        elif name in {'dshark-release.json','SHA256SUMS.txt','notes.md'}:src=rec/name
        else:src=package_files[name]
        if not src.is_file() or src.is_symlink() or src.stat().st_size!=f['bytes'] or digest(src)!=f['sha256']:fail()
        shutil.copyfile(src,dst/name)
    manifest=json.loads((dst/'dshark-release.json').read_text())
    if manifest['commit']!=c['revision'] or manifest['image']!=c['image'] or manifest['tag']!='v'+version:fail()
    channel=os.environ.get('CHANNEL')
    beta=os.environ.get('BETA_VERSION')
    if channel in {'stable','beta'}:
        if not beta or not re.fullmatch(re.escape(version)+r'-beta\.[1-9][0-9]*',beta):fail()
        manifest['betaVersion']=beta
    if channel=='beta':
        for name in ('latest.yml','latest-linux.yml'):
            path=dst/name
            original=path.read_text(encoding='utf-8')
            metadata,count=re.subn(r'^version: '+re.escape(version)+r'$', 'version: '+beta,original,flags=re.M)
            if count!=1:fail()
            path.write_text(metadata,encoding='utf-8')
        manifest['tag']='v'+beta
    if channel in {'stable','beta'}:
        (dst/'dshark-release.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    shutil.copyfile(rec/'candidate.json',dst/'candidate.json')
    print('PROMOTION_BYTES_PASS')
except Exception:
    print('PROMOTION_BYTES_BLOCKED',file=sys.stderr);sys.exit(1)
