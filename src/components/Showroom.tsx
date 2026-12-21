import { useProgress } from '@react-three/drei'
import { Canvas } from '@react-three/fiber'
import { PerformanceMonitor } from '@react-three/drei'
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import Scene, { type Secim } from '../three/Scene'
import type { MagazaVerisi } from '../types'
import { tl } from '../utils'
import FocusPanel from './FocusPanel'
import { Chevron } from './Icons'

function Yukleniyor() {
  // useProgress'i dogrudan dinlemek cok sayida doku yuklenirken art arda render tetikliyor;
  // bunun yerine durumu kisa araliklarla oku.
  const [{ progress, active }, setDurum] = useState({ progress: 0, active: true })
  useEffect(() => {
    const id = setInterval(() => {
      const st = useProgress.getState()
      setDurum((d) => (d.progress === st.progress && d.active === st.active ? d : { progress: st.progress, active: st.active }))
    }, 150)
    return () => clearInterval(id)
  }, [])
  const [gizli, setGizli] = useState(false)
  useEffect(() => {
    if (!active && progress >= 100) {
      const t = setTimeout(() => setGizli(true), 400)
      return () => clearTimeout(t)
    }
    setGizli(false)
  }, [active, progress])
  if (gizli) return null
  return (
    <div className={progress >= 100 ? 'yukleme bitti' : 'yukleme'} role="status">
      <div className="yukleme-kutu">
        <p>Showroom hazırlanıyor</p>
        <div className="cubuk">
          <span style={{ width: `${progress}%` }} />
        </div>
        <small>%{Math.round(progress)}</small>
      </div>
    </div>
  )
}

type Props = { data: MagazaVerisi }

export default function Showroom({ data }: Props) {
  const [bolum, setBolum] = useState(0)
  const [odak, setOdak] = useState<Secim | null>(null)
  const [renkler, setRenkler] = useState<Record<string, number>>({})
  const [ipucu, setIpucu] = useState(true)
  const dokunmatik = useMemo(() => typeof window !== 'undefined' && window.matchMedia('(pointer: coarse)').matches, [])
  const n = data.bolumler.length
  const git = useCallback((d: number) => setBolum((b) => (b + d + n) % n), [n])
  const urun = odak ? data.urunler.find((u) => u.id === odak.id) ?? null : null

  useEffect(() => {
    const t = setTimeout(() => setIpucu(false), 7000)
    return () => clearTimeout(t)
  }, [])

  // klavye: oklar ve Esc
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      const el = document.getElementById('magaza')
      if (!el) return
      const r = el.getBoundingClientRect()
      const gorunur = r.top < window.innerHeight * 0.5 && r.bottom > window.innerHeight * 0.5
      if (!gorunur) return
      if (e.key === 'Escape' && odak) setOdak(null)
      if (!odak && e.key === 'ArrowRight') git(1)
      if (!odak && e.key === 'ArrowLeft') git(-1)
    }
    window.addEventListener('keydown', f)
    return () => window.removeEventListener('keydown', f)
  }, [odak, git])

  // showroom ekrandayken yuzen WhatsApp dugmesini gizle (alt seritle cakismasin)
  useEffect(() => {
    const el = document.getElementById('magaza')
    if (!el) return
    const io = new IntersectionObserver(([e]) => document.documentElement.classList.toggle('showroomda', e.intersectionRatio > 0.6), { threshold: [0, 0.6, 1] })
    io.observe(el)
    return () => io.disconnect()
  }, [])

  // odak modunda sayfa kaydirmasini kilitle
  useEffect(() => {
    if (odak) {
      document.getElementById('magaza')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      document.documentElement.classList.add('kilitli')
    } else document.documentElement.classList.remove('kilitli')
    return () => document.documentElement.classList.remove('kilitli')
  }, [odak])

  // Dokunmatik ekranda saga/sola kaydirarak odalar arasinda gezinme
  const kaydirma = useRef<{ x: number; y: number; t: number } | null>(null)
  const kaydirBasla = (e: React.PointerEvent) => {
    if (odak || e.pointerType === 'mouse') return
    kaydirma.current = { x: e.clientX, y: e.clientY, t: performance.now() }
  }
  const kaydirBitir = (e: React.PointerEvent) => {
    const k = kaydirma.current
    kaydirma.current = null
    if (!k || odak) return
    const dx = e.clientX - k.x
    const dy = e.clientY - k.y
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.4 && performance.now() - k.t < 900) {
      git(dx < 0 ? 1 : -1)
      setIpucu(false)
    }
  }

  // Cihaza gore baslangic cozunurlugu; FPS dusukse otomatik azalir, iyiyse artar
  const dprUst = useMemo(() => Math.min(window.devicePixelRatio || 1, 1.5), [])
  const [dpr, setDpr] = useState(() => Math.min(window.devicePixelRatio || 1, 1.25))
  const b = data.bolumler[bolum]
  const bolumUrunleri = data.urunler.filter((u) => u.bolum === b.id)

  return (
    <section id="magaza" className={['showroom', odak && 'odak-modu', dokunmatik && 'dokunmatik'].filter(Boolean).join(' ')} aria-label="3D mağaza">
      <div className="tuval" onPointerDown={kaydirBasla} onPointerUp={kaydirBitir} onPointerCancel={() => (kaydirma.current = null)}>
        <Canvas
          frameloop="demand"
          dpr={dpr}
          camera={{ fov: 48, near: 0.05, far: 120, position: [0, 1.85, 4.2] }}
          gl={{ antialias: true, alpha: true, powerPreference: 'high-performance', stencil: false }}
          onCreated={({ gl }) => {
            gl.toneMapping = THREE.AgXToneMapping
            gl.toneMappingExposure = 1.0
          }}
          onPointerMissed={() => undefined}
        >
          <PerformanceMonitor
            ms={400}
            iterations={6}
            bounds={() => [40, 58]}
            onDecline={() => setDpr((d) => Math.max(0.75, +(d - 0.25).toFixed(2)))}
            onIncline={() => setDpr((d) => Math.min(dprUst, +(d + 0.25).toFixed(2)))}
          />
          <Suspense fallback={null}>
            <Scene
              data={data}
              bolum={bolum}
              odak={odak}
              renkler={renkler}
              onSec={(s) => {
                setOdak(s)
                setIpucu(false)
              }}
              panelAcik={!!odak}
              dokunmatik={dokunmatik}
            />
          </Suspense>
        </Canvas>
      </div>

      <Yukleniyor />

      {!odak && (
        <>
          <header className="bolum-baslik">
            <p className="sayac">
              {String(bolum + 1).padStart(2, '0')} <span>/ {String(n).padStart(2, '0')}</span>
            </p>
            <h2>{b.ad}</h2>
            <p>{b.aciklama}</p>
          </header>

          <button className="ok sol" onClick={() => git(-1)} aria-label={`Önceki bölüm: ${data.bolumler[(bolum - 1 + n) % n].ad}`}>
            <Chevron yon="sol" />
            <span className="ok-ad">{data.bolumler[(bolum - 1 + n) % n].ad}</span>
          </button>
          <button className="ok sag" onClick={() => git(1)} aria-label={`Sonraki bölüm: ${data.bolumler[(bolum + 1) % n].ad}`}>
            <span className="ok-ad">{data.bolumler[(bolum + 1) % n].ad}</span>
            <Chevron yon="sag" />
          </button>

          <nav className="bolum-alt" aria-label="Bölümler">
            <div className="noktalar">
              {data.bolumler.map((x, i) => (
                <button key={x.id} className={i === bolum ? 'nokta aktif' : 'nokta'} onClick={() => setBolum(i)} aria-label={x.ad} aria-current={i === bolum}>
                  <span>{x.ad}</span>
                </button>
              ))}
            </div>
            <div className="urun-seridi">
              {bolumUrunleri.map((u) => (
                <button key={u.id} className="urun-cip" onClick={() => setOdak({ id: u.id, ornek: 0 })}>
                  <span>{u.ad}</span>
                  <b>{tl(u.fiyat)}</b>
                </button>
              ))}
            </div>
          </nav>

          {ipucu && (
            <p className="ipucu" aria-live="polite">
              {dokunmatik ? 'Sağa sola kaydırarak odaları gezin, ürüne dokunarak inceleyin' : 'Sürükleyerek etrafa bakın, ürüne tıklayarak inceleyin'}
            </p>
          )}
        </>
      )}

      {odak && urun && (
        <>
          <p className="ipucu odak-ipucu">{dokunmatik ? 'Döndürmek için sürükleyin, yakınlaştırmak için iki parmak' : 'Döndürmek için basılı tutup sürükleyin, tekerlekle yakınlaştırın'}</p>
          <FocusPanel
            key={urun.id}
            data={data}
            urun={urun}
            secili={renkler[urun.id] ?? 0}
            setSecili={(i) => setRenkler((r) => ({ ...r, [urun.id]: i }))}
            kapat={() => setOdak(null)}
          />
        </>
      )}
    </section>
  )
}
