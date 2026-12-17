import { describe, it, expect } from 'vitest';
import { resolveAssetUrl } from './api';

describe('resolveAssetUrl', () => {
  it('returns undefined for a missing path', () => {
    expect(resolveAssetUrl(undefined)).toBeUndefined();
    expect(resolveAssetUrl(null)).toBeUndefined();
    expect(resolveAssetUrl('')).toBeUndefined();
  });

  it('prefixes a bare backend-relative path with the API origin', () => {
    expect(resolveAssetUrl('uploads/profiles/5_pic.png')).toBe('http://localhost:8000/uploads/profiles/5_pic.png');
  });

  it('strips a leading slash before prefixing, avoiding a double slash', () => {
    expect(resolveAssetUrl('/uploads/profiles/5_pic.png')).toBe('http://localhost:8000/uploads/profiles/5_pic.png');
  });

  it('leaves an already-absolute URL untouched', () => {
    expect(resolveAssetUrl('http://localhost:8000/uploads/profiles/5_pic.png')).toBe('http://localhost:8000/uploads/profiles/5_pic.png');
    expect(resolveAssetUrl('https://cdn.example.com/pic.png')).toBe('https://cdn.example.com/pic.png');
  });
});
