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
def proof_ok(proof):
    require(proof.count('Successfully verified package ')==1 and not re.search('^error:',proof,re.M|re.I),'missing successful signature record')
    require('Signature type: Repository' in proof and 'NuGet.org Repository by Microsoft' in proof,'missing NuGet repository signature')

def bind(records):
    material=json.dumps({k:[v['sha256'],v['sha512'],v['owners']] for k,v in records.items()},sort_keys=True).encode()
    require(hashlib.sha256(material).hexdigest()=='e33121724c9d73d042314b266ba865514deae52b9f114004c0c43fa8258c09ef','package hash or owner drift against 51570255940')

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
            if re.search(r'(^|/)(license|licence|notice|thirdparty|copyright|osmfeula)',n,re.I) and not n.endswith('/'):
                file=base+'-'+str(i)+'.txt'
                if 'eula' in n.lower():
                    file+='.sha256'
                    (out/file).write_text(hashlib.sha256(z.read(n)).hexdigest())
                else:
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
        proof_ok(proof)
        row['owners']=re.findall(r'^Owners: (.+)$',proof,re.M)
        expected={'xunit.v3':'xunit','coverlet.mtp':'daveMueller','microsoft.testing.platform':'Microsoft','cyclonedx':'CycloneDX'}.get(name.lower())
        if expected:
            require(any(expected in owners.split(', ') for owners in row['owners']),key+' owner changed')
        row['verified']=True
        write('packages.json',inventory)

def prepare_hook():
    folder=root/'probe'
    folder.mkdir()
    (folder/'Probe.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>')
    (folder/'StartupHook.cs').write_text("""using System;
using System.IO;
using System.Reflection;
using System.Diagnostics;
public class StartupHook {
 public static void Initialize() {
    if (Assembly.GetEntryAssembly()?.GetName().Name?.ToLowerInvariant()!="cyclonedx") return;
    var dest=Environment.GetEnvironmentVariable("ASSEMBLIES");
    AppDomain.CurrentDomain.ProcessExit += (_,__) => {
      var loaded=AppDomain.CurrentDomain.GetAssemblies();
      using var file=new StreamWriter(dest);
      file.WriteLine(Environment.Version+"|"+System.Runtime.InteropServices.RuntimeInformation.RuntimeIdentifier);
      foreach(var a in loaded) {
        if (a.IsDynamic || a.Location.Length==0) continue;
        var info=FileVersionInfo.GetVersionInfo(a.Location);
        file.WriteLine(a.GetName().Name+"|"+a.GetName().Version+"|"+info.ProductVersion+"|"+a.Location);
      }
    };
 }
}""")
    run('dotnet','build',folder,'-c','Release')

def rejects(fn,*args):
    try:
        fn(*args)
    except (ValueError, FileNotFoundError):
        return
    raise ValueError('negative accepted '+fn.__name__)

def trace(project,d,version,candidate=False):
    reportfile=out/(version+'-loaded.txt')
    log=out/(version+'-host.log')
    values=dict(DOTNET_STARTUP_HOOKS=str(root/'probe/bin/Release/net10.0/Probe.dll'),
                ASSEMBLIES=str(reportfile),DOTNET_HOST_TRACE='1',DOTNET_HOST_TRACEFILE=str(log),
                COREHOST_TRACE='1',COREHOST_TRACEFILE=str(log))
    env.update(values)
    try:
        run(tools/'dotnet-CycloneDX',project,'-o',d,*(['--output-format','Json'] if candidate else ['--json']),'--disable-package-restore')
    finally:
        for key in values:
            env.pop(key,None)
    def verify(file):
        require(file.stat().st_size>100,'missing trace')
        lines=reportfile.read_text().splitlines()
        require(lines[0]=='10.0.16|linux-x64','unreviewed host '+lines[0])
        files={}
        for entry in lines[1:]:
            name,assembly,info,path=entry.split('|')
            files[name]=dict(path=path,assembly=assembly,version=info,sha256=digest(Path(path)))
            if name in ('System.Text.Json','System.Formats.Asn1','System.Private.CoreLib'):
                require('/shared/Microsoft.NETCore.App/10.0.16/' in path,'unexpected shared binary')
        require({'CycloneDX','System.Private.CoreLib'}<=set(files),'missing host')
        write(version+'-assemblies.json',files)
        fw=Path(files['System.Private.CoreLib']['path']).parent
        write(version+'-framework.json',{name:dict(path=str(fw/name),sha256=digest(fw/name)) for name in ('System.Formats.Asn1.dll','System.Text.Json.dll')})
    rejects(verify,root/'absent-trace')
    verify(log)
    original=reportfile.read_text()
    try:
        reportfile.write_text(original.replace('10.0.16|linux-x64','6.0.2|linux-x64'))
        rejects(verify,log)
    finally:
        reportfile.write_text(original)

def verify_edges(graph,bom):
    names={n.lower():e['resolved'] for n,e in graph.items() if e['type'].lower()!='project'}
    expected={(n.lower(),dep.lower()) for n,e in graph.items() if n.lower() in names for dep in e.get('dependencies',{})}
    refs={x['bom-ref']:x['name'].lower() for x in bom['components'] if x.get('purl','').startswith('pkg:nuget/')}
    actual={(refs[x['ref']],refs[v]) for x in bom['dependencies'] if x['ref'] in refs for v in x['dependsOn']}
    require(expected==actual,'edge mismatch '+str(expected^actual))
    return len(actual)

def pack(prod,version):
    run('dotnet','pack',prod,'-c','Release','--no-build','-o',prod/'pkg')
    file,=(prod/'pkg').glob('*.nupkg')
    def validate(path):
        with zipfile.ZipFile(path) as z:
            entries=z.namelist()
            ns=ET.fromstring(z.read(next(k for k in entries if k.endswith('.nuspec'))))
            require(not ns.findall('.//{*}dependency') and [k for k in entries if k.lower().endswith('.dll')]==['lib/net10.0/Lib.dll'],'unexpected package payload')
            return entries
    write(version+'-distribution.json',dict(files=validate(file),sha256=digest(file)))
    copy=shutil.copy(file,root/'leak.nupkg')
    with zipfile.ZipFile(copy,'a') as z:
        z.write(next(cache.rglob('xunit.v3.assert.dll')),'lib/net10.0/xunit.v3.assert.dll')
    rejects(validate,copy)

def validate_targets(docs):
    result={}
    for doc in docs:
        for tfm,packages in doc['targets'].items():
            require(tfm not in result,'duplicate target')
            result[tfm]={}
            for key in packages:
                require(key in doc['libraries'],'missing library '+key)
                result[tfm][key]=doc['libraries'][key]
    return result

def cli():
    pkg=root/'cyclonedx.5.2.0.nupkg'
    fetch('https://api.nuget.org/v3-flatcontainer/cyclonedx/5.2.0/cyclonedx.5.2.0.nupkg',pkg)
    inspect(pkg)
    prepare_hook()
    local=root/'approved'
    local.mkdir()
    shutil.copy(pkg,local/pkg.name)
    private=root/'install.config'
    private.write_text(f'<configuration><packageSources><clear/><add key="verified" value="{local}"/></packageSources></configuration>')
    run('dotnet','tool','install','CycloneDX','--version','5.2.0','--tool-path',tools,'--configfile',private)
    with zipfile.ZipFile(pkg) as z:
        for name in z.namelist():
            if name.endswith('.runtimeconfig.json'):
                write(name.replace('/','-'),json.loads(z.read(name)))
        dlls=[p for p in tools.rglob('*.dll') if p.name.lower()=='cyclonedx.dll']
        require(dlls,'missing installed tool')
        for path in dlls:
            require(any(z.read(n)==path.read_bytes() for n in z.namelist() if n.endswith('/'+path.name)),'tool mismatch')
    write('tool-install.json',{str(p):digest(p) for p in dlls})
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

def regression(project,d,version):
    test=d/'Tests.cs'
    source=test.read_text()
    test.write_text(source.replace('Calc.Abs(-1)','Calc.Abs(1)'))
    try:
        dest=d/'regression'
        run('dotnet','test','--project',project,'-c','Release','--no-restore','--report-trx','--coverlet','--coverlet-output-format','cobertura','--results-directory',dest)
        xml,=dest.rglob('*.xml')
        trx,=dest.rglob('*.trx')
        shutil.copy(xml,out/(version+'-regression.xml'))
        shutil.copy(trx,out/(version+'-regression.trx'))
        node=ET.parse(xml).getroot()
        require(node.find(".//class[@name='Calc']") is not None,'missing production class')
        rate=int(node.attrib['branches-covered'])/int(node.attrib['branches-valid'])
        require(0<rate<1,'did not exercise branch regression')
        rejects(gate,rate,1,0)
        rejects(gate,rate,0,1)
        return dict(branchRate=rate,thresholdRejected=True,regressionRejected=True)
    finally:
        test.write_text(source)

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
    def exact(resolved):
        require(all((k.lower(),v) in resolved for k,v in refs.items()),'pin mismatch')
        require([v for k,v in resolved if k=='coverlet.mtp']==[version],'duplicate pin')
    exact(expected)
    rejects(exact,(expected-{('coverlet.mtp',version)})|{('coverlet.mtp','7.0.0')})
    rejects(exact,expected|{('coverlet.mtp','0.0.0')})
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
        shutil.copy(trx,out/(version+'-'+dest.name+'.trx'))
        rejects(ET.parse,root/'absent.trx')
        outcomes=[x.attrib['outcome'] for x in ET.parse(trx).findall('.//{*}UnitTestResult')]
        require(outcomes.count('Passed')==3-int(bad) and outcomes.count('Failed')==int(bad) and outcomes.count('NotExecuted')==1,'outcomes '+str(outcomes))
        counts=ET.parse(trx).find('.//{*}Counters').attrib
        write(version+'-'+dest.name+'.json',counts)
        require([int(counts[k]) for k in ('total','passed','failed','notExecuted')]==[4,3-int(bad),int(bad),1],'TRX counts')
    tests(False)
    tests(True)
    xml,=(d/'green').rglob('*.xml')
    shutil.copy(xml,out/(version+'-coverage.xml'))
    cov=ET.parse(xml).getroot()
    def production(doc):
        require(doc.find(".//package[@name='Lib']//class[@name='Calc']") is not None,'missing production module')
    production(cov)
    changed=ET.fromstring(ET.tostring(cov))
    changed.find('packages').clear()
    rejects(production,changed)
    for kind in ['lines','branches']:
        rate=int(cov.attrib[kind+'-covered'])/int(cov.attrib[kind+'-valid'])
        gate(rate,1,1)
    require(checks['CycloneDX']['passed'],'CLI unavailable')
    trace(project,d,version)
    bom=json.loads((d/'bom.json').read_text())
    write(version+'-bom.json',bom)
    got={(x['name'].lower(),x['version']) for x in bom['components'] if x.get('purl','').startswith('pkg:nuget/')}
    require(expected==got,'SBOM difference '+str(expected^got))
    edges=verify_edges(graph,bom)
    changed=json.loads(json.dumps(bom))
    next(x for x in changed['dependencies'] if x['ref'].startswith('pkg:nuget/') and x['dependsOn'])['dependsOn'].pop()
    rejects(verify_edges,graph,changed)
    check('pack-'+version,lambda:pack(prod,version))
    check('regression-'+version,lambda:regression(project,d,version))
    return dict(edges=edges,packages=len(expected),sbomMatched=True,lines=cov.attrib["lines-covered"],branches=cov.attrib["branches-covered"])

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

def feed(path):
    import gzip
    data=path.read_bytes()
    if data.startswith(b'\x1f\x8b'):
        data=gzip.decompress(data)
    return json.loads(data)

def bundle(candidate=False):
    docs=[json.loads(p.read_text()) for p in out.glob('cyclonedx-*-deps-*.json')]
    per_target=validate_targets(docs)
    write('target-libraries.json',per_target)
    if not candidate:
        variants=json.loads(json.dumps(docs))
        first=variants[0]
        items=next(iter(first['targets'].values()))
        key='System.Text.Json/6.0.2'
        for mapping in [items,first['libraries']]:
            mapping['System.Text.Json/6.0.9']=mapping.pop(key)
        altered=validate_targets(variants)
        require(sum(key in records for records in altered.values())==1,'target version loss')
        damaged=json.loads(json.dumps(docs))
        del damaged[0]['libraries'][next(iter(damaged[0]['libraries']))]
        rejects(validate_targets,damaged)
    libs={k:v for entries in per_target.values() for k,v in entries.items()}
    require(libs,'no CLI manifest')
    targets={}
    errors=[]
    for key,item in libs.items():
        if item['type']!='package':
            continue
        n,v=key.lower().split('/')
        require(re.fullmatch('[a-z0-9_.+-]+',n) and re.fullmatch('[a-z0-9_.+-]+',v),'invalid package')
        targets.setdefault(n,[]).append(v)
        pkg=root/(n+'.'+v+'.nupkg')
        try:
            fetch(f'https://api.nuget.org/v3-flatcontainer/{n}/{v}/{pkg.name}',pkg)
            inspect(pkg)
        except Exception as exc:
            errors.append([key,str(exc)[:160]])
    write('cli-inspection-errors.json',errors)
    if not candidate:
        tampered=root/'altered.nupkg'
        tampered.write_bytes((root/'cyclonedx.5.2.0.nupkg').read_bytes()[:1000])
        bind(inventory)
        altered=dict(inventory)
        altered['CycloneDX/5.2.0']=dict(altered['CycloneDX/5.2.0'],owners=['wrong'])
        rejects(bind,altered)
        rejects(lambda:proof_ok(run('dotnet','nuget','verify',tampered,'--all')))
        write('replay.json',dict(baseline=51570255940,packages=len(inventory),identicalHashesAndOwners=True,invalidPackageRejected=True,wrongOwnerRejected=True))
        for tool in ['cyclonedx','coverlet.mtp','microsoft.testing.platform','xunit.v3']:
            fetch(f'https://api.nuget.org/v3-flatcontainer/{tool}/index.json',out/(tool+'-versions.json'))
    index=root/'index.json'
    fetch('https://api.nuget.org/v3/vulnerabilities/index.json',index)
    write('advisory-index.json',feed(index))
    hits={}
    for page in feed(index):
        url=page['@id']
        require(url.startswith('https://api.nuget.org/v3-vulnerabilities/'),'audit origin')
        fetch(url,root/'page.json')
        for name,records in feed(root/'page.json').items():
            if name in targets:
                hits.setdefault(name,[]).extend(records)
    write('cli-advisory-candidates.json',hits)
    write('cli-versions.json',targets)
    scanner=root/'scanner'
    scanner.mkdir(exist_ok=True)
    (scanner/'Audit.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType></PropertyGroup><ItemGroup><Reference Include="NuGet.Versioning"><HintPath>$(MSBuildBinPath)/NuGet.Versioning.dll</HintPath></Reference></ItemGroup></Project>')
    (scanner/'Program.cs').write_text('''using System;
using System.IO;
using System.Text.Json;
using NuGet.Versioning;
var versions = JsonDocument.Parse(File.ReadAllBytes(args[0])).RootElement;
var records = JsonDocument.Parse(File.ReadAllBytes(args[1])).RootElement;
using var output = new Utf8JsonWriter(File.Create(args[2]));
output.WriteStartArray();
foreach (var pkg in records.EnumerateObject()) {
 foreach (var selected in versions.GetProperty(pkg.Name).EnumerateArray()) {
 var version = NuGetVersion.Parse(selected.GetString());
 foreach (var record in pkg.Value.EnumerateArray()) {
  if (VersionRange.Parse(record.GetProperty("versions").GetString()).Satisfies(version)) {
   output.WriteStartObject();
   output.WriteString("name",pkg.Name);
   output.WriteString("version",version.ToString());
   output.WritePropertyName("advisory");
   record.WriteTo(output);
   output.WriteEndObject();
  }
 }
}
}
output.WriteEndArray();''')
    run('dotnet','run','--project',scanner,'--',out/'cli-versions.json',out/'cli-advisory-candidates.json',out/'cli-matches.json')
    matches=json.loads((out/'cli-matches.json').read_text())
    attributed={}
    for tfm,entries in per_target.items():
        attributed[tfm]=[item for item in matches if (item['name']+'/'+item['version']) in {k.lower() for k in entries}]
    write('target-advisories.json',attributed)
    require(not errors and not matches,'CLI inspection errors '+str(len(errors))+' advisory matches '+str(len(matches)))
    return len(targets)

check('cli-closure',bundle)

def lifecycle():
    data={}
    for tool,current in [('cyclonedx','5.2.0'),('coverlet.mtp','8.0.0'),('microsoft.testing.platform','2.5.3'),('xunit.v3','4.0.4')]:
        versions=json.loads((out/(tool+'-versions.json')).read_bytes())['versions']
        latest=max((v for v in versions if re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',v)),key=lambda v:tuple(map(int,v.split('.'))))
        data[tool]=dict(latestStable=latest,metadata={})
        for version in sorted({current,latest}|({'6.0.0'} if tool=='cyclonedx' else set())|({'10.1.1'} if tool=='coverlet.mtp' else set())):
            url='https://api.nuget.org/v3/registration5-gz-semver2/'+tool+'/'+version+'.json'
            fetch(url,root/'registration')
            reg=feed(root/'registration')
            catalog=reg['catalogEntry']
            require(catalog.startswith('https://api.nuget.org/'),'untrusted catalog origin')
            fetch(catalog,root/'catalog')
            entry=feed(root/'catalog')
            data[tool]['metadata'][version]=dict(url=url,catalog=catalog,listed=reg.get('listed'),published=entry.get('published'),license=entry.get('licenseExpression'),deprecation=entry.get('deprecation'),hash=entry.get('packageHash'),hashAlgorithm=entry.get('packageHashAlgorithm'),dependencies=entry.get('dependencyGroups'))
            write('lifecycle.json',data)
    return {k:v['latestStable'] for k,v in data.items()}

check('lifecycle',lifecycle)

def alternative(version):
    # Isolated alternatives from the static review in 51575982016.
    global out,inventory,tools
    previous=(out,inventory,tools)
    out=out/('candidate-'+version)
    out.mkdir()
    inventory={}
    tools=root/('tools-'+version)
    try:
        folder=root/('feed-'+version)
        folder.mkdir()
        pkg=folder/f'cyclonedx.{version}.nupkg'
        meta=json.loads((previous[0]/'lifecycle.json').read_text())['cyclonedx']['metadata'][version]
        require(meta['listed'] and not meta['deprecation'] and meta['license']=='Apache-2.0','lifecycle not verified')
        fetch('https://api.nuget.org/v3-flatcontainer/cyclonedx/'+version+'/'+pkg.name,pkg)
        expected={'6.0.0':'d1ab94ecb2db5bf91d7f270512978f833f44eba2c2def62e4261d66f8b2a43006e0faf0e7c0a1ff89ab3bce2045a1ef79da1dd692301618f44259a08ae0ef9af',
                  '6.3.2':base64.b64decode('g+Xna2tAlyUcf2rIzl8XWS1DP9urXFEcF+P36EdQcUj9OPo6iGzJg7mOAjn2jyz56YkwyevyLGwQlVwleKbI1g==').hex()}
        require(expected[version]==base64.b64decode(meta['hash']).hex()==digest(pkg,'sha512'),'candidate catalog hash mismatch')
        inspect(pkg)
        with zipfile.ZipFile(pkg) as archive:
            for n in archive.namelist():
                if n.endswith('.runtimeconfig.json'):
                    write(n.replace('/','-'),json.loads(archive.read(n)))
        # Preserve the advisory failure even when rights screening also blocks.
        security_error=None
        try:
            graph=bundle(True)
        except ValueError as error:
            security_error=str(error)
            write('security-block.json',dict(reason=security_error))
        # Two reviewed embedded MIT texts. Exact key AND license digest required.
        allowed={'Json.More.Net/1.9.0':'9cbf3bb21776b2444c1efd5f3026966c3708527f7452207330e5136d7adcda93',
                 'JsonPointer.Net/3.0.3':'9cbf3bb21776b2444c1efd5f3026966c3708527f7452207330e5136d7adcda93',
                 'System.Security.Cryptography.ProtectedData/4.4.0':'d7a68596ab69b06f51ca278a6545148e4269a9381c26d597c13df5d88e08cf5b'}
        terms={}
        for k,v in inventory.items():
            if v['license'] in ('MIT','Apache-2.0'):
                continue
            if k in allowed and any(digest(out/file)==allowed[k] for name,file in v['notices']):
                continue
            terms[k]=v['license']
        write('unapproved-terms.json',terms)
        write('preflight.json',dict(version=version,securityError=security_error,unapprovedTerms=terms,installAllowed=not security_error and not terms and version=='6.0.0'))
        require(security_error is None,security_error)
        require(not terms,'candidate blocked before install by '+str(sorted(terms)))
        require(version=='6.0.0','6.3.2 execution blocked')
        private=root/'candidate.config'
        private.write_text(f'<configuration><packageSources><clear/><add key="verified" value="{folder}"/></packageSources></configuration>')
        run('dotnet','tool','install','CycloneDX','--version',version,'--tool-path',tools,'--configfile',private)
        with zipfile.ZipFile(pkg) as archive:
            installed=[x for x in tools.rglob('*.dll') if x.name.lower()=='cyclonedx.dll']
            require(installed and all(any(archive.read(n)==x.read_bytes() for n in archive.namelist() if n.endswith('/'+x.name)) for x in installed),'installed CLI differs')
            write('installed.json',{str(x):digest(x) for x in installed})
        run(tools/'dotnet-CycloneDX','--version')
        graphs={}
        for v in ['8.0.0','10.1.1']:
            d=root/v
            (d/'bom.json').unlink()
            trace(d/'Fixture.csproj',d,v,True)
            bom=json.loads((d/'bom.json').read_text())
            write(v+'-bom.json',bom)
            graphdata=json.loads((d/'packages.lock.json').read_text())['dependencies']['net10.0']
            expected={(n.lower(),e['resolved']) for n,e in graphdata.items() if e['type'].lower()!='project'}
            actual={(x['name'].lower(),x['version']) for x in bom['components'] if x.get('purl','').startswith('pkg:nuget/')}
            require(expected==actual,'candidate graph mismatch '+str(expected^actual))
            graphs[v]=dict(packages=len(actual),edges=verify_edges(graphdata,bom))
        return dict(dependencies=graph,graphs=graphs)
    finally:
        out,inventory,tools=previous

for candidate in ('6.3.2','6.0.0'):
    check('alternative-'+candidate,lambda:alternative(candidate))

def compare_releases():
    # Static archive review only. No restoration, installation or execution.
    releases=json.loads((out/'cyclonedx-versions.json').read_bytes())['versions']
    releases=releases[releases.index('5.2.0'):]
    metadata={}
    def archive(name,version):
        require(re.fullmatch('[a-z0-9.+-]+',version) and re.fullmatch('[a-z0-9.-]+',name),'unexpected coordinate')
        key=name+'/'+version
        target=root/(name+'.'+version+'.nupkg')
        if key not in metadata:
            url='https://api.nuget.org/v3-flatcontainer/'+key+'/'+target.name
            fetch(url,target)
            proof=run('dotnet','nuget','verify',target,'--all','--verbosity','detailed')
            proof_ok(proof)
            with zipfile.ZipFile(target) as z:
                meta=ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith('.nuspec')))).find('{*}metadata')
                require(meta.findtext('{*}id').lower()==name and meta.findtext('{*}version')==version,'identity drift')
                owners=re.findall(r'^Owners: (.+)$',proof,re.M)
                if name=='cyclonedx':
                    require('CycloneDX' in owners,'owner mismatch')
                terms=meta.findtext('{*}license')
                files={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if re.search('license|eula|notice',n,re.I)}
                metadata[key]=dict(url=url,sha256=digest(target),sha512=digest(target,'sha512'),owners=owners,terms=terms,files=files)
                if terms and 'eula' in terms.lower():
                    require(terms in files,'missing agreement')
                    # Record hash and applicability indicators without redistributing binary terms.
                    agreement=z.read(terms).decode('utf-8-sig').lower()
                    metadata[key]['feeLanguage']='fee' in agreement and 'revenue' in agreement
                write('release-archives.json',metadata)
        return target
    rows={}
    for version in releases:
        pkg=archive('cyclonedx',version)
        with zipfile.ZipFile(pkg) as z:
            targets=validate_targets([json.loads(z.read(n)) for n in z.namelist() if n.endswith('.deps.json')])
        require(targets,'missing runtime manifest')
        rows[version]={}
        for tfm,items in targets.items():
            libs=[x.lower() for x in items if x.lower().split('/')[0] in ('json.more.net','jsonpointer.net','jsonschema.net','system.formats.asn1','system.text.json')]
            terms={}
            for x in libs:
                if x.startswith('json'):
                    archive(*x.split('/'))
                    terms[x]=metadata[x]['terms']
            rows[version][tfm]=dict(selectedLibraries=libs,terms=terms,feeReview=any('eula' in str(v).lower() for v in terms.values()))
        write('release-comparison.json',rows)
    return len(rows)

check('release-screen',compare_releases)

def action(name,sha):
    base=f'https://raw.githubusercontent.com/actions/{name}/{sha}/'
    lock=out/(name+'-lock.json')
    fetch(base+'package-lock.json',lock)
    entries={'checkout':[''],'upload-artifact':['upload/','merge/'],'setup-dotnet':['setup/','cache-save/'],'download-artifact':['']}
    files={}
    for folder in entries[name]:
        path='dist/'+folder+'index.js'
        file=root/'bundle.js'
        fetch(base+path,file)
        files[path]=dict(sha256=digest(file),size=file.stat().st_size,buffersMarker=b'node_modules/buffers/' in file.read_bytes())
    write(name+'-entries.json',files)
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
def reconcile():
    required=['execution.log','packages.json','cli-matches.json','buffers-files.json','cli-versions.json']
    for v in ['8.0.0','10.1.1']:
        required.extend(v+'-'+f for f in ['lock.json','green.json','red.json','bom.json','audit.json','coverage.xml'])
    manifest={str(p.relative_to(out)):digest(p) for p in out.rglob('*') if p.is_file() and p.name!='results.json'}
    required.extend(['target-advisories.json','replay.json','release-comparison.json','release-archives.json'])
    for candidate in ('6.0.0','6.3.2'):
        required.extend('candidate-'+candidate+'/'+f for f in ['preflight.json','packages.json','target-libraries.json','target-advisories.json','cli-matches.json'])
    for v in ('8.0.0','10.1.1'):
        required.extend(v+'-'+k for k in ['assemblies.json','host.log','green.trx','red.trx','regression.trx','regression.xml','distribution.json'])
    require(all(k in manifest for k in required),'required evidence missing')
    require(all(value['verified'] for value in inventory.values()),'signature gap')
    write('manifest.json',dict(run=report['run'],attempt=report['attempt'],commit=report['commit'],files=manifest))
    return len(manifest)

check('evidence',reconcile)
write('results.json',report)
(out/'index.html').write_text('<!doctype html><meta charset=utf-8><title>R01</title><h1>TestOps tooling — blocked</h1><pre>'+html.escape(json.dumps(report,indent=2))+'</pre><h2>Evidence</h2>'+''.join(f'<p><a href="{p.name}">{p.name}</a></p>' for p in sorted(out.iterdir()) if p.is_file()))
sys.exit(1 if report['blockers'] or not all(c['passed'] for c in checks.values()) else 0)
