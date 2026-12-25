import React from 'react'

// The apps from the plan. The ones not built yet say which milestone brings them.
export const APPS = [
  { id: 'chat', label: 'Chat', glyph: '💬', live: true },
  { id: 'map', label: 'Map', glyph: '🗺', live: true },
  { id: 'characters', label: 'Characters', glyph: '👤', live: true },
  { id: 'moves', label: 'Movements', short: 'Moves', glyph: '🤸', live: true },
  { id: 'relationships', label: 'Relationships', short: 'People', glyph: '🔗', live: true },
  { id: 'locations', label: 'Locations', glyph: '🏠', live: true },
  { id: 'objects', label: 'Objects', glyph: '🎁', live: true },
  { id: 'events', label: 'Events', glyph: '📅', live: true },
  { id: 'story', label: 'Story', glyph: '📖', live: true },
  { id: 'memory', label: 'Memory', glyph: '🧠', live: true },
  { id: 'media', label: 'Pictures and videos', short: 'Pictures', glyph: '🎞', live: true },
  { id: 'graph', label: 'Knowledge graph', short: 'Graph', glyph: '🕸', live: true },
  { id: 'worlds', label: 'Worlds', glyph: '🌍', live: true },
  { id: 'setup', label: 'Setup and help', short: 'Setup', glyph: '🧰', live: true },
]

export default function Dock({ open, onOpen }) {
  return (
    <nav className="dock">
      {APPS.map((a) => (
        <button key={a.id} data-app={a.id} className={`dock-app ${a.live ? 'live' : ''} ${open === a.id ? 'open' : ''}`} disabled={!a.live}
                onClick={() => onOpen(a.id)}
                title={a.live ? a.label : `${a.label} (coming in ${a.when})`}>
          <span className="glyph">{a.glyph}</span>
          <span className="label">{a.label}</span>
        </button>
      ))}
    </nav>
  )
}
