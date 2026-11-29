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

const phaseStatus: Record<PortraitPhase, string> = {
  idle: "Drag to look around",
  listening: "Listening",
  thinking: "Thinking",
  speaking: "Answering",
  delighted: "Ready for another",
  error: "Lost that thread",
};

const whispers = [
  "Ask me something you won’t find on a résumé.",
  "Paste a job description — I’ll give you an honest fit.",
  "Built across defense, healthcare, SaaS, and DeFi.",
];

function gesture(elapsed: number, duration: number, cycles = 2) {
  if (elapsed < 0 || elapsed >= duration) return 0;
  const progress = elapsed / duration;
  return Math.sin(progress * Math.PI * cycles) * (1 - progress) ** 1.5;
}

function Portrait({
  conversation,
  reducedMotion,
  nudge,
  onNudge,
  windowPointer,
}: {
  conversation: PortraitConversationState;
  reducedMotion: boolean;
  nudge: number;
  onNudge: () => void;
  windowPointer: React.MutableRefObject<{ x: number; y: number }>;
}) {
  const { scene } = useGLTF("/models/arthur-head.glb");
  const model = useMemo(() => scene.clone(true), [scene]);
  const eyes = useMemo(() => model.getObjectByName("Arthur · Eyes"), [model]);
  const eyeOrigin = useMemo(() => eyes?.position.clone(), [eyes]);
  const group = useRef<THREE.Group>(null);
  const current = useRef(conversation);
  const previousPhase = useRef(conversation.phase);
  const previousTurn = useRef(conversation.turnCount);
  const previousReply = useRef(conversation.replyCount);
  const previousNudge = useRef(nudge);
  const phaseStarted = useRef(0);
  const turnStarted = useRef(-10);
  const replyStarted = useRef(-10);
  const nudgeStarted = useRef(-10);
  current.current = conversation;

  useEffect(() => {
    model.traverse((object) => {
      if (object instanceof THREE.Mesh) {
        object.castShadow = true;
        object.receiveShadow = true;
      }
    });
  }, [model]);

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

    if (reducedMotion) {
      group.current.rotation.set(0, 0.08, 0);
      group.current.position.set(0, 0, 0);
      if (eyes && eyeOrigin) eyes.position.copy(eyeOrigin);
      return;
    }

    const phaseTime = t - phaseStarted.current;
    const sendNod = gesture(t - turnStarted.current, 1.0, 2);
    const replyNod = gesture(t - replyStarted.current, 1.25, 2);
    const tapTilt = gesture(t - nudgeStarted.current, 1.35, 2);

    const px = windowPointer.current.x;
    const py = windowPointer.current.y;
    const pointerWeight = phase === "idle" ? 1 : 0.35;

    // Gentle default three-quarter turn toward the conversation column on the right
    let targetY = 0.08 + px * 0.16 * pointerWeight + Math.sin(t * 0.32) * 0.016;
    let targetX = -py * 0.06 * pointerWeight + Math.sin(t * 0.52) * 0.005;
    let targetZ = 0;
    let targetDepth = 0;

    if (phase === "listening") {
      targetY += 0.14;
      targetX += 0.015;
      targetZ = -0.022;
      targetDepth = 0.012;
    } else if (phase === "thinking") {
      targetY += 0.05 + Math.sin(phaseTime * 0.85) * 0.05;
      targetX += -0.05 + Math.sin(phaseTime * 0.6) * 0.01;
      targetZ = 0.028;
      targetDepth = -0.006;
    } else if (phase === "speaking") {
      targetY += 0.1 + Math.sin(t * 0.75) * 0.024;
      targetX += Math.sin(t * 3.0) * 0.01 + Math.sin(t * 1.4) * 0.007;
      targetZ = Math.sin(t * 1.1) * 0.01;
      targetDepth = 0.01;
    } else if (phase === "delighted") {
      targetY += 0.07;
      targetX += -0.012;
      targetZ = -0.014;
      targetDepth = 0.005;
    } else if (phase === "error") {
      targetY -= 0.05;
      targetX += 0.022;
      targetZ = 0.04;
    }

    targetX += sendNod * 0.06 + replyNod * 0.05;
    targetY += tapTilt * 0.09;
    targetZ += tapTilt * -0.06;

    const musicLift = audioManager.getAverageFrequency() * 0.012;

    group.current.rotation.y = THREE.MathUtils.damp(group.current.rotation.y, targetY, 4.2, delta);
    group.current.rotation.x = THREE.MathUtils.damp(group.current.rotation.x, targetX, 4.8, delta);
    group.current.rotation.z = THREE.MathUtils.damp(group.current.rotation.z, targetZ, 4.5, delta);
    group.current.position.z = THREE.MathUtils.damp(group.current.position.z, targetDepth, 4, delta);

    const speechBob = phase === "speaking" ? Math.sin(t * 3.0) * 0.0016 : 0;
    group.current.position.y = THREE.MathUtils.damp(
      group.current.position.y,
      Math.sin(t * 1.0) * 0.0014 + speechBob + musicLift * 0.2,
      5,
      delta,
    );

    if (eyes && eyeOrigin) {
      const lookRight = phase === "listening" || phase === "speaking" ? 0.0014 : 0.0004;
      eyes.position.x = THREE.MathUtils.damp(
        eyes.position.x,
        eyeOrigin.x + px * 0.0013 * pointerWeight + lookRight,
        8,
        delta,
      );
      eyes.position.y = THREE.MathUtils.damp(
        eyes.position.y,
        eyeOrigin.y + py * 0.0008 * pointerWeight + (phase === "thinking" ? 0.001 : 0),
        8,
        delta,
      );
    }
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

function ReactiveLight({ phase, reducedMotion }: { phase: PortraitPhase; reducedMotion: boolean }) {
  const light = useRef<THREE.PointLight>(null);
  const targetColor = useMemo(() => new THREE.Color(), []);

  useFrame((state, delta) => {
    if (!light.current) return;
    const color =
      phase === "thinking" ? "#c9d9ee" : phase === "error" ? "#e89b7e" : "#e8be74";
    targetColor.set(color);
    light.current.color.lerp(targetColor, 1 - Math.exp(-delta * 3));

    const musicBoost = reducedMotion ? 0 : audioManager.getAverageFrequency() * 0.45;
    const speakPulse =
      !reducedMotion && phase === "speaking" ? Math.sin(state.clock.elapsedTime * 3.0) * 0.08 : 0;
    const base =
      phase === "idle" ? 0.14 : phase === "speaking" ? 0.38 + speakPulse : 0.26;
    light.current.intensity = THREE.MathUtils.damp(
      light.current.intensity,
      base + musicBoost,
      5,
      delta,
    );
  });

  return (
    <pointLight
      ref={light}
      position={[0.26, 0.14, 0.34]}
      intensity={0.14}
      distance={0.95}
      decay={2}
    />
  );
}

export default function PortraitStage({
  conversation = initialPortraitConversation,
}: {
  conversation?: PortraitConversationState;
}) {
  const controls = useRef<OrbitControlsImpl>(null);
  const whisperTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const windowPointer = useRef({ x: 0, y: 0 });
  const [resetKey, setResetKey] = useState(0);
  const [hasRotated, setHasRotated] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [nudge, setNudge] = useState(0);
  const [showWhisper, setShowWhisper] = useState(false);
  const { phase } = conversation;

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    const onMove = (event: PointerEvent) => {
      windowPointer.current.x = (event.clientX / window.innerWidth) * 2 - 1;
      windowPointer.current.y = -(event.clientY / window.innerHeight) * 2 + 1;
    };
    window.addEventListener("pointermove", onMove, { passive: true });
    return () => window.removeEventListener("pointermove", onMove);
  }, []);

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
      className={`portrait-stage is-${phase}`}
      data-portrait-phase={phase}
      onDoubleClick={resetView}
    >
      <div className="portrait-aura" aria-hidden="true" />

      <Canvas
        key={resetKey}
        shadows
        dpr={[1, 1.75]}
        camera={{ position: [0.02, 0.03, 1.06], fov: 30, near: 0.01, far: 10 }}
        gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
        onCreated={({ gl }) => {
          gl.toneMapping = THREE.ACESFilmicToneMapping;
          gl.toneMappingExposure = 0.94;
        }}
        aria-label="Interactive 3D portrait of Arthur Zhuk. Drag to rotate or click for a reaction."
      >
        <ambientLight intensity={0.28} color="#f5efe6" />
        <directionalLight
          name="Warm studio key"
          position={[-0.4, 0.48, 0.52]}
          intensity={2.15}
          color="#ffe0be"
          castShadow
          shadow-mapSize={[1024, 1024]}
          shadow-normalBias={0.008}
        />
        <directionalLight
          name="Soft slate fill"
          position={[0.45, 0.14, 0.28]}
          intensity={0.62}
          color="#a8bfd4"
        />
        <spotLight
          name="Brass rim"
          position={[0.24, 0.36, -0.36]}
          intensity={2.5}
          color="#f0c982"
          angle={0.55}
          penumbra={1}
        />
        <ReactiveLight phase={phase} reducedMotion={reducedMotion} />

        <Suspense fallback={null}>
          <Portrait
            conversation={conversation}
            reducedMotion={reducedMotion}
            nudge={nudge}
            onNudge={triggerNudge}
            windowPointer={windowPointer}
          />
          <Environment resolution={128}>
            <Lightformer
              form="rect"
              intensity={1.3}
              position={[-2, 2, 3]}
              scale={[3, 3, 1]}
              color="#ffe5c4"
            />
            <Lightformer
              form="rect"
              intensity={0.65}
              position={[2.2, 0.2, 2]}
              scale={[2, 3, 1]}
              color="#b5c7d9"
            />
          </Environment>
          <ContactShadows
            position={[0, -0.25, 0]}
            opacity={0.35}
            scale={0.6}
            blur={2.8}
            far={0.35}
            color="#000000"
          />
        </Suspense>

        <OrbitControls
          ref={controls}
          target={[0, 0.025, 0]}
          enablePan={false}
          enableDamping
          dampingFactor={0.07}
          minDistance={0.78}
          maxDistance={1.28}
          minPolarAngle={Math.PI * 0.34}
          maxPolarAngle={Math.PI * 0.64}
          minAzimuthAngle={-Math.PI * 0.55}
          maxAzimuthAngle={Math.PI * 0.55}
          onStart={() => setHasRotated(true)}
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
            <RotateCcw size={12} /> Reset
          </button>
        ) : null}
      </div>
    </div>
  );
}

useGLTF.preload("/models/arthur-head.glb");
