#!/usr/bin/env python3
"""Build an isolated SwanSong/Cera port; never edit the root Iris shader source."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
TARGET=Path('/mnt/a400/Games/OneClient/clusters/1.8.9 Fabric/shaderpacks')

def version():
    value=(ROOT/'cera/VERSION').read_text().strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+',value): raise ValueError('Invalid Cera version')
    return value

def replace(path,old,new):
    text=path.read_text()
    if text.count(old)!=1: raise ValueError(f'Expected exactly one adaptation target in {path}: {old}')
    path.write_text(text.replace(old,new))

def stage(destination):
    destination=Path(destination)
    shutil.copytree(ROOT/'shaders',destination/'shaders')
    shaders=destination/'shaders'
    p=shaders/'lib/end/sky.glsl'
    assert 'btEndNoise' in p.read_text()
    p.write_text(p.read_text().replace('btEndNoise','gaux4'))
    replace(shaders/'shaders.properties','texture.composite.btEndNoise=', 'texture.composite.gaux4=')
    # Cera inherits vanilla blending. The mask already writes vec4(1), making
    # its own source alpha 1 even for translucent scene output on attachment 0.
    p=shaders/'shaders.properties'
    lines=p.read_text().splitlines()
    lines=[line for line in lines if not line.startswith('blend.')]
    lines=[re.sub(r'\b(?:FOG_POWDER_SNOW(?:_STRENGTH)?|FOG_DARKNESS(?:_STRENGTH)?)\b ?', '',line)
           if line.startswith(('screen.','sliders=')) else line for line in lines]
    p.write_text('\n'.join(lines)+'\n')
    replace(shaders/'lib/fog.glsl','uniform float darknessFactor;',
            '// No darkness status effect exists in Minecraft 1.8.9.\nconst float darknessFactor = 0.0;')
    p=shaders/'lib/settings.glsl'
    text=p.read_text()
    for name in ['FOG_DARKNESS','FOG_POWDER_SNOW']:
        text=re.sub(r'(?m)^#define '+name+r'$', '// Not available on 1.8.9: '+name,text)
    p.write_text(text)
    # Match the user's saved original BurntToast illumination setting; keep
    # exposure and tone mapping unchanged so custom sky is not brightened.
    replace(shaders/'lib/settings.glsl', '#define MIN_VISIBILITY_STRENGTH 0.08', '#define MIN_VISIBILITY_STRENGTH 0.20')
    p=shaders/'lib/settings.glsl'
    p.write_text(p.read_text()+'\n#define CERA_RESOURCEPACK_SKY\n')
    p=shaders/'shaders.properties'
    props=p.read_text().replace('MIN_VISIBILITY_STRENGTH=0.08','MIN_VISIBILITY_STRENGTH=0.20')
    props=props.replace('screen.Atmospherics=', 'screen.Atmospherics=CERA_RESOURCEPACK_SKY ')
    p.write_text(props)
    replace(shaders/'program/overworld/gbuffers_skybasic.fsh', 'void main() {',
            'void main() {\n#ifdef CERA_RESOURCEPACK_SKY\n    // Avoid adding native sky radiance beneath resource-pack sky layers.\n    discard;\n#endif')
    p=shaders/'lang/en_US.lang'
    p.write_text(p.read_text()+'\noption.CERA_RESOURCEPACK_SKY=Resource-pack Sky\noption.CERA_RESOURCEPACK_SKY.comment=Use with Fatcat or other custom-sky resource packs. Suppresses the native untextured sky layer to avoid a pale overlay. Disable for packs without custom skies.\n')
    # Full scene initialization is essential with layered/partially covered skies.
    replace(shaders/'program/overworld/deferred.fsh','const bool colortex1Clear = false;',
            '// Cera: resource-pack sky layers must not blend with previous frames.\nconst bool colortex1Clear = true;')
    p=shaders/'lib/buffers.glsl'
    p.write_text(p.read_text()+'\n// Cera: initialize uncovered void pixels before custom sky layers.\nconst vec4 colortex1ClearColor = vec4(0.0, 0.0, 0.0, 0.0);\n')
    # Native block IDs plus metadata in the 1.8.9 remapper; upper and lower
    # double plants occupy distinct metadata ranges.
    (shaders/'block.properties').write_text('''# Cera 1.8.9 numeric block IDs and metadata
block.10001=6 18 30 31 32 37 38 39 40 59 83 104 105 106 111 115 141 142 161 175 176 177
block.10018=18 161
block.10031=31
block.10059=6 37 38 39 40 59 83 115 141 142
block.10106=106
block.10051=51
block.10175=175:0 175:1 175:2 175:3 175:4 175:5 175:6 175:7
block.10176=175:8 175:9 175:10 175:11 175:12 175:13 175:14 175:15
block.10002=95 160
block.8=8 9
block.79=79
''')
    # Remove overlapping broad mappings: each legacy state should have one ID.
    replace(shaders/'block.properties','block.10001=6 18 30 31 32 37 38 39 40 59 83 104 105 106 111 115 141 142 161 175 176 177',
            'block.10001=30 32 104 105 111 176 177')
    # Installed SwanSong ColorBuffers.clear hardcodes colortex1 to WHITE and
    # ignores colortexNClearColor. Use unused colortex3 (black default) for
    # scene radiance instead; preserve colortex2 mask / colortex4 lighting LUT.
    replace(shaders/'program/overworld/deferred.fsh',
            'const bool colortex3Clear = false;', '// colortex3 is the scene target in this Cera build.')
    for path in shaders.rglob('*'):
        if not path.is_file() or path.suffix not in ('.glsl','.fsh','.vsh'): continue
        text=path.read_text()
        text=re.sub(r'\bcolortex1(?=[A-Za-z0-9_]*\b)', 'colortex3', text)
        text=re.sub(r'(DRAWBUFFERS:)([0-9]+)',
                    lambda match: match[1]+match[2].replace('1','3'),text)
        path.write_text(text)
    for name in ['CREDITS.txt','LICENSE.md']:
        shutil.copyfile(ROOT/name,destination/name)
    shutil.copytree(ROOT/'licenses',destination/'licenses')
    shutil.copyfile(ROOT/'cera/README.md',destination/'README.md')
    (destination/'VERSION').write_text(version()+'\n')
    (destination/'VARIANT').write_text('Cera 1.8.9\nIris source version '+(ROOT/'VERSION').read_text().strip()+'\n')
    return shaders

def build(output,install=False):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    archive=output/f'BurntToast_Cera_1.8.9_v{version()}.zip'
    with tempfile.TemporaryDirectory(prefix='burnttoast-cera-') as temporary:
        stage(temporary)
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as pack:
            for path in sorted(Path(temporary).rglob('*')):
                if not path.is_file(): continue
                info=zipfile.ZipInfo(path.relative_to(temporary).as_posix(),(2026,1,1,0,0,0))
                info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;info.create_system=3
                pack.writestr(info,path.read_bytes(),compresslevel=9)
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(f'{digest}  {archive.name}\n')
    if install:
        TARGET.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=TARGET,prefix='.BurntToast-Cera-',delete=False) as stream:
            tmp=Path(stream.name);stream.write(archive.read_bytes())
        tmp.replace(TARGET/archive.name)
        assert hashlib.sha256((TARGET/archive.name).read_bytes()).hexdigest()==digest
        print('Installed:',TARGET/archive.name)
    return archive

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'dist')
    parser.add_argument('--install',action='store_true')
    args=parser.parse_args()
    print(build(args.output,args.install))
