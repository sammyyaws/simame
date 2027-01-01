import { text } from "@/content";
import { useAppDispatch } from "@/store";
import { notify } from "@/store/notices";

/** Confirm a save with a short message at the bottom of the screen. */
export function useSaved() {
  const dispatch = useAppDispatch();
  return (message: string = text.common.saved) => {
    dispatch(notify(message));
  };
}
