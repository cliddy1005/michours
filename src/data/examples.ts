// Fixed example data for one ordinary weekday. NOT live data.
// Hours were checked against each exchange's own published material on 2026-12-30.
// The date is a winter weekday, so London = UTC+0, New York = UTC-5, Tokyo = UTC+9.

export type SessionType = 'opening_auction' | 'continuous' | 'closing_auction' | 'break';

export interface Session {
  type: SessionType;
  name: string;
  start: string; // local HH:MM
  end: string; // local HH:MM
}

export interface Example {
  mic: string;
  name: string;
  city: string;
  timezone: string;
  utcOffsetMinutes: number;
  offsetLabel: string;
  scope: string;
  sessions: Session[];
  source: { url: string; label: string };
}

export const EXAMPLE_DATE = '2027-01-13';
export const EXAMPLE_DAY_LABEL = 'Wednesday 13 January 2027';
export const CHECKED_AT = '2026-12-30';

export const examples: Example[] = [
  {
    mic: 'XLON',
    name: 'London Stock Exchange',
    city: 'London',
    timezone: 'Europe/London',
    utcOffsetMinutes: 0,
    offsetLabel: 'UTC+00:00',
    scope: 'SETS order book, standard trading day',
    sessions: [
      { type: 'opening_auction', name: 'Opening auction', start: '07:50', end: '08:00' },
      { type: 'continuous', name: 'Continuous trading', start: '08:00', end: '16:30' },
      { type: 'closing_auction', name: 'Closing auction', start: '16:30', end: '16:35' },
    ],
    source: {
      url: 'https://www.londonstockexchange.com/equities-trading/business-days',
      label: 'londonstockexchange.com',
    },
  },
  {
    mic: 'XNYS',
    name: 'New York Stock Exchange',
    city: 'New York',
    timezone: 'America/New_York',
    utcOffsetMinutes: -300,
    offsetLabel: 'UTC−05:00',
    scope: 'Core trading session',
    sessions: [
      { type: 'continuous', name: 'Core trading session', start: '09:30', end: '16:00' },
    ],
    source: {
      url: 'https://www.nyse.com/markets/hours-calendars',
      label: 'nyse.com',
    },
  },
  {
    mic: 'XTKS',
    name: 'Tokyo Stock Exchange',
    city: 'Tokyo',
    timezone: 'Asia/Tokyo',
    utcOffsetMinutes: 540,
    offsetLabel: 'UTC+09:00',
    scope: 'Domestic stocks, regular sessions',
    sessions: [
      { type: 'continuous', name: 'Morning session', start: '09:00', end: '11:30' },
      { type: 'break', name: 'Lunch break', start: '11:30', end: '12:30' },
      { type: 'continuous', name: 'Afternoon session', start: '12:30', end: '15:30' },
    ],
    source: {
      url: 'https://www.jpx.co.jp/english/equities/trading/domestic/01.html',
      label: 'jpx.co.jp',
    },
  },
];

export const toMinutes = (hhmm: string) => {
  const [h, m] = hhmm.split(':').map(Number);
  return h * 60 + m;
};

// Local HH:MM on EXAMPLE_DATE -> ISO 8601 UTC timestamp.
export const toUtcIso = (hhmm: string, offsetMinutes: number) => {
  const local = Date.UTC(2027, 0, 13) + toMinutes(hhmm) * 60_000;
  return new Date(local - offsetMinutes * 60_000).toISOString().replace('.000Z', 'Z');
};

export const toUtcHHMM = (hhmm: string, offsetMinutes: number) =>
  toUtcIso(hhmm, offsetMinutes).slice(11, 16);

// The JSON body that GET /v1/{mic}/hours?date=... is planned to return.
export const responseFor = (ex: Example) => ({
  mic: ex.mic,
  name: ex.name,
  date: EXAMPLE_DATE,
  timezone: ex.timezone,
  utc_offset: ex.offsetLabel.replace('UTC', '').replace('−', '-'),
  sessions: ex.sessions.map((s) => ({
    type: s.type,
    start: toUtcIso(s.start, ex.utcOffsetMinutes),
    end: toUtcIso(s.end, ex.utcOffsetMinutes),
    local: `${s.start}-${s.end}`,
  })),
  source: {
    url: ex.source.url,
    last_checked: `${CHECKED_AT}T00:00:00Z`,
  },
  example: true,
});
