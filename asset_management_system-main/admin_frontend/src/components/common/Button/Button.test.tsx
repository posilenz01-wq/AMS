import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, test, vi } from 'vitest';
import Button from './Button';

describe('Button component', () => {
  test('renders button with text', () => {
    render(<Button>Click me</Button>);
    expect(screen.getByText('Click me')).toBeInTheDocument();
  });

  test('calls onClick when clicked', () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Click me</Button>);
    fireEvent.click(screen.getByText('Click me'));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  test('is disabled when disabled prop is true', () => {
    render(<Button disabled>Click me</Button>);
    expect(screen.getByText('Click me').closest('button')).toBeDisabled();
  });

  test('shows loading state when loading prop is true', () => {
    render(<Button loading>Click me</Button>);
    expect(screen.getByRole('progressbar')).toBeInTheDocument();
    // Text should be hidden but still in the document
    expect(screen.getByText('Click me')).toBeInTheDocument();
    // Button should be disabled when loading
    expect(screen.getByText('Click me').closest('button')).toBeDisabled();
  });

  test('applies variant, color, and size props correctly', () => {
    render(
      <Button variant="outlined" color="secondary" size="large">
        Styled Button
      </Button>
    );
    const button = screen.getByText('Styled Button').closest('button');
    expect(button).toHaveClass('MuiButton-outlined');
    expect(button).toHaveClass('MuiButton-outlinedSecondary');
    expect(button).toHaveClass('MuiButton-sizeLarge');
  });

  test('renders with startIcon when provided and not loading', () => {
    const TestIcon = () => <span data-testid="test-icon">Icon</span>;
    render(<Button startIcon={<TestIcon />}>With Icon</Button>);
    expect(screen.getByTestId('test-icon')).toBeInTheDocument();
  });

  test('does not render startIcon when loading', () => {
    const TestIcon = () => <span data-testid="test-icon">Icon</span>;
    render(
      <Button startIcon={<TestIcon />} loading>
        With Icon
      </Button>
    );
    expect(screen.queryByTestId('test-icon')).not.toBeInTheDocument();
  });
});