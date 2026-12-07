import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import TextField from './TextField';

describe('TextField component', () => {
  test('renders with label', () => {
    render(<TextField label="Username" />);
    expect(screen.getByLabelText('Username')).toBeInTheDocument();
  });

  test('handles input changes', () => {
    render(<TextField label="Username" />);
    const input = screen.getByLabelText('Username');
    fireEvent.change(input, { target: { value: 'testuser' } });
    expect(input).toHaveValue('testuser');
  });

  test('shows error state and helper text', () => {
    render(
      <TextField
        label="Username"
        error={true}
        helperText="Username is required"
      />
    );
    expect(screen.getByText('Username is required')).toBeInTheDocument();
    expect(screen.getByLabelText('Username')).toHaveAttribute('aria-invalid', 'true');
  });

  test('renders with start adornment', () => {
    render(
      <TextField
        label="Username"
        startAdornment={<span data-testid="start-adornment">@</span>}
      />
    );
    expect(screen.getByTestId('start-adornment')).toBeInTheDocument();
  });

  test('renders with end adornment', () => {
    render(
      <TextField
        label="Password"
        endAdornment={<span data-testid="end-adornment">👁️</span>}
      />
    );
    expect(screen.getByTestId('end-adornment')).toBeInTheDocument();
  });

  test('applies disabled state correctly', () => {
    render(<TextField label="Username" disabled />);
    expect(screen.getByLabelText('Username')).toBeDisabled();
  });

  test('applies required attribute correctly', () => {
    render(<TextField label="Username" required />);
    expect(screen.getByLabelText('Username *')).toBeInTheDocument();
  });

  test('forwards ref correctly', () => {
    const ref = React.createRef<HTMLDivElement>();
    render(<TextField label="Username" ref={ref} />);
    expect(ref.current).not.toBeNull();
  });

  test('applies custom props to the input', () => {
    render(
      <TextField
        label="Username"
        inputProps={{ 'data-testid': 'custom-input', maxLength: 10 }}
      />
    );
    const input = screen.getByTestId('custom-input');
    expect(input).toHaveAttribute('maxLength', '10');
  });
});