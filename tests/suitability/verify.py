"""Disposable, read-only R01 evidence. Never approves a dependency."""
import base64, hashlib, html, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path.cwd()
out = root / 'evidence'
out.mkdir()
env = os.environ
source = 'https://api.nuget.org/v3/index.json'
sdk = '10.0.405'
report = dict(run=env['GITHUB_RUN_ID'], attempt=env['GITHUB_RUN_ATTEMPT'],
              commit=env['GITHUB_SHA'], testops='fbfa3ea1ddcefd2d2801c60472b38e5d1f63fa31',
              accepted=False, checks={}, blockers=[
              'Independent suitability review required',
              'Package repository signatures do not establish author identity',
              'Verify commercial use and all redistribution notices, including embedded code',
              'Action lockfiles are not proof of shipped bundle reachability or a buffers grant'])
checks = report['checks']

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def write(path, data):
    (out / path).write_text(json.dumps(data, indent=2, sort_keys=True))

def check(name, fn):
    try:
        result = fn()
        checks[name] = dict(passed=True, result=result)
        print(name, 'verified', flush=True)
    except Exception as exc:
        checks[name] = dict(passed=False, error=str(exc)[:500])
        print(name, str(exc)[:500], flush=True)
    write('results.json', report)

def run(*args, cwd=root, fail=False):
    cmd = list(map(str, args))
    p = subprocess.run(cmd, cwd=cwd, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=240)
    with (out/'execution.log').open('a') as log:
        log.write('$ '+' '.join(cmd)+'\n'+p.stdout+'\nexit '+str(p.returncode)+'\n')
    require((p.returncode != 0) == fail, 'exit '+str(p.returncode)+' '+cmd[0]+' '+p.stdout[-320:])
    return p.stdout

def fetch(url, target):
    require(url.startswith('https://'), 'HTTPS only')
    run('curl','-fsS','--proto','=https','--retry','2','--max-time','100',url,'-o',target)

def digest(path, algorithm='sha256'):
    return hashlib.file_digest(path.open('rb'),algorithm).hexdigest()

def setup():
    tar = root/'sdk.tar.gz'
    fetch('https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.405/dotnet-sdk-10.0.405-linux-x64.tar.gz',tar)
    actual = digest(tar,'sha512')
    require(actual=='04194d97c08e371b9a91fa0617ad23dc6b228d3f7c776201c01af1433d569f95f3f30c88c6617c3bbc70f54eb8b4c4333a8b02bdb3ec80fb684dce54e2a37da5','SDK hash')
    home=root/'sdk'
    home.mkdir()
    run('tar','-xzf',tar,'-C',home)
    env.update(DOTNET_ROOT=str(home),PATH=str(home)+':'+env['PATH'])
    for file in ['LICENSE.txt','ThirdPartyNotices.txt']:
        if (home/file).exists():
            shutil.copy(home/file,out/file)
    require(run('dotnet','--version').strip()==sdk,'SDK drift')
    run('dotnet','--info')
    return dict(version=sdk,sha512=actual,metadata='dotnet/core@3e3ae8f925f839e60c74295b871de8b95b5b5baf release-notes/10.0/releases.json')

(root/'global.json').write_text(json.dumps(dict(sdk=dict(version=sdk,rollForward='disable'),
                                               test=dict(runner='Microsoft.Testing.Platform'))))
config=root/'NuGet.Config'
config.write_text(f'<configuration><packageSources><clear/><add key="nuget.org" value="{source}"/></packageSources><auditSources><clear/><add key="nuget.org" value="{source}"/></auditSources></configuration>')
check('sdk',setup)
pins={'xunit.v3':'4.0.4','Microsoft.Testing.Extensions.TrxReport':'2.5.3','Microsoft.Testing.Platform':'2.5.3'}
tools=root/'tools'
cache=Path(env['NUGET_PACKAGES'])
inventory={}
def inspect(pkg):
    with zipfile.ZipFile(pkg) as z:
        meta=ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith('.nuspec')))).find('{*}metadata')
        name=meta.findtext('{*}id')
        ver=meta.findtext('{*}version')
        key=name+'/'+ver
        if key in inventory:
            require(inventory[key]['sha256']==digest(pkg),'duplicate package mismatch')
            return
        base=name.lower()+'-'+ver
        require(re.fullmatch('[a-zA-Z0-9_.+-]+',base),'unsafe package id')
        notices=[]
        for i,n in enumerate(z.namelist()):
            if re.search(r'(^|/)(license|licence|notice|thirdparty|copyright)',n,re.I) and not n.endswith('/'):
                file=base+'-'+str(i)+'.txt'
                (out/file).write_bytes(z.read(n))
                notices.append([n,file])
            if n.endswith('.deps.json') and name.lower()=='cyclonedx':
                write(base+'-deps-'+str(i)+'.json',json.loads(z.read(n)))
        repo=meta.find('{*}repository')
        row=dict(sha256=digest(pkg),sha512=digest(pkg,'sha512'),authors=meta.findtext('{*}authors'),
                 license=meta.findtext('{*}license'),licenseUrl=meta.findtext('{*}licenseUrl'),
                 repository=repo.attrib if repo is not None else {},notices=notices,
                 signature='.signature.p7s' in z.namelist(),verified=False)
        inventory[key]=row
        write('packages.json',inventory)
        require(row['signature'],key+' missing signature')
        proof=run('dotnet','nuget','verify',pkg,'--all','--verbosity','detailed')
        row['owners']=re.findall(r'^Owners: (.+)
        row['verified']=True
        write('packages.json',inventory)

def cli():
    pkg=root/'cyclonedx.5.2.0.nupkg'
    fetch('https://api.nuget.org/v3-flatcontainer/cyclonedx/5.2.0/cyclonedx.5.2.0.nupkg',pkg)
    inspect(pkg)
    run('dotnet','tool','install','CycloneDX','--version','5.2.0','--tool-path',tools,'--configfile',config)
    run(tools/'dotnet-CycloneDX','--version')
    return digest(pkg)

def gate(rate, threshold, baseline):
    require(all(type(v) in (int,float) and 0<=v<=1 for v in [rate,threshold,baseline]),'invalid rate')
    require(rate>=max(threshold,baseline),'threshold or regression')

def consolidate(rows):
    require(len(rows)==7 and {r['category'] for r in rows}==set('build test code-quality coverage dependency-security sbom knowledge'.split()),'category mismatch')
    for r in rows:
        require(all(r[k]==report[k] for k in ('run','attempt','commit')) and r['passed'] is True,'stale or failed')

def negative():
    rows=[dict(category=c,run=report['run'],attempt=report['attempt'],commit=report['commit'],passed=True)
          for c in 'build test code-quality coverage dependency-security sbom knowledge'.split()]
    consolidate(rows)
    gate(.9,.8,.9)
    cases=[rows[:-1],rows+[rows[0]]]+[rows[1:]+[dict(rows[0],**{k:v})] for k,v in [('attempt','0'),('run','0'),('commit','wrong'),('passed',False)]]
    for fn,params in [(consolidate,[r]) for r in cases]+[(gate,t) for t in [(.5,.8,.4),(.8,.7,.9),(None,0,0)]]:
        try:
            fn(*params)
        except ValueError:
            continue
        raise ValueError('negative accepted')
    return 'Synthetic consolidation and threshold cases only'

check('negative',negative)
if checks['sdk']['passed']:
    check('CycloneDX',cli)

def fixture(version):
    d=root/version
    d.mkdir()
    prod=d/'lib'
    prod.mkdir()
    (prod/'Lib.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>')
    (prod/'Class.cs').write_text('public static class Calc { public static int Abs(int v) => v < 0 ? -v : v; }')
    refs={**pins,'coverlet.MTP':version}
    project=d/'Fixture.csproj'
    project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType><IsTestProject>true</IsTestProject><NuGetAuditMode>all</NuGetAuditMode><WarningsAsErrors>NU1900;NU1901;NU1902;NU1903;NU1904;NU1905</WarningsAsErrors></PropertyGroup><ItemGroup><Compile Remove="lib/**"/><ProjectReference Include="lib/Lib.csproj"/>'+''.join(f'<PackageReference Include="{n}" Version="[{v}]"/>' for n,v in refs.items())+'</ItemGroup></Project>')
    (d/'Tests.cs').write_text('''using Xunit;
public class Tests {
 [Fact] public void Positive() => Assert.Equal(1,Calc.Abs(1));
 [Fact] public void Negative() => Assert.Equal(1,Calc.Abs(-1));
 [Fact(Skip="fixture")] public void Skip() {}
 [Fact] public void Controlled() => Assert.Null(System.Environment.GetEnvironmentVariable("FAIL_FIXTURE"));
}''')
    run('dotnet','restore',project,'--configfile',config,'--use-lock-file')
    lock=json.loads((d/'packages.lock.json').read_text())
    write(version+'-lock.json',lock)
    graph=lock['dependencies']['net10.0']
    expected=set()
    for name,entry in graph.items():
        if entry['type'].lower()=='project':
            continue
        ver=entry['resolved']
        expected.add((name.lower(),ver))
        pkg=cache/name.lower()/ver/(name.lower()+'.'+ver+'.nupkg')
        inspect(pkg)
        metadata=json.loads((pkg.parent/'.nupkg.metadata').read_text())
        require(metadata['source']==source and metadata['contentHash']==entry['contentHash'],name+' lock metadata mismatch')
        write(version+'-sources.json',{n:json.loads((cache/n.lower()/e['resolved']/'.nupkg.metadata').read_text()) for n,e in graph.items() if e['type'].lower()!='project'})
    require(all((k.lower(),v) in expected for k,v in refs.items()),'pin mismatch')
    run('dotnet','restore',project,'--locked-mode','--configfile',config)
    audit=json.loads(run('dotnet','list',project,'package','--vulnerable','--include-transitive','--format','json','--no-restore'))
    write(version+'-audit.json',audit)
    require(audit.get('projects') and not audit.get('problems') and audit.get('sources')==[source] and all(not f.get('topLevelPackages') and not f.get('transitivePackages') for p in audit['projects'] for f in p.get('frameworks',[])),'audit findings or incomplete')
    run('dotnet','build',project,'--no-restore','-c','Release','-warnaserror')
    def tests(bad):
        dest=d/('red' if bad else 'green')
        if bad:
            env['FAIL_FIXTURE']='yes'
        try:
            run('dotnet','test','--project',project,'-c','Release','--no-build','--report-trx','--results-directory',dest,
                *([] if bad else ['--coverlet','--coverlet-output-format','cobertura']),fail=bad)
        finally:
            env.pop('FAIL_FIXTURE',None)
        trx,=dest.rglob('*.trx')
        counts=ET.parse(trx).find('.//{*}Counters').attrib
        write(version+'-'+dest.name+'.json',counts)
        require([int(counts[k]) for k in ('total','passed','failed','notExecuted')]==[4,3-int(bad),int(bad),1],'TRX counts')
    tests(False)
    tests(True)
    xml,=(d/'green').rglob('*.xml')
    shutil.copy(xml,out/(version+'-coverage.xml'))
    cov=ET.parse(xml).getroot()
    for kind in ['lines','branches']:
        rate=int(cov.attrib[kind+'-covered'])/int(cov.attrib[kind+'-valid'])
        gate(rate,1,1)
    require(checks['CycloneDX']['passed'],'CLI unavailable')
    run(tools/'dotnet-CycloneDX',project,'-o',d,'-F','Json','--disable-package-restore')
    bom=json.loads((d/'bom.json').read_text())
    write(version+'-bom.json',bom)
    got={(x['name'].lower(),x['version']) for x in bom['components'] if x.get('purl','').startswith('pkg:nuget/')}
    require(expected==got,'SBOM difference '+str(expected^got))
    return len(expected)

if checks['sdk']['passed']:
    for ver in ('8.0.0','10.1.1'):
        check('coverlet-'+ver,lambda:fixture(ver))

def licenses():
    projects={'xunit.v3':'xunit/xunit','coverlet.MTP':'coverlet-coverage/coverlet','Microsoft.Testing.Platform':'microsoft/testfx','CycloneDX':'CycloneDX/cyclonedx-dotnet'}
    found={}
    for key,row in inventory.items():
        name=key.split('/')[0]
        if name not in projects:
            continue
        commit=row['repository']['commit']
        require(re.fullmatch('[a-f0-9]{40}',commit),'unbound repository')
        path=out/(key.replace('/','-')+'-LICENSE')
        url=f'https://raw.githubusercontent.com/{projects[name]}/{commit}/LICENSE'
        fetch(url,path)
        found[key]=dict(source=url,sha256=digest(path))
    require(len(found)==5,'missing primary license')
    return found

check('licenses',licenses)

def bundle():
    libs={}
    for path in out.glob('cyclonedx-*-deps-*.json'):
        libs.update(json.loads(path.read_text())['libraries'])
    require(libs,'no CLI manifest')
    targets={}
    errors=[]
    for key,item in libs.items():
        if item['type']!='package':
            continue
        n,v=key.lower().split('/')
        require(re.fullmatch('[a-z0-9_.+-]+',n) and re.fullmatch('[a-z0-9_.+-]+',v),'invalid package')
        targets[n]=v
        pkg=root/(n+'.'+v+'.nupkg')
        try:
            fetch(f'https://api.nuget.org/v3-flatcontainer/{n}/{v}/{pkg.name}',pkg)
            inspect(pkg)
        except Exception as exc:
            errors.append([key,str(exc)[:160]])
    write('cli-inspection-errors.json',errors)
    index=root/'index.json'
    fetch('https://api.nuget.org/v3/vulnerabilities/index.json',index)
    write('advisory-index.json',json.loads(index.read_text()))
    hits={}
    for page in json.loads(index.read_text()):
        url=page['@id']
        require(url.startswith('https://api.nuget.org/v3-vulnerabilities/'),'audit origin')
        fetch(url,root/'page.json')
        for name,records in json.loads((root/'page.json').read_text()).items():
            if name in targets:
                hits.setdefault(name,[]).extend(records)
    write('cli-advisory-candidates.json',hits)
    write('cli-versions.json',targets)
    require(not errors and not hits,'CLI package or advisory scope needs review')
    return len(targets)

check('cli-closure',bundle)

def action(name,sha):
    base=f'https://raw.githubusercontent.com/actions/{name}/{sha}/'
    lock=out/(name+'-lock.json')
    fetch(base+'package-lock.json',lock)
    graph=json.loads(lock.read_text())['packages']
    matches={k:v for k,v in graph.items() if k.endswith('/buffers')}
    for path in ['LICENSE','dist/licenses.txt']:
        try:
            fetch(base+path,out/(name+'-'+path.split('/')[-1]))
        except ValueError:
            report['blockers'].append(name+' missing '+path)
    if matches:
        item=matches['node_modules/buffers']
        require(item['resolved']=='https://registry.npmjs.org/buffers/-/buffers-0.1.1.tgz','buffers source')
        pkg=root/'buffers.tgz'
        fetch(item['resolved'],pkg)
        algo,sri=item['integrity'].split('-',1)
        require(algo in ['sha512','sha1'] and base64.b64encode(bytes.fromhex(digest(pkg,algo))).decode()==sri,'buffers integrity')
        import tarfile
        with tarfile.open(pkg) as tar:
            write('buffers-files.json',dict(sha256=digest(pkg),files=tar.getnames()))
            write('buffers-package.json',json.load(tar.extractfile('package/package.json')))
    payload={}
    for k,v in graph.items():
        if k and 'version' in v:
            payload.setdefault(k.split('node_modules/')[-1],[]).append(v['version'])
    write(name+'-query.json',payload)
    run('curl','-fsS','--max-time','60','-H','Content-Type: application/json','--data-binary','@'+str(out/(name+'-query.json')),'https://registry.npmjs.org/-/npm/v1/security/advisories/bulk','-o',out/(name+'-advisories.json'))
    advisories=json.loads((out/(name+'-advisories.json')).read_text())
    if advisories:
        report['blockers'].append(name+' has advisory candidates requiring bundle reconciliation')
    return dict(commit=sha,sha256=digest(lock),packages=len(graph)-1,buffers=matches)

for name,sha in {"checkout":"11d5960a326750d5838078e36cf38b85af677262","setup-dotnet":"67a3573c9a986a3f9c594539f4ab511d57bb3ce9","upload-artifact":"ea165f8d65b6e75b540449e92b4886f43607fa02","download-artifact":"d3f86a106a0bac45b974a628896c90dbdf5c8093"}.items():
    check(name,lambda:action(name,sha))
write('results.json',report)
(out/'index.html').write_text('<!doctype html><meta charset=utf-8><title>R01</title><h1>TestOps tooling — blocked</h1><pre>'+html.escape(json.dumps(report,indent=2))+'</pre><h2>Evidence</h2>'+''.join(f'<p><a href="{p.name}">{p.name}</a></p>' for p in sorted(out.iterdir())))
sys.exit(1 if report['blockers'] or not all(c['passed'] for c in checks.values()) else 0)
,proof,re.M)
        expected={'xunit.v3':'xunit','coverlet.mtp':'daveMueller','microsoft.testing.platform':'Microsoft','cyclonedx':'CycloneDX'}.get(name.lower())
        if expected:
            require(any(expected in owners.split(', ') for owners in row['owners']),key+' owner changed')
        row['verified']=True
        write('packages.json',inventory)

def cli():
    pkg=root/'cyclonedx.5.2.0.nupkg'
    fetch('https://api.nuget.org/v3-flatcontainer/cyclonedx/5.2.0/cyclonedx.5.2.0.nupkg',pkg)
    inspect(pkg)
    run('dotnet','tool','install','CycloneDX','--version','5.2.0','--tool-path',tools,'--configfile',config)
    run(tools/'dotnet-CycloneDX','--version')
    return digest(pkg)

def gate(rate, threshold, baseline):
    require(all(type(v) in (int,float) and 0<=v<=1 for v in [rate,threshold,baseline]),'invalid rate')
    require(rate>=max(threshold,baseline),'threshold or regression')

def consolidate(rows):
    require(len(rows)==7 and {r['category'] for r in rows}==set('build test code-quality coverage dependency-security sbom knowledge'.split()),'category mismatch')
    for r in rows:
        require(all(r[k]==report[k] for k in ('run','attempt','commit')) and r['passed'] is True,'stale or failed')

def negative():
    rows=[dict(category=c,run=report['run'],attempt=report['attempt'],commit=report['commit'],passed=True)
          for c in 'build test code-quality coverage dependency-security sbom knowledge'.split()]
    consolidate(rows)
    gate(.9,.8,.9)
    cases=[rows[:-1],rows+[rows[0]]]+[rows[1:]+[dict(rows[0],**{k:v})] for k,v in [('attempt','0'),('run','0'),('commit','wrong'),('passed',False)]]
    for fn,params in [(consolidate,[r]) for r in cases]+[(gate,t) for t in [(.5,.8,.4),(.8,.7,.9),(None,0,0)]]:
        try:
            fn(*params)
        except ValueError:
            continue
        raise ValueError('negative accepted')
    return 'Synthetic consolidation and threshold cases only'

check('negative',negative)
if checks['sdk']['passed']:
    check('CycloneDX',cli)

def fixture(version):
    d=root/version
    d.mkdir()
    prod=d/'lib'
    prod.mkdir()
    (prod/'Lib.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>')
    (prod/'Class.cs').write_text('public static class Calc { public static int Abs(int v) => v < 0 ? -v : v; }')
    refs={**pins,'coverlet.MTP':version}
    project=d/'Fixture.csproj'
    project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType><IsTestProject>true</IsTestProject><NuGetAuditMode>all</NuGetAuditMode><WarningsAsErrors>NU1900;NU1901;NU1902;NU1903;NU1904;NU1905</WarningsAsErrors></PropertyGroup><ItemGroup><Compile Remove="lib/**"/><ProjectReference Include="lib/Lib.csproj"/>'+''.join(f'<PackageReference Include="{n}" Version="[{v}]"/>' for n,v in refs.items())+'</ItemGroup></Project>')
    (d/'Tests.cs').write_text('''using Xunit;
public class Tests {
 [Fact] public void Positive() => Assert.Equal(1,Calc.Abs(1));
 [Fact] public void Negative() => Assert.Equal(1,Calc.Abs(-1));
 [Fact(Skip="fixture")] public void Skip() {}
 [Fact] public void Controlled() => Assert.Null(System.Environment.GetEnvironmentVariable("FAIL_FIXTURE"));
}''')
    run('dotnet','restore',project,'--configfile',config,'--use-lock-file')
    lock=json.loads((d/'packages.lock.json').read_text())
    write(version+'-lock.json',lock)
    graph=lock['dependencies']['net10.0']
    expected=set()
    for name,entry in graph.items():
        if entry['type'].lower()=='project':
            continue
        ver=entry['resolved']
        expected.add((name.lower(),ver))
        pkg=cache/name.lower()/ver/(name.lower()+'.'+ver+'.nupkg')
        inspect(pkg)
        metadata=json.loads((pkg.parent/'.nupkg.metadata').read_text())
        require(metadata['source']==source and metadata['contentHash']==entry['contentHash'],name+' lock metadata mismatch')
        write(version+'-sources.json',{n:json.loads((cache/n.lower()/e['resolved']/'.nupkg.metadata').read_text()) for n,e in graph.items() if e['type'].lower()!='project'})
    require(all((k.lower(),v) in expected for k,v in refs.items()),'pin mismatch')
    run('dotnet','restore',project,'--locked-mode','--configfile',config)
    audit=json.loads(run('dotnet','list',project,'package','--vulnerable','--include-transitive','--format','json','--no-restore'))
    write(version+'-audit.json',audit)
    require(audit.get('projects') and not audit.get('problems') and audit.get('sources')==[source] and all(not f.get('topLevelPackages') and not f.get('transitivePackages') for p in audit['projects'] for f in p.get('frameworks',[])),'audit findings or incomplete')
    run('dotnet','build',project,'--no-restore','-c','Release','-warnaserror')
    def tests(bad):
        dest=d/('red' if bad else 'green')
        if bad:
            env['FAIL_FIXTURE']='yes'
        try:
            run('dotnet','test','--project',project,'-c','Release','--no-build','--report-trx','--results-directory',dest,
                *([] if bad else ['--coverlet','--coverlet-output-format','cobertura']),fail=bad)
        finally:
            env.pop('FAIL_FIXTURE',None)
        trx,=dest.rglob('*.trx')
        counts=ET.parse(trx).find('.//{*}Counters').attrib
        write(version+'-'+dest.name+'.json',counts)
        require([int(counts[k]) for k in ('total','passed','failed','notExecuted')]==[4,3-int(bad),int(bad),1],'TRX counts')
    tests(False)
    tests(True)
    xml,=(d/'green').rglob('*.xml')
    shutil.copy(xml,out/(version+'-coverage.xml'))
    cov=ET.parse(xml).getroot()
    for kind in ['lines','branches']:
        rate=int(cov.attrib[kind+'-covered'])/int(cov.attrib[kind+'-valid'])
        gate(rate,1,1)
    require(checks['CycloneDX']['passed'],'CLI unavailable')
    run(tools/'dotnet-CycloneDX',project,'-o',d,'-F','Json','--disable-package-restore')
    bom=json.loads((d/'bom.json').read_text())
    write(version+'-bom.json',bom)
    got={(x['name'].lower(),x['version']) for x in bom['components'] if x.get('purl','').startswith('pkg:nuget/')}
    require(expected==got,'SBOM difference '+str(expected^got))
    return len(expected)

if checks['sdk']['passed']:
    for ver in ('8.0.0','10.1.1'):
        check('coverlet-'+ver,lambda:fixture(ver))

def action(name,sha):
    base=f'https://raw.githubusercontent.com/actions/{name}/{sha}/'
    lock=out/(name+'-lock.json')
    fetch(base+'package-lock.json',lock)
    graph=json.loads(lock.read_text())['packages']
    matches={k:v for k,v in graph.items() if k.endswith('/buffers')}
    for path in ['LICENSE','dist/licenses.txt']:
        try:
            fetch(base+path,out/(name+'-'+path.split('/')[-1]))
        except ValueError:
            report['blockers'].append(name+' missing '+path)
    return dict(commit=sha,sha256=digest(lock),packages=len(graph)-1,buffers=matches)

for name,sha in {"checkout":"11d5960a326750d5838078e36cf38b85af677262","setup-dotnet":"67a3573c9a986a3f9c594539f4ab511d57bb3ce9","upload-artifact":"ea165f8d65b6e75b540449e92b4886f43607fa02","download-artifact":"d3f86a106a0bac45b974a628896c90dbdf5c8093"}.items():
    check(name,lambda:action(name,sha))
write('results.json',report)
(out/'index.html').write_text('<!doctype html><meta charset=utf-8><title>R01</title><h1>TestOps tooling — blocked</h1><pre>'+html.escape(json.dumps(report,indent=2))+'</pre><h2>Evidence</h2>'+''.join(f'<p><a href="{p.name}">{p.name}</a></p>' for p in sorted(out.iterdir())))
sys.exit(1 if report['blockers'] or not all(c['passed'] for c in checks.values()) else 0)
