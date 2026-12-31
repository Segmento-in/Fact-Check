import '@testing-library/jest-dom/vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ContentKindSelector } from './ContentKindSelector';
import { CONTENT_KIND_ORDER, CONTENT_KIND_LABEL } from '@/lib/vocabulary';

describe('ContentKindSelector component', () => {
  it('renders a fieldset with visible legend "What are you checking?"', () => {
    render(<ContentKindSelector value="claim_or_text" onChange={vi.fn()} />);
    const legend = screen.getByText('What are you checking?');
    expect(legend).toBeInTheDocument();
  });

  it('renders both radio options in exact required order and omits Headline and Social post', () => {
    render(<ContentKindSelector value="claim_or_text" onChange={vi.fn()} />);
    const radios = screen.getAllByRole('radio');
    expect(radios.length).toBe(2);

    CONTENT_KIND_ORDER.forEach((kind, idx) => {
      expect(radios[idx]).toHaveAttribute('value', kind);
      expect(screen.getByText(CONTENT_KIND_LABEL[kind])).toBeInTheDocument();
    });
    expect(screen.queryByText('Headline')).not.toBeInTheDocument();
    expect(screen.queryByDisplayValue('headline')).not.toBeInTheDocument();
    expect(screen.queryByText('Social post')).not.toBeInTheDocument();
    expect(screen.queryByDisplayValue('social_post')).not.toBeInTheDocument();
  });

  it('selects the default Claim or text option', () => {
    render(<ContentKindSelector value="claim_or_text" onChange={vi.fn()} />);
    const radios = screen.getAllByRole('radio');
    expect(radios[0]).toBeChecked();
    expect(radios[1]).not.toBeChecked();
  });

  it('calls onChange with selected kind when an option is clicked', () => {
    const handleChange = vi.fn();
    render(<ContentKindSelector value="claim_or_text" onChange={handleChange} />);

    const articleLinkRadio = screen.getByLabelText('Article link');
    fireEvent.click(articleLinkRadio);

    expect(handleChange).toHaveBeenCalledWith('article_link');
  });

  it('disables all radio inputs when disabled prop is true', () => {
    render(<ContentKindSelector value="claim_or_text" onChange={vi.fn()} disabled />);
    const radios = screen.getAllByRole('radio');
    radios.forEach((radio) => {
      expect(radio).toBeDisabled();
    });
  });

  it('renders an icon alongside each label', () => {
    const { container } = render(
      <ContentKindSelector value="claim_or_text" onChange={vi.fn()} />
    );
    const svgs = container.querySelectorAll('svg');
    expect(svgs.length).toBe(2);
  });
});

