"""Triangle v2 plus with the Tron Ares style faceplate.

Same case as ../triangle, built from the same script with the faceplate set to "tron".
Output goes to this folder (export/ and omi_triangle_tron.FCStd).

Run in FreeCAD: exec(open(".../triangle_tron/build.py").read())
"""
import os

os.environ["OMI_TRI_FACE"] = "tron"
_src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    if "__file__" in dir() else "/home/crxssrazr93/Desktop/Tools/omi-devkit2", "triangle", "omi_triangle_plus.py")
try:
    exec(compile(open(_src).read(), _src, "exec"), {"__file__": _src, "__name__": "__main__"})
finally:
    os.environ["OMI_TRI_FACE"] = "reactor"
