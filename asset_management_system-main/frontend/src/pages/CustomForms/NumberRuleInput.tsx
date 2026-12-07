import React, { useEffect, useState } from 'react';
import { TextField } from '@mui/material';
import {
  NUMBER_RULE_MAX_LENGTH,
  numberRulePattern,
  partialNumberRulePattern,
  toRuleNumber,
} from './validationRules';

const toText = (v: unknown) => (typeof v === 'number' || typeof v === 'string' ? String(v) : '');

// Text input for a numeric validation rule. Shows exactly what was typed and passes up a real
// number ('' while incomplete or invalid, which blocks saving). While focused, only characters
// that can never form a valid number are flagged; full validation (syntax, range and the
// cross-field `error` from the parent) is shown once the field loses focus.
const NumberRuleInput: React.FC<{
  value: unknown;
  integer: boolean;
  allowNegative: boolean;
  min?: number;
  error?: string;
  helperText?: string;
  onChange: (value: number | '') => void;
}> = ({ value, integer, allowNegative, min, error, helperText, onChange }) => {
  const [text, setText] = useState(toText(value));
  const [focused, setFocused] = useState(false);
  useEffect(() => {
    // Sync external changes (field switch, default seeding) without clobbering in-progress typing.
    if (value !== '' && toRuleNumber(value) !== toRuleNumber(text)) setText(toText(value));
  }, [value]); // eslint-disable-line react-hooks/exhaustive-deps

  const strict = numberRulePattern(integer, allowNegative);
  const partial = partialNumberRulePattern(integer, allowNegative);
  const trimmed = text.trim();
  const syntaxText = !integer ? 'Only numbers are allowed'
    : allowNegative ? 'Only whole numbers are allowed' : `Only whole numbers (${min ?? 0} or more) are allowed`;
  const shownError = !partial.test(trimmed) ? syntaxText
    : focused ? undefined
    : !strict.test(trimmed) ? (trimmed === '' ? 'Enter a value or turn the rule off' : syntaxText)
    : error;

  return (
    <TextField size="small" fullWidth value={text}
      onChange={(e) => {
        const next = e.target.value;
        setText(next);
        onChange(strict.test(next.trim()) ? Number(next) : '');
      }}
      onFocus={() => setFocused(true)}
      onBlur={() => {
        setFocused(false);
        // Tidy incomplete-but-numeric input on blur: "5." -> "5", ".5" -> "0.5".
        if (!strict.test(trimmed) && partial.test(trimmed) && /\d/.test(trimmed)) {
          const normalized = String(Number(trimmed));
          if (strict.test(normalized)) {
            setText(normalized);
            onChange(Number(normalized));
          }
        }
      }}
      inputProps={{ inputMode: integer ? 'numeric' : 'decimal', maxLength: NUMBER_RULE_MAX_LENGTH }}
      error={!!shownError}
      helperText={shownError || helperText}
    />
  );
};

export default NumberRuleInput;
