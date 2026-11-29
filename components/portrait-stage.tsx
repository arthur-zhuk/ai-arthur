"use client";

import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { ContactShadows, Environment, Lightformer, OrbitControls, useGLTF } from "@react-three/drei";
import { RotateCcw } from "lucide-react";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import { audioManager } from "@/lib/audio-manager";
import {
  initialPortraitConversation,
  type PortraitConversationState,
  type PortraitPhase,
} from "@/lib/portrait-state";

export type RunnerTheme = "acid" | "cyan" | "vermilion";

const themeRimHex: Record<RunnerTheme, string> = {
  acid: "#d2ff00",
  cyan: "#00e5ff",
  vermilion: "#ff3b1f",
};

const themeEmissiveHex: Record<RunnerTheme, string> = {
  acid: "#e4ff66",
  cyan: "#5ceeff",
  vermilion: "#ff7854",
};

const phaseStatus: Record<PortraitPhase, string> = {
  idle: "SIGNAL READY // DRAG TO ORBIT",
  listening: "INPUT DETECTED // LISTENING",
  thinking: "PROCESSING // HYDROGEN",
  speaking: "TRANSMITTING // ACTIVE",
  delighted: "LINK STABLE // READY",
  error: "FAULT // RETRY SIGNAL",
};

const whispers = [
  "Ask me something you won’t find on a résumé.",
  "Paste a job description — I’ll give you an honest read.",
  "10+ years across defense, healthcare, SaaS, and DeFi.",
];

function gesture(elapsed: number, duration: number, cycles = 2) {
  if (elapsed < 0 || elapsed >= duration) return 0;
  const progress = elapsed / duration;
  return Math.sin(progress * Math.PI * cycles) * (1 - progress) ** 1.5;
}

interface GazeSignal {
  /** Normalized horizontal look target (-1..1, positive = look right) */
  x: number;
  /** Normalized vertical look target (-1..1, positive = look up) */
  y: number;
  /** Timestamp (performance.now()) of most recent explicit user interaction */
  lastActiveMs: number;
  /** Whether a subtle typing/click impulse just occurred */
  impulse: number;
}

function Portrait({
  conversation,
  theme,
  reducedMotion,
  nudge,
  onNudge,
  gazeRef,
  isOrbitingRef,
}: {
  conversation: PortraitConversationState;
  theme: RunnerTheme;
  reducedMotion: boolean;
  nudge: number;
  onNudge: () => void;
  gazeRef: React.MutableRefObject<GazeSignal>;
  isOrbitingRef: React.MutableRefObject<boolean>;
}) {
  const { scene } = useGLTF("/models/arthur-head.glb");
  const { model, emissiveMaterials } = useMemo(() => {
    const cloned = scene.clone(true);
    cloned.updateMatrixWorld(true);

    // Normalize any pro-made GLB asset cleanly to heroic bust framing (~0.45m) centered at (0, 0.02, 0)
    const box = new THREE.Box3().setFromObject(cloned);
    const size = box.getSize(new THREE.Vector3());
    const maxDim = Math.max(size.x, size.y, size.z) || 1;
    const scale = 0.44 / maxDim;
    cloned.scale.setScalar(scale);
    cloned.updateMatrixWorld(true);

    const scaledBox = new THREE.Box3().setFromObject(cloned);
    const center = scaledBox.getCenter(new THREE.Vector3());
    cloned.position.sub(center);
    cloned.position.y += 0.022;

    const emissives: THREE.MeshStandardMaterial[] = [];
    const seen = new Map<THREE.Material, THREE.MeshStandardMaterial>();
    cloned.traverse((object) => {
      if (object instanceof THREE.Mesh) {
        object.castShadow = true;
        object.receiveShadow = true;
        const mat = object.material;
        if (mat instanceof THREE.MeshStandardMaterial && (mat.emissiveMap || mat.emissiveIntensity > 0)) {
          let instance = seen.get(mat);
          if (!instance) {
            instance = mat.clone();
            instance.envMapIntensity = 1.45;
            seen.set(mat, instance);
            emissives.push(instance);
          }
          object.material = instance;
        }
      }
    });
    return { model: cloned, emissiveMaterials: emissives };
  }, [scene]);
  const group = useRef<THREE.Group>(null);
  const targetEmissiveColor = useMemo(() => new THREE.Color(), []);
  const current = useRef(conversation);
  const currentTheme = useRef(theme);
  const previousPhase = useRef(conversation.phase);
  const previousTurn = useRef(conversation.turnCount);
  const previousReply = useRef(conversation.replyCount);
  const previousNudge = useRef(nudge);
  const phaseStarted = useRef(0);
  const turnStarted = useRef(-10);
  const replyStarted = useRef(-10);
  const nudgeStarted = useRef(-10);
  current.current = conversation;
  currentTheme.current = theme;

  useEffect(
    () => () => {
      emissiveMaterials.forEach((mat) => mat.dispose());
    },
    [emissiveMaterials],
  );

  useFrame((state, delta) => {
    if (!group.current) return;
    const t = state.clock.elapsedTime;
    const { phase, turnCount, replyCount } = current.current;

    if (phase !== previousPhase.current) {
      previousPhase.current = phase;
      phaseStarted.current = t;
    }
    if (turnCount !== previousTurn.current) {
      previousTurn.current = turnCount;
      turnStarted.current = t;
    }
    if (replyCount !== previousReply.current) {
      previousReply.current = replyCount;
      replyStarted.current = t;
    }
    if (nudge !== previousNudge.current) {
      previousNudge.current = nudge;
      nudgeStarted.current = t;
    }

    if (emissiveMaterials.length > 0) {
      const baseHex = themeEmissiveHex[currentTheme.current];
      const activeHex =
        phase === "thinking" ? "#5ceeff" : phase === "error" ? "#ff5a3c" : baseHex;
      targetEmissiveColor.set(activeHex);
      const blend = 1 - Math.exp(-delta * 6);
      const pulse =
        !reducedMotion && (phase === "speaking" || phase === "thinking")
          ? 2.1 + Math.sin(t * 4.2) * 0.55
          : 1.65;
      for (const mat of emissiveMaterials) {
        mat.emissive.lerp(targetEmissiveColor, blend);
        mat.emissiveIntensity = THREE.MathUtils.damp(mat.emissiveIntensity, pulse, 6, delta);
      }
    }

    if (reducedMotion) {
      group.current.rotation.set(0, 0.14, 0);
      group.current.position.set(0, 0, 0);
      return;
    }

    const phaseTime = t - phaseStarted.current;
    const sendNod = gesture(t - turnStarted.current, 1.0, 2);
    const replyNod = gesture(t - replyStarted.current, 1.25, 2);
    const tapTilt = gesture(t - nudgeStarted.current, 1.35, 2);

    // Decay subtle interaction impulse (typing/clicks) smoothly
    gazeRef.current.impulse = THREE.MathUtils.damp(gazeRef.current.impulse, 0, 7, delta);

    const idleSeconds = (performance.now() - gazeRef.current.lastActiveMs) / 1000;
    const activeFade = isOrbitingRef.current
      ? 0.08
      : idleSeconds > 4.5
        ? Math.max(0.25, 1 - (idleSeconds - 4.5) * 0.18)
        : 1;

    const px = gazeRef.current.x * activeFade;
    const py = gazeRef.current.y * activeFade;
    const pointerWeight = phase === "idle" ? 1 : phase === "listening" ? 0.72 : 0.55;

    // Expressive, natural head tracking toward mouse / touch / phone tilt / focused UI
    let targetY = 0.06 + px * 0.48 * pointerWeight + Math.sin(t * 0.38) * 0.024;
    let targetX = -py * 0.28 * pointerWeight + Math.sin(t * 0.54) * 0.012;
    let targetZ = -px * 0.065 * pointerWeight;
    let targetDepth = gazeRef.current.impulse * 0.014;

    if (phase === "listening") {
      targetY += 0.12;
      targetX += 0.025;
      targetZ += -0.025;
      targetDepth += 0.015;
    } else if (phase === "thinking") {
      targetY += 0.04 + Math.sin(phaseTime * 0.95) * 0.07;
      targetX += -0.06 + Math.sin(phaseTime * 0.65) * 0.018;
      targetZ += 0.032;
      targetDepth += -0.006;
    } else if (phase === "speaking") {
      targetY += 0.09 + Math.sin(t * 0.8) * 0.03;
      targetX += Math.sin(t * 3.0) * 0.016 + Math.sin(t * 1.4) * 0.01;
      targetZ += Math.sin(t * 1.1) * 0.014;
      targetDepth += 0.012;
    } else if (phase === "delighted") {
      targetY += 0.06;
      targetX += -0.018;
      targetZ += -0.018;
      targetDepth += 0.008;
    } else if (phase === "error") {
      targetY -= 0.06;
      targetX += 0.028;
      targetZ += 0.045;
    }

    targetX += sendNod * 0.08 + replyNod * 0.06 + gazeRef.current.impulse * 0.035;
    targetY += tapTilt * 0.14;
    targetZ += tapTilt * -0.08;

    const musicLift = audioManager.getAverageFrequency() * 0.012;

    group.current.rotation.y = THREE.MathUtils.damp(group.current.rotation.y, targetY, 6.2, delta);
    group.current.rotation.x = THREE.MathUtils.damp(group.current.rotation.x, targetX, 6.5, delta);
    group.current.rotation.z = THREE.MathUtils.damp(group.current.rotation.z, targetZ, 5.5, delta);
    group.current.position.z = THREE.MathUtils.damp(group.current.position.z, targetDepth, 5, delta);

    const speechBob = phase === "speaking" ? Math.sin(t * 3.0) * 0.0024 : 0;
    group.current.position.y = THREE.MathUtils.damp(
      group.current.position.y,
      Math.sin(t * 1.15) * 0.0045 + speechBob + musicLift * 0.35,
      5,
      delta,
    );
  });

  return (
    <group
      ref={group}
      onClick={(event) => {
        if (event.delta > 6) return;
        event.stopPropagation();
        onNudge();
      }}
    >
      <primitive object={model} />
    </group>
  );
}

function ReactiveLights({
  phase,
  theme,
  reducedMotion,
  gazeRef,
}: {
  phase: PortraitPhase;
  theme: RunnerTheme;
  reducedMotion: boolean;
  gazeRef: React.MutableRefObject<GazeSignal>;
}) {
  const rimSpot = useRef<THREE.SpotLight>(null);
  const accentPoint = useRef<THREE.PointLight>(null);
  const targetColor = useMemo(() => new THREE.Color(), []);

  useFrame((state, delta) => {
    const baseHex = themeRimHex[theme];
    const activeHex =
      phase === "thinking" ? "#00e5ff" : phase === "error" ? "#ff3b1f" : baseHex;
    targetColor.set(activeHex);

    if (rimSpot.current) {
      rimSpot.current.color.lerp(targetColor, 1 - Math.exp(-delta * 5));
      if (!reducedMotion) {
        rimSpot.current.position.x = THREE.MathUtils.damp(
          rimSpot.current.position.x,
          0.36 + gazeRef.current.x * 0.24,
          4,
          delta,
        );
        rimSpot.current.position.y = THREE.MathUtils.damp(
          rimSpot.current.position.y,
          0.36 + gazeRef.current.y * 0.16,
          4,
          delta,
        );
      }
    }
    if (accentPoint.current) {
      accentPoint.current.color.lerp(targetColor, 1 - Math.exp(-delta * 5));
      const musicBoost = reducedMotion ? 0 : audioManager.getAverageFrequency() * 0.65;
      const speakPulse =
        !reducedMotion && phase === "speaking" ? Math.sin(state.clock.elapsedTime * 3.2) * 0.12 : 0;
      const base = phase === "idle" ? 0.24 : phase === "speaking" ? 0.52 + speakPulse : 0.34;
      accentPoint.current.intensity = THREE.MathUtils.damp(
        accentPoint.current.intensity,
        base + musicBoost,
        5,
        delta,
      );
    }
  });

  return (
    <>
      <spotLight
        ref={rimSpot}
        name="Marathon rim"
        position={[0.36, 0.36, -0.46]}
        intensity={3.6}
        color={themeRimHex[theme]}
        angle={0.52}
        penumbra={0.9}
      />
      <pointLight
        ref={accentPoint}
        position={[0.36, 0.18, -0.22]}
        intensity={0.24}
        distance={1.15}
        decay={2}
      />
    </>
  );
}

export default function PortraitStage({
  conversation = initialPortraitConversation,
  theme = "acid",
}: {
  conversation?: PortraitConversationState;
  theme?: RunnerTheme;
}) {
  const stageRef = useRef<HTMLDivElement>(null);
  const controls = useRef<OrbitControlsImpl>(null);
  const whisperTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const isOrbitingRef = useRef(false);
  const gyroBaselineRef = useRef<{ beta: number; gamma: number } | null>(null);
  const gyroPermissionAskedRef = useRef(false);
  const gazeRef = useRef<GazeSignal>({ x: 0, y: 0, lastActiveMs: 0, impulse: 0 });
  const [resetKey, setResetKey] = useState(0);
  const [hasRotated, setHasRotated] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [nudge, setNudge] = useState(0);
  const [showWhisper, setShowWhisper] = useState(false);
  const { phase } = conversation;

  const setGazeFromClientPoint = useCallback((clientX: number, clientY: number, impulse = 0) => {
    const rect = stageRef.current?.getBoundingClientRect();
    let nx: number;
    let ny: number;
    if (rect && rect.width > 0 && rect.height > 0) {
      const cx = rect.left + rect.width * 0.5;
      const cy = rect.top + rect.height * 0.48;
      // Smoothly map distance from the helmet's screen center so looking at the chat panel feels natural
      const scaleX = Math.max(rect.width * 0.85, window.innerWidth * 0.36);
      const scaleY = Math.max(rect.height * 0.72, window.innerHeight * 0.34);
      nx = Math.tanh((clientX - cx) / scaleX);
      ny = Math.tanh(-(clientY - cy) / scaleY);
    } else {
      nx = Math.max(-1, Math.min(1, (clientX / window.innerWidth) * 2 - 1));
      ny = Math.max(-1, Math.min(1, -(clientY / window.innerHeight) * 2 + 1));
    }
    gazeRef.current.x = nx;
    gazeRef.current.y = ny;
    gazeRef.current.lastActiveMs = performance.now();
    if (impulse > 0) {
      gazeRef.current.impulse = Math.min(1, gazeRef.current.impulse + impulse);
    }
  }, []);

  const setGazeFromElement = useCallback(
    (el: Element | null, impulse = 0) => {
      if (!el || !(el instanceof HTMLElement)) return;
      const r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) return;
      setGazeFromClientPoint(r.left + r.width * 0.5, r.top + r.height * 0.5, impulse);
    },
    [setGazeFromClientPoint],
  );

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);

  // Cross-platform interaction tracking:
  // - Desktop: continuous mouse pointer tracking relative to the 3D stage + click/typing/focus reactions
  // - Mobile / Tablet: touch tap/drag tracking + passive gyroscope tilt (with iOS first-tap permission)
  useEffect(() => {
    const isCoarsePointer = window.matchMedia("(pointer: coarse)").matches;

    const onPointerMove = (event: PointerEvent) => {
      if (event.pointerType === "mouse" || event.pointerType === "pen") {
        setGazeFromClientPoint(event.clientX, event.clientY);
      } else if (event.pointerType === "touch") {
        setGazeFromClientPoint(event.clientX, event.clientY);
      }
    };

    const onPointerDown = (event: PointerEvent) => {
      setGazeFromClientPoint(event.clientX, event.clientY, 0.35);

      // On iOS 13+ touch devices, gently request gyroscope orientation on first tap
      if (
        isCoarsePointer &&
        !gyroPermissionAskedRef.current &&
        typeof DeviceOrientationEvent !== "undefined" &&
        "requestPermission" in DeviceOrientationEvent &&
        typeof (DeviceOrientationEvent as unknown as { requestPermission?: () => Promise<string> })
          .requestPermission === "function"
      ) {
        gyroPermissionAskedRef.current = true;
        (DeviceOrientationEvent as unknown as { requestPermission: () => Promise<string> })
          .requestPermission()
          .catch(() => {});
      }
    };

    const onFocusIn = (event: FocusEvent) => {
      setGazeFromElement(event.target as Element | null, 0.25);
    };

    const onKeyDown = () => {
      if (document.activeElement && document.activeElement !== document.body) {
        setGazeFromElement(document.activeElement, 0.22);
      }
    };

    const onPointerLeave = () => {
      gazeRef.current.x = 0;
      gazeRef.current.y = 0;
    };

    const onDeviceOrientation = (event: DeviceOrientationEvent) => {
      if (!isCoarsePointer || isOrbitingRef.current) return;
      if (event.gamma === null || event.beta === null) return;
      // Don't override a recent explicit touch for 2.5 seconds
      if (performance.now() - gazeRef.current.lastActiveMs < 2500) return;

      if (!gyroBaselineRef.current) {
        gyroBaselineRef.current = { beta: event.beta, gamma: event.gamma };
      }
      const dGamma = event.gamma - gyroBaselineRef.current.gamma;
      const dBeta = event.beta - gyroBaselineRef.current.beta;
      gazeRef.current.x = Math.tanh(dGamma / 24);
      gazeRef.current.y = Math.tanh(-dBeta / 24);
    };

    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("pointerdown", onPointerDown, { passive: true });
    window.addEventListener("focusin", onFocusIn, { passive: true });
    window.addEventListener("keydown", onKeyDown, { passive: true });
    document.documentElement.addEventListener("pointerleave", onPointerLeave, { passive: true });
    window.addEventListener("deviceorientation", onDeviceOrientation, { passive: true });

    return () => {
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("focusin", onFocusIn);
      window.removeEventListener("keydown", onKeyDown);
      document.documentElement.removeEventListener("pointerleave", onPointerLeave);
      window.removeEventListener("deviceorientation", onDeviceOrientation);
    };
  }, [setGazeFromClientPoint, setGazeFromElement]);

  useEffect(
    () => () => {
      if (whisperTimer.current) clearTimeout(whisperTimer.current);
    },
    [],
  );

  const triggerNudge = useCallback(() => {
    setNudge((value) => value + 1);
    setShowWhisper(true);
    if (whisperTimer.current) clearTimeout(whisperTimer.current);
    whisperTimer.current = setTimeout(() => setShowWhisper(false), 3200);
  }, []);

  const resetView = useCallback(() => {
    setResetKey((value) => value + 1);
    setHasRotated(false);
  }, []);

  const whisperText = whispers[(Math.max(1, nudge) - 1) % whispers.length];

  return (
    <div
      ref={stageRef}
      className={`portrait-stage is-${phase}`}
      data-portrait-phase={phase}
      onDoubleClick={resetView}
    >
      <div className="portrait-aura" aria-hidden="true" />
      <div className="portrait-watermark" aria-hidden="true">
        AZ—01
      </div>
      <div className="portrait-crosshairs" aria-hidden="true">
        <span className="xhair xh-tl">+</span>
        <span className="xhair xh-tr">+</span>
        <span className="xhair xh-bl">+</span>
        <span className="xhair xh-br">+</span>
      </div>
      <div className="portrait-corners" aria-hidden="true">
        <span className="corner tl" />
        <span className="corner tr" />
        <span className="corner bl" />
        <span className="corner br" />
      </div>

      <div className="portrait-tag" aria-hidden="true">
        <span className="tag-block">RUNNER // AZ-01</span>
        <span className="tag-sub">HELMET SHELL</span>
      </div>

      <div className="portrait-ruler" aria-hidden="true">
        <span>00</span>
        <i />
        <span>01</span>
        <i />
        <span>02</span>
        <i />
        <span>03</span>
      </div>

      <Canvas
        key={resetKey}
        shadows
        dpr={[1, 1.75]}
        camera={{ position: [0.02, 0.025, 1.08], fov: 30, near: 0.01, far: 10 }}
        gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
        onCreated={({ gl }) => {
          gl.toneMapping = THREE.ACESFilmicToneMapping;
          gl.toneMappingExposure = 0.96;
        }}
        aria-label="Interactive 3D Runner portrait of Arthur Zhuk. Drag to rotate or click for a reaction."
      >
        <ambientLight intensity={0.28} color="#eef3f8" />
        <directionalLight
          name="Crisp graphic key"
          position={[-0.42, 0.48, 0.54]}
          intensity={2.25}
          color="#fff6ec"
          castShadow
          shadow-mapSize={[1024, 1024]}
          shadow-normalBias={0.008}
        />
        <directionalLight
          name="Cool studio fill"
          position={[0.45, 0.14, 0.28]}
          intensity={0.72}
          color="#a8dcff"
        />
        <ReactiveLights
          phase={phase}
          theme={theme}
          reducedMotion={reducedMotion}
          gazeRef={gazeRef}
        />

        <Suspense fallback={null}>
          <Portrait
            conversation={conversation}
            theme={theme}
            reducedMotion={reducedMotion}
            nudge={nudge}
            onNudge={triggerNudge}
            gazeRef={gazeRef}
            isOrbitingRef={isOrbitingRef}
          />
          <Environment resolution={256}>
            <Lightformer
              form="rect"
              intensity={2.0}
              position={[-2.2, 2.0, 2.8]}
              scale={[3.0, 2.2, 1]}
              color="#fff6ec"
            />
            <Lightformer
              form="rect"
              intensity={1.3}
              position={[2.4, 0.6, 2.2]}
              scale={[1.8, 3.2, 1]}
              color="#d4eeff"
            />
            <Lightformer
              form="rect"
              intensity={1.35}
              position={[0, 3.4, 0.4]}
              rotation={[Math.PI / 2, 0, 0]}
              scale={[4.5, 0.55, 1]}
              color="#f2f7ff"
            />
            <Lightformer
              form="rect"
              intensity={2.4}
              position={[2.8, 0.8, -2.2]}
              rotation={[0, -Math.PI * 0.72, 0]}
              scale={[1.4, 4.0, 1]}
              color={themeRimHex[theme]}
            />
            <Lightformer
              form="rect"
              intensity={0.9}
              position={[0, -2.6, 1.5]}
              rotation={[-Math.PI / 2, 0, 0]}
              scale={[4, 2, 1]}
              color="#222b36"
            />
          </Environment>
          <ContactShadows
            position={[0, -0.25, 0]}
            opacity={0.4}
            scale={0.65}
            blur={2.8}
            far={0.35}
            color="#000000"
          />
        </Suspense>

        <OrbitControls
          ref={controls}
          target={[0, 0.015, 0]}
          enablePan={false}
          enableDamping
          dampingFactor={0.07}
          minDistance={0.78}
          maxDistance={1.32}
          minPolarAngle={Math.PI * 0.34}
          maxPolarAngle={Math.PI * 0.64}
          minAzimuthAngle={-Math.PI * 0.55}
          maxAzimuthAngle={Math.PI * 0.55}
          onStart={() => {
            isOrbitingRef.current = true;
            setHasRotated(true);
          }}
          onEnd={() => {
            isOrbitingRef.current = false;
          }}
        />
      </Canvas>

      {showWhisper ? (
        <div className="portrait-whisper" role="status" key={nudge}>
          <p>“{whisperText}”</p>
        </div>
      ) : null}

      <div className="portrait-caption">
        <span className="portrait-status" role="status" aria-live="polite">
          <i aria-hidden="true" />
          {phaseStatus[phase]}
        </span>
        {hasRotated ? (
          <button
            type="button"
            className="portrait-reset"
            onClick={resetView}
            aria-label="Reset portrait view"
            title="Reset view"
          >
            <RotateCcw size={12} /> RESET
          </button>
        ) : null}
      </div>
    </div>
  );
}

useGLTF.preload("/models/arthur-head.glb");
