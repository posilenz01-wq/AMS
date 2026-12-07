import { describe, expect, it } from 'vitest';
import {
  getNumberRuleDefault,
  getNumberRuleErrors,
  getNumberRuleMin,
  numberRulePattern,
  partialNumberRulePattern,
  toRuleNumber,
} from '../validationRules';

const NUMERIC = { min_value: { type: 'int' }, max_value: { type: 'int' }, allow_negative: { type: 'bool' } };
const DECIMAL = {
  min_value: { type: 'float' }, max_value: { type: 'float' },
  max_digits: { type: 'int' }, decimal_places: { type: 'int' },
};
const DATE = { min_date: { type: 'date' }, max_days_from_today: { type: 'int' } };
const TEXT = { min_length: { type: 'int' }, max_length: { type: 'int' }, regex: { type: 'str' } };

describe('rule minimums and defaults', () => {
  it('lets only min_value/max_value go negative', () => {
    expect(getNumberRuleMin('min_value')).toBeUndefined();
    expect(getNumberRuleMin('max_value')).toBeUndefined();
    // A future rule that merely ends in "_value" is not negative-allowed.
    expect(getNumberRuleMin('step_value')).toBe(0);
  });

  it('requires 1 or more for the rules the backend rejects 0 for', () => {
    expect(getNumberRuleMin('max_digits')).toBe(1);
    expect(getNumberRuleMin('decimal_places')).toBe(1);
    expect(getNumberRuleMin('max_days_from_today')).toBe(1);
    expect(getNumberRuleMin('min_length')).toBe(0);
  });

  it('seeds valid defaults when a rule is switched on', () => {
    expect(getNumberRuleDefault('max_digits')).toBe(10);
    expect(getNumberRuleDefault('decimal_places')).toBe(2);
    expect(getNumberRuleDefault('max_days_from_today')).toBe(30);
    expect(getNumberRuleDefault('min_value')).toBe(0);
    expect(getNumberRuleDefault('min_length')).toBe(0);
    // Every seeded default passes validation on its own.
    for (const [schema, keys] of [[DECIMAL, ['max_digits', 'decimal_places']], [DATE, ['max_days_from_today']]] as const) {
      for (const key of keys) expect(getNumberRuleErrors({ [key]: getNumberRuleDefault(key) }, schema)).toEqual({});
    }
    expect(getNumberRuleErrors({ max_digits: 10, decimal_places: 2 }, DECIMAL)).toEqual({});
  });
});

describe('number patterns', () => {
  it('strict: whole numbers only for integer rules', () => {
    const p = numberRulePattern(true, false);
    expect(p.test('5')).toBe(true);
    expect(p.test('5.5')).toBe(false);
    expect(p.test('-5')).toBe(false);
    expect(numberRulePattern(true, true).test('-5')).toBe(true);
  });

  it('strict: decimals for float rules', () => {
    const p = numberRulePattern(false, true);
    expect(p.test('-7.25')).toBe(true);
    expect(p.test('5.')).toBe(false);
    expect(p.test('.5')).toBe(false);
  });

  it('partial: accepts in-progress input but not impossible characters', () => {
    const f = partialNumberRulePattern(false, true);
    for (const s of ['', '-', '5.', '.5', '-.', '12.3']) expect(f.test(s)).toBe(true);
    for (const s of ['abc', '5..', '1-2', '5e3']) expect(f.test(s)).toBe(false);
    const i = partialNumberRulePattern(true, false);
    expect(i.test('5.')).toBe(false); // a decimal point can never be valid for an integer rule
    expect(i.test('-')).toBe(false); // nor a sign for a non-negative rule
  });
});

describe('toRuleNumber', () => {
  it('reads numbers and numeric strings, NaN otherwise', () => {
    expect(toRuleNumber(5)).toBe(5);
    expect(toRuleNumber(' 7.5 ')).toBe(7.5);
    expect(toRuleNumber('')).toBeNaN();
    expect(toRuleNumber('abc')).toBeNaN();
    expect(toRuleNumber(undefined)).toBeNaN();
  });
});

describe('getNumberRuleErrors', () => {
  it('returns nothing when the schema has not loaded', () => {
    expect(getNumberRuleErrors({ decimal_places: 0 }, undefined)).toEqual({});
  });

  it('flags 0 for max_digits / decimal_places / max_days_from_today (backend 400s)', () => {
    expect(getNumberRuleErrors({ max_digits: 0, decimal_places: 0 }, DECIMAL)).toEqual({
      max_digits: 'Must be 1 or more',
      decimal_places: 'Must be 1 or more',
    });
    expect(getNumberRuleErrors({ max_days_from_today: 0 }, DATE)).toEqual({ max_days_from_today: 'Must be 1 or more' });
  });

  it('flags empty, non-integer, negative and oversized values', () => {
    expect(getNumberRuleErrors({ min_value: '' }, NUMERIC)).toEqual({ min_value: 'Enter a valid number' });
    expect(getNumberRuleErrors({ min_value: 5.5 }, NUMERIC)).toEqual({ min_value: 'Only whole numbers are allowed' });
    expect(getNumberRuleErrors({ min_length: -1 }, TEXT)).toEqual({ min_length: 'Must be 0 or more' });
    expect(getNumberRuleErrors({ max_value: 2 ** 53 }, NUMERIC)).toEqual({ max_value: 'Number is too large' });
  });

  it('allows negative min/max values and decimals for float rules', () => {
    expect(getNumberRuleErrors({ min_value: -10, max_value: 10 }, NUMERIC)).toEqual({});
    expect(getNumberRuleErrors({ min_value: -0.5, max_value: 7.25 }, DECIMAL)).toEqual({});
  });

  it('mirrors the backend cross-field checks', () => {
    expect(getNumberRuleErrors({ min_value: 10, max_value: 10 }, NUMERIC)).toEqual({ max_value: 'Must be greater than min value' });
    expect(getNumberRuleErrors({ min_value: 20, max_value: 7.5 }, DECIMAL)).toEqual({ max_value: 'Must be greater than min value' });
    expect(getNumberRuleErrors({ max_digits: 3, decimal_places: 4 }, DECIMAL)).toEqual({ decimal_places: 'Must not be more than max digits' });
    expect(getNumberRuleErrors({ max_digits: 4, decimal_places: 4 }, DECIMAL)).toEqual({});
  });

  it('ignores non-numeric rules and accepts legacy numeric strings', () => {
    expect(getNumberRuleErrors({ regex: '', allow_negative: false }, { ...TEXT, ...NUMERIC })).toEqual({});
    expect(getNumberRuleErrors({ min_value: '3', max_value: '9' }, NUMERIC)).toEqual({});
  });
});
