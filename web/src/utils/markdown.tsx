import React from 'react';

function renderInline(text: string): React.ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={idx} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    const linkMatch = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(part);
    if (linkMatch) {
      return (
        <a
          key={idx}
          href={linkMatch[2]}
          target="_blank"
          rel="noreferrer"
          className="font-medium text-teal-700 underline decoration-teal-300 underline-offset-2 hover:text-teal-900"
        >
          {linkMatch[1]}
        </a>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

export function HindiMarkdown({ content }: { content: string }): React.ReactElement {
  const lines = content.split(/\r?\n/);
  const blocks: React.ReactNode[] = [];
  let listItems: string[] = [];
  let isOrdered = false;

  const flushList = (keyPrefix: string) => {
    if (listItems.length === 0) return;
    const Tag = isOrdered ? 'ol' : 'ul';
    blocks.push(
      <Tag
        key={keyPrefix}
        className={`${isOrdered ? 'list-decimal' : 'list-disc'} pl-5 space-y-1.5 text-[14.5px] leading-relaxed text-slate-700 my-2.5`}
      >
        {listItems.map((item, idx) => (
          <li key={idx}>{renderInline(item)}</li>
        ))}
      </Tag>,
    );
    listItems = [];
  };

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trim();
    if (!line) {
      flushList(`list-${idx}`);
      return;
    }

    if (line.startsWith('>')) {
      flushList(`list-${idx}`);
      blocks.push(
        <div
          key={`quote-${idx}`}
          className="my-3 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-[13.5px] leading-relaxed text-amber-950"
        >
          {renderInline(line.replace(/^>\s*/, ''))}
        </div>,
      );
      return;
    }

    if (line.startsWith('### ')) {
      flushList(`list-${idx}`);
      blocks.push(
        <h3
          key={`h3-${idx}`}
          className="mt-5 mb-2 border-l-4 border-teal-600 pl-3 text-[15.5px] font-bold text-slate-900"
        >
          {renderInline(line.slice(4))}
        </h3>,
      );
      return;
    }

    if (line.startsWith('## ') || line.startsWith('# ')) {
      flushList(`list-${idx}`);
      const txt = line.replace(/^#+\s*/, '');
      blocks.push(
        <h2 key={`h2-${idx}`} className="mt-4 mb-2 text-[17px] font-bold text-slate-900">
          {renderInline(txt)}
        </h2>,
      );
      return;
    }

    const bulletMatch = /^[-*•]\s+(.*)$/.exec(line);
    if (bulletMatch) {
      if (isOrdered && listItems.length > 0) flushList(`list-${idx}`);
      isOrdered = false;
      listItems.push(bulletMatch[1]);
      return;
    }

    const ordMatch = /^\d+[.)]\s+(.*)$/.exec(line);
    if (ordMatch) {
      if (!isOrdered && listItems.length > 0) flushList(`list-${idx}`);
      isOrdered = true;
      listItems.push(ordMatch[1]);
      return;
    }

    flushList(`list-${idx}`);
    blocks.push(
      <p key={`p-${idx}`} className="my-2 text-[14.5px] leading-relaxed text-slate-700">
        {renderInline(line)}
      </p>,
    );
  });

  flushList('list-end');
  return <div className="hindi-prose">{blocks}</div>;
}
