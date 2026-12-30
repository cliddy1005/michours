// Single place for site-wide settings.
export const site = {
  name: 'MICHours',
  url: 'https://michours.com',
  title: 'MICHours: exchange hours and holidays, by MIC',
  description:
    'An upcoming API for exchange trading hours, holidays and notices, looked up by ISO 10383 MIC. Every record will link to its source.',
  // Early access and contact both use this address (mailto only, no form).
  email: 'hello@michours.com',
};

export const earlyAccessHref = `mailto:${site.email}?subject=${encodeURIComponent(
  'MICHours early access',
)}`;
