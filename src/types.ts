export type Secenek = { ad: string; renk: string }

export type Urun = {
  id: string
  bolum: string
  ad: string
  kategori: string
  /** [x, z, donusY(derece), y?] */
  konumlar: number[][]
  fiyat: number
  eskiFiyat?: number
  etiket?: string
  aciklama: string
  ozellikler: [string, string][]
  secenekTuru: string
  secenekler: Secenek[]
}

export type Bolum = { id: string; ad: string; aciklama: string; merkezX: number }

export type MagazaVerisi = {
  firma: {
    ad: string
    altBaslik: string
    slogan: string
    tanitim: string
    ozellikler: { baslik: string; metin: string }[]
    telefon: string
    telefonLink: string
    whatsapp: string
    adres: string
    haritaLink: string
    eposta: string
    calismaSaatleri: string
  }
  taksit: { aciklama: string; secenekler: { ay: number; vadeFarki: number }[] }
  bolumler: Bolum[]
  urunler: Urun[]
}
