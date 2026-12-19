import { ContactShadows, Environment, Html, Lightformer, OrbitControls, useGLTF } from '@react-three/drei'
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'
import type { MagazaVerisi, Urun } from '../types'
import { modelUrl, tl } from '../utils'

export type Secim = { id: string; ornek: number }

type SceneProps = {
  data: MagazaVerisi
  bolum: number
  odak: Secim | null
  renkler: Record<string, number>
  onSec: (s: Secim) => void
  panelAcik: boolean
  dokunmatik: boolean
}

const MAGAZA = modelUrl('magaza')

/* ---------- TV ekranina dinamik goruntu ---------- */
let ekranDokusu: THREE.CanvasTexture | null = null
function ekranTexture() {
  if (ekranDokusu) return ekranDokusu
  const c = document.createElement('canvas')
  c.width = 1024
  c.height = 576
  const g = c.getContext('2d')!
  const sky = g.createLinearGradient(0, 0, 0, 576)
  sky.addColorStop(0, '#1d3557')
  sky.addColorStop(0.45, '#e76f51')
  sky.addColorStop(0.62, '#f4a261')
  sky.addColorStop(1, '#2a1f2d')
  g.fillStyle = sky
  g.fillRect(0, 0, 1024, 576)
  g.fillStyle = 'rgba(255,236,190,0.95)'
  g.beginPath()
  g.arc(640, 330, 70, 0, Math.PI * 2)
  g.fill()
  const katman = (renk: string, taban: number, genlik: number, seed: number) => {
    g.fillStyle = renk
    g.beginPath()
    g.moveTo(0, 576)
    for (let x = 0; x <= 1024; x += 8) {
      const y = taban - Math.abs(Math.sin(x * 0.006 + seed) * genlik + Math.sin(x * 0.017 + seed * 2) * genlik * 0.35)
      g.lineTo(x, y)
    }
    g.lineTo(1024, 576)
    g.fill()
  }
  katman('#5a3a4a', 430, 110, 1)
  katman('#3b2738', 480, 80, 3)
  katman('#1f1622', 540, 50, 5)
  g.fillStyle = 'rgba(255,255,255,0.85)'
  g.font = '600 26px system-ui, sans-serif'
  g.fillText('4K QLED', 46, 70)
  ekranDokusu = new THREE.CanvasTexture(c)
  ekranDokusu.colorSpace = THREE.SRGBColorSpace
  return ekranDokusu
}

/* ---------- Magaza kabugu ---------- */
function Magaza({ gorunur }: { gorunur: boolean }) {
  const { scene } = useGLTF(MAGAZA)
  useEffect(() => {
    scene.traverse((o) => {
      const m = o as THREE.Mesh
      if (m.isMesh) {
        m.receiveShadow = true
        m.castShadow = false
        const mat = m.material as THREE.MeshStandardMaterial
        if (mat.name === 'zemin') mat.envMapIntensity = 1.2
      }
    })
  }, [scene])
  return <primitive object={scene} visible={gorunur} />
}

/* ---------- Tek bir urun ornegi ---------- */
type UrunProps = {
  urun: Urun
  ornek: number
  renk: string
  gorunur: boolean
  odakta: boolean
  ustunde: boolean
  setUstunde: (k: string | null) => void
  onSec: (s: Secim) => void
  kayit: (k: string, g: THREE.Group | null) => void
  dokunmatik: boolean
}

function UrunNesnesi({ urun, ornek, renk, gorunur, odakta, ustunde, setUstunde, onSec, kayit, dokunmatik }: UrunProps) {
  const { scene } = useGLTF(modelUrl(urun.id))
  const k = urun.konumlar[ornek]
  const anahtar = `${urun.id}#${ornek}`

  const nesne = useMemo(() => {
    const c = scene.clone(true)
    c.traverse((o) => {
      const m = o as THREE.Mesh
      if (m.isMesh) {
        const mat = (m.material as THREE.MeshStandardMaterial).clone()
        m.material = mat
        m.castShadow = true
        m.receiveShadow = true
        if (mat.name === 'ekran') {
          // Sculta kutusunda UV yok: on yuze gore 0..1 UV uret
          const geo = m.geometry.clone()
          geo.computeBoundingBox()
          const bb = geo.boundingBox!
          const pos = geo.attributes.position
          const uv = new Float32Array(pos.count * 2)
          for (let i = 0; i < pos.count; i++) {
            uv[i * 2] = (pos.getX(i) - bb.min.x) / (bb.max.x - bb.min.x)
            uv[i * 2 + 1] = (pos.getY(i) - bb.min.y) / (bb.max.y - bb.min.y)
          }
          geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
          m.geometry = geo
          mat.color.set('#000000')
          mat.emissive.set('#ffffff')
          mat.emissiveMap = ekranTexture()
          mat.emissiveIntensity = 0.9
          mat.roughness = 0.12
        }
        if (mat.transparent) m.castShadow = false
      }
    })
    return c
  }, [scene])

  const kutu = useMemo(() => new THREE.Box3().setFromObject(nesne), [nesne])
  const kutuBoyut = useMemo(() => kutu.getSize(new THREE.Vector3()), [kutu])
  const kutuMerkez = useMemo(() => kutu.getCenter(new THREE.Vector3()), [kutu])

  useEffect(() => {
    nesne.traverse((o) => {
      const m = o as THREE.Mesh
      if (m.isMesh) {
        const mat = m.material as THREE.MeshStandardMaterial
        if (mat.name === 'ANA') mat.color.set(renk)
      }
    })
  }, [nesne, renk])

  const vurgu = ustunde && !odakta
  useFrame((_, dt) => {
    // hover'da hafif yukselme
    const g = grup.current
    if (!g) return
    const hedefY = (k[3] ?? 0) + (vurgu ? 0.03 : 0)
    g.position.y = THREE.MathUtils.damp(g.position.y, hedefY, 10, dt)
  })

  const grup = useRef<THREE.Group>(null)
  useEffect(() => {
    kayit(anahtar, grup.current)
    return () => kayit(anahtar, null)
  }, [anahtar, kayit])

  const tikla = (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation()
    if (e.delta > 6 || odakta) return
    onSec({ id: urun.id, ornek })
  }

  return (
    <group ref={grup} position={[k[0], k[3] ?? 0, k[1]]} rotation={[0, THREE.MathUtils.degToRad(k[2] ?? 0), 0]} visible={gorunur}>
      <primitive object={nesne} />
      {gorunur && !odakta && (
        <mesh
          position={kutuMerkez}
          onClick={tikla}
          onPointerOver={(e) => {
            e.stopPropagation()
            setUstunde(anahtar)
            document.body.style.cursor = 'pointer'
          }}
          onPointerOut={() => {
            setUstunde(null)
            document.body.style.cursor = ''
          }}
        >
          <boxGeometry args={[kutuBoyut.x + 0.04, kutuBoyut.y + 0.04, kutuBoyut.z + 0.04]} />
          <meshBasicMaterial transparent opacity={0} depthWrite={false} colorWrite={false} />
        </mesh>
      )}
      {vurgu && !dokunmatik && (
        <Html position={[kutuMerkez.x, kutu.max.y + 0.18, kutuMerkez.z]} center distanceFactor={7} zIndexRange={[20, 0]} style={{ pointerEvents: 'none' }}>
          <div className="etiket3d">
            <strong>{urun.ad}</strong>
            <span>{tl(urun.fiyat)}</span>
            <em>İncelemek için tıklayın</em>
          </div>
        </Html>
      )}
    </group>
  )
}

/* ---------- Kamera ---------- */
type Gorus = { pos: THREE.Vector3; hedef: THREE.Vector3; odak: boolean; yaricap: number }

function kolay(t: number) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2
}

function KameraRig({ gorus, panelAcik }: { gorus: Gorus; panelAcik: boolean }) {
  const kontrol = useRef<OrbitControlsImpl>(null)
  const { camera, size } = useThree()
  const anim = useRef({ t: 1, p0: new THREE.Vector3(), h0: new THREE.Vector3() })
  const ofset = useRef({ x: 0, y: 0 })

  useEffect(() => {
    const c = kontrol.current
    if (!c) return
    anim.current = { t: 0, p0: camera.position.clone(), h0: c.target.clone() }
  }, [gorus, camera])

  useFrame((_, dt) => {
    const c = kontrol.current
    if (!c) return
    const a = anim.current
    if (a.t < 1) {
      a.t = Math.min(1, a.t + dt / 1.15)
      const e = kolay(a.t)
      camera.position.lerpVectors(a.p0, gorus.pos, e)
      c.target.lerpVectors(a.h0, gorus.hedef, e)
      c.enabled = a.t >= 1
      c.update()
    }
    // Odak panelinin arkasinda kalmamak icin goruntu merkezini kaydir
    const persp = camera as THREE.PerspectiveCamera
    const masaustu = size.width > 900
    const hx = panelAcik && masaustu ? Math.min(420, size.width * 0.36) / 2 : 0
    const hy = panelAcik && !masaustu ? -size.height * 0.24 : 0
    ofset.current.x = THREE.MathUtils.damp(ofset.current.x, hx, 6, dt)
    ofset.current.y = THREE.MathUtils.damp(ofset.current.y, hy, 6, dt)
    if (Math.abs(ofset.current.x) > 0.5 || Math.abs(ofset.current.y) > 0.5) {
      persp.setViewOffset(size.width, size.height, ofset.current.x, -ofset.current.y, size.width, size.height)
    } else if (persp.view) {
      persp.clearViewOffset()
    }
  })

  const odak = gorus.odak
  return (
    <OrbitControls
      ref={kontrol}
      makeDefault
      enablePan={false}
      enableZoom={odak}
      enableDamping
      dampingFactor={0.08}
      rotateSpeed={odak ? 0.8 : 0.45}
      minDistance={odak ? gorus.yaricap * 1.2 : 2.5}
      maxDistance={odak ? gorus.yaricap * 6 : 7.5}
      minPolarAngle={odak ? 0.15 : 0.95}
      maxPolarAngle={odak ? 1.62 : 1.47}
      minAzimuthAngle={odak ? -Infinity : -0.85}
      maxAzimuthAngle={odak ? Infinity : 0.85}
    />
  )
}

/* ---------- Isiklar ---------- */
function Isiklar({ merkez }: { merkez: THREE.Vector3 }) {
  const isik = useRef<THREE.DirectionalLight>(null)
  const hedef = useMemo(() => new THREE.Object3D(), [])
  useFrame((_, dt) => {
    const l = isik.current
    if (!l) return
    const k = 4
    l.position.x = THREE.MathUtils.damp(l.position.x, merkez.x + 2.5, k, dt)
    l.position.z = THREE.MathUtils.damp(l.position.z, merkez.z + 3.5, k, dt)
    hedef.position.x = THREE.MathUtils.damp(hedef.position.x, merkez.x, k, dt)
    hedef.position.z = THREE.MathUtils.damp(hedef.position.z, merkez.z, k, dt)
    hedef.updateMatrixWorld()
  })
  return (
    <>
      <hemisphereLight args={['#fff6ea', '#8f8272', 0.35]} />
      <primitive object={hedef} />
      <directionalLight
        ref={isik}
        position={[2.5, 7, 2]}
        target={hedef}
        intensity={2.4}
        color="#fff1dc"
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-bias={-0.0004}
        shadow-normalBias={0.025}
        shadow-camera-left={-7}
        shadow-camera-right={7}
        shadow-camera-top={7}
        shadow-camera-bottom={-7}
        shadow-camera-near={0.5}
        shadow-camera-far={20}
      />
      <Environment resolution={256} frames={1}>
        <color attach="background" args={['#d9d2c8']} />
        {[-6, -2, 2, 6].map((x) => (
          <Lightformer key={x} form="rect" intensity={2.2} color="#fff4e6" position={[x, 4, 0]} rotation-x={Math.PI / 2} scale={[2.5, 8, 1]} />
        ))}
        <Lightformer form="rect" intensity={1.2} color="#ffffff" position={[0, 2, 6]} scale={[12, 3, 1]} />
        <Lightformer form="rect" intensity={0.6} color="#ffd9b0" position={[-8, 2, 0]} rotation-y={Math.PI / 2} scale={[10, 3, 1]} />
        <Lightformer form="rect" intensity={0.5} color="#dfe8ff" position={[8, 2, 0]} rotation-y={-Math.PI / 2} scale={[10, 3, 1]} />
      </Environment>
    </>
  )
}

/* ---------- Ana sahne ---------- */
export default function Scene({ data, bolum, odak, renkler, onSec, panelAcik, dokunmatik }: SceneProps) {
  const { size, camera } = useThree()
  const gruplar = useRef<Record<string, THREE.Group | null>>({})
  const [ustunde, setUstunde] = useState<string | null>(null)
  const [, yenile] = useState(0)
  const kayit = useMemo(
    () => (k: string, g: THREE.Group | null) => {
      gruplar.current[k] = g
    },
    [],
  )
  const b = data.bolumler[bolum]
  const odakAnahtar = odak ? `${odak.id}#${odak.ornek}` : null

  // odaklaninca kutuyu hesaplamak icin bir kare bekle
  useEffect(() => {
    if (odak) requestAnimationFrame(() => yenile((x) => x + 1))
  }, [odak])

  const gorus: Gorus = useMemo(() => {
    const persp = camera as THREE.PerspectiveCamera
    const aspect = size.width / Math.max(1, size.height)
    if (odakAnahtar && gruplar.current[odakAnahtar]) {
      const g = gruplar.current[odakAnahtar]!
      g.updateMatrixWorld(true)
      const kutu = new THREE.Box3().setFromObject(g.children[0])
      const merkez = kutu.getCenter(new THREE.Vector3())
      const r = kutu.getSize(new THREE.Vector3()).length() / 2
      const vfov = THREE.MathUtils.degToRad(persp.fov)
      const hfov = 2 * Math.atan(Math.tan(vfov / 2) * aspect)
      const fov = Math.min(vfov, hfov)
      const masaustu = size.width > 900
      const doluluk = masaustu ? 0.78 : 0.62
      const mesafe = (r / Math.sin(fov / 2)) * (1 / doluluk) * 0.8
      const rotY = g.rotation.y
      const yon = new THREE.Vector3(Math.sin(rotY + 0.45), 0.42, Math.cos(rotY + 0.45)).normalize()
      return { pos: merkez.clone().addScaledVector(yon, Math.max(mesafe, 0.9)), hedef: merkez, odak: true, yaricap: r }
    }
    const portre = aspect < 1
    const hedef = new THREE.Vector3(b.merkezX, 0.85, -1.2)
    const pos = portre ? new THREE.Vector3(b.merkezX, 2.3, 4.4) : new THREE.Vector3(b.merkezX, 1.85, 4.2)
    return { pos, hedef, odak: false, yaricap: 1 }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [odakAnahtar, bolum, size.width, size.height, camera, gruplar.current[odakAnahtar ?? '']])

  useEffect(() => {
    const p = camera as THREE.PerspectiveCamera
    p.fov = size.width / size.height < 1 ? 62 : 48
    p.updateProjectionMatrix()
  }, [size, camera])

  const isikMerkez = useMemo(() => (gorus.odak ? gorus.hedef.clone() : new THREE.Vector3(b.merkezX, 0, -1.5)), [gorus, b.merkezX])

  const odakUrun = odak ? data.urunler.find((u) => u.id === odak.id) : null
  const odakTaban = useMemo(() => {
    if (!odak || !odakUrun) return null
    const k = odakUrun.konumlar[odak.ornek]
    return new THREE.Vector3(k[0], k[3] ?? 0, k[1])
  }, [odak, odakUrun])

  return (
    <>
      <Isiklar merkez={isikMerkez} />
      <Magaza gorunur={!odak} />
      {data.urunler.map((u) =>
        u.konumlar.map((_, i) => {
          const anahtar = `${u.id}#${i}`
          const secenek = u.secenekler[renkler[u.id] ?? 0]
          return (
            <UrunNesnesi
              key={anahtar}
              urun={u}
              ornek={i}
              renk={secenek?.renk ?? '#ffffff'}
              gorunur={!odak || anahtar === odakAnahtar}
              odakta={anahtar === odakAnahtar}
              ustunde={ustunde === anahtar}
              setUstunde={setUstunde}
              onSec={onSec}
              kayit={kayit}
              dokunmatik={dokunmatik}
            />
          )
        }),
      )}
      {odak && odakTaban && (
        <group position={[gorus.hedef.x, odakTaban.y, gorus.hedef.z]}>
          <mesh rotation-x={-Math.PI / 2} position-y={-0.002} receiveShadow>
            <circleGeometry args={[Math.max(2.5, gorus.yaricap * 3), 64]} />
            <meshStandardMaterial color="#ebe6df" roughness={0.9} />
          </mesh>
          <ContactShadows position-y={0.001} scale={Math.max(3, gorus.yaricap * 3.2)} blur={2.4} opacity={0.55} far={2} resolution={512} />
        </group>
      )}
      <KameraRig gorus={gorus} panelAcik={panelAcik} />
    </>
  )
}

useGLTF.preload(MAGAZA)
