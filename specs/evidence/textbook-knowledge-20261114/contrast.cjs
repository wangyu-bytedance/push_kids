const { listThemes } = require('/Users/bytedance/Documents/push_kids/apps/miniprogram/presentation/theme/registry');
const colors = (hex) => hex.slice(1).match(/../g).map((component) => parseInt(component, 16) / 255)
  .map((channel) => channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4);
const luminance = (hex) => colors(hex).reduce((total, component, index) => total + component * [0.2126, 0.7152, 0.0722][index], 0);
const ratio = (first, second) => {
  const [light, dark] = [luminance(first) + 0.05, luminance(second) + 0.05].sort((a, b) => b - a);
  return light / dark;
};
const checks = [['pk-ink', 'pk-surface'], ['pk-text-muted', 'pk-surface'], ['pk-ink', 'pk-primary-wash'],
  ['pk-text-muted', 'pk-primary-wash'], ['pk-primary-strong', 'pk-primary-wash'],
  ['pk-danger-ink', 'pk-primary-wash'], ['pk-ink', 'pk-surface-raised']];
const rows = listThemes().map(({ id, tokens }) => ({ id, checks: checks.map(([foreground, background]) => ({
  foreground, background, ratio: ratio(tokens[foreground], tokens[background]) })) }));
console.log(JSON.stringify(rows, null, 2));
if (rows.some((row) => row.checks.some((check) => check.ratio < 4.5))) process.exitCode = 1;
