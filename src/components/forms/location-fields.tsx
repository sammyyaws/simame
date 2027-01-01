"use client";

import { useFormikContext } from "formik";
import { useState } from "react";
import { LuLocateFixed } from "react-icons/lu";

import { Button } from "@/components/ui/button";
import { text } from "@/content";
import { mapLink } from "@/lib/format";
import { isLatitude, isLongitude } from "@/lib/validation";

import { TextField } from "./fields";

const DECIMALS = 6; // What the API stores: about 10 cm.
const TIMEOUT_MS = 15000;

/** Latitude and longitude, filled from the device, with a link to check the point. */
export function LocationFields({ allowDevice = true }: { allowDevice?: boolean }) {
  const { values, setValues } = useFormikContext<{ latitude: string; longitude: string }>();
  const [state, setState] = useState<"idle" | "locating" | "denied">("idle");
  const copy = text.branches;

  const locate = () => {
    setState("locating");
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setState("idle");
        setValues((current) => ({
          ...current,
          latitude: coords.latitude.toFixed(DECIMALS),
          longitude: coords.longitude.toFixed(DECIMALS),
        }));
      },
      () => setState("denied"),
      { enableHighAccuracy: true, timeout: TIMEOUT_MS },
    );
  };

  return (
    <div className="space-y-4">
      {allowDevice && (
        <Button variant="outline" onClick={locate} busy={state === "locating"}>
          <LuLocateFixed aria-hidden />
          {state === "locating" ? copy.locating : copy.useLocation}
        </Button>
      )}
      {state === "denied" && (
        <p role="alert" className="font-semibold text-danger">
          {copy.locationDenied}
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <TextField name="latitude" label={copy.latitude} autoComplete="off" />
        <TextField name="longitude" label={copy.longitude} autoComplete="off" />
      </div>
      {isLatitude(values.latitude) && isLongitude(values.longitude) && (
        <a
          href={mapLink(values.latitude, values.longitude)}
          target="_blank"
          rel="noreferrer"
          className="inline-block font-semibold text-primary underline underline-offset-4"
        >
          {text.common.checkMap}
        </a>
      )}
    </div>
  );
}
