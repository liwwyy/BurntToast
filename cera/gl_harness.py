"""Small EGL compatibility-context harness for shader regression tests."""
import ctypes as c
P,I,U,F=c.c_void_p,c.c_int,c.c_uint,c.c_float

class Renderer:
    def bind(self,lib,name,ret,args):
        fn=getattr(lib,name);fn.restype=ret;fn.argtypes=args;return fn
    def __init__(self):
        self.gl=c.CDLL('libGL.so.1');egl=c.CDLL('libEGL.so.1')
        e=lambda n,r,a:self.bind(egl,n,r,a)
        display=e('eglGetPlatformDisplay',P,[U,P,c.POINTER(I)])(0x31DD,None,None)
        a,b=I(),I()
        assert e('eglInitialize',U,[P,c.POINTER(I),c.POINTER(I)])(display,c.byref(a),c.byref(b))
        assert e('eglBindAPI',U,[U])(0x30A2)
        attrs=(I*7)(0x3098,3,0x30FB,3,0x30FD,2,0x3038)
        context=e('eglCreateContext',P,[P,P,P,c.POINTER(I)])(display,None,None,attrs)
        assert context and e('eglMakeCurrent',U,[P,P,P,P])(display,None,None,context)
        specs={
          'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,c.POINTER(c.c_char_p),P]),
          'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,c.POINTER(I)]),
          'glGetShaderInfoLog':(None,[U,I,P,c.c_char_p]),'glCreateProgram':(U,[]),
          'glAttachShader':(None,[U,U]),'glLinkProgram':(None,[U]),'glGetProgramiv':(None,[U,U,c.POINTER(I)]),
          'glGetProgramInfoLog':(None,[U,I,P,c.c_char_p]),'glUseProgram':(None,[U]),
          'glGetUniformLocation':(I,[U,c.c_char_p]),'glUniform1i':(None,[I,I]),
          'glUniform1f':(None,[I,F]),'glUniform4f':(None,[I,F,F,F,F]),
          'glGenTextures':(None,[I,c.POINTER(U)]),'glBindTexture':(None,[U,U]),
          'glActiveTexture':(None,[U]),'glTexParameteri':(None,[U,U,I]),
          'glTexImage2D':(None,[U,I,I,I,I,I,U,U,P]),'glGenFramebuffers':(None,[I,c.POINTER(U)]),
          'glBindFramebuffer':(None,[U,U]),'glFramebufferTexture2D':(None,[U,U,U,U,I]),
          'glDrawBuffers':(None,[I,c.POINTER(U)]),'glReadBuffer':(None,[U]),
          'glViewport':(None,[I,I,I,I]),'glBegin':(None,[U]),'glEnd':(None,[]),
          'glTexCoord2f':(None,[F,F]),'glVertex2f':(None,[F,F]),
          'glReadPixels':(None,[I,I,I,I,U,U,P]),'glClearColor':(None,[F,F,F,F]),'glClear':(None,[U]),
          'glEnable':(None,[U]),'glDisable':(None,[U]),'glBlendFunc':(None,[U,U]),'glGetError':(U,[])}
        for name,(ret,args) in specs.items():setattr(self,name,self.bind(self.gl,name,ret,args))
        target=self.texture(3)
        fbo=U();self.glGenFramebuffers(1,c.byref(fbo));self.glBindFramebuffer(0x8D40,fbo.value)
        self.glFramebufferTexture2D(0x8D40,0x8CE0,0x0DE1,target,0)
        self.glViewport(0,0,8,8)
    def texture(self,unit,color=(0,0,0,0)):
        tex=U();self.glGenTextures(1,c.byref(tex));self.glActiveTexture(0x84C0+unit);self.glBindTexture(0x0DE1,tex.value)
        for p in [0x2800,0x2801]:self.glTexParameteri(0x0DE1,p,0x2600)
        data=(F*256)(*(list(color)*64))
        self.glTexImage2D(0x0DE1,0,0x8814,8,8,0,0x1908,0x1406,data)
        return tex.value
    def program(self,vertex,fragment):
        p=self.glCreateProgram()
        for kind,source in [(0x8B31,vertex),(0x8B30,fragment)]:
            shader=self.glCreateShader(kind);pointer=c.c_char_p(source.encode())
            self.glShaderSource(shader,1,c.byref(pointer),None);self.glCompileShader(shader)
            status=I();self.glGetShaderiv(shader,0x8B81,c.byref(status))
            if not status.value:
                log=c.create_string_buffer(65536);self.glGetShaderInfoLog(shader,len(log),None,log);raise AssertionError(log.value.decode())
            self.glAttachShader(p,shader)
        self.glLinkProgram(p);status=I();self.glGetProgramiv(p,0x8B82,c.byref(status))
        if not status.value:
            log=c.create_string_buffer(65536);self.glGetProgramInfoLog(p,len(log),None,log);raise AssertionError(log.value.decode())
        self.glUseProgram(p);return p
    def uniform(self,p,name,value):
        loc=self.glGetUniformLocation(p,name.encode())
        if isinstance(value,int):self.glUniform1i(loc,value)
        elif isinstance(value,float):self.glUniform1f(loc,value)
        else:self.glUniform4f(loc,*value)
    def draw(self):
        self.glBegin(0x0005)
        for x,y in [(-1,-1),(1,-1),(-1,1),(1,1)]:
            self.glTexCoord2f((x+1)/2,(y+1)/2);self.glVertex2f(x,y)
        self.glEnd()
        assert self.glGetError()==0
    def pixels(self,attachment=0):
        self.glReadBuffer(0x8CE0+attachment)
        data=(F*256)();self.glReadPixels(0,0,8,8,0x1908,0x1406,data);return list(data)
