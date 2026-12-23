import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
// The Kairos faces, self-hosted so the room works offline: Inter for the UI, Source Serif 4 for
// the characters' words, JetBrains Mono for anything a machine says. Skins choose which to use.
import '@fontsource-variable/inter'
import '@fontsource-variable/source-serif-4'
import '@fontsource-variable/jetbrains-mono'
import './base.css'

createRoot(document.getElementById('root')).render(<App />)
