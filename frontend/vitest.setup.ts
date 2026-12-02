import '@testing-library/jest-dom/vitest';

process.env.NEXT_PUBLIC_SAMPLE_DELAY_MS = '0';
// Sample fixtures are the default; live HTTP behavior tests explicitly opt in.
process.env.NEXT_PUBLIC_DATA_SOURCE = 'sample';

