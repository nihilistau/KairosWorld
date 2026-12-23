// The block map on its own, with people in made-up spots: `npm run dev`, then /room/dev/blockmap.html
import React from 'react'
import { createRoot } from 'react-dom/client'
import BlockMap from '../src/blockmap/BlockMap.jsx'

const P = (id, name, parent, ...people) => ({ id, name, parent, people: people.map(([i, n, you]) => ({ id: i, name: n, you })) })
const places = [
  P('shannon-world', 'The neighbourhood'), P('home', 'Home', 'shannon-world'), P('kitchen', 'Kitchen', 'home', ['shannon', 'Shannon'], ['player', 'You', true]),
  P('shopping-mall', 'Shopping mall', 'shannon-world'), P('food-court', 'Food court', 'shopping-mall'),
  P('university', 'University', 'shannon-world', ['john', 'John']), P('campus-cafe', 'Campus cafe', 'university'), P('library', 'University library', 'university', ['lucia', 'Lucia']),
  P('john-lucia-home', "John and Lucia's place", 'shannon-world'), P('john-lucia-lounge', "John and Lucia's lounge", 'john-lucia-home'),
]
createRoot(document.getElementById('root')).render(<BlockMap places={places} here="kitchen" onGo={(id) => console.log('go', id)} />)
