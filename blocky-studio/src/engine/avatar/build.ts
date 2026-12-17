// The blocky avatar: six rigid parts, measured on the reference (reconstruction report B, section 1).
// Units are studs. Feet at y = 0, facing +Z. "L" = the left of the character = +X.
//   legs 1x2x1 (y 0..2), torso 2x2x1 (y 2..4), arms 1x2x1 hanging from the torso top corners,
//   head = rounded cylinder r 0.6, 1.2 tall, sitting on the torso with no neck. Box edges are hard (no bevel).
import * as THREE from "three";
import type { CharacterDef } from "../../schema/cast";
import type { Pose } from "../anim/clips";
import { faceKey, type FaceOpts } from "./faces";
import { buildHair } from "./hair";
import { armSide, headTexture, legSide, torsoFront, torsoSide } from "./outfits";

const HEAD_PROFILE: [number, number][] = [[0, 0], [0.36, 0], [0.52, 0.06], [0.59, 0.18], [0.6, 0.3], [0.6, 0.92], [0.57, 1.06], [0.48, 1.16], [0.32, 1.2], [0, 1.2]];
let HEAD: THREE.BufferGeometry | null = null;
export const headGeometry = () => {
  if (HEAD) return HEAD;
  // phiStart = -PI puts u = 0.5 at the front (+Z); v is remapped to be linear in height
  HEAD = new THREE.LatheGeometry(HEAD_PROFILE.map(([r, y]) => new THREE.Vector2(r, y)), 40, -Math.PI, Math.PI * 2);
  const pos = HEAD.getAttribute("position"), uv = HEAD.getAttribute("uv");
  for (let i = 0; i < uv.count; i++) uv.setY(i, pos.getY(i) / 1.2);
  HEAD.computeVertexNormals();
  return HEAD;
};
const LIMB = new THREE.BoxGeometry(1, 2, 1);
const LEG = new THREE.BoxGeometry(0.975, 2, 1); // the two legs touch; a hairline gap reads as the seam
const TORSO = new THREE.BoxGeometry(2, 2, 1);
const ROUGH = 0.85; // avatars are matte: no visible specular in the reference
const mat = (o: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial({ roughness: ROUGH, metalness: 0, ...o });
// clothes: the printed knit/denim also drives a bump, so ribs and stripes catch the light
const cloth = (map: THREE.Texture) => mat({ map, bumpMap: map, bumpScale: 1.6 });
const d2r = Math.PI / 180;

export class Avatar {
  readonly root = new THREE.Group(); // place and yaw this
  private lean = new THREE.Group(); // torsoPitch + rootY
  private head = new THREE.Group();
  private shoulder: Record<"L" | "R", THREE.Group> = { L: new THREE.Group(), R: new THREE.Group() };
  private hip: Record<"L" | "R", THREE.Group> = { L: new THREE.Group(), R: new THREE.Group() };
  private headMat: THREE.MeshStandardMaterial;
  private expression = "";

  constructor(readonly def: CharacterDef, expression = "neutralTalk") {
    const { skin, outfit } = def;
    this.root.add(this.lean);
    const shadow = (m: THREE.Mesh) => { m.castShadow = true; m.receiveShadow = true; return m; };

    // torso material order: +x, -x, +y, -y, +z (front), -z
    const side = cloth(torsoSide(outfit.torso)), top = mat({ color: outfit.torso.color });
    const torso = shadow(new THREE.Mesh(TORSO, [side, side, top, top, cloth(torsoFront(outfit.torso)), side]));
    torso.position.y = 3;
    this.lean.add(torso);

    const armM = cloth(armSide(outfit, skin)), armTop = mat({ color: outfit.sleeves?.color ?? outfit.torso.color }), hand = mat({ color: skin });
    const legM = cloth(legSide(outfit, skin)), legTop = mat({ color: outfit.legs.color }), sole = mat({ color: outfit.legs.shoes ?? "#0c0a0e" });
    for (const s of ["L", "R"] as const) {
      const sx = s === "L" ? 1 : -1;
      // shoulder pivot at the top corner of the torso; the arm box hangs outside it
      this.shoulder[s].position.set(sx * 1, 4, 0);
      this.shoulder[s].rotation.order = "ZXY";
      const arm = shadow(new THREE.Mesh(LIMB, [armM, armM, armTop, hand, armM, armM]));
      arm.position.set(sx * 0.5, -1, 0);
      this.shoulder[s].add(arm);
      this.lean.add(this.shoulder[s]);
      this.hip[s].position.set(sx * 0.5, 2, 0);
      const leg = shadow(new THREE.Mesh(LEG, [legM, legM, legTop, sole, legM, legM]));
      leg.position.y = -1;
      this.hip[s].add(leg);
      this.lean.add(this.hip[s]);
    }

    this.head.position.set(0, 3.96, 0);
    this.headMat = mat({ roughness: 0.62 });
    this.head.add(shadow(new THREE.Mesh(headGeometry(), this.headMat)));
    this.head.add(buildHair(def.hair.style, def.hair.color));
    if (def.accessories?.glasses) this.head.add(buildGlasses(def.accessories.glasses, shadow));
    if (def.accessories?.headphones) this.head.add(buildHeadphones(def.accessories.headphones, shadow));
    this.lean.add(this.head);
    if (def.accessories?.scarf) this.lean.add(buildScarf(def.accessories.scarf, shadow));
    if (def.accessories?.backpack) this.lean.add(buildBackpack(def.accessories.backpack, shadow));
    if (def.scale) this.root.scale.setScalar(def.scale);
    this.setExpression(expression);
  }

  /** hide everything but the head (used by the expression sheet) */
  showOnlyHead() {
    for (const c of this.lean.children) c.visible = c === this.head;
  }

  /** swap the whole face decal (instant, as in the reference) */
  setExpression(name: string, opts?: FaceOpts) {
    const key = faceKey(name, opts);
    if (key === this.expression) return;
    this.expression = key;
    this.headMat.map = headTexture(this.def.skin, name, opts);
    this.headMat.needsUpdate = true;
  }

  /** apply a pose (degrees). Missing channels are 0 = rest. */
  setPose(p: Pose) {
    const v = (k: string) => p[k] ?? 0;
    for (const s of ["L", "R"] as const) {
      const sx = s === "L" ? 1 : -1;
      const pitch = v(`${s}.shoulderPitch`), roll = v(`${s}.shoulderRoll`);
      // roll always opens the arm outward, whether it hangs down or points up
      this.shoulder[s].rotation.set(-pitch * d2r, 0, sx * roll * d2r * (Math.cos(pitch * d2r) >= 0 ? 1 : -1));
      this.hip[s].rotation.set(-v(`${s}.hipPitch`) * d2r, 0, 0);
    }
    this.head.rotation.set(v("headPitch") * d2r, v("headYaw") * d2r, v("headRoll") * d2r, "YXZ");
    this.lean.rotation.x = v("torsoPitch") * d2r;
    this.lean.position.y = v("rootY");
  }

  /** attachment point at the end of an arm (for held props and hand VFX) */
  handAnchor(s: "L" | "R") {
    const a = new THREE.Object3D();
    a.position.set((s === "L" ? 1 : -1) * 0.5, -2, 0);
    this.shoulder[s].add(a);
    return a;
  }
}

type Sh = (m: THREE.Mesh) => THREE.Mesh;

function buildGlasses(color: string, shadow: Sh): THREE.Group {
  const g = new THREE.Group();
  const m = mat({ color, roughness: 0.45 });
  const lensM = new THREE.MeshStandardMaterial({ color: "#dff4ff", transparent: true, opacity: 0.22, roughness: 0.2 });
  const y = 0.61, z = 0.615, w = 0.34, h = 0.26, t = 0.045;
  for (const sx of [-1, 1]) {
    const cx = sx * 0.22;
    const addBar = (bw: number, bh: number, bd: number, px: number, py: number, pz: number) => {
      const mesh = shadow(new THREE.Mesh(new THREE.BoxGeometry(bw, bh, bd), m));
      mesh.position.set(px, py, pz);
      g.add(mesh);
    };
    addBar(w, t, t, cx, y + h / 2, z);
    addBar(w, t, t, cx, y - h / 2, z);
    addBar(t, h + t, t, cx - w / 2, y, z);
    addBar(t, h + t, t, cx + w / 2, y, z);
    addBar(t, t, 0.55, sx * (0.22 + w / 2), y, z - 0.27);
    const lens = new THREE.Mesh(new THREE.BoxGeometry(w - t, h - t, 0.015), lensM);
    lens.position.set(cx, y, z - 0.01);
    g.add(lens);
  }
  const bridge = shadow(new THREE.Mesh(new THREE.BoxGeometry(0.14, t, t), m));
  bridge.position.set(0, y + 0.04, z);
  g.add(bridge);
  return g;
}

function buildHeadphones(color: string, shadow: Sh): THREE.Group {
  const g = new THREE.Group();
  const m = mat({ color, roughness: 0.4 });
  const padM = mat({ color: "#22242c", roughness: 0.85 });
  const band = shadow(new THREE.Mesh(new THREE.TorusGeometry(0.66, 0.055, 8, 24, Math.PI), m));
  band.position.set(0, 0.62, 0);
  g.add(band);
  for (const sx of [-1, 1]) {
    const cup = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.14, 16), m));
    cup.rotation.z = Math.PI / 2;
    cup.position.set(sx * 0.65, 0.56, 0);
    g.add(cup);
    const pad = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.08, 16), padM));
    pad.rotation.z = Math.PI / 2;
    pad.position.set(sx * 0.58, 0.56, 0);
    g.add(pad);
  }
  return g;
}

function buildScarf(color: string, shadow: Sh): THREE.Group {
  const g = new THREE.Group();
  const m = mat({ color, roughness: 0.9 });
  const collar = shadow(new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.3, 1.12), m));
  collar.position.set(0, 3.92, 0);
  g.add(collar);
  const tail = shadow(new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.88, 0.16), m));
  tail.position.set(0.32, 3.45, 0.55);
  tail.rotation.z = -0.1;
  g.add(tail);
  return g;
}

function buildBackpack(color: string, shadow: Sh): THREE.Group {
  const g = new THREE.Group();
  const m = mat({ color, roughness: 0.8 });
  const trim = mat({ color: "#222530", roughness: 0.7 });
  const pack = shadow(new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.55, 0.6), m));
  pack.position.set(0, 3.02, -0.78);
  g.add(pack);
  const flap = shadow(new THREE.Mesh(new THREE.BoxGeometry(1.56, 0.38, 0.64), trim));
  flap.position.set(0, 3.66, -0.78);
  g.add(flap);
  for (const sx of [-1, 1]) {
    const strap = shadow(new THREE.Mesh(new THREE.BoxGeometry(0.22, 1.75, 0.12), trim));
    strap.position.set(sx * 0.56, 3.08, 0.52);
    g.add(strap);
  }
  return g;
}
