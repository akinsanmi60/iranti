import type { Metadata } from 'next';
import { RootProvider } from 'fumadocs-ui/provider/next';
import { JetBrains_Mono, Montserrat } from 'next/font/google';
import './global.css';
import { appName, appTagline } from '@/lib/shared';

// Montserrat is the brand face: it sets the body, and at 700 it sets the
// headlines too, so the page speaks in one voice rather than two.
const montserrat = Montserrat({
  subsets: ['latin'],
  style: ['normal', 'italic'],
  variable: '--ir-font-next-sans',
});
const mono = JetBrains_Mono({
  subsets: ['latin'],
  variable: '--ir-font-next-mono',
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
    url: '/',
    // Docs pages generate their own card from the page title; every other
    // route shares this one. It is `assets/social-preview.png`, drawn by
    // `assets/social-preview.py` from the same `tools/incidents.py` data as
    // the hero chart, so the card and the page cannot disagree.
    images: [
      {
        url: '/social-preview.png',
        width: 2560,
        height: 1280,
        alt:
          'Iranti — 18 major smart-contract incidents plotted by date and ' +
          'sized by loss, with arcs joining the ones that share a root cause',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: `${appName} — ${appTagline}`,
    description:
      'The same root causes, for a decade. 142 cited precedents across EVM, TRON, ' +
      'Solana and TON.',
    images: ['/social-preview.png'],
  },
};

// Everything that animates is gated on this class, so with JavaScript off the
// page renders in its final state instead of waiting for an entrance.
const enableMotion = `document.documentElement.classList.add('js')`;

export default function Layout({ children }: LayoutProps<'/'>) {
  return (
    <html
      lang="en"
      className={`${montserrat.variable} ${mono.variable}`}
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
