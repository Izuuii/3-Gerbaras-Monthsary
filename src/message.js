// Every word, Gerbera message, and asset path lives here so it's easy to edit.

const asset = (path) => `${import.meta.env.BASE_URL}${path}`

export const message = {
  title: 'Happy 20th Monthsary Antine',
  hint: 'tap each gerbera  ·  tap photos & garden  ·  drag to look around',
}

// Each message lives directly inside one of the 3 Blender 3D Gerberas.
export const gerberaMessages = [
  {
    id: 'Gerbera_01',
    numeral: '1',
    flowerName: 'Soft Blush Pink Gerbera',
    accent: '#ef76a3',
    accentSoft: 'rgba(239, 118, 163, 0.2)',
    heartColor: '#ff7eb3',
    greeting: 'Why Three Gerberas?',
    paragraphs: [
      'In the language of flowers, three blooms carry three simple words: “I love you” — one flower for each word, meant only for you.',
    ],
    closing: 'Three gerberas, one heart — always yours ♥',
  },
  {
    id: 'Gerbera_02',
    numeral: '2',
    flowerName: 'Coral-Peach Gerbera',
    accent: '#f0815e',
    accentSoft: 'rgba(240, 129, 94, 0.2)',
    heartColor: '#ff9473',
    greeting: 'Happy 20th Monthsary & Happy New Year!',
    paragraphs: [
      "Happy 20th monthsary, my love, and Happy New Year! Mahal na mahal kita! Thank you for everything that you've done for me, and here's a little surprise for you. I hope you like it! :> More dates, more cozy days, more late-night talks, and so many more monthsaries to celebrate hand in hand.",
    ],
    closing: 'Happy 20th Monthsary & Happy New Year ♥',
  },
  {
    id: 'Gerbera_03',
    numeral: '3',
    flowerName: 'Warm Cream Gerbera',
    accent: '#e2a84b',
    accentSoft: 'rgba(226, 168, 75, 0.22)',
    heartColor: '#f6c368',
    greeting: 'How Lucky I Am to Have You',
    paragraphs: [
      'I honestly still can’t believe how lucky I am to have you as my girlfriend. You have the kindest, softest heart I have ever known, and the way you love me so deeply and genuinely makes me feel like the luckiest guy in the world.',
      'And just in case I don’t tell you enough — you are so, so pretty. Every time you smile, every little look you give me, I fall for you all over again.',
      'Thank you for loving me so much, and for simply being you. I love you more than words could ever hold.',
    ],
    closing: 'Forever yours, Dan ♥',
  },
]

export const YOUTUBE_SONG = {
  id: '5B7MuMbtUFk', // always with me flute - spirited away
  title: 'Always With Me',
  artist: 'Spirited Away',
}

export const photos = [
  'photos/photo-06.jpg',
  'photos/photo-03.png',
  'photos/photo-05.jpg',
  'photos/photo-07.jpg',
  'photos/photo-01.png',
  'photos/photo-08.png',
].map(asset)

export const MODEL_URL = asset('models/gerberas.glb')
export const GARDEN_MODEL_URL = asset('models/garden.glb')
