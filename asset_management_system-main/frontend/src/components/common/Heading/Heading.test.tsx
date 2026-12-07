import { render, screen } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import Heading from './Heading';

describe('Heading component', () => {
  test('renders heading with text', () => {
    render(<Heading>Hello World</Heading>);
    expect(screen.getByText('Hello World')).toBeInTheDocument();
  });

  test('renders correct heading level', () => {
    render(<Heading level={2}>Level 2 Heading</Heading>);
    const heading = screen.getByText('Level 2 Heading');
    expect(heading.tagName).toBe('H2');
  });

  test('applies custom className', () => {
    render(<Heading className="custom-heading">Custom Heading</Heading>);
    const heading = screen.getByText('Custom Heading');
    expect(heading).toHaveClass('custom-heading');
  });

  test('defaults to h1 when no level is provided', () => {
    render(<Heading>Default Heading</Heading>);
    const heading = screen.getByText('Default Heading');
    expect(heading.tagName).toBe('H1');
  });
});