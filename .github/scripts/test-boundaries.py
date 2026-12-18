"""Offline regression checks using synthetic fixtures only; no secret values or private source."""
import hashlib,io,json,os,pathlib,shutil,subprocess,sys,tarfile,tempfile,unittest,zipfile
from textwrap import dedent
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent
BASH=os.environ.get('TEST_BASH','bash')

def run(script,*args,env=None):
    return subprocess.run([sys.executable,str(HERE/script),*map(str,args)],capture_output=True,text=True,env=env)

class Boundaries(unittest.TestCase):
    def test_release_refs(self):
        script=(HERE/'release-ref.sh').as_posix()
        allowed=('release/0.0.11-beta.1', 'release/0.0.11-beta.2', 'release/0.0.11-hotfix.1')
        denied=('', 'release/0.0.11', 'release/0.0.11-beta.0', 'release/0.0.11-beta.extra.2', 'release/0.0.12-beta.2')
        for ref in allowed+denied:
            result=subprocess.run([BASH,'-c','source "$1"; release_ref 0.0.11 "$2"','fixture',script,ref],
                                  capture_output=True,text=True)
            if ref in allowed:
                self.assertEqual((result.returncode,result.stdout.strip()),(0,ref))
            else:
                self.assertEqual(result.returncode,1)

    @unittest.skipUnless(shutil.which('jq'), 'requires jq')
    def test_promotion_accepts_only_the_complete_freeze(self):
        root=HERE.parent.parent
        workflow=(root/'.github/workflows/publish-verified.yml').read_text()
        guard=dedent(workflow.split('      - name: Require the successful freeze and native acceptance run\n',1)[1]
                     .split('        run: |\n',1)[1].split('      - uses:',1)[0])
        freeze={'head_sha':'a'*40,'head_branch':'main','event':'workflow_dispatch','path':'.github/workflows/build.yml',
                'status':'completed','conclusion':'success','display_title':f'DSHark candidate 0.0.11 {"b"*40} release/0.0.11-beta.2'}
        verified=[{'name':'verified','conclusion':'success'}]
        gh='gh() { if [[ $2 == *"/jobs?"* ]]; then printf "%s" "$JOBS"; else printf "%s" "$FREEZE"; fi; }\n'
        with tempfile.TemporaryDirectory() as d:
            envfile=pathlib.Path(d)/'env'
            env={**os.environ,'BUILD_RUN_ID':'123','CHANNEL':'stable','GITHUB_SHA':'a'*40,
                 'GITHUB_ENV':str(envfile),'GITHUB_REPOSITORY':'fixture/distribution'}
            for run,jobs,expected in [(freeze,verified,0),(freeze,[],1),
                                      (freeze,verified+[{'name':'acceptance','conclusion':'skipped'}],1),
                                      ({**freeze,'conclusion':'failure'},verified,1),
                                      ({**freeze,'head_sha':'c'*40},verified,1)]:
                result=subprocess.run([BASH,'-c',gh+guard],cwd=root,env={**env,'FREEZE':json.dumps(run),
                                      'JOBS':json.dumps({'jobs':jobs})},capture_output=True,text=True)
                self.assertEqual(int(result.returncode!=0),expected,result.stderr)
            self.assertEqual(dict(line.split('=',1) for line in envfile.read_text().splitlines()),
                             {'VERSION':'0.0.11','REVISION':'b'*40,'BETA_VERSION':'0.0.11-beta.2'})
            target=dedent(workflow.split('      - name: Check publication target\n',1)[1]
                          .split('        run: |\n',1)[1].split('      - name:',1)[0])
            gh='gh() { case "$2" in --paginate) printf "%s" "$RELEASES";; */matching-refs/*) printf "%s" "$TAGS";; *) echo v0.0.10;; esac; }\n'
            for releases,tags,expected in [('[]','[]',0),('[{"tag_name":"v0.0.11"}]','[]',1),
                                          ('[]','[{"ref":"refs/tags/v0.0.11"}]',1)]:
                result=subprocess.run([BASH,'-c',gh+target],cwd=root,env={**env,'VERSION':'0.0.11',
                                      'RELEASES':releases,'TAGS':tags},capture_output=True,text=True)
                self.assertEqual(int(result.returncode!=0),expected,result.stderr)
            beta_env={**env,'CHANNEL':'beta','VERSION':'0.0.11','BETA_VERSION':'0.0.11-beta.2','TAGS':'[]'}
            for releases,expected in [('[{"tag_name":"v0.0.10"}]',0),('[{"tag_name":"v0.0.11-beta.2"}]',1)]:
                result=subprocess.run([BASH,'-c',gh+target],cwd=root,env={**beta_env,'RELEASES':releases},
                                      capture_output=True,text=True)
                self.assertEqual(int(result.returncode!=0),expected,result.stderr)
        self.assertLess(workflow.index("assert assets[f.name]['digest']"),workflow.index('gh release edit "$tag" --draft=false --latest'))

    def test_desktop_collects_only_available_platform_assets(self):
        workflow=(HERE.parent/'workflows'/'build.yml').read_text()
        collect=dedent('          mkdir -p ../../installers'+workflow.split('          mkdir -p ../../installers',1)[1]
                       .split('          node ../scripts/native-artifact-manifest.mjs',1)[0])
        for os_name,runner,packages,metadata in [
            ('macOS','macos-26',['mac-arm64.zip'],[]),
            ('Windows','windows-2025',['win-x64.exe'],['DSHark-0.0.11-win-x64.exe.blockmap','latest.yml']),
            ('Linux','ubuntu-24.04',['linux-x86_64.AppImage','linux-amd64.deb'],['latest-linux.yml']),
        ]:
            with self.subTest(runner=runner), tempfile.TemporaryDirectory() as d:
                root=pathlib.Path(d)
                app=root/'source'/'app'
                packaged=app/'dist-pack'
                packaged.mkdir(parents=True)
                expected=[f'DSHark-0.0.11-{suffix}' for suffix in packages]
                for file in expected+metadata:
                    (packaged/file).write_text('synthetic')
                result=subprocess.run([BASH,'-uc',collect],cwd=app,text=True,capture_output=True,
                                      env={**os.environ,'RUNNER_OS':os_name,'RUNNER_LABEL':runner,'VERSION':'0.0.11'})
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(sorted(x.name for x in (root/'installers').iterdir()),sorted(expected))
                self.assertEqual(sorted(x.name for x in (root/'update-metadata').iterdir()),sorted(metadata))

    def test_source_gate(self):
        with tempfile.TemporaryDirectory() as d:
            base=pathlib.Path(d); root=base/'source';root.mkdir();(root/'scripts').mkdir()
            (root/'scripts/release-inputs.json').write_bytes((HERE/'release-inputs.json').read_bytes())
            (root/'NOTICE').write_text('synthetic')
            def git(*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.DEVNULL,text=True).strip()
            git('init','-q');git('add','.');git('-c','user.name=Synthetic','-c','user.email=fixture@example.com','commit','-qm','fixture')
            env={**os.environ,'REVISION':git('rev-parse','HEAD'),'RUNNER_TEMP':str(base),'GITHUB_ENV':str(base/'env')}
            for name in list(env):
                if name.endswith(('_API_KEY','_TOKEN','_ACCESS_TOKEN','_REFRESH_TOKEN','_CLIENT_SECRET','_PASSWORD')):env.pop(name)
            def source():return subprocess.run(['node',str(HERE/'source-boundary.mjs'),str(root)],env=env,capture_output=True,text=True)
            self.assertEqual(source().returncode,0)
            self.assertIn('GIT_NO_LAZY_FETCH=1',(base/'env').read_text().splitlines())
            (root/'.env').write_text('synthetic')
            self.assertEqual(source().returncode,1)
            (root/'.env').unlink();env['OPENAI_API_KEY']='synthetic fixture'
            self.assertEqual(source().returncode,1)
            env.pop('OPENAI_API_KEY')
            excluded = root/'web/migration-design.md'; excluded.parent.mkdir()
            excluded.write_text('synthetic excluded blob')
            git('add','web/migration-design.md');git('-c','user.name=Synthetic','-c','user.email=fixture@example.com','commit','-qm','excluded fixture')
            env['REVISION']=git('rev-parse','HEAD')
            git('update-index','--skip-worktree','web/migration-design.md');excluded.unlink()
            self.assertEqual(source().returncode,1)
    def test_file_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);p=root/'synthetic.txt';p.write_text('public fixture')
            self.assertEqual(run('output-boundary.py','tree',root).returncode,0)
            (root/'.env').write_text('synthetic fixture')
            self.assertEqual(run('output-boundary.py','tree',root).returncode,1)
            (root/'.env').unlink()
            p.write_text('gh'+'p_'+'a'*40)
            r=run('output-boundary.py','tree',root)
            self.assertEqual(r.returncode,1);self.assertEqual(r.stderr.strip().splitlines(),['OUTPUT_BOUNDARY_REASON=credential-pattern','OUTPUT_BOUNDARY_BLOCKED'])
    def test_nested_archive_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);archive=root/'synthetic.zip'
            with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('data.txt','synthetic fixture')
            self.assertEqual(run('output-boundary.py','tree',root).returncode,0)
            with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('.env','synthetic fixture')
            self.assertEqual(run('output-boundary.py','tree',root).returncode,1)
    @unittest.skipUnless(shutil.which('dpkg-deb'), 'requires dpkg-deb')
    def test_deb_control_archive_is_inspected(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); package=root/'pkg'; control=package/'DEBIAN'
            control.mkdir(parents=True)
            (control/'control').write_text('Package: fixture\nVersion: 1\nArchitecture: all\nMaintainer: Fixture <fixture@example.invalid>\nDescription: Synthetic package\n')
            postinst=control/'postinst'
            archive=root/'fixture.deb'
            def inspect(body):
                postinst.write_text('#!/bin/sh\n# '+body+'\n')
                postinst.chmod(0o755)
                subprocess.run(['dpkg-deb','-Zxz','--build',str(package),str(archive)],check=True,capture_output=True)
                return run('output-boundary.py','installer',root,archive)
            self.assertEqual(inspect('synthetic fixture').returncode,0)
            self.assertEqual(inspect('gh'+'p_'+'a'*40).returncode,1)
    def test_first_party_maps_and_profile_names(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);vendor=root/'node_modules/dshark/node_modules/public-package';vendor.mkdir(parents=True)
            (vendor/'src.map').write_text('public fixture')
            (vendor/'cookies').mkdir();(vendor/'cookies/index.js').write_text('public fixture')
            self.assertEqual(run('output-boundary.py','tree',root).returncode,0)
            (root/'node_modules/dshark/private.js.map').write_text('synthetic first-party source map')
            self.assertEqual(run('output-boundary.py','tree',root).returncode,1)
            (root/'node_modules/dshark/private.js.map').unlink();(root/'Cookies').write_text('synthetic browser profile')
            self.assertEqual(run('output-boundary.py','tree',root).returncode,1)
    def test_driver_matched_browser_fingerprint_is_path_and_digest_scoped(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('synthetic_browser_gate',HERE/'output-boundary.py')
        gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
        fixture=('gh'+'p_'+'a'*40).encode(); extra=('gh'+'p_'+'b'*40).encode()
        digest=hashlib.sha256(fixture).hexdigest(); fingerprints={digest}
        strict='browser/chrome/win64-1.2.3.4/chrome-win64/chrome.dll'
        signed='browser/chrome/mac_arm-1.2.3.4/framework'
        gate.PUBLIC_DRIVER_BROWSER_FILES={strict:(digest,True,fingerprints),signed:(digest,False,fingerprints)}
        gate.scan_stream(io.BytesIO(fixture),'resources/'+strict)
        gate.scan_stream(io.BytesIO(fixture+b' changed signature'),'resources/'+signed)
        for data,path in [(fixture+b' changed',strict),(fixture,'private/chrome.dll'),(fixture,signed.replace('1.2.3.4','1.2.3.5')),(fixture+b' '+extra,signed)]:
            with self.assertRaises(ValueError):gate.scan_stream(io.BytesIO(data),path)

    def test_exact_upstream_file_exception(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('synthetic_gate',HERE/'output-boundary.py')
        gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
        fixture=('gh'+'p_'+'a'*40).encode()
        path='public-package/fixture.txt'; gate.PUBLIC_UPSTREAM={path:hashlib.sha256(fixture).hexdigest()}
        gate.scan_stream(io.BytesIO(fixture),path)
        with self.assertRaises(ValueError):gate.scan_stream(io.BytesIO(fixture+b' changed'),path)
        with self.assertRaises(ValueError):gate.scan_stream(io.BytesIO(fixture),'private/fixture.txt')
        with self.assertRaises(ValueError):gate.scan_stream(io.BytesIO(b'mutated CA fixture'),'certifi/cacert.pem')
    def test_lower_image_layer_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'image.tar'
            def image(name,body):
                layer=io.BytesIO()
                with tarfile.open(fileobj=layer,mode='w') as tf:
                    i=tarfile.TarInfo(name);i.size=len(body);tf.addfile(i,io.BytesIO(body))
                with tarfile.open(p,'w') as tf:
                    for n,b in [('manifest.json',json.dumps([{'Config':'config.json','Layers':['layer.tar']}]).encode()),('config.json',b'{}'),('layer.tar',layer.getvalue())]:
                        i=tarfile.TarInfo(n);i.size=len(b);tf.addfile(i,io.BytesIO(b))
            image('opt/dshark/synthetic.txt',b'public fixture');self.assertEqual(run('output-boundary.py','image',p).returncode,0)
            image('opt/dshark/.env',b'synthetic fixture');self.assertEqual(run('output-boundary.py','image',p).returncode,1)
    def test_beta_and_stable_publish_the_verified_product_notes(self):
        repository='fixture/releases'
        version='1.2.3'
        stable_url=f'https://github.com/{repository}/releases/download/v{version}/'
        beta_tag=f'v{version}-beta.2'
        product="## What's new\n\n### Fix · PR `#14`\n\nFix a Project error.\n\n### Feature · PR `#15`\n\nAdd a Beta choice.\n"
        names=['DSHark-1.2.3-'+name for name in ['win-x64.exe','mac-arm64.zip','linux-amd64.deb','linux-x86_64.AppImage']]
        links=''.join(f'[Download]({stable_url}{name})\n' for name in names+['SHA256SUMS.txt'])
        marker='<!-- candidate: 1.2.3-beta.2 -->\n'
        notes=product+marker+'\n<!-- downloads -->\n## Download\n'+links+'<!-- /downloads -->\n'
        with tempfile.TemporaryDirectory() as directory:
            root=pathlib.Path(directory)
            source=root/'notes.md'
            source.write_text(notes,encoding='utf-8')
            env={**os.environ,'VERSION':version,'BUILD_RUN_ID':'123','GITHUB_REPOSITORY':repository,'BETA_VERSION':'1.2.3-beta.2'}
            draft=root/'draft.md'
            draft.write_text('# DSHark 1.2.3\n\n'+product+marker,encoding='utf-8')
            self.assertEqual(run('render-release-notes.py','--check',draft,env=env).returncode,0)
            self.assertNotEqual(run('render-release-notes.py','--check',draft,env={**env,'BETA_VERSION':'1.2.3-beta.3'}).returncode,0)
            for channel,tag in [('stable','v'+version),('beta',beta_tag)]:
                with self.subTest(channel=channel):
                    output=root/channel
                    result=run('render-release-notes.py',source,output,env={**env,'CHANNEL':channel,'RELEASE_TAG':tag})
                    self.assertEqual(result.returncode,0,result.stderr)
                    body=output.read_text(encoding='utf-8')
                    self.assertIn(product,body+'\n')
                    if channel=='stable':
                        self.assertEqual(body,notes.replace(marker,""))
                    else:
                        self.assertTrue(body.startswith('DSHark 1.2.3 Beta 2 (verified candidate build 123).\n\n'))
                        self.assertNotIn(stable_url,body)
                        self.assertIn(f'https://github.com/{repository}/releases/download/{beta_tag}/{names[0]}',body)
                        self.assertIn(f'https://github.com/{repository}/releases/download/{beta_tag}/SHA256SUMS.txt',body)
            self.assertEqual(source.read_text(encoding='utf-8'),notes)
            for invalid in [product,notes.replace(marker,""),notes.replace(marker,"<!-- candidate: 1.2.3-beta.1 -->"),notes.replace(product,'Verified build.'),notes.replace('SHA256SUMS.txt','wrong'),notes+notes]:
                source.write_text(invalid,encoding='utf-8')
                for channel,tag in [('stable','v'+version),('beta',beta_tag)]:
                    rejected=run('render-release-notes.py',source,root/'invalid',env={**env,'CHANNEL':channel,'RELEASE_TAG':tag})
                    self.assertEqual(rejected.returncode,1)

    def test_promotion_requires_identical_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)/'inputs';root.mkdir()
            version='1.2.3';rev='a'*40;workflow='b'*40;tree='c'*40;img='ghcr.io/c47-dev/dshark@sha256:'+'d'*64
            groups={'installers-windows-2025':['win-x64.exe'],'installers-macos-26':['mac-arm64.zip'],'installers-ubuntu-24.04':['linux-x86_64.AppImage','linux-amd64.deb'],'updates-windows-2025':['win-x64.exe.blockmap','latest.yml'],'updates-ubuntu-24.04':['latest-linux.yml'],'candidate-record':[],'image-receipt-amd64':[],'image-receipt-arm64':[]}
            entries=[];def_digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            def add(p,name=None):entries.append({'name':name or p.name,'bytes':p.stat().st_size,'sha256':def_digest(p)})
            for group,files in groups.items():
                sub=root/group;sub.mkdir()
                for suffix in files:
                    name=suffix if suffix.startswith('latest') else f'DSHark-{version}-{suffix}'
                    p=sub/name
                    p.write_text(f'version: {version}\nfiles:\n  - url: synthetic\n' if name.startswith('latest') else 'synthetic '+name)
                    add(p)
                    if group.startswith('installers'):add(p,'DSHark-'+suffix)
            for runner in ['windows-2025','macos-26','ubuntu-24.04']:(root/f'installers-{runner}'/'native-artifact.json').write_text('{}')
            image_sources={arch:'ghcr.io/c47-dev/dshark@sha256:'+digit*64 for arch,digit in [('amd64','a'),('arm64','b')]}
            for arch,source in image_sources.items():(root/f'image-receipt-{arch}'/f'{arch}.txt').write_text(source+'\n')
            rec=root/'candidate-record'
            for name,text in [('dshark-release.json',json.dumps({'commit':rev,'image':img,'tag':'v'+version})),('SHA256SUMS.txt','synthetic sums'),('notes.md','synthetic notes')]:
                p=rec/name;p.write_text(text);add(p)
            (rec/'candidate.json').write_text(json.dumps({'schema':1,'version':version,'revision':rev,'sourceTree':tree,'workflow':workflow,'run':'123','image':img,'imageSources':image_sources,'files':entries}))
            env={**os.environ,'VERSION':version,'REVISION':rev,'BUILD_RUN_ID':'123','BUILD_WORKFLOW_REVISION':workflow,'SOURCE_TREE':tree}
            self.assertEqual(run('verify-promotion.py',root,pathlib.Path(d)/'verified',env=env).returncode,0)
            stable=pathlib.Path(d)/'stable'
            self.assertEqual(run('verify-promotion.py',root,stable,env={**env,'CHANNEL':'stable',
                                 'BETA_VERSION':version+'-beta.10'}).returncode,0)
            stable_manifest=json.loads((stable/'dshark-release.json').read_text())
            self.assertEqual(stable_manifest['tag'],'v'+version)
            self.assertEqual(stable_manifest['betaVersion'],version+'-beta.10')
            self.assertEqual((stable/'latest.yml').read_bytes(),(pathlib.Path(d)/'verified'/'latest.yml').read_bytes())
            beta=pathlib.Path(d)/'beta'
            beta_env={**env,'CHANNEL':'beta','BETA_VERSION':version+'-beta.10'}
            self.assertEqual(run('verify-promotion.py',root,beta,env=beta_env).returncode,0)
            self.assertEqual(json.loads((beta/'dshark-release.json').read_text())['tag'],'v'+version+'-beta.10')
            for name in ('latest.yml','latest-linux.yml'):
                self.assertEqual((beta/name).read_text(),(pathlib.Path(d)/'verified'/name).read_text().replace(
                    f'version: {version}\n',f'version: {version}-beta.10\n'))
            for name in (*[f['name'] for f in entries if f['name'].startswith('DSHark-')], 'candidate.json', 'SHA256SUMS.txt'):
                self.assertEqual((beta/name).read_bytes(),(pathlib.Path(d)/'verified'/name).read_bytes())
            self.assertEqual(run('verify-promotion.py',root,pathlib.Path(d)/'wrong-version',
                                 env={**beta_env,'BETA_VERSION':'1.2.4-beta.10'}).returncode,1)
            amd=root/'image-receipt-amd64'/'amd64.txt'
            amd.write_text(image_sources['arm64']+'\n')
            self.assertEqual(run('verify-promotion.py',root,pathlib.Path(d)/'changed-receipt',env=env).returncode,1)
            amd.write_text(image_sources['amd64']+'\n')
            (root/'installers-windows-2025'/f'DSHark-{version}-win-x64.exe').write_text('tampered')
            self.assertEqual(run('verify-promotion.py',root,pathlib.Path(d)/'blocked',env=env).returncode,1)
if __name__=='__main__':unittest.main()
