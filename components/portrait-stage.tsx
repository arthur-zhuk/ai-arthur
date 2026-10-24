"use client";

import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { ContactShadows, Environment, Lightformer, OrbitControls, useGLTF } from "@react-three/drei";
import { RotateCcw, Sparkles } from "lucide-react";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import {
  initialPortraitConversation,
  type PortraitConversationState,
  type PortraitPhase,
} from "@/lib/portrait-state";

const phaseCopy: Record<PortraitPhase, { label: string; hint: string; signal: string }> = {
  idle: { label: "PRESENT", hint: "DRAG TO ROTATE · TAP ARTHUR TO NUDGE", signal: "READY" },
  listening: { label: "LISTENING", hint: "I’M WITH YOU · KEEP TYPING", signal: "INPUT" },
  thinking: { label: "THINKING", hint: "CONNECTING THE DOTS", signal: "INTENT" },
  speaking: { label: "RESPONDING", hint: "FOLLOW THE RESPONSE", signal: "OUTPUT" },
  delighted: { label: "ANSWER READY", hint: "ASK ME ANOTHER · OR NUDGE ME", signal: "COMPLETE" },
  error: { label: "RECALIBRATING", hint: "THAT THREAD BROKE · TRY AGAIN", signal: "RETRY" },
};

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
}: {
  conversation: PortraitConversationState;
  reducedMotion: boolean;
  nudge: number;
  onNudge: () => void;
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
      group.current.rotation.set(0, 0, 0);
      group.current.position.set(0, 0, 0);
      if (eyes && eyeOrigin) eyes.position.copy(eyeOrigin);
      return;
    }

    const phaseTime = t - phaseStarted.current;
    const sendAcknowledgment = gesture(t - turnStarted.current, 1.05, 2);
    const answerAcknowledgment = gesture(t - replyStarted.current, 1.35, 3);
    const curious = gesture(t - nudgeStarted.current, 1.6, 2);
    const pointerInfluence = phase === "idle" ? 1 : 0.25;
    let targetY = state.pointer.x * 0.13 * pointerInfluence + Math.sin(t * 0.28) * 0.018;
    let targetX = -state.pointer.y * 0.045 * pointerInfluence + Math.sin(t * 0.48) * 0.006;
    let targetZ = 0;
    let targetDepth = 0;

    if (phase === "listening") {
      targetY += 0.14;
      targetX += 0.012;
      targetZ = -0.025;
      targetDepth = 0.014;
    } else if (phase === "thinking") {
      targetY += 0.08 + Math.sin(phaseTime * 0.85) * 0.055;
      targetX += -0.055 + Math.sin(phaseTime * 0.6) * 0.012;
      targetZ = 0.035;
      targetDepth = -0.006;
    } else if (phase === "speaking") {
      targetY += 0.075 + Math.sin(t * 0.7) * 0.025;
      targetX += Math.sin(t * 3.1) * 0.011 + Math.sin(t * 1.35) * 0.008;
      targetZ = Math.sin(t * 1.15) * 0.012;
      targetDepth = 0.01;
    } else if (phase === "delighted") {
      targetY += 0.045;
      targetX += -0.018;
      targetZ = -0.018;
      targetDepth = 0.006;
    } else if (phase === "error") {
      targetY -= 0.07;
      targetX += 0.025;
      targetZ = 0.055;
    }

    targetX += sendAcknowledgment * 0.075 + answerAcknowledgment * 0.065;
    targetY += curious * 0.12;
    targetZ += curious * -0.8;

    group.current.rotation.y = THREE.MathUtils.damp(group.current.rotation.y, targetY, 4.2, delta);
    group.current.rotation.x = THREE.MathUtils.damp(group.current.rotation.x, targetX, 5, delta);
    group.current.rotation.z = THREE.MathUtils.damp(group.current.rotation.z, targetZ, 4.5, delta);
    group.current.position.z = THREE.MathUtils.damp(group.current.position.z, targetDepth, 4, delta);
    const speechBob = phase === "speaking" ? Math.sin(t * 3.1) * 0.0018 : 0;
    group.current.position.y = THREE.MathUtils.damp(
      group.current.position.y,
      Math.sin(t * 1.05) * 0.0015 + speechBob,
      5,
      delta,
    );

    if (eyes && eyeOrigin) {
      const gazeRight = phase === "listening" || phase === "speaking" ? 0.0014 : 0;
      eyes.position.x = THREE.MathUtils.damp(
        eyes.position.x,
        eyeOrigin.x + state.pointer.x * 0.0012 * pointerInfluence + gazeRight,
        8,
        delta,
      );
      eyes.position.y = THREE.MathUtils.damp(
        eyes.position.y,
        eyeOrigin.y + state.pointer.y * 0.0007 * pointerInfluence + (phase === "thinking" ? 0.0011 : 0),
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
    const color = phase === "thinking" ? "#a9c8ff" : phase === "error" ? "#ffad8a" : "#b8f5d0";
    targetColor.set(color);
    light.current.color.lerp(targetColor, 1 - Math.exp(-delta * 3));
    const pulse = !reducedMotion && phase === "speaking" ? Math.sin(state.clock.elapsedTime * 3.1) * 0.08 : 0;
    const target = phase === "idle" ? 0.08 : phase === "speaking" ? 0.32 + pulse : 0.2;
    light.current.intensity = THREE.MathUtils.damp(light.current.intensity, target, 5, delta);
  });
  return <pointLight ref={light} position={[0.24, 0.12, 0.34]} intensity={0.08} distance={0.85} decay={2} />;
}

export default function PortraitStage({
  conversation = initialPortraitConversation,
}: {
  conversation?: PortraitConversationState;
}) {
  const controls = useRef<OrbitControlsImpl>(null);
  const noticeTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [resetKey, setResetKey] = useState(0);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [nudge, setNudge] = useState(0);
  const [showNudge, setShowNudge] = useState(false);
  const { phase } = conversation;
  const copy = phaseCopy[phase];

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  useEffect(() => () => {
    if (noticeTimer.current) clearTimeout(noticeTimer.current);
  }, []);

  const nudgePortrait = useCallback(() => {
    setNudge((value) => value + 1);
    setShowNudge(true);
    if (noticeTimer.current) clearTimeout(noticeTimer.current);
    noticeTimer.current = setTimeout(() => setShowNudge(false), 3600);
  }, []);

  return (
    <div className={`portrait-stage is-${phase}`} data-portrait-phase={phase}>
      <div className="portrait-stage-top">
        <span><i /> ARTHUR / DIGITAL DOUBLE</span>
        <span role="status" aria-live="polite">{copy.label}</span>
      </div>
      <div className="portrait-orbit orbit-one" aria-hidden="true" />
      <div className="portrait-orbit orbit-two" aria-hidden="true" />
      <svg className="portrait-signal" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        <path d="M 57 44 C 68 42, 73 25, 94 25" />
        <circle cx="57" cy="44" r="0.45" />
      </svg>
      <div className="portrait-frequency" aria-hidden="true">
        <span>{copy.signal}</span>
        <div>{[9, 18, 28, 15, 34, 22, 12].map((height, index) => (
          <i key={index} style={{ height, animationDelay: `${index * -0.11}s` }} />
        ))}</div>
      </div>
      <Canvas
        key={resetKey}
        shadows
        dpr={[1, 1.75]}
        camera={{ position: [0.01, 0.02, 0.93], fov: 31, near: 0.01, far: 10 }}
        gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
        onCreated={({ gl }) => {
          gl.toneMapping = THREE.ACESFilmicToneMapping;
          gl.toneMappingExposure = 0.95;
        }}
        aria-label="Interactive realistic 3D portrait of Arthur Zhuk. Drag to rotate, scroll to zoom, or click Arthur for a reaction."
      >
        <ambientLight intensity={0.35} />
        <directionalLight
          name="Warm portrait key"
          position={[-0.35, 0.45, 0.5]}
          intensity={2.2}
          color="#ffd3ac"
          castShadow
          shadow-mapSize={[1024, 1024]}
          shadow-normalBias={0.008}
        />
        <directionalLight position={[0.4, 0.15, 0.25]} intensity={0.8} color="#a9c8ff" />
        <spotLight position={[0.18, 0.35, -0.35]} intensity={2.2} color="#b8f5d0" angle={0.5} penumbra={1} />
        <ReactiveLight phase={phase} reducedMotion={reducedMotion} />
        <Suspense fallback={null}>
          <Portrait conversation={conversation} reducedMotion={reducedMotion} nudge={nudge} onNudge={nudgePortrait} />
          <Environment resolution={128}>
            <Lightformer form="rect" intensity={1.4} position={[-2, 2, 3]} scale={[3, 3, 1]} color="#ffe2c4" />
            <Lightformer form="rect" intensity={0.8} position={[2, 0, 2]} scale={[2, 3, 1]} color="#b6d4ff" />
          </Environment>
          <ContactShadows position={[0, -0.25, 0]} opacity={0.32} scale={0.6} blur={2.8} far={0.35} color="#000000" />
        </Suspense>
        <OrbitControls
          ref={controls}
          target={[0, 0.01, 0]}
          enablePan={false}
          enableDamping
          dampingFactor={0.07}
          minDistance={0.68}
          maxDistance={1.12}
          minPolarAngle={Math.PI * 0.32}
          maxPolarAngle={Math.PI * 0.66}
          minAzimuthAngle={-Math.PI * 0.65}
          maxAzimuthAngle={Math.PI * 0.65}
        />
      </Canvas>
      {showNudge ? (
        <div className="portrait-whisper" role="status" key={nudge}>
          <span>ARTHUR / AI</span>
          <p>“Ask me something you won’t find on a résumé.”</p>
        </div>
      ) : null}
      <div className="portrait-stage-bottom">
        <span>{copy.hint}</span>
        <div className="portrait-controls">
          <button type="button" onClick={nudgePortrait} aria-label="Nudge Arthur" title="Nudge Arthur">
            <Sparkles size={14} /> Nudge
          </button>
          <button
            type="button"
            onClick={() => setResetKey((value) => value + 1)}
            aria-label="Reset portrait view"
            title="Reset portrait view"
          >
            <RotateCcw size={14} /> Reset view
          </button>
        </div>
      </div>
    </div>
  );
}

useGLTF.preload("/models/arthur-head.glb");
