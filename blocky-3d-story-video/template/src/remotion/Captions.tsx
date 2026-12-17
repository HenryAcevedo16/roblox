// One-word captions, to the spec measured on the reference (report: editing, captions and audio):
//   white #FCFCFC fill, 4 px black outline, hard black shadow at (+2, +2) with no blur, x-height 36 px, cap height 44 px,
//   baseline at y = 680 of 960 as measured by the analysis; 682 here after matching glyph boxes on two reference frames, centred, never wraps, hard switch on the word's first frame, never blank
//   once speech has started, holds through pauses. All pixel values scale with the frame height.
// Captions are drawn in the DOM above the 3D canvas, so they are never shaken or motion-blurred.
import React, { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export type Caption = { w: string; f: number; g?: number }; // text as displayed, first frame, index of the first word of its group

const FONT = "CaptionFont";
// Poppins metrics (units per em 1000): ascender 1050, x-height 548
const EM_PER_XHEIGHT = 1 / 0.548, ASCENT = 1.05;
// box: a dark semi-transparent plate behind the line, so it reads on bright skies and grass (null = none)
export const CAPTION_TUNE = { xHeight: 42, baseline: 634, outline: 6, shadow: 4, highlight: "#FFD21F", maxWidth: 0.86, box: "rgba(0,0,0,0.55)" as string | null }; // at 960 px frame height; baseline 0.66 of the height as on the 9:16 reference

export const useCaptionFont = () => {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const h = delayRender("caption font");
    const face = new FontFace(FONT, `url(${staticFile("fonts/Poppins-Bold.ttf")})`);
    face.load().then((f) => {
      (document.fonts as unknown as { add: (f: FontFace) => void }).add(f);
      setReady(true);
      continueRender(h);
    });
  }, []);
  return ready;
};

export const Captions: React.FC<{ captions: Caption[] }> = ({ captions }) => {
  const frame = useCurrentFrame();
  const { height, width } = useVideoConfig();
  const ready = useCaptionFont();
  let cur = -1;
  for (let i = 0; i < captions.length; i++) if (captions[i].f <= frame) cur = i; else break;
  if (!ready || cur < 0) return null;
  // a group of up to 3 words (captions sharing "g"), in capitals, the word being spoken in the highlight colour
  const g = captions[cur].g;
  const group = g === undefined ? [cur] : captions.map((c, i) => (c.g === g ? i : -1)).filter((i) => i >= 0);
  const text = group.map((i) => (g === undefined ? captions[i].w : captions[i].w.toUpperCase())).join(" ");
  const k = height / 960;
  let size = CAPTION_TUNE.xHeight * EM_PER_XHEIGHT * k;
  const ctx = document.createElement("canvas").getContext("2d")!;
  ctx.font = `700 ${size}px ${FONT}`;
  const tw = ctx.measureText(text).width + CAPTION_TUNE.outline * 4 * k;
  if (tw > width * CAPTION_TUNE.maxWidth) size *= (width * CAPTION_TUNE.maxWidth) / tw;   // never wider than the frame
  const base: React.CSSProperties = {
    position: "absolute", left: 0, width, textAlign: "center", whiteSpace: "nowrap",
    top: CAPTION_TUNE.baseline * k - ASCENT * size, fontFamily: FONT, fontSize: size, lineHeight: 1.4, fontWeight: 700,
    WebkitTextStroke: `${CAPTION_TUNE.outline * 2 * k}px #000`, paintOrder: "stroke fill", letterSpacing: 0,
  };
  const s = CAPTION_TUNE.shadow * k;
  ctx.font = `700 ${size}px ${FONT}`;
  const bw = ctx.measureText(text).width + size * 0.9, bh = size * 1.32;
  return (
    <>
      {CAPTION_TUNE.box ? <div style={{ position: "absolute", left: (width - bw) / 2, width: bw, height: bh, borderRadius: size * 0.28,
        top: CAPTION_TUNE.baseline * k - size * 1.0, background: CAPTION_TUNE.box }} /> : null}
      <div style={{ ...base, color: "#000", transform: `translate(${s}px, ${s}px)` }}>{text}</div>
      <div style={{ ...base, color: "#FCFCFC", textShadow: `0 ${4 * k}px ${12 * k}px rgba(0,0,0,0.75)` }}>
        {group.map((i, j) => (
          <span key={i} style={{ color: i === cur && g !== undefined ? CAPTION_TUNE.highlight : "#FCFCFC" }}>
            {(g === undefined ? captions[i].w : captions[i].w.toUpperCase()) + (j < group.length - 1 ? " " : "")}
          </span>
        ))}
      </div>
    </>
  );
};

/** Caption text rules measured on the reference: lowercase (also at sentence starts), no punctuation except
 *  apostrophes, capitals only for "I" and listed names, sound-effect words in ALL CAPS. */
export const captionText = (spoken: string, names: string[] = [], sfx: string[] = []) => {
  const bare = spoken.replace(/[^\p{L}\p{N}'’-]/gu, "").replace(/’/g, "'");
  const low = bare.toLowerCase();
  if (sfx.some((x) => x.toLowerCase() === low)) return bare.toUpperCase();
  const name = names.find((x) => x.toLowerCase() === low);
  if (name) return name;
  if (low === "i" || low.startsWith("i'")) return "I" + low.slice(1);
  return low;
};
