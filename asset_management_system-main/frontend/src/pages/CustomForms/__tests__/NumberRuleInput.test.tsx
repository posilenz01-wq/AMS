import React, { useState } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import NumberRuleInput from '../NumberRuleInput';

const setup = (props: Partial<React.ComponentProps<typeof NumberRuleInput>> = {}) => {
  const onChange = vi.fn();
  const Harness = () => {
    const [value, setValue] = useState<unknown>(props.value);
    return (
      <NumberRuleInput integer={false} allowNegative {...props} value={value}
        onChange={(v) => { onChange(v); setValue(v); }} />
    );
  };
  render(<Harness />);
  const input = screen.getByRole('textbox') as HTMLInputElement;
  return { input, onChange };
};

const type = (input: HTMLInputElement, text: string) => fireEvent.change(input, { target: { value: text } });

describe('NumberRuleInput', () => {
  it('does not flag in-progress input while focused ("-", "5.", ".5")', () => {
    const { input, onChange } = setup();
    fireEvent.focus(input);
    for (const text of ['-', '5.', '.5']) {
      type(input, text);
      expect(input).not.toHaveAttribute('aria-invalid', 'true');
      expect(onChange).toHaveBeenLastCalledWith('');
    }
  });

  it('flags impossible characters immediately, even while focused', () => {
    const { input } = setup({ integer: true, allowNegative: false, min: 1 });
    fireEvent.focus(input);
    type(input, '5.5');
    expect(input).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByText('Only whole numbers (1 or more) are allowed')).toBeInTheDocument();
  });

  it('tidies incomplete numbers on blur', () => {
    const { input, onChange } = setup();
    fireEvent.focus(input);
    type(input, '.5');
    fireEvent.blur(input);
    expect(input.value).toBe('0.5');
    expect(onChange).toHaveBeenLastCalledWith(0.5);
  });

  it('shows an empty-value error on blur', () => {
    const { input } = setup({ value: 3 });
    fireEvent.focus(input);
    type(input, '');
    expect(input).not.toHaveAttribute('aria-invalid', 'true');
    fireEvent.blur(input);
    expect(screen.getByText('Enter a value or turn the rule off')).toBeInTheDocument();
  });

  it('shows the parent (range / cross-field) error only when not focused', () => {
    const { input } = setup({ value: 0, error: 'Must be 1 or more' });
    expect(screen.getByText('Must be 1 or more')).toBeInTheDocument();
    fireEvent.focus(input);
    expect(screen.queryByText('Must be 1 or more')).not.toBeInTheDocument();
  });

  it('passes valid numbers up as numbers and caps the length', () => {
    const { input, onChange } = setup();
    type(input, '-12.75');
    expect(onChange).toHaveBeenLastCalledWith(-12.75);
    expect(input).toHaveAttribute('maxlength', '17');
  });

  it('displays a legacy numeric string value', () => {
    const { input } = setup({ value: '42' });
    expect(input.value).toBe('42');
  });
});
