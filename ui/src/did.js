// Tell whoever is teaching (Tutorials.jsx) that something was just done: 'open:map',
// 'saved:event', 'said', or a bare word from the 3D world such as 'walk'.
export const did = (what) => window.dispatchEvent(new CustomEvent('kw-did', { detail: what }))
