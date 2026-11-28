// Present structured tool failures without depending on provider-specific prose.
export function describeToolError(error) {
  const envelope = error?.envelope ?? error;
  const code = typeof envelope?.error === 'string' ? envelope.error : 'calculation_error';
  const tool = typeof envelope?.tool === 'string' ? envelope.tool : '';
  const toolLabel = tool ? ` for ${tool}` : '';
  const details = Array.isArray(envelope?.details) ? envelope.details : [];
  const locations = [...new Set(details
    .map(detail => Array.isArray(detail?.loc) ? detail.loc.map(String).join(' → ') : '')
    .filter(Boolean))];

  if (code === 'invalid_tool_arguments') return {
    code, title: 'This request could not be checked',
    message: `The arguments${toolLabel} did not match the supported format. No calculation was run.`,
    recovery: 'Review the highlighted field and try a supported question.', locations
  };
  if (code === 'unknown_tool') return {
    code, title: 'This request uses an unsupported action',
    message: 'Compass only runs its approved local calculations. No other action was run.',
    recovery: 'Choose one of the supported question examples.', locations: []
  };
  if (code === 'evidence_not_found') return {
    code, title: 'The source evidence is unavailable',
    message: 'Compass could not resolve the source rows for this result, so it cannot confirm the amount.',
    recovery: 'Run the question again against the current imported data. No amount is shown without its evidence.', locations: []
  };
  return {
    code, title: 'Compass could not complete this calculation',
    message: 'No result was produced.', recovery: 'Try a supported question again.', locations: []
  };
}
