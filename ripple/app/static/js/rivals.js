// "Sensors that need you to DO something": four lamps under the duel.
// MOTION comes from the simulated motion sensor (pir); SOUND, SHAKE, NEAR are the
// kit sensors on the model room (rivals). Lit = it believes someone is there.
import { byId, setData, setHidden, setText } from './dom.js';
import { isNum } from './format.js';

const HIT_WINDOW_S = 0.3;
const KIT_NAMES = Object.freeze(['sound', 'shake', 'near']);

function lampView(id) {
  const root = byId(id);
  const state = root.querySelector('[data-role="state"]');
  return (lamp) => {
    const on = Boolean(lamp && lamp.on);
    setData(root, 'on', on);
    setData(root, 'hit', Boolean(lamp && lamp.hit));
    setText(state, lamp ? (on ? 'lit: thinks someone is here' : 'dark: gave up') : 'no reading');
  };
}

// The motion sensor has no "hit" flag; it was just triggered if its countdown
// is still (almost) full.
function motionLamp(pir) {
  if (!pir || pir.on === null) return null;
  const fresh = isNum(pir.remaining_s) && isNum(pir.timeout_s) && pir.timeout_s - pir.remaining_s < HIT_WINDOW_S;
  return { on: pir.on, hit: Boolean(pir.on && fresh) };
}

export function createRivals() {
  const motion = lampView('lamp-motion');
  const kit = Object.freeze(KIT_NAMES.map((name) => Object.freeze({
    name,
    root: byId(`lamp-${name}`),
    render: lampView(`lamp-${name}`),
  })));

  const render = (m) => {
    motion(motionLamp(m ? m.pir : null));
    const rivals = m ? m.rivals : [];
    kit.forEach((k) => {
      const lamp = rivals.find((r) => r.name === k.name) ?? null;
      setHidden(k.root, lamp === null);
      k.render(lamp);
    });
  };

  return Object.freeze({ render });
}
