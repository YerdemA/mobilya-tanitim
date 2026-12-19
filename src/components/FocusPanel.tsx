import { useMemo, useState } from 'react'
import type { MagazaVerisi, Urun } from '../types'
import { tl, tl2, whatsappLink } from '../utils'
import { IconPhone, IconWhatsapp } from './Icons'

type Props = {
  data: MagazaVerisi
  urun: Urun
  secili: number
  setSecili: (i: number) => void
  kapat: () => void
}

export default function FocusPanel({ data, urun, secili, setSecili, kapat }: Props) {
  const secenekler = data.taksit.secenekler
  const [ay, setAy] = useState(secenekler[Math.min(3, secenekler.length - 1)]?.ay ?? 1)
  const s = urun.secenekler[secili]
  const taksit = useMemo(() => {
    const t = secenekler.find((x) => x.ay === ay) ?? secenekler[0]
    const toplam = urun.fiyat * (1 + t.vadeFarki)
    return { aylik: toplam / t.ay, toplam, vadeFarki: t.vadeFarki }
  }, [ay, secenekler, urun.fiyat])
  const indirim = urun.eskiFiyat ? Math.round((1 - urun.fiyat / urun.eskiFiyat) * 100) : 0

  const mesaj =
    `Merhaba, web sitenizdeki "${urun.ad}" ürünü hakkında bilgi almak istiyorum.\n` +
    `${urun.secenekTuru}: ${s?.ad ?? '-'}\n` +
    `Fiyat: ${tl(urun.fiyat)}` +
    (ay > 1 ? `\nTaksit: ${ay} ay × ${tl2(taksit.aylik)}` : '')

  return (
    <aside className="odak-panel" aria-label={`${urun.ad} detayları`}>
      <div className="odak-ust">
        <button className="geri" onClick={kapat}>
          <span aria-hidden>←</span> Mağazaya dön
        </button>
      </div>
      <div className="odak-icerik">
        <p className="ust-etiket">
          {urun.kategori}
          {urun.etiket && <span className="rozet">{urun.etiket}</span>}
        </p>
        <h2>{urun.ad}</h2>
        <p className="aciklama">{urun.aciklama}</p>

        <div className="fiyat">
          <strong>{tl(urun.fiyat)}</strong>
          {urun.eskiFiyat && (
            <>
              <s>{tl(urun.eskiFiyat)}</s>
              <span className="indirim">%{indirim} indirim</span>
            </>
          )}
        </div>

        <div className="blok">
          <div className="blok-baslik">
            <span>{urun.secenekTuru}</span>
            <b>{s?.ad}</b>
          </div>
          <div className="renkler" role="radiogroup" aria-label={urun.secenekTuru}>
            {urun.secenekler.map((r, i) => (
              <button
                key={r.ad}
                role="radio"
                aria-checked={i === secili}
                aria-label={r.ad}
                title={r.ad}
                className={i === secili ? 'renk aktif' : 'renk'}
                style={{ ['--renk' as string]: r.renk }}
                onClick={() => setSecili(i)}
              />
            ))}
          </div>
        </div>

        <div className="blok">
          <div className="blok-baslik">
            <span>Taksit seçenekleri</span>
          </div>
          <div className="aylar" role="radiogroup" aria-label="Taksit sayısı">
            {secenekler.map((t) => (
              <button key={t.ay} role="radio" aria-checked={t.ay === ay} className={t.ay === ay ? 'ay aktif' : 'ay'} onClick={() => setAy(t.ay)}>
                {t.ay === 1 ? 'Peşin' : `${t.ay} ay`}
              </button>
            ))}
          </div>
          <div className="taksit-sonuc">
            {ay === 1 ? (
              <p>
                <strong>{tl2(taksit.toplam)}</strong> tek çekim
              </p>
            ) : (
              <p>
                <strong>
                  {ay} × {tl2(taksit.aylik)}
                </strong>
                <span>
                  Toplam {tl2(taksit.toplam)}
                  {taksit.vadeFarki === 0 ? ' · vade farksız' : ` · %${Math.round(taksit.vadeFarki * 100)} vade farkı`}
                </span>
              </p>
            )}
          </div>
          <p className="not">{data.taksit.aciklama}</p>
        </div>

        <div className="blok">
          <div className="blok-baslik">
            <span>Ürün özellikleri</span>
          </div>
          <dl className="ozellik-tablo">
            {urun.ozellikler.map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
      <div className="odak-alt">
        <a className="btn whatsapp" href={whatsappLink(data.firma.whatsapp, mesaj)} target="_blank" rel="noopener noreferrer">
          <IconWhatsapp /> WhatsApp ile sor
        </a>
        <a className="btn ikincil" href={`tel:${data.firma.telefonLink}`} aria-label="Telefonla ara">
          <IconPhone /> Ara
        </a>
      </div>
    </aside>
  )
}
