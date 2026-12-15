import defaultMdxComponents from 'fumadocs-ui/mdx';
import type { MDXComponents } from 'mdx/types';
import { Refusal, Refusals, Scope, Step, Steps } from './docs-cards';

/**
 * The docs render straight from MDX, so the look is set here rather than in
 * the content. Headings, lists and inline code are styled by `.ir-prose` in
 * global.css; the three elements that need their own box — tables, code
 * blocks and blockquotes — are overridden below so each can scroll inside
 * itself instead of widening the page.
 */
export function getMDXComponents(components?: MDXComponents) {
  return {
    ...defaultMdxComponents,

    // The blocks the docs landing page is built from. A capitalised tag in
    // MDX resolves against this map, so these are what make <Steps>, <Step>,
    // <Refusals>, <Refusal> and <Scope> work in generated content.
    Steps,
    Step,
    Refusals,
    Refusal,
    Scope,

    table: (props: React.ComponentProps<'table'>) => (
      <div className="ir-scroll-x my-6 overflow-x-auto rounded-xl border border-ir-line">
        <table {...props} className="w-full border-collapse text-[13.5px]" />
      </div>
    ),
    th: (props: React.ComponentProps<'th'>) => (
      <th
        {...props}
        className="border-b border-ir-line bg-ir-sunk px-4 py-2.5 text-left align-top font-semibold text-ir-fg"
      />
    ),
    td: (props: React.ComponentProps<'td'>) => (
      <td
        {...props}
        className="border-b border-ir-line px-4 py-2.5 align-top text-ir-dim last:border-b-0"
      />
    ),

    pre: (props: React.ComponentProps<'pre'>) => (
      <pre
        {...props}
        // No `border`: .ir-term draws its own edge as an inset ring, so the
        // block keeps the design's exact padding instead of a border's extra
        // pixel on each side.
        className="ir-term ir-mono ir-scroll-x my-6 overflow-x-auto rounded-[10px] p-4 text-[13px] leading-[1.7]"
      />
    ),

    blockquote: (props: React.ComponentProps<'blockquote'>) => (
      <blockquote
        {...props}
        className="my-6 border-l-2 border-ir-accent bg-ir-sunk py-3 pl-4 pr-3 text-ir-dim"
      />
    ),

    ...components,
  } satisfies MDXComponents;
}

export const useMDXComponents = getMDXComponents;

declare global {
  type MDXProvidedComponents = ReturnType<typeof getMDXComponents>;
}
