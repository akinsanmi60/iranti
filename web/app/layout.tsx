import type { Metadata } from 'next';
import { RootProvider } from 'fumadocs-ui/provider/next';
import { Inter, JetBrains_Mono, Newsreader } from 'next/font/google';
import './global.css';
import { appName, appTagline } from '@/lib/shared';

const inter = Inter({ subsets: ['latin'], variable: '--font-sans' });
const mono = JetBrains_Mono({ subsets: ['latin'], variable: '--font-mono' });
const serif = Newsreader({
  subsets: ['latin'],
  style: ['italic'],
  weight: ['400'],
  variable: '--font-serif',
});

// Set NEXT_PUBLIC_SITE_URL in Vercel once the domain is attached; until then
// the preview URL is used, so social cards resolve on deploy previews too.
const siteUrl =
  process.env.NEXT_PUBLIC_SITE_URL ??
  (process.env.VERCEL_PROJECT_PRODUCTION_URL
    ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`
    : 'http://localhost:3000');

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: `${appName} — ${appTagline}`,
    template: `%s — ${appName}`,
  },
  description:
    'A security skill for AI coding agents. 142 cited real-world smart-contract ' +
    'incidents, 132 questions to put to a codebase, and a rule that nothing counts ' +
    'as a finding without a passing exploit test.',
  openGraph: {
    title: `${appName} — ${appTagline}`,
    description:
      'The same root causes, for a decade. 142 cited precedents across EVM, TRON, ' +
      'Solana and TON.',
    type: 'website',
  },
};

// Everything that animates is gated on this class, so with JavaScript off the
// page renders in its final state instead of waiting for an entrance.
const enableMotion = `document.documentElement.classList.add('js')`;

export default function Layout({ children }: LayoutProps<'/'>) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${mono.variable} ${serif.variable}`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: enableMotion }} />
      </head>
      <body className="flex flex-col min-h-screen font-sans">
        <RootProvider>{children}</RootProvider>
      </body>
    </html>
  );
}
