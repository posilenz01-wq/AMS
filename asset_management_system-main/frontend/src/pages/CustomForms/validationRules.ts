// Numeric validation-rule helpers for the Custom Forms field builder.
// Limits mirror backend apps/custom_forms/services/validation.py; keep them in sync.

export const NUMBER_RULE_TYPES = ['int', 'number', 'float'];
export const isNumberRuleType = (type: unknown) => NUMBER_RULE_TYPES.includes(type as string);

// Rules that may be negative. Explicit list, so a future rule is non-negative unless added here.
export const NEGATIVE_ALLOWED_RULES = new Set(['min_value', 'max_value']);
// Rules the backend requires to be >= 1 (it rejects 0 as "must be a positive integer").
export const MIN_ONE_RULES = new Set(['max_digits', 'decimal_places', 'max_days_from_today']);
// Value seeded when a rule is switched on; other numeric rules start at their minimum (or 0).
export const NUMBER_RULE_DEFAULTS: Record<string, number> = { max_digits: 10, decimal_places: 2, max_days_from_today: 30 };
// 15 digits plus sign and decimal point: stays within Number's exact precision (2^53).
export const NUMBER_RULE_MAX_LENGTH = 17;

// Lowest allowed value for a numeric rule; undefined = no lower bound.
export const getNumberRuleMin = (ruleKey: string): number | undefined =>
  NEGATIVE_ALLOWED_RULES.has(ruleKey) ? undefined : MIN_ONE_RULES.has(ruleKey) ? 1 : 0;

export const getNumberRuleDefault = (ruleKey: string): number =>
  NUMBER_RULE_DEFAULTS[ruleKey] ?? getNumberRuleMin(ruleKey) ?? 0;

export const formatRuleName = (ruleKey: string) => ruleKey.replace(/_/g, ' ');

// Strict number syntax for a rule (applied on blur/submit, not while typing).
export const numberRulePattern = (integer: boolean, allowNegative: boolean) =>
  new RegExp(`^${allowNegative ? '-?' : ''}\\d+${integer ? '' : '(\\.\\d+)?'}$`);
// Lenient syntax while typing, so "-", "5." or ".5" don't flag an error mid-entry.
export const partialNumberRulePattern = (integer: boolean, allowNegative: boolean) =>
  new RegExp(`^${allowNegative ? '-?' : ''}\\d*${integer ? '' : '\\.?\\d*'}$`);

// Numeric rule value as a number. Accepts numeric strings (legacy data); anything else is NaN.
export const toRuleNumber = (value: unknown): number => {
  if (typeof value === 'number') return value;
  if (typeof value === 'string' && /^-?\d+(\.\d+)?$/.test(value.trim())) return Number(value);
  return NaN;
};

// Per-rule error messages for the numeric rules in `rules`, including the cross-field checks the
// backend applies (min_value < max_value, decimal_places <= max_digits). Empty object = valid.
export const getNumberRuleErrors = (
  rules: Record<string, unknown>,
  schema: Record<string, { type?: string }> | undefined,
): Record<string, string> => {
  const errors: Record<string, string> = {};
  if (!schema) return errors;
  for (const [key, raw] of Object.entries(rules)) {
    const type = schema[key]?.type;
    if (!isNumberRuleType(type)) continue;
    const value = toRuleNumber(raw);
    const min = getNumberRuleMin(key);
    if (!Number.isFinite(value)) errors[key] = 'Enter a valid number';
    else if (type !== 'float' && !Number.isInteger(value)) errors[key] = 'Only whole numbers are allowed';
    else if (!Number.isSafeInteger(Math.trunc(value))) errors[key] = 'Number is too large';
    else if (min !== undefined && value < min) errors[key] = `Must be ${min} or more`;
  }
  const num = (key: string) => (key in rules && !errors[key] ? toRuleNumber(rules[key]) : NaN);
  if (num('min_value') >= num('max_value')) errors.max_value = 'Must be greater than min value';
  if (num('decimal_places') > num('max_digits')) errors.decimal_places = 'Must not be more than max digits';
  return errors;
};
