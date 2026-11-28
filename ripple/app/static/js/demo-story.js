// The 60-second demo story: who is in the room, and what the page should say.

export const LOOP_S = 60;
export const SETTLE_FOR_BREATH_S = 4;

// "truth" is what really happens in the simulated room.
export const PHASES = Object.freeze([
  Object.freeze({ from: 0, to: 10, truth: 'empty', leg: 'idle' }),
  Object.freeze({ from: 10, to: 18, truth: 'moving', leg: 'arrive' }),
  Object.freeze({ from: 18, to: 50, truth: 'still', leg: 'sit' }),
  Object.freeze({ from: 50, to: 55, truth: 'moving', leg: 'leave' }),
  Object.freeze({ from: 55, to: LOOP_S, truth: 'empty', leg: 'gone' }),
]);

export function phaseAt(clockS) {
  const t = ((clockS % LOOP_S) + LOOP_S) % LOOP_S;
  return PHASES.find((p) => t >= p.from && t < p.to) ?? PHASES[0];
}

const LINES = Object.freeze({
  releasing: 'Last ripple has faded. Releasing the room…',
  empty: 'Room is empty. Lights and cooling are off.',
  arrive: 'Someone walked in. The radio picture is churning.',
  settling: 'They sat down. Movement stopped, but their shadow stays in the Wi-Fi.',
  breathing: 'Sitting perfectly still. Ripple can see them breathing.',
  pirWrong: 'The motion sensor gave up and switched off on them. Ripple keeps the room on.',
  leave: 'They are up and walking out.',
  released: 'Released the room seconds after they left. The ledger is counting.',
  calibrating: 'Learning the empty room. Keep the room clear for 10 seconds.',
});

export function lineFor({ phase, roomOn, breathClear, pirWrong, calibrating }) {
  if (calibrating) return LINES.calibrating;
  if (phase.leg === 'arrive') return LINES.arrive;
  if (phase.leg === 'leave') return LINES.leave;
  if (phase.leg === 'sit') {
    if (pirWrong) return LINES.pirWrong;
    return breathClear ? LINES.breathing : LINES.settling;
  }
  if (roomOn) return LINES.releasing;
  return phase.leg === 'gone' ? LINES.released : LINES.empty;
}
