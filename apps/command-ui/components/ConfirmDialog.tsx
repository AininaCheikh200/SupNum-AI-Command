"use client";

import {
  useEffect,
  useId,
  useRef,
  useState,
  type ReactNode,
} from "react";

import type { RefCallback } from "react";

import { errorMessage } from "@/lib/api/client";
import { InlineAlert } from "./StateViews";

type DialogTone = "danger" | "warning" | "primary";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description?: ReactNode;
  confirmLabel?: string;
  tone?: DialogTone;
  requireText?: string;
  noteLabel?: string;
  noteRequired?: boolean;
  notePlaceholder?: string;
  onConfirm: (note: string) => Promise<void> | void;
  onClose: () => void;
  children?: ReactNode;
}

const FOCUSABLE =
  'button:not([disabled]), [href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  tone = "primary",
  requireText,
  noteLabel,
  noteRequired = false,
  notePlaceholder,
  onConfirm,
  onClose,
  children,
}: ConfirmDialogProps) {
  const titleId = useId();
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const initialFocusRef = useRef<HTMLElement | null>(null);
  const captureFocus: RefCallback<HTMLElement> = (node) => {
    initialFocusRef.current = node;
  };
  const [text, setText] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setText("");
    setNote("");
    setError(null);
    setBusy(false);
    const previous = document.activeElement as HTMLElement | null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const timer = setTimeout(() => {
      if (initialFocusRef.current) initialFocusRef.current.focus();
      else {
        const first = dialogRef.current?.querySelector<HTMLElement>(FOCUSABLE);
        first?.focus();
      }
    }, 0);
    return () => {
      clearTimeout(timer);
      document.body.style.overflow = previousOverflow;
      previous?.focus?.();
    };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !busy) {
        event.preventDefault();
        onClose();
        return;
      }
      if (event.key !== "Tab") return;
      const nodes = dialogRef.current?.querySelectorAll<HTMLElement>(FOCUSABLE);
      if (!nodes || nodes.length === 0) return;
      const first = nodes[0];
      const last = nodes[nodes.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, busy, onClose]);

  if (!open) return null;

  const textMatches = !requireText || text.trim() === requireText;
  const noteMatches = !noteRequired || note.trim().length > 0;
  const canConfirm = textMatches && noteMatches && !busy;

  const submit = async () => {
    if (!textMatches) {
      setError(`Type “${requireText}” exactly to continue.`);
      return;
    }
    if (!noteMatches) {
      setError("A reason is required.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onConfirm(note.trim());
      onClose();
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="dialog-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !busy) onClose();
      }}
    >
      <div
        className={`dialog dialog--${tone}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        ref={dialogRef}
      >
        <h2 className="dialog__title" id={titleId}>
          {title}
        </h2>
        {description ? <div className="dialog__description">{description}</div> : null}
        {children}
        {requireText ? (
          <label className="field">
            <span className="field__label">
              Type <code>{requireText}</code> to confirm
            </span>
            <input
              ref={captureFocus}
              className="input"
              value={text}
              onChange={(event) => setText(event.target.value)}
              autoComplete="off"
              spellCheck={false}
              disabled={busy}
            />
            {!textMatches ? (
              <span className="field__hint">The confirmation text must match exactly.</span>
            ) : null}
          </label>
        ) : null}
        {noteLabel ? (
          <label className="field">
            <span className="field__label">
              {noteLabel}
              {noteRequired ? <span className="field__required"> (required)</span> : null}
            </span>
            <textarea
              ref={!requireText ? captureFocus : undefined}
              className="input input--textarea"
              value={note}
              onChange={(event) => setNote(event.target.value)}
              placeholder={notePlaceholder}
              rows={3}
              disabled={busy}
            />
          </label>
        ) : null}
        {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}
        <div className="dialog__actions">
          <button type="button" className="button" onClick={onClose} disabled={busy}>
            Cancel
          </button>
          <button
            type="button"
            className={`button button--${tone}`}
            onClick={() => void submit()}
            disabled={!canConfirm}
          >
            {busy ? "Working…" : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
