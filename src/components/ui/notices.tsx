"use client";

import { useEffect } from "react";
import { LuX } from "react-icons/lu";

import { text } from "@/content";
import { cx } from "@/lib/cx";
import { useAppDispatch, useAppSelector } from "@/store";
import { dismiss, type Notice } from "@/store/notices";

const VISIBLE_MS = 6000;

function NoticeItem({ notice }: { notice: Notice }) {
  const dispatch = useAppDispatch();

  useEffect(() => {
    const timer = setTimeout(() => dispatch(dismiss(notice.id)), VISIBLE_MS);
    return () => clearTimeout(timer);
  }, [dispatch, notice.id]);

  return (
    <li
      className={cx(
        "flex items-center justify-between gap-3 rounded-lg border border-current py-1 pr-1 pl-4 font-semibold",
        notice.tone === "success" ? "bg-success-soft text-success" : "bg-danger-soft text-danger",
      )}
    >
      {notice.message}
      <button
        type="button"
        aria-label={text.common.dismiss}
        className="grid size-11 shrink-0 place-items-center"
        onClick={() => dispatch(dismiss(notice.id))}
      >
        <LuX aria-hidden />
      </button>
    </li>
  );
}

export function Notices() {
  const notices = useAppSelector((state) => state.notices);
  return (
    <ul
      role="status"
      className="fixed inset-x-4 bottom-4 z-50 ml-auto flex max-w-sm flex-col gap-2 empty:hidden"
    >
      {notices.map((notice) => (
        <NoticeItem key={notice.id} notice={notice} />
      ))}
    </ul>
  );
}
