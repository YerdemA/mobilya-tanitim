import { lazy, Suspense, useEffect, useState } from 'react'
import { IconClock, IconMail, IconPhone, IconPin, IconWhatsapp } from './components/Icons'
import type { MagazaVerisi } from './types'
import { BASE, whatsappLink } from './utils'

const Showroom = lazy(() => import('./components/Showroom'))

export default function App() {
  const [data, setData] = useState<MagazaVerisi | null>(null)
  const [hata, setHata] = useState(false)

  useEffect(() => {
    fetch(`${BASE}data/magaza.json`)
      .then((r) => r.json())
      .then((d: MagazaVerisi) => {
        setData(d)
        document.title = `${d.firma.ad} · 3D Showroom`
      })
      .catch(() => setHata(true))
  }, [])

  if (hata) return <p className="hata">Mağaza bilgileri yüklenemedi. Lütfen sayfayı yenileyin.</p>
  if (!data) return <div className="bos" />

  const f = data.firma
  const genelMesaj = `Merhaba, ${f.ad} web sitesinden yazıyorum. Ürünleriniz hakkında bilgi almak istiyorum.`

  return (
    <>
      <header className="ust-bar">
        <a href="#" className="logo" aria-label={f.ad}>
          <span className="logo-isaret" aria-hidden />
          {f.ad}
        </a>
        <nav>
          <a href="#magaza">3D Showroom</a>
          <a href="#iletisim">İletişim</a>
          <a className="tel" href={`tel:${f.telefonLink}`}>
            <IconPhone /> <span>{f.telefon}</span>
          </a>
        </nav>
      </header>

      <section className="hero">
        <div className="hero-gorsel" style={{ backgroundImage: `url(${BASE}img/hero.jpg)` }} aria-hidden />
        <div className="hero-icerik">
          <p className="ust-etiket">{f.altBaslik}</p>
          <h1>{f.slogan}</h1>
          <p className="hero-metin">{f.tanitim}</p>
          <div className="hero-butonlar">
            <a className="btn birincil" href="#magaza">
              Mağazayı 3D gezin
            </a>
            <a className="btn cizgili" href={whatsappLink(f.whatsapp, genelMesaj)} target="_blank" rel="noopener noreferrer">
              <IconWhatsapp /> WhatsApp
            </a>
          </div>
        </div>
        <ul className="hero-ozellikler">
          {f.ozellikler.map((o) => (
            <li key={o.baslik}>
              <strong>{o.baslik}</strong>
              <span>{o.metin}</span>
            </li>
          ))}
        </ul>
        <a href="#magaza" className="asagi" aria-label="Showroom'a in">
          <span />
        </a>
      </section>

      <Suspense fallback={<section id="magaza" className="showroom" />}>
        <Showroom data={data} />
      </Suspense>

      <section id="iletisim" className="iletisim">
        <div className="iletisim-sol">
          <p className="ust-etiket">Bize ulaşın</p>
          <h2>Showroom'umuzda sizi bekliyoruz</h2>
          <p>Beğendiğiniz ürünleri yerinde görmek, kumaş ve renk kartelalarını incelemek için mağazamıza uğrayın ya da hemen yazın.</p>
          <div className="hero-butonlar">
            <a className="btn whatsapp" href={whatsappLink(f.whatsapp, genelMesaj)} target="_blank" rel="noopener noreferrer">
              <IconWhatsapp /> WhatsApp'tan yazın
            </a>
            <a className="btn koyu-cizgili" href={`tel:${f.telefonLink}`}>
              <IconPhone /> Hemen arayın
            </a>
          </div>
        </div>
        <ul className="iletisim-liste">
          <li>
            <IconPhone />
            <div>
              <span>Telefon</span>
              <a href={`tel:${f.telefonLink}`}>{f.telefon}</a>
            </div>
          </li>
          <li>
            <IconWhatsapp />
            <div>
              <span>WhatsApp</span>
              <a href={whatsappLink(f.whatsapp, genelMesaj)} target="_blank" rel="noopener noreferrer">
                +{f.whatsapp.replace(/^(\d{2})(\d{3})(\d{3})(\d{2})(\d{2})$/, '$1 $2 $3 $4 $5')}
              </a>
            </div>
          </li>
          <li>
            <IconPin />
            <div>
              <span>Adres</span>
              <a href={f.haritaLink} target="_blank" rel="noopener noreferrer">
                {f.adres}
              </a>
            </div>
          </li>
          <li>
            <IconMail />
            <div>
              <span>E-posta</span>
              <a href={`mailto:${f.eposta}`}>{f.eposta}</a>
            </div>
          </li>
          <li>
            <IconClock />
            <div>
              <span>Çalışma saatleri</span>
              <p>{f.calismaSaatleri}</p>
            </div>
          </li>
        </ul>
      </section>

      <footer className="alt-bilgi">
        <p>
          © {new Date().getFullYear()} {f.ad}. Tüm hakları saklıdır.
        </p>
        <p>Görseller temsilidir, fiyatlar bilgi amaçlıdır.</p>
      </footer>

      <a className="wa-yuzen" href={whatsappLink(f.whatsapp, genelMesaj)} target="_blank" rel="noopener noreferrer" aria-label="WhatsApp ile yazın">
        <IconWhatsapp />
      </a>
    </>
  )
}
