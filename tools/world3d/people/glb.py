"""Writes a skinned, animated GLB straight from arrays."""

from __future__ import annotations

import io
import json
import struct

import numpy as np

FLOAT, U8, U16, U32 = 5126, 5121, 5123, 5125
KIND = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}


class GLB:
    def __init__(self):
        self.bin = bytearray()
        self.j = {"asset": {"version": "2.0", "generator": "kairos-world people"}, "scene": 0, "scenes": [{"nodes": []}],
                  "nodes": [], "meshes": [], "materials": [], "textures": [], "images": [], "samplers": [{"magFilter": 9729, "minFilter": 9987}],
                  "accessors": [], "bufferViews": [], "skins": [], "animations": []}

    @classmethod
    def read(cls, path):
        """A file this class wrote, to go on with."""
        d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; g = cls(); g.j = json.loads(d[20:20 + n]); g.bin = bytearray(d[28 + n:])
        g.bones = {g.j["nodes"][k]["name"]: k for k in g.j["skins"][0]["joints"]}; return g

    def note(self, **k):
        """Things the app should know, on the scene (three.js: gltf.scene.userData)."""
        self.j["scenes"][0].setdefault("extras", {}).update(k)

    def view(self, data, target=None):
        self.bin += b"\0" * (-len(self.bin) % 4)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        self.bin += data
        self.j["bufferViews"].append(v)
        return len(self.j["bufferViews"]) - 1

    def array(self, a, ctype=FLOAT, target=None, normalized=False):
        a = np.asarray(a, {FLOAT: "<f4", U8: "u1", U16: "<u2", U32: "<u4"}[ctype])
        a = a.reshape(len(a), -1)
        k = {"bufferView": self.view(a.tobytes(), target), "componentType": ctype, "count": len(a), "type": KIND[a.shape[1]]}
        if normalized:
            k["normalized"] = True
        if ctype == FLOAT:
            k["min"], k["max"] = a.min(0).tolist(), a.max(0).tolist()
        self.j["accessors"].append(k)
        return len(self.j["accessors"]) - 1

    def texture(self, im, name):
        b = io.BytesIO(); im.save(b, "PNG")
        self.j["images"].append({"bufferView": self.view(b.getvalue()), "mimeType": "image/png", "name": name})
        self.j["textures"].append({"sampler": 0, "source": len(self.j["images"]) - 1, "name": name})
        return len(self.j["textures"]) - 1

    def material(self, name, color=(1, 1, 1), rough=0.6, metal=0.0, image=None, normal=None, normal_scale=1.0, cut=None, double=False):
        """`color` is linear. `cut` is the alpha-test level for cut-out hair and lashes."""
        m = {"name": name, "pbrMetallicRoughness": {"baseColorFactor": [*map(float, color), 1.0], "roughnessFactor": rough, "metallicFactor": metal}}
        if image is not None:
            m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": self.texture(image, name)}
        if normal is not None:
            m["normalTexture"] = {"index": self.texture(normal, name + "-normal"), "scale": normal_scale}
        if cut:
            m["alphaMode"] = "MASK"; m["alphaCutoff"] = cut
        if double:
            m["doubleSided"] = True
        self.j["materials"].append(m)
        return len(self.j["materials"]) - 1

    def mesh(self, name, part, material):
        """part: v, n, uv, tris, optional color, morphs {name: (dv, dn)}, weights (n, bones)."""
        w = part["weights"]
        top = np.argsort(-w, 1)[:, :4]
        x = np.take_along_axis(w, top, 1); x = x / x.sum(1, keepdims=True)
        x = np.round(x * 255); x[:, 0] += 255 - x.sum(1)
        top = np.where(x > 0, top, 0)
        at = {"POSITION": self.array(part["v"], target=34962), "NORMAL": self.array(part["n"], target=34962),
              "TEXCOORD_0": self.array(part["uv"], target=34962), "JOINTS_0": self.array(top, U8, 34962),
              "WEIGHTS_0": self.array(x, U8, 34962, True)}
        if part.get("color") is not None:
            c = np.column_stack([part["color"], np.ones(len(part["v"]))])
            at["COLOR_0"] = self.array(np.round(c.clip(0, 1) * 65535), U16, 34962, True)
        p = {"attributes": at, "indices": self.array(part["tris"].ravel(), U32, 34963), "material": material}
        m = {"name": name, "primitives": [p]}
        if part.get("morphs"):
            p["targets"] = [{"POSITION": self.array(dv, target=34962), "NORMAL": self.array(dn, target=34962)} for dv, dn in part["morphs"].values()]
            m["extras"] = {"targetNames": list(part["morphs"])}
            m["weights"] = [0.0] * len(part["morphs"])
        self.j["meshes"].append(m)
        self.j["nodes"].append({"name": name, "mesh": len(self.j["meshes"]) - 1, "skin": 0})
        self.j["scenes"][0]["nodes"].append(len(self.j["nodes"]) - 1)
        return len(self.j["nodes"]) - 1

    def skeleton(self, names, parent, head):
        """Bones have no turn of their own at rest, only a place."""
        self.bones = {}
        for n, p, h in zip(names, parent, head):
            t = h - head[p] if p >= 0 else h
            self.j["nodes"].append({"name": n, "translation": [float(x) for x in t]})
            k = self.bones[n] = len(self.j["nodes"]) - 1
            if p >= 0:
                self.j["nodes"][self.bones[names[p]]].setdefault("children", []).append(k)
            else:
                self.j["scenes"][0]["nodes"].append(k)
        inv = np.tile(np.eye(4), (len(names), 1, 1)); inv[:, 3, :3] = -head     # column-major
        self.j["skins"].append({"joints": list(self.bones.values()), "inverseBindMatrices": self.array(inv.reshape(-1, 16)),
                                "skeleton": self.bones[names[0]]})

    def clip(self, name, times, turns, moves=None, shapes=None):
        """turns {bone: (k,4) quaternions xyzw}, moves {bone: (k,3)}, shapes {mesh node: (k, morphs)}.
        Tracks that never change are written once."""
        a = {"name": name, "channels": [], "samplers": []}
        full = self.array(np.asarray(times)[:, None]); one = self.array(np.array([[0.0]]))

        def add(node, path, val):
            val = np.asarray(val, float)
            still = path == "weights" or np.abs(val - val[:1]).max() < 1e-5
            v = val[:1] if still else val
            a["samplers"].append({"input": one if still else full, "output": self.array(v if path != "weights" else v.reshape(-1, 1)), "interpolation": "LINEAR"})
            a["channels"].append({"sampler": len(a["samplers"]) - 1, "target": {"node": node, "path": path}})
        for b, q in turns.items():
            add(self.bones[b], "rotation", q)
        for b, t in (moves or {}).items():
            add(self.bones[b], "translation", t)
        for node, w in (shapes or {}).items():
            add(node, "weights", w)     # (keys, morphs): written flat
        self.j["animations"].append(a)

    def write(self, path):
        self.bin += b"\0" * (-len(self.bin) % 4)
        j = {k: v for k, v in self.j.items() if v != []}
        j["buffers"] = [{"byteLength": len(self.bin)}]
        t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(self.bin)))
            f.write(struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(self.bin), b"BIN\0") + self.bin)
