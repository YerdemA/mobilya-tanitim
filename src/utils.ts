export const BASE = import.meta.env.BASE_URL

export const tl = (n: number) =>
  new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY', maximumFractionDigits: n % 1 ? 2 : 0 }).format(n)

export const tl2 = (n: number) =>
  new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n)

export const whatsappLink = (numara: string, mesaj: string) =>
  `https://wa.me/${numara}?text=${encodeURIComponent(mesaj)}`

export const modelUrl = (id: string) => `${BASE}models/${id}.glb`
