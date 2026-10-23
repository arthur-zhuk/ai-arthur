"use client";

import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { ContactShadows, Environment, Lightformer, OrbitControls, useGLTF } from "@react-three/drei";
import { RotateCcw } from "lucide-react";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";

function Portrait({ active, reducedMotion }: { active: boolean; reducedMotion: boolean }) {
  const { scene } = useGLTF("/models/arthur-head.glb");
  const model = useMemo(() => scene.clone(true), [scene]);
  const group = useRef<THREE.Group>(null);

  useEffect(() => {
    model.traverse((object) => {
      if (object instanceof THREE.Mesh) {
        object.castShadow = true;
        object.receiveShadow = true;
      }
    });
  }, [model]);

  useFrame((state, delta) => {
    if (!group.current || reducedMotion) return;
    const t = state.clock.elapsedTime;
    const attention = active ? 1.45 : 1;
    const targetY = state.pointer.x * 0.13 * attention + Math.sin(t * 0.28) * 0.018;
    const targetX = -state.pointer.y * 0.045 + Math.sin(t * 0.48) * 0.006;
    group.current.rotation.y = THREE.MathUtils.damp(group.current.rotation.y, targetY, 3.5, delta);
    group.current.rotation.x = THREE.MathUtils.damp(group.current.rotation.x, targetX, 3.5, delta);
    group.current.position.y = Math.sin(t * 1.05) * 0.0015;
  });

  return (
    <group ref={group}>
      <primitive object={model} />
    </group>
  );
}

export default function PortraitStage({ active = false }: { active?: boolean }) {
  const controls = useRef<OrbitControlsImpl>(null);
  const [resetKey, setResetKey] = useState(0);
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);

  return (
    <div className={`portrait-stage ${active ? "is-thinking" : ""}`}>
      <div className="portrait-stage-top">
        <span><i /> DIGITAL DOUBLE / BLENDER</span>
        <span>{active ? "LISTENING" : "PRESENT"}</span>
      </div>
      <div className="portrait-orbit orbit-one" aria-hidden="true" />
      <div className="portrait-orbit orbit-two" aria-hidden="true" />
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
        aria-label="Interactive realistic 3D portrait of Arthur Zhuk. Drag to rotate and scroll to zoom."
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
        <Suspense fallback={null}>
          <Portrait active={active} reducedMotion={reducedMotion} />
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
      <div className="portrait-stage-bottom">
        <span>DRAG TO ROTATE · SCROLL TO ZOOM</span>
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
  );
}

useGLTF.preload("/models/arthur-head.glb");
