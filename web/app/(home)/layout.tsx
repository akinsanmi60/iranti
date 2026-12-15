import { SiteFooter } from '@/components/site-footer';

/**
 * The marketing shell. Fumadocs' HomeLayout is not used here: its nav is a
 * full-width bar, and the design puts a floating pill inside the hero sky on
 * `/` and on paper on the inner pages. So each page renders its own <SiteNav>
 * with the right variant, and only the footer is shared.
 */
export default function Layout({ children }: LayoutProps<'/'>) {
  return (
    <div className="ir flex min-h-screen flex-col">
      <div className="flex-1">{children}</div>
      <SiteFooter />
    </div>
  );
}
