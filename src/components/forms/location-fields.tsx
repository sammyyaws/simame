"use client";

import { getIn, useFormikContext } from "formik";
import { useState } from "react";
import { LuLocateFixed } from "react-icons/lu";

import { Button } from "@/components/ui/button";
import { text } from "@/content";
import { mapLink } from "@/lib/format";
import { useDeviceLocation } from "@/lib/use-device-location";
import { isLatitude, isLongitude } from "@/lib/validation";

import { TextField } from "./fields";
import { MapPicker } from "./map-picker";

const DECIMALS = 6; // What the API stores: about 10 cm.

/** A point chosen from the device, on a map, or by typing. */
export function LocationFields({
  prefix = "",
  start,
}: {
  /** Where the values sit in the form, for example "inbound.". */
  prefix?: string;
  /** Where the map opens before a point is chosen. */
  start?: { latitude: string; longitude: string };
}) {
  const { values, errors, submitCount, setFieldValue } = useFormikContext();
  const names = { latitude: `${prefix}latitude`, longitude: `${prefix}longitude` };
  const latitude: string = getIn(values, names.latitude) ?? "";
  const longitude: string = getIn(values, names.longitude) ?? "";
  const isSet = isLatitude(latitude) && isLongitude(longitude);
  const isWrong = submitCount > 0 && Boolean(getIn(errors, names.latitude));
  const [isTyping, setIsTyping] = useState(false);
  const copy = text.branches;

  const set = (point: { latitude: number; longitude: number }) => {
    setFieldValue(names.latitude, point.latitude.toFixed(DECIMALS));
    setFieldValue(names.longitude, point.longitude.toFixed(DECIMALS));
  };
  const device = useDeviceLocation(set);
  const shown = isSet ? { latitude, longitude } : start;

  return (
    <div className="space-y-4">
      <Button variant="outline" onClick={device.locate} busy={device.isLocating}>
        <LuLocateFixed aria-hidden />
        {device.isLocating ? copy.locating : copy.useLocation}
      </Button>
      {device.isDenied && (
        <p role="alert" className="font-semibold text-danger">
          {copy.locationDenied}
        </p>
      )}
      {shown && (
        <MapPicker
          point={{ latitude: Number(shown.latitude), longitude: Number(shown.longitude) }}
          isSet={isSet}
          onChange={set}
        />
      )}
      <details
        open={isTyping || isWrong || !shown}
        onToggle={(event) => setIsTyping(event.currentTarget.open)}
      >
        <summary className="min-h-11 content-center font-semibold text-primary">
          {copy.typeLocation}
        </summary>
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField name={names.latitude} label={copy.latitude} autoComplete="off" />
          <TextField name={names.longitude} label={copy.longitude} autoComplete="off" />
        </div>
      </details>
      {isSet && (
        <a
          href={mapLink(latitude, longitude)}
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
