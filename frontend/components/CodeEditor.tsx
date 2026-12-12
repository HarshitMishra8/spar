"use client";
import Editor, { loader, type OnMount } from "@monaco-editor/react";
import { useEffect, useRef } from "react";

// Serve Monaco from /public so the editor works with no internet.
loader.config({ paths: { vs: "/monaco/vs" } });

export interface LineMark {
  line: number;
  kind: "redteam" | "coach";
  message?: string;
}

type EditorInstance = Parameters<OnMount>[0];
type MonacoInstance = Parameters<OnMount>[1];

export default function CodeEditor({
  value,
  onChange,
  marks = [],
  focusLine,
  height = "100%",
}: {
  value: string;
  onChange: (v: string) => void;
  marks?: LineMark[];
  focusLine?: number | null;
  height?: string;
}) {
  const editorRef = useRef<EditorInstance | null>(null);
  const monacoRef = useRef<MonacoInstance | null>(null);
  const decoRef = useRef<ReturnType<EditorInstance["createDecorationsCollection"]> | null>(null);

  const applyMarks = () => {
    const editor = editorRef.current;
    const monaco = monacoRef.current;
    if (!editor || !monaco) return;
    const model = editor.getModel();
    const maxLine = model?.getLineCount() ?? 1;
    const decorations = marks
      .filter((m) => m.line >= 1 && m.line <= maxLine)
      .map((m) => ({
        range: new monaco.Range(m.line, 1, m.line, 1),
        options: {
          isWholeLine: true,
          className: m.kind === "redteam" ? "spar-line-redteam" : "spar-line-coach",
          glyphMarginClassName: m.kind === "redteam" ? "spar-glyph-redteam" : "spar-glyph-coach",
          hoverMessage: m.message ? { value: m.message } : undefined,
        },
      }));
    if (!decoRef.current) decoRef.current = editor.createDecorationsCollection(decorations);
    else decoRef.current.set(decorations);
  };

  const onMount: OnMount = (editor, monaco) => {
    editorRef.current = editor;
    monacoRef.current = monaco;
    applyMarks();
  };

  useEffect(applyMarks, [marks, value]);

  useEffect(() => {
    if (focusLine && editorRef.current) {
      editorRef.current.revealLineInCenter(focusLine);
      editorRef.current.setPosition({ lineNumber: focusLine, column: 1 });
    }
  }, [focusLine]);

  return (
    <Editor
      height={height}
      language="cpp"
      theme="vs-dark"
      value={value}
      onChange={(v) => onChange(v ?? "")}
      onMount={onMount}
      loading={<div className="p-4 text-sm text-muted">Loading editor…</div>}
      options={{
        fontSize: 14,
        minimap: { enabled: false },
        glyphMargin: true,
        scrollBeyondLastLine: false,
        automaticLayout: true,
        tabSize: 4,
        padding: { top: 12 },
        fontFamily: "ui-monospace, 'SF Mono', Menlo, Monaco, Consolas, monospace",
      }}
    />
  );
}
