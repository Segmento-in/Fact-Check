import type { DataSource } from './types';
import { createLiveDataSource } from './live';

export function getDataSource(): DataSource {
  return createLiveDataSource();
}

export type { DataSource } from './types';

