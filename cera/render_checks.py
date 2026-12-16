#!/usr/bin/env python3
"""Exercise stale-frame sky accumulation and real hand shaders on OpenGL.

Uses generated sky layers, not copyrighted resource-pack assets. The sequence
represents Fatcat's alpha/add/screen modes and Prodigy's replace-mode behavior.
This is a reproduction of buffer accumulation, not an in-game visual verdict.
"""
import ctypes as c
import math
from pathlib import Path
import sys
import tempfile
import build
from gl_harness import Renderer,U,F
sys.path.insert(0,str(build.ROOT/'.github/scripts'))
import validate

def main():
    r=Renderer()
    vertex='''#version 330 compatibility
out vec4 color; out vec2 texcoord;
void main(){gl_Position=gl_Vertex; texcoord=gl_MultiTexCoord0.xy; color=vec4(1);}
'''
    source='#version 330 compatibility\n'+(build.ROOT/'shaders/program/overworld/gbuffers_skytextured.fsh').read_text()
    p=r.program(vertex,source)
    r.texture(0,(0.1,0.2,0.3,0.2));r.uniform(p,'texture',0)
    def frame(poison,clear,mode):
        r.glDisable(0x0BE2);r.glClearColor(*poison);r.glClear(0x4000)
        if clear:r.glClearColor(0,0,0,0);r.glClear(0x4000)
        if mode=='replace':r.glDisable(0x0BE2)
        else:
            r.glEnable(0x0BE2)
            r.glBlendFunc(0x0302,0x0303) if mode=='alpha' else r.glBlendFunc(1,1 if mode=='add' else 0x0301)
        r.draw();return r.pixels()
    checks=0
    for mode in ['alpha','add','screen','replace']:
        a=frame((0.7,0.0,0.1,1.0),False,mode)
        b=frame((0.0,0.5,0.1,1.0),False,mode)
        if mode!='replace':assert max(abs(x-y) for x,y in zip(a,b))>0.1
        else:assert a==b
        a=frame((0.7,0.0,0.1,1.0),True,mode)
        b=frame((0.0,0.5,0.1,1.0),True,mode)
        assert a==b and all(math.isfinite(x) for x in a)
        checks+=1
    r.glDisable(0x0BE2)
    # Compile the real hand fragment, use standard per-output source alpha,
    # and verify transparent texture alpha does not weaken the mask.
    mask=r.texture(5)
    r.glFramebufferTexture2D(0x8D40,0x8CE1,0x0DE1,mask,0)
    r.glDrawBuffers(2,(U*2)(0x8CE0,0x8CE1))
    with tempfile.TemporaryDirectory() as temporary:
        staged=build.stage(temporary);validate.SHADERS=staged
        hand=validate.expand(staged/'gbuffers_hand.fsh')
        vertex='''#version 330 compatibility
out vec4 color;out vec4 lmtexcoord;out vec4 shadowPos;
void main(){gl_Position=gl_Vertex;color=vec4(1);lmtexcoord=vec4(0.5);shadowPos=vec4(0);}
'''
        p=r.program(vertex,hand)
        r.uniform(p,'texture',0);r.uniform(p,'gaux1',1);r.uniform(p,'shadow',2)
        r.texture(1,(0.2,0.2,0.2,1))
        r.glEnable(0x0BE2);r.glBlendFunc(0x0302,0x0303)
        for alpha in [0.05,0.25,0.5,1.0]:
            r.texture(0,(0.4,0.5,0.6,alpha))
            r.glClearColor(0,0,0,0);r.glClear(0x4000);r.draw()
            pixels=r.pixels(1)
            assert all(abs(v-1.0)<1e-6 for v in pixels[0::4]),alpha
            checks+=1
        # Zero-alpha pixels discard and must not mark the hand mask.
        r.texture(0,(0.4,0.5,0.6,0));r.glClear(0x4000);r.draw()
        assert all(v==0.0 for v in r.pixels(1)[0::4]);checks+=1
    # Reproduce installed SwanSong clear semantics: colortex1 is white,
    # while colortex3 is black. Uncovered pixels must start black, and
    # resource-pack alpha layers must blend against that fresh frame.
    r.glDrawBuffers(1,(U*1)(0x8CE0));r.glDisable(0x0BE2)
    r.glUseProgram(r.program('#version 330 compatibility\nvoid main(){gl_Position=gl_Vertex;}',
        '#version 330 compatibility\nvoid main(){gl_FragData[0]=vec4(0.1,0.2,0.3,0.25);}'))
    results=[]
    for clear in [(1,1,1,1),(0,0,0,0)]:
        r.glClearColor(*clear);r.glClear(0x4000)
        before=r.pixels();assert before[:3]==list(clear[:3])
        r.glEnable(0x0BE2);r.glBlendFunc(0x0302,0x0303);r.draw()
        results.append(r.pixels()[:3]);r.glDisable(0x0BE2);checks+=1
    assert all(v<0.1 for v in results[1]) and all(v>0.7 for v in results[0])
    # Resource-pack mode must leave sky pixels untouched; the native sky
    # path remains available for packs without custom sky textures.
    r.glDisable(0x0BE2)
    with tempfile.TemporaryDirectory() as temporary:
        staged=build.stage(temporary);validate.SHADERS=staged
        vertex='#version 330 compatibility\nflat out vec4 sunVec;void main(){gl_Position=gl_Vertex;sunVec=vec4(0,1,0,1);}'
        p=r.program(vertex,validate.expand(staged/'gbuffers_skybasic.fsh'))
        r.glClearColor(0.03,0.1,0.2,1);r.glClear(0x4000)
        before=r.pixels();r.draw();assert r.pixels()==before
        checks+=1
        fragment='#version 330 compatibility\n#define BT_OVERWORLD\n'+validate.expand(staged/'lib/settings.glsl')+validate.expand(staged/'lib/surface.glsl')+'\nvoid main(){gl_FragData[0]=vec4(btSurfaceLight(vec3(0)),1);}'
        r.program('#version 330 compatibility\nvoid main(){gl_Position=gl_Vertex;}',fragment)
        r.draw();assert all(abs(v-0.20)<1e-5 for v in r.pixels()[:3]);checks+=1
    print(f'PASS: {checks} OpenGL sky blend/history, translucent hand-mask and SwanSong clear, custom-sky isolation and illumination regression cases')

if __name__=='__main__': main()
