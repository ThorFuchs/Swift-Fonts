"""Small FreeType ABI wrapper for an outline-only unhinted raster witness."""
import ctypes as C
import ctypes.util
P=C.c_void_p
L=C.c_long
I=C.c_int
U=C.c_uint
US=C.c_ushort
S=C.c_short
B=C.c_ubyte
class Generic(C.Structure):
    _fields_=[("data",P),("finalizer",P)]
class Bounds(C.Structure):
    _fields_=[("xMin",L),("yMin",L),("xMax",L),("yMax",L)]
class Face(C.Structure):
    _fields_=[("num_faces",L),("face_index",L),("face_flags",L),("style_flags",L),("num_glyphs",L),
        ("family_name",C.c_char_p),("style_name",C.c_char_p),("num_fixed_sizes",I),("available_sizes",P),
        ("num_charmaps",I),("charmaps",P),("generic",Generic),("bbox",Bounds),
        ("units_per_EM",US),("ascender",S),("descender",S),("height",S),("max_advance_width",S),
        ("max_advance_height",S),("underline_position",S),("underline_thickness",S),("glyph",P),("size",P),("charmap",P)]
class Vector(C.Structure):
    _fields_=[("x",L),("y",L)]
class Glyph(C.Structure):
    _fields_=[("library",P),("clazz",P),("format",C.c_uint32),("advance",Vector)]
class Bitmap(C.Structure):
    _fields_=[("rows",U),("width",U),("pitch",I),("buffer",C.POINTER(B)),("num_grays",US),
              ("pixel_mode",B),("palette_mode",B),("palette",P)]
class BitmapGlyph(C.Structure):
    _fields_=[("root",Glyph),("left",I),("top",I),("bitmap",Bitmap)]
lib=C.CDLL(ctypes.util.find_library("freetype") or "libfreetype.so.6")
def api(name,types):
    f=getattr(lib,name);f.argtypes=types;f.restype=I;return f
init=api("FT_Init_FreeType",[C.POINTER(P)])
new=api("FT_New_Face",[P,C.c_char_p,L,C.POINTER(P)])
size=api("FT_Set_Pixel_Sizes",[P,U,U])
load=api("FT_Load_Char",[P,C.c_ulong,C.c_int32])
get=api("FT_Get_Glyph",[P,C.POINTER(P)])
convert=api("FT_Glyph_To_Bitmap",[C.POINTER(P),I,P,B])
done_face=api("FT_Done_Face",[P])
done_library=api("FT_Done_FreeType",[P])
done_glyph=lib.FT_Done_Glyph;done_glyph.argtypes=[P];done_glyph.restype=None
def check(err): assert err==0,("FreeType error",err)
class Raster:
    def __init__(self,path):
        self.lib=P();self.face=P();check(init(C.byref(self.lib)));check(new(self.lib,str(path).encode(),0,C.byref(self.face)))
    def image(self,cp,px):
        check(size(self.face,0,px))
        # NO_HINTING | NO_BITMAP | NO_AUTOHINT. Keep the original geometric advances.
        check(load(self.face,cp,(1<<1)|(1<<3)|(1<<15)))
        slot=C.cast(self.face,C.POINTER(Face)).contents.glyph
        g=P();check(get(slot,C.byref(g)))
        try:
            check(convert(C.byref(g),0,None,1))
            b=C.cast(g,C.POINTER(BitmapGlyph)).contents; bm=b.bitmap
            assert bm.pitch>=0 and bm.width>0 and bm.rows>0
            bits=C.string_at(bm.buffer,bm.pitch*bm.rows)
            return (bm.width,bm.rows,bm.pitch,bm.pixel_mode,b.left,b.top,b.root.advance.x,b.root.advance.y,bits)
        finally: done_glyph(g)
    def close(self):
        check(done_face(self.face));check(done_library(self.lib))

def library_version():
    l=P();check(init(C.byref(l)))
    try:
        version=lib.FT_Library_Version
        version.argtypes=[P,C.POINTER(I),C.POINTER(I),C.POINTER(I)]
        version.restype=None
        a,b,c=I(),I(),I()
        version(l,C.byref(a),C.byref(b),C.byref(c))
        return f"{a.value}.{b.value}.{c.value}"
    finally:check(done_library(l))
