import { createMDX } from 'fumadocs-mdx/next';
import { fileURLToPath } from 'node:url';
import { dirname } from 'node:path';

const withMDX = createMDX();

// The site lives in a subdirectory of the Iranti repo, so pin the workspace
// root — otherwise the bundler walks up and picks a lockfile outside it.
const here = dirname(fileURLToPath(import.meta.url));

/** @type {import('next').NextConfig} */
const config = {
  reactStrictMode: true,
  turbopack: { root: here },
  // /checks was a separate list of the same questions. Each precedent now
  // carries its own check, so the route is gone and its links point there.
  async redirects() {
    return [{ source: '/checks', destination: '/precedents', permanent: true }];
  },
  async rewrites() {
    return [
      {
        source: '/docs/:path*.md',
        destination: '/llms.mdx/docs/:path*.md',
      },
      {
        source: '/docs/:path*.txt',
        destination: '/llms.mdx/docs/:path*.txt',
      },
    ];
  },
};

export default withMDX(config);
