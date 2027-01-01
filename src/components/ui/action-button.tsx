"use client";

import type { ComponentProps } from "react";

import { errorMessage } from "@/lib/errors";
import { useSaved } from "@/lib/use-saved";
import { useAppDispatch } from "@/store";
import { notify } from "@/store/notices";
import { useState } from "react";

import { Button } from "./button";

/** A button that does one thing, shows it is working, and says what happened. */
export function ActionButton({
  run,
  done,
  ...props
}: Omit<ComponentProps<typeof Button>, "onClick" | "busy"> & {
  run: () => Promise<unknown>;
  /** What to say when it worked. */
  done?: string;
}) {
  const [isBusy, setIsBusy] = useState(false);
  const saved = useSaved();
  const dispatch = useAppDispatch();

  const click = async () => {
    setIsBusy(true);
    try {
      await run();
      if (done) saved(done);
    } catch (error) {
      dispatch(notify(errorMessage(error), "danger"));
    } finally {
      setIsBusy(false);
    }
  };

  return <Button {...props} busy={isBusy} onClick={click} />;
}
