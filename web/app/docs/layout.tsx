import { SiteFooter } from '@/components/site-footer';
import { SiteNav } from '@/components/site-nav';

/**
 * The docs shell. Fumadocs' DocsLayout is not used: it is built around a
 * left sidebar, and this site's inner-page format is a centred column with a
 * single aside on the right. The content is still Fumadocs MDX — only the
 * chrome is ours. Pages are listed beside the table of contents instead of in
 * a sidebar, which is where the docs index also lists them.
 */
export default function Layout({ children }: LayoutProps<'/docs'>) {
  return (
    <div className="ir flex min-h-screen flex-col">
      <div className="mx-auto w-full max-w-[var(--ir-measure)] px-[clamp(1rem,4vw,2.5rem)] pt-5">
        <SiteNav />
      </div>
      <div className="flex-1">{children}</div>
      <SiteFooter />
    </div>
  );
}
