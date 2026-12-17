// SET "stage": an empty, data-driven set for ANY topic (school, forest, snow, sea floor, space, city, desert, hospital...).
// Everything comes from setParams: the ground, an optional room, and scenery scattered in rectangles.
import * as THREE from "three";
import { rng } from "../core/rng";
import { noiseCanvas } from "../tex/textures";
import { groundRelief } from "../tex/relief";

export type Scenery = {
  kind: "house" | "building" | "tree" | "pine" | "rock" | "mountain" | "pillar" | "crystal" | "coral" | "bush" | "crate" | "lamp" | "desk" | "bed" | "shelf" | "car" | "pole" | "vending" | "plant" | "screen";
  /** how many, spread over `area` = [x0, z0, x1, z1]. Or give `at` = [[x, z], ...] to place them one by one */
  count?: number; area?: [number, number, number, number]; at?: [number, number][];
  height?: [number, number]; color?: string; color2?: string; yaw?: number; seed?: number;
};
export type StageParams = {
  /** only a name for the place (used by scripts/revisar.py to count different places) */
  place?: string;
  ground?: { color?: string; color2?: string; roughness?: number; bumps?: number };
  /** indoor walls: back wall at z = -depth, side walls at x = +/- width/2 */
  room?: { color?: string; height?: number; width?: number; depth?: number; trim?: string; windows?: number; windowColor?: string;
    /** "plain" (default) | "stripes" wallpaper; wainscot = height of a lower panel in the trim colour (0 = none) */
    wallpaper?: "plain" | "stripes"; color2?: string; wainscot?: number;
    /** "wood" lays a plank floor over the ground inside the room */
    floor?: "wood"; floorColor?: string };
  scenery?: Scenery[];
};

const DEFAULT_HEIGHT: Record<string, [number, number]> = {
  house: [9, 14], building: [20, 48], tree: [9, 15], pine: [9, 17], rock: [1.5, 4], mountain: [50, 90], pillar: [10, 16], crystal: [3, 9],
  coral: [3, 8], bush: [1.2, 2.4], crate: [1.6, 2.6], lamp: [7, 9], desk: [2.6, 2.6], bed: [1.8, 1.8], shelf: [7, 9], car: [3, 3], pole: [13, 15], vending: [4.6, 4.6], plant: [2.4, 4], screen: [2.4, 2.4],
};
const DEFAULT_COLOR: Record<string, [string, string]> = {
  house: ["#d8c4a8", "#a8453a"], building: ["#8d94a6", "#ffe6a8"], tree: ["#4f8f3f", "#6a4a32"], pine: ["#2f6b4a", "#5a3e2a"], rock: ["#7d7a76", "#6a6663"],
  mountain: ["#7a8294", "#eef2f8"], pillar: ["#cfc8b8", "#a89f8c"], crystal: ["#7fd8f0", "#c9a2ff"], coral: ["#f0707a", "#f5b14c"], bush: ["#5a9a48", "#468038"],
  crate: ["#a8783f", "#80582c"], lamp: ["#2c2c33", "#ffd98a"], desk: ["#b98a52", "#4a4e58"], bed: ["#5a86c8", "#f2f2f2"], shelf: ["#8a5f38", "#c8504a"], car: ["#d2463c", "#20232b"], pole: ["#8a8478", "#1e1e22"], vending: ["#d83a32", "#e8f4ff"], plant: ["#3f8a4a", "#b8643a"], screen: ["#1c1c22", "#7ac8f0"],
};

const mat = (color: string, extra: Partial<THREE.MeshStandardMaterialParameters> = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.88, ...extra });
const box = (g: THREE.Group, m: THREE.Material, w: number, h: number, d: number, x = 0, y = 0, z = 0) => {
  const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
  b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; g.add(b); return b;
};
const shape = (g: THREE.Group, geo: THREE.BufferGeometry, m: THREE.Material, x = 0, y = 0, z = 0) => {
  const s = new THREE.Mesh(geo, m); s.position.set(x, y, z); s.castShadow = s.receiveShadow = true; g.add(s); return s;
};

const build = (s: Scenery, h: number, r: () => number): THREE.Group => {
  const g = new THREE.Group();
  const [c1, c2] = [s.color ?? DEFAULT_COLOR[s.kind][0], s.color2 ?? DEFAULT_COLOR[s.kind][1]];
  const a = mat(c1), b = mat(c2);
  switch (s.kind) {
    case "house": {
      const w = 8 + r() * 5, d = 7 + r() * 3, wall = h * 0.65;
      box(g, a, w, wall, d, 0, wall / 2);
      shape(g, new THREE.ConeGeometry(Math.SQRT1_2, 1, 4).rotateY(Math.PI / 4), b, 0, wall + h * 0.175).scale.set(w * 1.12, h * 0.35, d * 1.12);
      box(g, mat("#5a3b26"), 2, 3.6, 0.2, -w * 0.2, 1.8, d / 2 + 0.1);
      box(g, mat("#bfe0ff"), 1.8, 1.8, 0.2, w * 0.22, wall * 0.58, d / 2 + 0.1);
      break;
    }
    case "building": {
      const w = 9 + r() * 7, d = 8 + r() * 4;
      box(g, a, w, h, d, 0, h / 2);
      const lit = new THREE.MeshBasicMaterial({ color: c2 }), dark = mat("#2a3040");
      for (let y = 3; y < h - 2; y += 4) for (let x = -w / 2 + 2; x < w / 2 - 1; x += 3) box(g, r() < 0.4 ? lit : dark, 1.4, 2, 0.2, x, y, d / 2 + 0.1);
      break;
    }
    case "tree":
      box(g, b, 1.2, h * 0.55, 1.2, 0, h * 0.275);
      box(g, a, h * 0.5, h * 0.34, h * 0.5, 0, h * 0.7); box(g, a, h * 0.34, h * 0.22, h * 0.34, 0, h * 0.93);
      break;
    case "pine":
      box(g, b, 0.9, h * 0.3, 0.9, 0, h * 0.15);
      for (let i = 0; i < 3; i++) shape(g, new THREE.ConeGeometry(h * (0.26 - i * 0.05), h * 0.34, 8), a, 0, h * (0.38 + i * 0.21));
      break;
    case "rock": {
      const rock = shape(g, new THREE.DodecahedronGeometry(h * 0.7, 0), a, 0, h * 0.3);
      rock.rotation.set(r() * 3, r() * 3, r() * 3); rock.scale.set(1.2, 0.75, 1);
      break;
    }
    case "mountain":
      shape(g, new THREE.ConeGeometry(h * 0.75, h, 7), a, 0, h / 2);
      shape(g, new THREE.ConeGeometry(h * 0.21, h * 0.28, 7), b, 0, h * 0.87);
      break;
    case "pillar":
      shape(g, new THREE.CylinderGeometry(0.9, 1, h, 16), a, 0, h / 2);
      box(g, b, 2.6, 0.6, 2.6, 0, 0.3); box(g, b, 2.6, 0.6, 2.6, 0, h);
      break;
    case "crystal":
      for (let i = 0; i < 4; i++) {
        const k = h * (0.45 + r() * 0.55);
        const c = shape(g, new THREE.ConeGeometry(k * 0.14, k, 5), mat(i % 2 ? c2 : c1, { emissive: new THREE.Color(i % 2 ? c2 : c1), emissiveIntensity: 0.35 }), (r() - 0.5) * 2, k / 2, (r() - 0.5) * 2);
        c.rotation.z = (r() - 0.5) * 0.7;
      }
      break;
    case "coral":
      for (let i = 0; i < 6; i++) {
        const k = h * (0.4 + r() * 0.6), m = i % 2 ? a : b;
        const c = shape(g, new THREE.CylinderGeometry(0.22, 0.38, k, 7), m, (r() - 0.5) * 2.4, k / 2, (r() - 0.5) * 2.4);
        c.rotation.set((r() - 0.5) * 0.8, 0, (r() - 0.5) * 0.8);
        shape(g, new THREE.SphereGeometry(0.42, 8, 8), m, c.position.x - Math.sin(c.rotation.z) * k / 2, k, c.position.z + Math.sin(c.rotation.x) * k / 2);
      }
      break;
    case "bush":
      box(g, a, h * 1.4, h, h * 1.2, 0, h / 2); box(g, b, h * 0.9, h * 0.7, h * 0.9, h * 0.7, h * 0.35, 0.2);
      break;
    case "crate":
      box(g, a, h, h, h, 0, h / 2); box(g, b, h * 1.03, h * 0.12, h * 1.03, 0, h * 0.5);
      break;
    case "lamp":
      shape(g, new THREE.CylinderGeometry(0.18, 0.25, h, 8), a, 0, h / 2);
      box(g, new THREE.MeshBasicMaterial({ color: c2 }), 1, 1.1, 1, 0, h + 0.4); box(g, a, 1.3, 0.2, 1.3, 0, h + 1.05);
      break;
    case "desk":
      box(g, a, 4.2, 0.3, 2.4, 0, h); for (const x of [-1.8, 1.8]) for (const z of [-0.9, 0.9]) box(g, b, 0.25, h, 0.25, x, h / 2, z);
      box(g, b, 1.8, 0.25, 1.8, 0, h * 0.55, -2.2); box(g, b, 1.8, 2, 0.25, 0, h * 0.55 + 1, -3);
      break;
    case "bed":
      box(g, mat("#6a4a32"), 3.6, 0.8, 7, 0, 0.7); box(g, a, 3.4, 0.7, 4.8, 0, 1.4, 0.9); box(g, b, 3, 0.55, 1.4, 0, 1.35, -2.4);
      box(g, mat("#6a4a32"), 3.8, 3, 0.4, 0, 1.5, -3.6);
      break;
    case "shelf":
      box(g, a, 6, h, 1.2, 0, h / 2);
      for (let y = 0.9; y < h - 1; y += 1.8) for (let x = -2.4; x < 2.6; x += 0.7) box(g, mat([c2, "#3f7ab8", "#e0b448", "#4f9a62"][Math.floor(r() * 4)]), 0.5, 1 + r() * 0.4, 0.4, x, y, 0.55);
      break;
    case "car":
      box(g, a, 8, 1.8, 4, 0, 1.6); box(g, a, 4.2, 1.6, 3.8, -0.4, 3.3); box(g, mat("#bfe0ff"), 4.3, 1, 3.9, -0.4, 3.4);
      for (const x of [-2.6, 2.6]) for (const z of [-2, 2]) shape(g, new THREE.CylinderGeometry(1, 1, 0.7, 14).rotateX(Math.PI / 2), b, x, 1, z);
      break;
    case "pole": {   // Japanese utility pole: concrete post, two cross arms, insulators, a transformer can
      shape(g, new THREE.CylinderGeometry(0.28, 0.36, h, 10), a, 0, h / 2);
      for (const y of [h - 0.6, h - 2]) { box(g, b, 4.6, 0.25, 0.3, 0, y); for (const x of [-1.9, -0.7, 0.7, 1.9]) shape(g, new THREE.CylinderGeometry(0.1, 0.1, 0.45, 6), mat("#e8e4da"), x, y + 0.35); }
      shape(g, new THREE.CylinderGeometry(0.55, 0.55, 1.6, 10), mat("#9a9a96"), 0.75, h - 4, 0.4);
      box(g, mat("#e8c63a"), 0.7, 2.2, 0.08, 0, 2.6, 0.38);
      break;
    }
    case "vending": {  // a glowing drinks machine
      box(g, a, 3.2, h, 2.2, 0, h / 2);
      box(g, new THREE.MeshBasicMaterial({ color: c2 }), 2.6, h * 0.5, 0.1, 0, h * 0.62, 1.12);
      for (let row = 0; row < 3; row++) for (let i = 0; i < 5; i++) box(g, mat(["#e84a3a", "#3a8ae8", "#e8c43a", "#4ac86a"][(row + i) % 4]), 0.32, 0.6, 0.1, -1 + i * 0.5, h * 0.45 + row * 0.75, 1.2);
      box(g, mat("#1e1e22"), 2.2, 0.6, 0.1, 0, h * 0.18, 1.12);
      break;
    }
    case "plant":
      shape(g, new THREE.CylinderGeometry(0.75, 0.55, 1.2, 12), b, 0, 0.6);
      for (let i = 0; i < 5; i++) box(g, a, 1.2 + r() * 0.6, h * (0.5 + r() * 0.4), 1.2 + r() * 0.6, (r() - 0.5) * 0.9, 1.2 + h * 0.3, (r() - 0.5) * 0.9).rotation.y = r() * 3;
      break;
    case "screen":   // a monitor on a desk leg, screen lit
      box(g, mat("#3a3a40"), 0.3, h, 0.3, 0, h / 2);
      box(g, a, 3.2, 2.2, 0.4, 0, h + 1.1); box(g, new THREE.MeshBasicMaterial({ color: c2 }), 2.8, 1.8, 0.05, 0, h + 1.1, 0.22);
      break;
  }
  return g;
};

export const buildStage = (scene: THREE.Scene, p: StageParams, seed: number) => {
  const gr = p.ground ?? {};
  const color = gr.color ?? "#8f8a80";
  const canvas = noiseCanvas({ size: 1024, seed: 17, dark: gr.color2 ?? "#" + new THREE.Color(color).multiplyScalar(0.72).getHexString(), light: color, baseCells: 24, octaves: 5, contrast: 1.2, grain: 0.3 });
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), groundRelief(canvas, 22, { repeat: [36, 36], strength: gr.bumps ?? 1.4, roughness: gr.roughness ?? 0.95, cells: 64 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true;
  scene.add(ground);

  if (p.room) {
    const q = p.room, h = q.height ?? 18, w = q.width ?? 44, d = q.depth ?? 20;
    const base = q.color ?? "#d9d2c3", dark = q.color2 ?? "#" + new THREE.Color(base).multiplyScalar(0.86).getHexString();
    const wc = noiseCanvas({ size: 512, seed: 31, dark, light: base, baseCells: 14, octaves: 4, contrast: 0.55, grain: 0.25 });
    if (q.wallpaper === "stripes") { const c = wc.getContext("2d")!; c.globalAlpha = 0.22; c.fillStyle = dark; for (let x = 0; x < 512; x += 64) c.fillRect(x, 0, 24, 512); }
    const wtex = new THREE.CanvasTexture(wc); wtex.wrapS = wtex.wrapT = THREE.RepeatWrapping; wtex.repeat.set(6, 3); wtex.colorSpace = THREE.SRGBColorSpace;
    const wall = mat("#ffffff", { map: wtex }), trim = mat(q.trim ?? "#7a6a55"), glass = new THREE.MeshBasicMaterial({ color: q.windowColor ?? "#bfe3ff" });
    const g = new THREE.Group();
    box(g, wall, w, h, 1, 0, h / 2, -d - 0.5);
    for (const x of [-w / 2 - 0.5, w / 2 + 0.5]) box(g, wall, 1, h, d + 30, x, h / 2, (30 - d) / 2);
    box(g, trim, w, 0.8, 0.3, 0, 0.4, -d + 0.1);
    const ws = q.wainscot ?? 0;
    if (ws > 0) {
      box(g, trim, w, ws, 0.2, 0, ws / 2, -d + 0.05); box(g, mat("#" + new THREE.Color(q.trim ?? "#7a6a55").multiplyScalar(0.7).getHexString()), w, 0.3, 0.4, 0, ws, -d + 0.15);
      for (const x of [-w / 2 + 0.05, w / 2 - 0.05]) { box(g, trim, 0.2, ws, d + 30, x, ws / 2, (30 - d) / 2); }
    }
    if (q.floor === "wood") {
      const fc = document.createElement("canvas"); fc.width = 512; fc.height = 512; const c = fc.getContext("2d")!, fb = new THREE.Color(q.floorColor ?? "#9a6a42"), fr = rng(seed + 5);
      for (let i = 0; i < 8; i++) { const k = 0.82 + fr() * 0.3; c.fillStyle = "#" + fb.clone().multiplyScalar(k).getHexString(); c.fillRect(0, i * 64, 512, 64);
        c.fillStyle = "rgba(0,0,0,0.35)"; c.fillRect(0, i * 64, 512, 3); c.fillRect(((i * 197) % 512), i * 64, 3, 64);
        c.fillStyle = "rgba(0,0,0,0.06)"; for (let j = 0; j < 12; j++) c.fillRect(fr() * 512, i * 64 + 8 + fr() * 48, 60 + fr() * 120, 2); }
      const ft = new THREE.CanvasTexture(fc); ft.wrapS = ft.wrapT = THREE.RepeatWrapping; ft.repeat.set(w / 12, (d + 30) / 12); ft.colorSpace = THREE.SRGBColorSpace;
      const fl = new THREE.Mesh(new THREE.PlaneGeometry(w, d + 30), mat("#ffffff", { map: ft, roughness: 0.7 }));
      fl.rotation.x = -Math.PI / 2; fl.position.set(0, 0.02, (30 - d) / 2); fl.receiveShadow = true; g.add(fl);
    }
    const n = q.windows ?? 0;
    for (let i = 0; i < n; i++) {
      const x = ((i + 0.5) / n - 0.5) * w * 0.8;
      box(g, trim, 6.4, 6.4, 0.3, x, h * 0.55, -d + 0.05); box(g, glass, 5.6, 5.6, 0.2, x, h * 0.55, -d + 0.2);
      box(g, trim, 0.25, 5.6, 0.2, x, h * 0.55, -d + 0.35); box(g, trim, 5.6, 0.25, 0.2, x, h * 0.55, -d + 0.35);
    }
    scene.add(g);
  }

  (p.scenery ?? []).forEach((s, k) => {
    if (!DEFAULT_HEIGHT[s.kind]) throw new Error(`unknown scenery kind "${s.kind}". Known: ${Object.keys(DEFAULT_HEIGHT).join(", ")}`);
    const r = rng(s.seed ?? seed + k * 37);
    const [h0, h1] = s.height ?? DEFAULT_HEIGHT[s.kind];
    const [x0, z0, x1, z1] = s.area ?? [-30, -40, 30, -12];
    const n = s.at?.length ?? s.count ?? 6;
    // jittered grid: fills the rectangle without piling things on top of each other
    const cols = Math.max(1, Math.round(Math.sqrt((n * Math.abs(x1 - x0)) / Math.max(1, Math.abs(z1 - z0))))), rows = Math.ceil(n / cols);
    for (let i = 0; i < n; i++) {
      const item = build(s, h0 + r() * (h1 - h0), r);
      const [x, z] = s.at?.[i] ?? [x0 + ((i % cols + 0.2 + r() * 0.6) / cols) * (x1 - x0), z0 + ((Math.floor(i / cols) + 0.2 + r() * 0.6) / rows) * (z1 - z0)];
      item.position.set(x, 0, z);
      item.rotation.y = THREE.MathUtils.degToRad(s.yaw ?? (s.at ? 0 : (r() - 0.5) * 30));
      scene.add(item);
    }
  });
};
