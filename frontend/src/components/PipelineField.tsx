import { useEffect, useRef } from "react";

/**
 * The background: test cases flowing dataset -> model -> scorer, turning green or red
 * as they are graded. Pure canvas, no state, pauses with the tab and honours
 * prefers-reduced-motion (draws one still frame).
 */

type Mode = "hero" | "ambient";
type Point = { x: number; y: number };
type Packet = { route: Point[]; leg: number; t: number; speed: number; verdict: boolean };

const STAGES = [
  { label: "dataset", x: 0.18, nodes: 5 },
  { label: "model", x: 0.5, nodes: 3 },
  { label: "scorer", x: 0.82, nodes: 2 },
];

const COLORS = {
  edge: "rgba(141,152,168,0.10)",
  node: "rgba(141,152,168,0.35)",
  packet: "rgba(228,233,240,0.85)",
  pass: "61,220,151",
  fail: "255,92,122",
  label: "rgba(141,152,168,0.55)",
};

function bezier(a: Point, b: Point, t: number): Point {
  const cx = (a.x + b.x) / 2;
  const u = 1 - t;
  // Cubic with horizontal tangents: control points (cx, a.y) and (cx, b.y).
  return {
    x: u * u * u * a.x + 3 * u * u * t * cx + 3 * u * t * t * cx + t * t * t * b.x,
    y: u * u * u * a.y + 3 * u * u * t * a.y + 3 * u * t * t * b.y + t * t * t * b.y,
  };
}

function curve(ctx: CanvasRenderingContext2D, a: Point, b: Point) {
  const cx = (a.x + b.x) / 2;
  ctx.moveTo(a.x, a.y);
  ctx.bezierCurveTo(cx, a.y, cx, b.y, b.x, b.y);
}

const pick = <T,>(items: T[]) => items[Math.floor(Math.random() * items.length)];

export default function PipelineField({ mode = "ambient" }: { mode?: Mode }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    const hero = mode === "hero";
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let width = 0;
    let height = 0;
    let stages: Point[][] = [];
    let packets: Packet[] = [];
    const flashes: { at: Point; age: number; verdict: boolean }[] = [];
    let frame = 0;
    let last = performance.now();
    let spawnClock = 0;

    function layout() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = canvas!.clientWidth;
      height = canvas!.clientHeight;
      canvas!.width = width * dpr;
      canvas!.height = height * dpr;
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0);
      const top = height * (hero ? 0.22 : 0.12);
      const span = height * (hero ? 0.72 : 0.76);
      stages = STAGES.map((stage) =>
        Array.from({ length: stage.nodes }, (_, i) => ({
          x: width * stage.x,
          y: top + (span * (i + 0.5)) / stage.nodes,
        })),
      );
    }

    function spawn() {
      const entry = { x: -20, y: Math.random() * height };
      const route = [entry, ...stages.map(pick)];
      const end = route[route.length - 1];
      route.push({ x: width + 20, y: end.y + (Math.random() - 0.5) * height * 0.3 });
      packets.push({
        route,
        leg: 0,
        t: 0,
        speed: 0.35 + Math.random() * 0.35,
        verdict: Math.random() < 0.72,
      });
    }

    function draw(dt: number) {
      ctx!.clearRect(0, 0, width, height);

      // Static wiring between neighbouring stages.
      ctx!.beginPath();
      for (let s = 0; s < stages.length - 1; s++) {
        for (const a of stages[s]) for (const b of stages[s + 1]) curve(ctx!, a, b);
      }
      ctx!.strokeStyle = COLORS.edge;
      ctx!.lineWidth = 1;
      ctx!.stroke();

      // Packets.
      // route = [entry, dataset, model, scorer, exit]; leg 3 starts at the scorer.
      const scorerLeg = stages.length;
      packets = packets.filter((p) => p.leg < p.route.length - 1);
      for (const p of packets) {
        p.t += dt * p.speed;
        if (p.t >= 1) {
          p.t = 0;
          p.leg += 1;
          if (p.leg === scorerLeg) {
            flashes.push({ at: p.route[p.leg], age: 0, verdict: p.verdict });
          }
          if (p.leg >= p.route.length - 1) continue;
        }
        const graded = p.leg >= scorerLeg;
        const color = graded ? `rgba(${p.verdict ? COLORS.pass : COLORS.fail},0.95)` : COLORS.packet;
        const a = p.route[p.leg];
        const b = p.route[p.leg + 1];
        // Short trail.
        for (let k = 4; k >= 0; k--) {
          const pt = bezier(a, b, Math.max(0, p.t - k * 0.025));
          ctx!.globalAlpha = k === 0 ? 1 : 0.5 - k * 0.1;
          ctx!.fillStyle = color;
          const size = k === 0 ? 3 : 2;
          ctx!.fillRect(pt.x - size / 2, pt.y - size / 2, size, size);
        }
        ctx!.globalAlpha = 1;
      }

      // Verdict rings at the scorer.
      for (let i = flashes.length - 1; i >= 0; i--) {
        const f = flashes[i];
        f.age += dt;
        if (f.age > 0.9) {
          flashes.splice(i, 1);
          continue;
        }
        ctx!.beginPath();
        ctx!.arc(f.at.x, f.at.y, 4 + f.age * 22, 0, Math.PI * 2);
        ctx!.strokeStyle = `rgba(${f.verdict ? COLORS.pass : COLORS.fail},${0.6 * (1 - f.age / 0.9)})`;
        ctx!.stroke();
      }

      // Nodes and stage labels.
      stages.forEach((nodes, s) => {
        for (const n of nodes) {
          ctx!.fillStyle = COLORS.node;
          ctx!.fillRect(n.x - 3, n.y - 3, 6, 6);
        }
        if (hero) {
          ctx!.font = "11px 'JetBrains Mono Variable', monospace";
          ctx!.fillStyle = COLORS.label;
          ctx!.textAlign = "center";
          ctx!.fillText(STAGES[s].label.toUpperCase(), nodes[0].x, 14);
        }
      });
    }

    function tick(now: number) {
      const dt = Math.min((now - last) / 1000, 0.05);
      last = now;
      spawnClock += dt;
      const every = hero ? 0.22 : 0.6;
      while (spawnClock > every) {
        spawnClock -= every;
        if (packets.length < (hero ? 60 : 28)) spawn();
      }
      draw(dt);
      frame = requestAnimationFrame(tick);
    }

    layout();
    const observer = new ResizeObserver(layout);
    observer.observe(canvas);

    if (still) {
      for (let i = 0; i < 30; i++) {
        spawn();
        const p = packets[packets.length - 1];
        p.leg = Math.floor(Math.random() * (p.route.length - 1));
        p.t = Math.random();
      }
      draw(0);
    } else {
      frame = requestAnimationFrame(tick);
    }

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, [mode]);

  if (mode === "hero") {
    // Contained: fills its (relative) parent, labels on, no fade.
    return <canvas ref={canvasRef} aria-hidden className="absolute inset-0 size-full" />;
  }

  return (
    <div
      aria-hidden
      className="pointer-events-none fixed inset-0 -z-10 opacity-60"
      style={{
        backgroundImage:
          "radial-gradient(circle at 1px 1px, rgba(141,152,168,0.09) 1px, transparent 0)",
        backgroundSize: "24px 24px",
      }}
    >
      <canvas ref={canvasRef} className="size-full" />
      <div
        className="absolute inset-0"
        style={{
          background:
            "linear-gradient(90deg, rgba(7,9,12,0.8) 0%, rgba(7,9,12,0.45) 50%, rgba(7,9,12,0.8) 100%)",
        }}
      />
    </div>
  );
}
