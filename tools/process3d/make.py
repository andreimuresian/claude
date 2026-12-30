"""Builds istanbul_process_3d.html (offline) from template.html + three.js r128.  usage: make.py <unpacked three@0.128.0 npm package>"""
import sys; d = sys.argv[1]; t = open("template.html").read()
t = t.replace("/*THREE*/", open(d + "/build/three.min.js").read()).replace("/*ORBIT*/", open(d + "/examples/js/controls/OrbitControls.js").read()); open("istanbul_process_3d.html", "w").write(t)
