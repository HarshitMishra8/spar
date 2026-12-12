"use client";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

// Light TeX → Unicode so statements read well without a math library
// (keeps the demo fully offline).
const TEX: [RegExp, string][] = [
  [/\\le(q)?\b/g, "≤"],
  [/\\ge(q)?\b/g, "≥"],
  [/\\ne(q)?\b/g, "≠"],
  [/\\cdot\b/g, "·"],
  [/\\times\b/g, "×"],
  [/\\l?dots\b|\\cdots\b/g, "…"],
  [/\\sum\b/g, "Σ"],
  [/\\to\b/g, "→"],
  [/\\infty\b/g, "∞"],
  [/\\lfloor\b/g, "⌊"],
  [/\\rfloor\b/g, "⌋"],
  [/\\bmod\b|\\mod\b/g, "mod"],
  [/\\,|\;|\\!/g, " "],
  [/\\\{/g, "{"],
  [/\\\}/g, "}"],
];
const SUP: Record<string, string> = { "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹", "-": "⁻", "+": "⁺", n: "ⁿ", i: "ⁱ", k: "ᵏ" };
const SUB: Record<string, string> = { "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄", "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉", i: "ᵢ", j: "ⱼ", n: "ₙ", k: "ₖ", m: "ₘ", x: "ₓ", "+": "₊", "-": "₋" };

function mapAll(s: string, table: Record<string, string>): string | null {
  let out = "";
  for (const ch of s) {
    if (!(ch in table)) return null;
    out += table[ch];
  }
  return out;
}

function texToText(expr: string): string {
  let s = expr;
  for (const [re, rep] of TEX) s = s.replace(re, rep);
  s = s.replace(/\^\{([^}]*)\}|\^(\w)/g, (m, a, b) => mapAll(a ?? b, SUP) ?? `^${a ?? b}`);
  s = s.replace(/_\{([^}]*)\}|_(\w)/g, (m, a, b) => mapAll(a ?? b, SUB) ?? `_${a ?? b}`);
  return s.replace(/\s+/g, " ").trim();
}

export function renderMath(md: string): string {
  // Leave fenced code blocks untouched.
  return md
    .split(/(```[\s\S]*?```)/g)
    .map((part) =>
      part.startsWith("```")
        ? part
        : part
            .replace(/\$\$([\s\S]+?)\$\$/g, (_, e) => `*${texToText(e)}*`)
            .replace(/\$([^$\n]+?)\$/g, (_, e) => `*${texToText(e)}*`),
    )
    .join("");
}

export default function Markdown({ children }: { children: string }) {
  return (
    <div className="prose-spar text-[15px] text-ink/90">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{renderMath(children)}</ReactMarkdown>
    </div>
  );
}
