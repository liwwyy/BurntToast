#!/usr/bin/env python3
"""Check bindings and block mappings with the actual installed SwanSong JARs."""
from pathlib import Path
import subprocess
import tempfile
import zipfile
import build

HARNESS='''import java.nio.file.*;
import com.ventooth.swansong.shader.info.ShaderProperties;
import com.ventooth.swansong.shader.BufferNameUtil;
import com.ventooth.swansong.shader.mappings.*;
public class CeraLoaderCheck {
 public static void main(String[] args) throws Exception {
  var root=Path.of(args[0]);
  var props=ShaderProperties.parse(Files.readAllBytes(root.resolve("shaders.properties")));
  if(BufferNameUtil.gbufferIndexFromName("btEndNoise")!=null)throw new AssertionError("Expected old binding failure");
  if(!props.texture().containsKey("composite.gaux4"))throw new AssertionError("Missing End noise binding");
  if(BufferNameUtil.gbufferIndexFromName("gaux4")==null)throw new AssertionError("Missing standard sampler");
  if(!Files.isRegularFile(root.resolve(props.texture().get("composite.gaux4"))))throw new AssertionError("Missing texture file");
  var properties=new OrderedProperties();
  try(var stream=Files.newInputStream(root.resolve("block.properties"))){properties.load(stream);}
  var method=BlockIDRemapper.class.getDeclaredMethod("parse",Iterable.class,BlockStateLookup.class);
  method.setAccessible(true);
  var remap=(BlockIDRemapper)method.invoke(null,properties,new BlockStateLookup(){});
  int[][] expected={{18,0,10018},{161,3,10018},{31,1,10031},{175,0,10175},{175,8,10176},{106,0,10106},{51,0,10051},{8,0,8},{9,0,8},{95,0,10002}};
  for(var test:expected)if(remap.remap(test[0],test[1])!=test[2])throw new AssertionError(java.util.Arrays.toString(test));
  if(props.shaderVars().size()<20)throw new AssertionError("Missing custom uniform declarations");
  System.out.println("PASS: installed SwanSong parser accepts End texture, custom uniform declarations and 10 legacy block-state mappings; reproduces old sampler failure");
 }
}'''

def main():
    metadata=Path('/mnt/a400/Games/OneClient/metadata')
    installed=build.TARGET.parent/'mods/cera-1.3.1.jar'
    with tempfile.TemporaryDirectory(prefix='cera-loader-') as temporary:
        tmp=Path(temporary)
        jars=[]
        with zipfile.ZipFile(installed) as mod:
            for name in mod.namelist():
                if name.startswith('META-INF/jars/') and name.endswith('.jar'):
                    target=tmp/Path(name).name;target.write_bytes(mod.read(name));jars.append(target)
        for pattern in ['fastutil-*.jar','joml-*.jar','commons-lang3-*.jar','log4j-api-*.jar','annotations-*.jar','asm-*.jar']:
            choices=list((metadata/'libraries').rglob(pattern))
            if choices:jars.append(max(choices,key=lambda p:p.stat().st_mtime))
        source=tmp/'CeraLoaderCheck.java';source.write_text(HARNESS)
        cp=':'.join(map(str,jars))
        subprocess.run(['javac','-cp',cp,'-d',str(tmp),str(source)],check=True)
        shaders=build.stage(tmp/'pack')
        subprocess.run(['java','-cp',str(tmp)+':'+cp,'CeraLoaderCheck',str(shaders)],check=True)

if __name__=='__main__':main()
