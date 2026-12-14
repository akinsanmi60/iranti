import type { BaseLayoutProps } from 'fumadocs-ui/layouts/shared';
import { appName, repoUrl } from './shared';

export function baseOptions(): BaseLayoutProps {
  return {
    nav: {
      title: (
        <span className="flex items-baseline gap-2">
          <span className="font-bold tracking-tight text-[17px]">{appName}</span>
          <span className="ir-ink text-xs text-fd-muted-foreground hidden sm:inline">
            memory
          </span>
        </span>
      ),
    },
    links: [
      { text: 'Precedents', url: '/precedents' },
      { text: 'Checks', url: '/checks' },
      { text: 'Docs', url: '/docs' },
    ],
    githubUrl: repoUrl,
  };
}
