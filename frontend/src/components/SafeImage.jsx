import React, { useEffect, useMemo, useState } from 'react';
import { API_BASE_URL } from '../api/client';

export const FALLBACK_IMAGE = '/images/image-unavailable.svg';

const IMAGE_PREFIXES = ['/media/', '/static/'];

function encodePath(pathname) {
  return pathname.split('/').map((part) => {
    if (!part) return part;
    let decoded = part;
    try { decoded = decodeURIComponent(part); } catch { /* keep malformed text safe */ }
    return encodeURIComponent(decoded);
  }).join('/');
}

export function resolveImageSrc(value) {
  if (typeof value !== 'string') return FALLBACK_IMAGE;
  const src = value.trim();
  if (!src || src.includes('\0')) return FALLBACK_IMAGE;
  if (src.startsWith('blob:')) return src;
  if (/^data:image\//i.test(src)) return src;
  if (/^https?:\/\//i.test(src)) {
    try {
      const url = new URL(src);
      url.pathname = encodePath(url.pathname);
      return url.toString();
    } catch { return FALLBACK_IMAGE; }
  }
  if (src.startsWith('//')) {
    try { return resolveImageSrc(`${window.location.protocol}${src}`); } catch { return FALLBACK_IMAGE; }
  }
  if (/^[a-z][a-z\d+.-]*:/i.test(src)) return FALLBACK_IMAGE;
  if (src === FALLBACK_IMAGE || src.startsWith('/images/') || src.startsWith('/assets/')) return encodePath(src);
  if (src.startsWith('/')) {
    const prefix = IMAGE_PREFIXES.find((p) => src.startsWith(p));
    const encoded = encodePath(src);
    return prefix && API_BASE_URL ? `${API_BASE_URL}${encoded}` : encoded;
  }
  if (src.startsWith('images/') || src.startsWith('assets/')) return `/${encodePath(src)}`;
  return `${API_BASE_URL}/media/${encodePath(src)}`;
}

export default function SafeImage({
  src,
  alt = '',
  className = '',
  fallbackSrc = FALLBACK_IMAGE,
  loading = 'lazy',
  onError,
  ...props
}) {
  const resolvedSrc = useMemo(() => resolveImageSrc(src), [src]);
  const [failedSrc, setFailedSrc] = useState(null);
  const safeFallback = resolveImageSrc(fallbackSrc);
  const displaySrc = failedSrc === resolvedSrc ? safeFallback : resolvedSrc;

  useEffect(() => { setFailedSrc(null); }, [resolvedSrc]);

  function handleError(event) {
    const currentSrc = event.currentTarget.currentSrc || event.currentTarget.src;
    const showingFallback = displaySrc === safeFallback;
    if (import.meta.env.DEV) {
      console.warn('[SafeImage] Image loading failed', {
        originalSrc: src,
        attemptedSrc: currentSrc || displaySrc,
        fallbackSrc: showingFallback ? safeFallback : undefined,
        alt,
      });
    }
    if (onError) onError(event);
    if (showingFallback || resolvedSrc === safeFallback) return;
    setFailedSrc(resolvedSrc);
  }

  return (
    <img
      {...props}
      src={displaySrc}
      alt={alt}
      className={className}
      loading={loading}
      decoding="async"
      onError={handleError}
    />
  );
}
