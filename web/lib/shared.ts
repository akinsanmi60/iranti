import { createGetUrl } from 'fumadocs-core/source';

export const appName = 'Iranti';
export const appTagline = 'The security skill for AI coding agents.';
export const docsRoute = '/docs';
export const docsImageRoute = '/og/docs';

export const gitConfig = {
  user: 'akinsanmi60',
  repo: 'iranti',
  branch: 'main',
};

export const repoUrl = `https://github.com/${gitConfig.user}/${gitConfig.repo}`;

/** A file in the repo, at the branch the site is built from. */
export function blobUrl(path: string): string {
  return `${repoUrl}/blob/${gitConfig.branch}/${path}`;
}

export const installCommands = [
  '/plugin marketplace add akinsanmi60/iranti',
  '/plugin install iranti@iranti-skills',
];

const getImageUrl = createGetUrl(docsImageRoute);

export function getPageImageUrl(page: { slugs: string[]; locale?: string }) {
  const segments = [...page.slugs, 'image.png'];

  return { segments, url: getImageUrl(segments, page.locale) };
}
