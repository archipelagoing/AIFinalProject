export const PIG_STATES = Object.freeze(['idle', 'listening', 'thinking', 'reveal', 'supportive']);

const transitions = Object.freeze({
  idle: Object.freeze({ focus: 'listening', submit: 'thinking', reset: 'idle' }),
  listening: Object.freeze({ focus: 'listening', blur: 'idle', submit: 'thinking', reset: 'idle' }),
  thinking: Object.freeze({ focus: 'thinking', blur: 'thinking', success: 'reveal', partial: 'supportive', failure: 'supportive', reset: 'idle' }),
  reveal: Object.freeze({ focus: 'listening', blur: 'reveal', submit: 'thinking', partial: 'supportive', reset: 'idle' }),
  supportive: Object.freeze({ focus: 'listening', blur: 'supportive', submit: 'thinking', reset: 'idle' })
});

export const PIG_MESSAGES = Object.freeze({
  idle: 'Ready when you are. Your result will come from imported activity.',
  listening: 'I’m listening. Ask about one of the supported questions.',
  thinking: 'Checking the deterministic calculation and its source rows.',
  reveal: 'Your result is ready. Review the calculation and source evidence.',
  supportive: 'Let’s take this one step at a time. Review coverage and exclusions before relying on a result.'
});

export function transitionPigState(current, event) {
  if (!PIG_STATES.includes(current)) throw new RangeError('Unknown pig state.');
  const next = transitions[current][event];
  if (!next) throw new RangeError(`Event ${event} is not allowed from ${current}.`);
  return next;
}
