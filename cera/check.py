#!/usr/bin/env python3
"""Validate the staged Cera pack and verify byte-identical Iris packaging."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile
import zipfile

import build
ROOT=build.ROOT
sys.path.insert(0,str(ROOT/'.github/scripts'))
import package
import validate

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    with tempfile.TemporaryDirectory(prefix='burnttoast-isolation-') as temporary:
        tmp=Path(temporary)
        before=digest(package.build(tmp/'iris-before'))
        staged=build.stage(tmp/'cera')
        artifact=build.build(tmp/'artifacts')
        after=digest(package.build(tmp/'iris-after'))
        assert before==after, 'Cera build changed Iris package'
        original_root,original_shaders=validate.ROOT,validate.SHADERS
        validate.ROOT=tmp
        validate.SHADERS=staged
        pairs=validate.entrypoints()
        count=0
        # Cera supplies MC_VERSION=10809 and does not define IS_IRIS.
        # Expand and compile directly instead of the Iris-only compile_pair.
        import subprocess
        for name,overrides in {**validate.VARIANTS,'native_sky':{'CERA_RESOURCEPACK_SKY':None}}.items():
            for vertex in pairs:
                paths=[]
                for suffix,stage in [('.vsh','.vert'),('.fsh','.frag')]:
                    source=validate.expand(vertex.with_suffix(suffix),overrides)
                    validate.validate_iris_directives(source)
                    source=source.replace('#version 330 compatibility','#version 330 compatibility\n#define MC_VERSION 10809')
                    target=tmp/('program'+stage);target.write_text(source);paths.append(str(target))
                result=subprocess.run(['glslangValidator','-l',*paths],capture_output=True,text=True)
                assert result.returncode==0, f'{name}/{vertex.relative_to(staged)}\n{result.stdout}{result.stderr}'
                count+=1
        validate.ROOT,validate.SHADERS=original_root,original_shaders
        with zipfile.ZipFile(artifact) as pack:
            props=pack.read('shaders/shaders.properties').decode()
            assert 'texture.composite.gaux4=texture/complementary-noise.png' in props
            assert not any(line.startswith('blend.') for line in props.splitlines())
            assert 'btEndNoise' not in pack.read('shaders/lib/end/sky.glsl').decode()
            assert pack.read('VARIANT').startswith(b'Cera 1.8.9')
            for name in ['FOG_DARKNESS','FOG_POWDER_SNOW']:
                assert all(name not in line for line in props.splitlines() if line.startswith(('screen.','sliders=')))
        for path in staged.rglob('*'):
            if not path.is_file() or path.suffix not in ('.fsh','.vsh','.glsl'):continue
            source=path.read_text()
            import re
            assert not re.search(r'\bcolortex1[A-Za-z0-9_]*',source),path
            for targets in re.findall(r'DRAWBUFFERS:([0-9]+)',source):assert '1' not in targets,path
        assert 'const bool colortex3Clear = true;' in (staged/'program/overworld/deferred.fsh').read_text()
        assert 'colortex3Format = R11F_G11F_B10F' in (staged/'lib/buffers.glsl').read_text()
        assert 'DRAWBUFFERS:32' in (staged/'program/overworld/gbuffers_hand.fsh').read_text()
        assert 'texture2D(colortex3' in (staged/'program/overworld/composite.fsh').read_text()
        assert '#define MIN_VISIBILITY_STRENGTH 0.20' in (staged/'lib/settings.glsl').read_text()
        assert 'CERA_RESOURCEPACK_SKY' in (staged/'shaders.properties').read_text()
        # Unique numeric ID/metadata mappings; prevent ambiguous vegetation IDs.
        mappings={}
        for line in (staged/'block.properties').read_text().splitlines():
            if not line.startswith('block.'):continue
            key,tokens=line.split('=')
            for token in tokens.split():
                fields=token.split(':');block=int(fields[0]);metas=[int(fields[1])] if len(fields)>1 else range(16)
                for meta in metas:
                    state=(block,meta)
                    assert state not in mappings,(state,key,mappings.get(state))
                    mappings[state]=key
        assert mappings[(175,0)]=='block.10175' and mappings[(175,8)]=='block.10176'
        assert mappings[(18,0)]=='block.10018' and mappings[(9,0)]=='block.8'
        print(f'PASS: {count} Cera GLSL links; target bindings, archive and legacy mapping checks; Iris ZIP byte-identical ({before})')

if __name__=='__main__': main()
