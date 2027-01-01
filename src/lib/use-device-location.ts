import { useState } from "react";

const TIMEOUT_MS = 15000;

/** Ask the browser where the person is. Nothing is asked until `locate` is called. */
export function useDeviceLocation(
  onFound: (point: { latitude: number; longitude: number }) => void,
) {
  const [state, setState] = useState<"idle" | "locating" | "denied">("idle");
  const locate = () => {
    if (!navigator.geolocation) return setState("denied");
    setState("locating");
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setState("idle");
        onFound({ latitude: coords.latitude, longitude: coords.longitude });
      },
      () => setState("denied"),
      { enableHighAccuracy: true, timeout: TIMEOUT_MS },
    );
  };
  return { locate, isLocating: state === "locating", isDenied: state === "denied" };
}
