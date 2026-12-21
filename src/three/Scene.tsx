import { Environment, Html, Lightformer, OrbitControls, useGLTF, useTexture } from '@react-three/drei'
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'
import type { MagazaVerisi, Urun } from '../types'
import { BASE, modelUrl, tl } from '../utils'
import golgeler from './golgeler.json'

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
const ISIK_HARITASI = `${BASE}models/magaza_lm.webp`
const GOLGE = (id: string) => `${BASE}models/${id}_golge.png`
/** Bolum merkezinden bu uzakliktan otesindeki urunler hic cizilmez. */
const CIZIM_MESAFESI = 13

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
  const lm = useTexture(ISIK_HARITASI)
  useEffect(() => {
    // Blender/Cycles'ta pisirilmis isik (dogrudan + yansiyan): gercek zamanli isik/golge hesabi yok
    lm.flipY = false
    lm.channel = 1
    lm.colorSpace = THREE.SRGBColorSpace
    lm.needsUpdate = true
    scene.traverse((o) => {
      const m = o as THREE.Mesh
      if (!m.isMesh) return
      m.matrixAutoUpdate = false
      m.updateMatrix()
      const mats = Array.isArray(m.material) ? m.material : [m.material]
      for (const mat of mats as THREE.MeshStandardMaterial[]) {
        const isikli = mat.emissive && mat.emissive.getHex() !== 0 && mat.emissiveIntensity > 0
        mat.envMapIntensity = mat.name === 'zemin' ? 0.55 : mat.metalness > 0.5 ? 0.6 : 0.12
        if (!isikli) {
          mat.lightMap = lm
          mat.lightMapIntensity = 4 * Math.PI * 0.5
        }
        mat.needsUpdate = true
      }
    })
  }, [scene, lm])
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
        m.castShadow = false
        m.receiveShadow = false
        if (mat.aoMap) mat.aoMapIntensity = 1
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
      }
    })
    return c
  }, [scene])
  const golgeDoku = useTexture(GOLGE(urun.id))
  const golgeBoyut = (golgeler as unknown as Record<string, [number, number]>)[urun.id]

  const kutu = useMemo(() => new THREE.Box3().setFromObject(nesne), [nesne])
  const kutuBoyut = useMemo(() => kutu.getSize(new THREE.Vector3()), [kutu])
  const kutuMerkez = useMemo(() => kutu.getCenter(new THREE.Vector3()), [kutu])

  const invalidate = useThree((st) => st.invalidate)
  useEffect(() => {
    nesne.traverse((o) => {
      const m = o as THREE.Mesh
      if (m.isMesh) {
        const mat = m.material as THREE.MeshStandardMaterial
        if (mat.name === 'ANA') mat.color.set(renk)
      }
    })
    invalidate()
  }, [nesne, renk, invalidate])

  const vurgu = ustunde && !odakta
  useFrame((st, dt) => {
    // hover'da hafif yukselme (yalnizca hareket varken yeni kare istenir)
    const g = grup.current
    if (!g) return
    const hedefY = (k[3] ?? 0) + (vurgu ? 0.03 : 0)
    if (Math.abs(g.position.y - hedefY) < 0.0005) return
    g.position.y = THREE.MathUtils.damp(g.position.y, hedefY, 10, dt)
    st.invalidate()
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
      {golgeBoyut && (k[3] ?? 0) < 1 && (
        <mesh rotation-x={-Math.PI / 2} position-y={0.004 - (vurgu ? 0.03 : 0)} renderOrder={1}>
          <planeGeometry args={golgeBoyut} />
          <meshBasicMaterial color="#000" alphaMap={golgeDoku} transparent opacity={0.82} depthWrite={false} toneMapped={false} />
        </mesh>
      )}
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

function KameraRig({ gorus, panelAcik, dokunmatik }: { gorus: Gorus; panelAcik: boolean; dokunmatik: boolean }) {
  const kontrol = useRef<OrbitControlsImpl>(null)
  const { camera, size, invalidate } = useThree()
  const anim = useRef({ t: 1, p0: new THREE.Vector3(), h0: new THREE.Vector3() })
  const ofset = useRef({ x: 0, y: 0 })

  useEffect(() => {
    const c = kontrol.current
    if (!c) return
    anim.current = { t: 0, p0: camera.position.clone(), h0: c.target.clone() }
    invalidate()
  }, [gorus, camera, invalidate])
  useEffect(() => invalidate(), [panelAcik, invalidate])

  useFrame((st, dt) => {
    const c = kontrol.current
    if (!c) return
    const a = anim.current
    let devam = false
    if (a.t < 1) {
      devam = true
      a.t = Math.min(1, a.t + dt / 1.15)
      const e = kolay(a.t)
      camera.position.lerpVectors(a.p0, gorus.pos, e)
      c.target.lerpVectors(a.h0, gorus.hedef, e)
      c.enabled = a.t >= 1 && (gorus.odak || !dokunmatik)
      c.update()
    }
    // Odak panelinin arkasinda kalmamak icin goruntu merkezini kaydir
    const persp = camera as THREE.PerspectiveCamera
    const masaustu = size.width > 900
    const hx = panelAcik && masaustu ? Math.min(420, size.width * 0.36) / 2 : 0
    const hy = panelAcik && !masaustu ? -size.height * 0.24 : 0
    if (Math.abs(ofset.current.x - hx) > 0.3 || Math.abs(ofset.current.y - hy) > 0.3) devam = true
    ofset.current.x = THREE.MathUtils.damp(ofset.current.x, hx, 6, dt)
    ofset.current.y = THREE.MathUtils.damp(ofset.current.y, hy, 6, dt)
    if (devam) st.invalidate()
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
      enabled={odak || !dokunmatik}
      enablePan={false}
      enableZoom={odak}
      enableDamping
      dampingFactor={0.08}
      rotateSpeed={odak ? 0.8 : 0.45}
      minDistance={odak ? gorus.yaricap * 1.2 : 2.5}
      maxDistance={odak ? gorus.yaricap * 6 : 7.5}
      // Magaza modunda kamera tavana cikmasin / zemine inmesin
      minPolarAngle={odak ? 0.2 : 1.18}
      maxPolarAngle={odak ? 1.55 : 1.5}
      minAzimuthAngle={odak ? -Infinity : -0.85}
      maxAzimuthAngle={odak ? Infinity : 0.85}
    />
  )
}

/* ---------- Isiklar ---------- */
// Urunler, magaza tavanindaki LED seritlerini taklit eden bir ortam haritasiyla aydinlatilir.
// Golgeler ve ortam kapatma Blender'da pisirildigi icin gercek zamanli golge haritasi yok.
function Isiklar() {
  return (
    <Environment resolution={128} frames={1}>
      <color attach="background" args={['#cfc8bd']} />
      {[-6, -2, 2, 6].map((x) => (
        <Lightformer key={x} form="rect" intensity={2.6} color="#fff4e6" position={[x, 4, 0]} rotation-x={Math.PI / 2} scale={[2.5, 8, 1]} />
      ))}
      <Lightformer form="rect" intensity={1.6} color="#ffffff" position={[2, 2.5, 6]} scale={[12, 3, 1]} />
      <Lightformer form="rect" intensity={0.7} color="#ffd9b0" position={[-8, 2, 0]} rotation-y={Math.PI / 2} scale={[10, 3, 1]} />
      <Lightformer form="rect" intensity={0.5} color="#dfe8ff" position={[8, 2, 0]} rotation-y={-Math.PI / 2} scale={[10, 3, 1]} />
      <mesh position={[0, -2, 0]} rotation-x={-Math.PI / 2} scale={30}>
        <planeGeometry />
        <meshBasicMaterial color="#6f655a" />
      </mesh>
    </Environment>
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

  const odakUrun = odak ? data.urunler.find((u) => u.id === odak.id) : null
  const odakTaban = useMemo(() => {
    if (!odak || !odakUrun) return null
    const k = odakUrun.konumlar[odak.ornek]
    return new THREE.Vector3(k[0], k[3] ?? 0, k[1])
  }, [odak, odakUrun])

  return (
    <>
      <Isiklar />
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
              gorunur={odak ? anahtar === odakAnahtar : Math.abs(u.konumlar[i][0] - b.merkezX) < CIZIM_MESAFESI}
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
          <mesh rotation-x={-Math.PI / 2} position-y={-0.002}>
            <circleGeometry args={[Math.max(2.5, gorus.yaricap * 3), 64]} />
            <meshStandardMaterial color="#ebe6df" roughness={0.9} envMapIntensity={0.8} />
          </mesh>
        </group>
      )}
      <KameraRig gorus={gorus} panelAcik={panelAcik} dokunmatik={dokunmatik} />
    </>
  )
}

useGLTF.preload(MAGAZA)
useTexture.preload(ISIK_HARITASI)
