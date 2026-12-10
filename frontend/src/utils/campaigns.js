// Shared helpers for campaign API responses and availability display.

/**
 * DRF list endpoints are paginated ({ count, results }) while some custom
 * endpoints return a plain array. Always return an array either way.
 */
export function unwrapList(data) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data.results)) return data.results;
  return [];
}

function parseDate(value) {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

/** Format a date/time, showing "/" when the value is blank or invalid. */
export function formatDateTime(value, fallback = '/') {
  const date = parseDate(value);
  return date ? date.toLocaleString() : fallback;
}

/** Format a date only, showing "/" when the value is blank or invalid. */
export function formatDate(value, fallback = '/') {
  const date = parseDate(value);
  return date ? date.toLocaleDateString() : fallback;
}

/**
 * Mirror Campaign.is_open_for_entries on the client so the UI stays consistent
 * even if a cached API response is missing/stale. The server flag is respected
 * when it says "closed"; local date and sold-out checks can only close entries,
 * never open them beyond what the backend allows.
 */
export function getCampaignAvailability(campaign) {
  const maxTickets = Number(campaign?.max_tickets ?? 0);
  const soldCount = Number(campaign?.tickets_sold_count ?? 0);
  const remaining = Math.max(maxTickets - soldCount, 0);
  const soldOut = remaining <= 0;

  const now = Date.now();
  const startsAt = parseDate(campaign?.starts_at);
  const closesAt = parseDate(campaign?.closes_at);
  const beforeStart = Boolean(startsAt && startsAt.getTime() > now);
  const pastClose = Boolean(closesAt && closesAt.getTime() < now);

  const status = String(campaign?.status || '').toLowerCase();
  const statusOpen = status === 'active' || status === 'published';
  const serverSaysOpen = campaign?.is_open_for_entries !== false;

  return {
    isOpen: statusOpen && !soldOut && !beforeStart && !pastClose && serverSaysOpen,
    soldOut,
    beforeStart,
    pastClose,
    statusOpen,
  };
}
