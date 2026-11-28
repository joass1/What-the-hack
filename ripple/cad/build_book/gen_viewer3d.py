"""Assemble the 3D viewer page: template + app script + part shapes.

Usage: python gen_viewer3d.py parts3d.json out.html
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
parts = open(sys.argv[1], encoding="utf-8").read()
app = open(os.path.join(HERE, "viewer3d_app.js"), encoding="utf-8").read()
page = open(os.path.join(HERE, "viewer3d_template.html"), encoding="utf-8").read()
page = page.replace("/*PARTS*/", parts).replace("/*APP*/", app)
open(sys.argv[2], "w", encoding="utf-8").write(page)
print("wrote", sys.argv[2], len(page), "bytes")
