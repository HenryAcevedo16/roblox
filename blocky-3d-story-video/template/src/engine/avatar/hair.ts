// Hair and hats: separate faceted low-poly meshes sitting on the head (head: radius 0.6, height 1.2, origin at the chin).
import * as THREE from "three";

export type HairStyle = "sidePart" | "bob" | "long" | "ponytail" | "tufts" | "bun" | "curly" | "spikyTop" | "bald" | "beanie" | "rainHat" | "messy";

// strand texture: thin light and dark streaks along v, darker at the roots; also used as the bump map
let STRANDS: THREE.CanvasTexture | null = null;
const strands = () => {
  if (STRANDS) return STRANDS;
  const c = document.createElement("canvas"); c.width = c.height = 256;
  const g = c.getContext("2d")!;
  g.fillStyle = "#d8d8d8"; g.fillRect(0, 0, 256, 256);
  let seed = 7; const r = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 420; i++) {
    const x = r() * 256, w = 0.8 + r() * 2.2, l = r() < 0.5;
    g.fillStyle = l ? `rgba(255,255,255,${(0.25 + r() * 0.45).toFixed(2)})` : `rgba(40,30,30,${(0.25 + r() * 0.4).toFixed(2)})`;
    g.fillRect(x, r() * 40, w, 120 + r() * 136);
  }
  const root = g.createLinearGradient(0, 0, 0, 256); root.addColorStop(0, "rgba(0,0,0,0)"); root.addColorStop(1, "rgba(0,0,0,0.28)");
  g.fillStyle = root; g.fillRect(0, 0, 256, 256);
  STRANDS = new THREE.CanvasTexture(c); STRANDS.colorSpace = THREE.SRGBColorSpace; STRANDS.anisotropy = 8;
  STRANDS.wrapS = STRANDS.wrapT = THREE.RepeatWrapping; STRANDS.repeat.set(2, 1);
  return STRANDS;
};
const hairMat = (color: string, flat = true) => new THREE.MeshStandardMaterial({ color, roughness: 0.62, flatShading: flat, map: strands(), bumpMap: strands(), bumpScale: 2.5 });

const cap = (r: number, h: number, seg = 9) => {
  // faceted dome covering the top of the head
  const g = new THREE.SphereGeometry(r, seg, 4, 0, Math.PI * 2, 0, Math.PI / 2);
  g.scale(1, h / r, 1);
  return g;
};
const add = (grp: THREE.Group, geo: THREE.BufferGeometry, mat: THREE.Material, p: [number, number, number], rot: [number, number, number] = [0, 0, 0], s: [number, number, number] = [1, 1, 1]) => {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(...p); m.rotation.set(...rot); m.scale.set(...s);
  m.castShadow = true;
  grp.add(m);
  return m;
};

export const buildHair = (style: HairStyle, color: string) => {
  const grp = new THREE.Group();
  if (style === "bald") return grp;
  const mat = hairMat(color);
  const R = 0.66;
  const spike = new THREE.ConeGeometry(0.16, 0.42, 4);
  const box = new THREE.BoxGeometry(1, 1, 1);
  switch (style) {
    case "sidePart": { // H01: smooth swept cap sitting low on the forehead, lower on one side, short pointed sideburns
      const smooth = hairMat(color, false);
      // hairline: high over the forehead (tilted back), lower at the back; tilted sideways so one side sits lower
      const dome = new THREE.SphereGeometry(0.71, 16, 8, 0, Math.PI * 2, 0, Math.PI * 0.5);
      add(grp, dome, smooth, [0, 0.8, -0.05], [-0.3, 0, -0.14], [1, 0.86, 1.03]);
      add(grp, new THREE.SphereGeometry(0.3, 10, 6), smooth, [0.22, 1.0, 0.34], [0, 0, -0.3], [1.25, 0.5, 1]); // the swept fringe bulge
      for (const sx of [-1, 1]) add(grp, spike, smooth, [sx * 0.59, 0.72, 0.1], [Math.PI, 0, 0], [0.3, 0.6, 0.8]);
      break;
    }
    case "bob": // H02: shoulder-length straight bob with a straight fringe
      add(grp, cap(R, 0.4), mat, [0, 0.9, 0]);
      add(grp, box, mat, [0, 0.42, -0.34], [0, 0, 0], [1.34, 1.05, 0.66]);
      for (const sx of [-1, 1]) add(grp, box, mat, [sx * 0.6, 0.45, 0], [0, 0, 0], [0.16, 1.0, 0.9]);
      add(grp, box, mat, [0, 0.98, 0.52], [0, 0, 0], [1.1, 0.2, 0.16]);
      break;
    case "long": // H03: long layered hair, one thick lock in front of the shoulder
      add(grp, cap(R + 0.04, 0.48), mat, [0, 0.9, 0]);
      add(grp, box, mat, [0, 0.1, -0.4], [0.08, 0, 0], [1.4, 1.9, 0.6]);
      add(grp, box, mat, [0.62, 0.0, 0.2], [0, 0, 0.08], [0.34, 1.8, 0.4]);
      add(grp, box, mat, [-0.62, 0.45, 0.05], [0, 0, 0], [0.18, 1.0, 0.8]);
      add(grp, spike, mat, [0.2, 0.98, 0.5], [1.75, 0, 0.9], [1.1, 1.1, 0.6]);
      break;
    case "ponytail": // H04
      add(grp, cap(R + 0.02, 0.46), mat, [0, 0.9, 0]);
      add(grp, box, mat, [0, 0.65, -0.3], [0, 0, 0], [1.3, 0.6, 0.7]);
      add(grp, box, mat, [0.5, -0.1, -0.2], [0, 0, 0.12], [0.36, 1.7, 0.36]);
      break;
    case "tufts": // H05
      add(grp, cap(R, 0.36), mat, [0, 0.92, 0]);
      for (let i = 0; i < 6; i++) add(grp, spike, mat, [Math.cos(i * 1.05) * 0.36, 1.2, Math.sin(i * 1.05) * 0.36], [Math.sin(i) * 0.5, 0, Math.cos(i * 2) * 0.5], [0.8, 0.7, 0.8]);
      break;
    case "bun": // H06
      add(grp, cap(R, 0.4), mat, [0, 0.9, 0]);
      add(grp, new THREE.IcosahedronGeometry(0.26, 0), mat, [0, 1.42, -0.1]);
      break;
    case "curly": // H07
      for (let i = 0; i < 9; i++) add(grp, new THREE.IcosahedronGeometry(0.3, 0), mat, [Math.cos(i * 0.7) * 0.42 * (i < 8 ? 1 : 0), 0.95 + (i % 3) * 0.13, Math.sin(i * 0.7) * 0.42 * (i < 8 ? 1 : 0) - 0.05]);
      break;
    case "spikyTop": // H08
      add(grp, cap(R, 0.3), mat, [0, 0.92, 0]);
      for (let i = 0; i < 7; i++) add(grp, spike, mat, [Math.cos(i * 0.9) * 0.3, 1.32, Math.sin(i * 0.9) * 0.3], [0, i, 0], [0.9, 1.3, 0.9]);
      break;
    case "messy": { // voluminous chunky clumps fanning out from the crown, a fringe swept over the forehead
      const smooth = hairMat(color, false);
      const clump = new THREE.ConeGeometry(0.27, 0.46, 7, 1); // fat, blunt clumps: mass, not spikes
      add(grp, new THREE.SphereGeometry(0.72, 20, 10, 0, Math.PI * 2, 0, Math.PI * 0.55), smooth, [0, 0.78, -0.04], [-0.12, 0, 0], [1, 1.05, 1.03]);
      for (let i = 0; i < 16; i++) { // ring of clumps around the crown, tips out and up
        const a = (i / 16) * Math.PI * 2 + 0.2, fr = Math.cos(a) > 0.55 ? 0.8 : 1; // a little shorter over the face
        const tilt = 1.05 + 0.18 * Math.sin(i * 2.3);
        const m = add(grp, clump, smooth, [Math.sin(a) * 0.6, 1.08 + 0.05 * Math.sin(i * 1.7), Math.cos(a) * 0.6 - 0.04], [0, 0, 0], [1.3, fr * 0.9, 1.0]);
        m.lookAt(m.position.x + Math.sin(a) * 2, m.position.y + 1.4 / tilt, m.position.z + Math.cos(a) * 2); m.rotateX(Math.PI / 2);
      }
      for (let i = 0; i < 7; i++) { // top layer
        const a = (i / 7) * Math.PI * 2 + 0.5;
        const m = add(grp, clump, smooth, [Math.sin(a) * 0.3, 1.3, Math.cos(a) * 0.3 - 0.08], [0, 0, 0], [1.5, 0.95, 1.2]);
        m.lookAt(m.position.x + Math.sin(a), m.position.y + 0.9, m.position.z + Math.cos(a) - 0.3); m.rotateX(Math.PI / 2);
      }
      for (let i = 0; i < 4; i++) { // fringe, swept to one side
        const x = -0.36 + i * 0.24;
        const m = add(grp, clump, smooth, [x, 1.04, 0.5], [0, 0, 0], [1.3, 0.7, 0.9]);
        m.lookAt(x + 0.5, 0.75, 1.2); m.rotateX(Math.PI / 2);
      }
      break;
    }
    case "rainHat": // a domed hat with a wide brim, lower at the back
      mat.flatShading = false;
      add(grp, cap(R + 0.04, 0.6, 20), mat, [0, 0.8, 0]);
      add(grp, new THREE.CylinderGeometry(R + 0.42, R + 0.5, 0.09, 24), mat, [0, 0.82, -0.06], [-0.12, 0, 0]);
      break;
    case "beanie": // H11
      mat.flatShading = false;
      add(grp, cap(R + 0.03, 0.62, 20), mat, [0, 0.78, 0]);
      add(grp, new THREE.CylinderGeometry(R + 0.06, R + 0.06, 0.2, 20), mat, [0, 0.82, 0]);
      break;
  }
  return grp;
};
