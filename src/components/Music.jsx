import { useEffect, useRef, useState } from 'react'
import { YOUTUBE_SONG } from '../message.js'

const TARGET_VOLUME = 68

// Load the official YouTube IFrame API script once.
let ytApiPromise = null
function loadYouTubeAPI() {
  if (typeof window === 'undefined') return Promise.reject()
  if (window.YT?.Player) return Promise.resolve(window.YT)
  if (ytApiPromise) return ytApiPromise

  ytApiPromise = new Promise((resolve) => {
    const prev = window.onYouTubeIframeAPIReady
    window.onYouTubeIframeAPIReady = () => {
      prev?.()
      resolve(window.YT)
    }
    const tag = document.createElement('script')
    tag.src = 'https://www.youtube.com/iframe_api'
    tag.async = true
    document.head.appendChild(tag)
  })
  return ytApiPromise
}

// Background song via YouTube IFrame Player (wave to earth - peach eyes).
// Starts softly on first interaction anywhere on the page or when clicking the pill.
export default function Music() {
  const hostRef = useRef(null)
  const playerRef = useRef(null)
  const fadeTimer = useRef(null)
  const wantPlay = useRef(true)
  const userInteracted = useRef(false)

  const [ready, setReady] = useState(false)
  const [playing, setPlaying] = useState(false)
  const [errored, setErrored] = useState(false)

  const fadeVolume = (to, onDone) => {
    clearInterval(fadeTimer.current)
    const p = playerRef.current
    if (!p?.getVolume || !p?.setVolume) {
      onDone?.()
      return
    }
    let vol = typeof p.getVolume === 'function' ? p.getVolume() : 0
    const step = to > vol ? 6 : -8
    fadeTimer.current = setInterval(() => {
      vol += step
      const done = step > 0 ? vol >= to : vol <= to
      if (done) {
        p.setVolume(to)
        clearInterval(fadeTimer.current)
        onDone?.()
      } else {
        p.setVolume(Math.max(0, Math.min(100, vol)))
      }
    }, 80)
  }

  const startPlayback = () => {
    const p = playerRef.current
    if (!p?.playVideo) return
    try {
      p.unMute?.()
      p.setVolume?.(0)
      p.playVideo()
      fadeVolume(TARGET_VOLUME)
    } catch {
      // will retry on next click
    }
  }

  const pausePlayback = () => {
    const p = playerRef.current
    if (!p?.pauseVideo) return
    fadeVolume(0, () => {
      try {
        p.pauseVideo()
      } catch {
        // ignore
      }
    })
  }

  useEffect(() => {
    let mounted = true

    loadYouTubeAPI()
      .then((YT) => {
        if (!mounted || !hostRef.current) return
        const player = new YT.Player(hostRef.current, {
          height: '200',
          width: '200',
          videoId: YOUTUBE_SONG.id,
          playerVars: {
            autoplay: 0,
            controls: 0,
            disablekb: 1,
            fs: 0,
            loop: 1,
            playlist: YOUTUBE_SONG.id,
            modestbranding: 1,
            playsinline: 1,
            rel: 0,
            origin: window.location.origin,
          },
          events: {
            onReady: () => {
              if (!mounted) return
              playerRef.current = player
              setReady(true)
              if (userInteracted.current && wantPlay.current) {
                startPlayback()
              }
            },
            onStateChange: (ev) => {
              if (!mounted) return
              // 1 = PLAYING, 0 = ENDED
              if (ev.data === 1) {
                setPlaying(true)
              } else if (ev.data === 2 || ev.data === 0) {
                setPlaying(false)
                if (ev.data === 0 && wantPlay.current) {
                  player.seekTo(0)
                  player.playVideo()
                }
              }
            },
            onError: () => {
              if (!mounted) return
              setErrored(true)
              setPlaying(false)
            },
          },
        })
        playerRef.current = player
      })
      .catch(() => {
        if (mounted) setErrored(true)
      })

    return () => {
      mounted = false
      clearInterval(fadeTimer.current)
      try {
        playerRef.current?.destroy?.()
      } catch {
        // ignore
      }
      playerRef.current = null
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  // First tap or key press anywhere starts the song smoothly.
  useEffect(() => {
    const onFirstGesture = (e) => {
      if (e.target.closest?.('.music-toggle')) return
      userInteracted.current = true
      if (wantPlay.current && ready && !playing && !errored) {
        startPlayback()
      }
    }
    window.addEventListener('pointerdown', onFirstGesture)
    window.addEventListener('keydown', onFirstGesture)
    return () => {
      window.removeEventListener('pointerdown', onFirstGesture)
      window.removeEventListener('keydown', onFirstGesture)
    }
  }, [ready, playing, errored]) // eslint-disable-line react-hooks/exhaustive-deps

  // Pause when browser tab is hidden, resume when returning.
  useEffect(() => {
    const onVisibility = () => {
      const p = playerRef.current
      if (!p) return
      if (document.hidden) {
        p.pauseVideo?.()
      } else if (wantPlay.current && userInteracted.current && ready && !errored) {
        p.playVideo?.()
      }
    }
    document.addEventListener('visibilitychange', onVisibility)
    return () => document.removeEventListener('visibilitychange', onVisibility)
  }, [ready, errored])

  const toggle = () => {
    userInteracted.current = true
    if (errored) {
      window.open(`https://www.youtube.com/watch?v=${YOUTUBE_SONG.id}`, '_blank', 'noopener,noreferrer')
      return
    }
    if (playing) {
      wantPlay.current = false
      setPlaying(false)
      pausePlayback()
    } else {
      wantPlay.current = true
      startPlayback()
    }
  }

  return (
    <>
      {/* Hidden off-screen YouTube audio host (kept rendered for browser audio playback) */}
      <div className="yt-audio-host" aria-hidden="true">
        <div ref={hostRef} />
      </div>

      <button
        type="button"
        className={`music-toggle${playing ? ' is-playing' : ''}`}
        onClick={toggle}
        aria-label={playing ? `Pause ${YOUTUBE_SONG.title}` : `Play ${YOUTUBE_SONG.title}`}
        title={
          errored
            ? `Open ${YOUTUBE_SONG.artist} – ${YOUTUBE_SONG.title} on YouTube`
            : `${YOUTUBE_SONG.artist} – ${YOUTUBE_SONG.title}`
        }
      >
        <span className="music-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="20" height="20">
            <path d="M4 9.5h3.2L12 5.5v13l-4.8-4H4z" fill="currentColor" />
            {playing ? (
              <g fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
                <path d="M15.2 9.2a4 4 0 0 1 0 5.6" />
                <path d="M17.8 6.8a7.5 7.5 0 0 1 0 10.4" />
              </g>
            ) : (
              <g fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
                <path d="M15.5 9.5l5 5M20.5 9.5l-5 5" />
              </g>
            )}
          </svg>
        </span>
        <span className="music-meta">
          <span className="music-song">{YOUTUBE_SONG.title}</span>
          <span className="music-artist">{YOUTUBE_SONG.artist}</span>
        </span>
      </button>
    </>
  )
}
