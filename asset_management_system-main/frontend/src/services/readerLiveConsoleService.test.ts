import { describe, expect, test } from 'vitest';
import { connectReaderLiveConsole } from './readerLiveConsoleService';

describe('reader live console placeholder', () => {
  test('does not fabricate a WebSocket connection before the backend exists', async () => {
    await expect(connectReaderLiveConsole('reader-id')).resolves.toEqual({
      status: 'unavailable',
      message: 'Live reader streaming is not available yet.',
    });
  });
});
