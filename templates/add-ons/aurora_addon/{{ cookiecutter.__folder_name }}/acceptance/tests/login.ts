import type { Page } from '@playwright/test';
import { cookie } from '@plone/react-router';

export type LoginOptions = {
  apiURL?: string;
  frontendURL?: string;
  username?: string;
  password?: string;
};

const DEFAULT_PLONE_AUTH: [string, string] = ['admin', 'secret'];

function getDefaults(options: LoginOptions) {
  const hostname = process.env.BACKEND_HOST || '127.0.0.1';
  const siteId = process.env.SITE_ID || 'plone';

  const apiURL =
    options.apiURL ||
    process.env.API_PATH ||
    `http://${hostname}:55001/${siteId}`;

  const username = options.username || DEFAULT_PLONE_AUTH[0];
  const password = options.password || DEFAULT_PLONE_AUTH[1];

  const frontendURL =
    options.frontendURL || process.env.FRONTEND_URL || 'http://localhost:3000';

  return { apiURL, username, password, frontendURL };
}

function normalizeSameSite(value: string): 'Lax' | 'Strict' | 'None' {
  switch (value.toLowerCase()) {
    case 'none':
      return 'None';
    case 'strict':
      return 'Strict';
    default:
      return 'Lax';
  }
}

/**
 * Logs in by POSTing to `${apiURL}/@login` and setting the signed `auth_seven`
 * cookie of Plone Aurora in the current browser context.
 *
 * `cookie.serialize()` signs the token with `process.env.COOKIE_SECRET`, as
 * the app does: both must use the same secret.
 */
export async function login(page: Page, options: LoginOptions = {}) {
  const { apiURL, username, password, frontendURL } = getDefaults(options);

  const response = await page.request.post(`${apiURL}/@login`, {
    headers: { Accept: 'application/json' },
    data: { login: username, password },
  });

  if (!response.ok()) {
    throw new Error(
      `Login failed: POST ${apiURL}/@login returned ${response.status()} ${response.statusText()}`,
    );
  }

  const body = (await response.json()) as { token?: string };
  if (!body.token) {
    throw new Error('Login failed: response did not include body.token');
  }

  // Sign the token exactly like the server does, so it passes cookie.parse.
  const serialized = await cookie.serialize(body.token);
  const match = serialized.match(/^auth_seven=([^;]+);?/);
  if (!match) {
    throw new Error('Failed to serialize auth cookie');
  }

  await page.context().addCookies([
    {
      name: 'auth_seven',
      value: match[1],
      url: frontendURL,
      httpOnly: /; ?HttpOnly/i.test(serialized),
      secure: /; ?Secure/i.test(serialized),
      sameSite: normalizeSameSite(
        /; ?SameSite=([^;]+)/i.exec(serialized)?.[1] || 'lax',
      ),
    },
  ]);

  return { token: body.token };
}
