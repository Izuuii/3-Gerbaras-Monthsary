# Happy 20th Monthsary 🌼

An interactive 3D bouquet of **3 Gerbera daisies** (Soft Blush Pink, Coral-Peach, and Warm Cream) crafted procedurally in **Blender**, centered inside a full **360° interactive sunny flower garden** with drifting petals, floating hearts, fluttering butterflies, and *Always With Me (Spirited Away – Flute)* — built with React + Three.js ([React Three Fiber](https://r3f.docs.pmnd.rs)).

## Run it

```sh
npm install   # first time only
npm run dev   # then open http://localhost:5173
```

- **Tap each of the 3 Gerberas** directly to read its message:
  1. **Soft Blush Pink Gerbera** — Why 3 Gerberas
  2. **Coral-Peach Gerbera** — Happy 20th Monthsary & Happy New Year
  3. **Warm Cream Gerbera** — How lucky Dan is to have Antine
- **Tap any hanging Polaroid** on the left or right fairy-light garden clotheslines to view it full-size (arrows / swipe to flip through all 6 memories)
- **Click anywhere in the 3D garden** (meadow, trees, lily pond, cottages, or floral wooden signpost) to bloom flowers, summon butterflies, splash ripples, or pop sparkles & hearts
- **Drag to look 360° around the flower garden**, pinch or scroll to zoom
- **Music pill** (bottom-right) plays/pauses *Always With Me (Spirited Away)* (embedded YouTube audio; change `YOUTUBE_SONG` in [`src/message.js`](src/message.js) anytime)

## Edit the messages or photos

All text and the photo list live in [`src/message.js`](src/message.js) (photo files are in `public/photos/`).

## Rebuild the 3D Gerberas & Garden in Blender

Both `public/models/gerberas.glb` and `public/models/garden.glb` are generated procedurally in Blender 5.3:

```sh
blender --background --python blender/build_gerberas.py
blender --background --python blender/build_garden.py
```

## Build for sharing

```sh
npm run build
```
