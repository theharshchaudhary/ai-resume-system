import { describe, it, expect, beforeEach } from 'vitest';
import { storage } from './storage';

describe('storage', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('get returns null for a key that was never set', () => {
    expect(storage.get('missing')).toBeNull();
  });

  it('set/get round-trips a plain string', () => {
    storage.set('foo', 'bar');
    expect(storage.get('foo')).toBe('bar');
  });

  it('prefixes keys so they do not collide with unrelated localStorage entries', () => {
    storage.set('foo', 'bar');
    expect(localStorage.getItem('foo')).toBeNull();
    expect(localStorage.getItem('resumeai_foo')).toBe('bar');
  });

  it('remove deletes a previously set key', () => {
    storage.set('foo', 'bar');
    storage.remove('foo');
    expect(storage.get('foo')).toBeNull();
  });

  it('setJSON/getJSON round-trips an object', () => {
    const value = { a: 1, b: ['x', 'y'], c: { nested: true } };
    storage.setJSON('obj', value);
    expect(storage.getJSON('obj')).toEqual(value);
  });

  it('getJSON returns null for malformed JSON instead of throwing', () => {
    localStorage.setItem('resumeai_broken', '{not valid json');
    expect(storage.getJSON('broken')).toBeNull();
  });
});
