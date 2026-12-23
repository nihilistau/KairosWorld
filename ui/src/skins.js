// Skins are plain CSS files in public/skins/, listed in public/skins/skins.json. Adding a skin is
// dropping in a file and a line: nothing in the code changes. A skin sets the CSS variables the
// room reads (see base.css) and may restyle anything else.

const KEY = 'kw-skin'

export async function listSkins() {
  try {
    const r = await fetch('./skins/skins.json')
    return (await r.json()).skins || []
  } catch { return [{ id: 'kairos', name: 'Kairos', file: 'kairos.css' }] }
}

export function currentSkin() {
  return new URLSearchParams(location.search).get('skin') || localStorage.getItem(KEY) || 'kairos'
}

export function applySkin(skin) {
  const link = document.getElementById('skin')
  if (link && skin?.file) link.href = `./skins/${skin.file}`
  if (skin?.id) {
    localStorage.setItem(KEY, skin.id)
    document.documentElement.dataset.skin = skin.id
  }
}
