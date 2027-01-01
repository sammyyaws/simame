"use client";

import type { Map as LeafletMap, Marker } from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef } from "react";

import { env } from "@/config/env";
import { text } from "@/content";

type Point = { latitude: number; longitude: number };

const CLOSE_ZOOM = 16;
const PIN = `<span class="map-pin"></span>`;

/** A map with one pin. Tap the map or drag the pin to move it. */
export function MapPicker({
  point,
  isSet,
  onChange,
}: {
  point: Point;
  /** False while `point` is only a place to start looking from. */
  isSet: boolean;
  onChange: (point: Point) => void;
}) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<{ map: LeafletMap; marker: Marker } | null>(null);
  const report = useRef(onChange);
  const first = useRef({ point, isSet });

  useEffect(() => {
    report.current = onChange;
  }, [onChange]);

  useEffect(() => {
    let isGone = false;
    // Loaded only when a map is shown, to keep other pages light.
    import("leaflet").then(({ default: L }) => {
      if (isGone || !box.current) return;
      const { latitude, longitude } = first.current.point;
      const created = L.map(box.current).setView(
        [latitude, longitude],
        first.current.isSet ? CLOSE_ZOOM : CLOSE_ZOOM - 3,
      );
      L.tileLayer(env.mapTiles, { attribution: env.mapAttribution }).addTo(created);
      const icon = L.divIcon({
        html: PIN,
        className: "",
        iconSize: [28, 28],
        iconAnchor: [14, 34],
      });
      const marker = L.marker([latitude, longitude], { icon, draggable: true }).addTo(created);
      const send = ({ lat, lng }: { lat: number; lng: number }) =>
        report.current({ latitude: lat, longitude: lng });
      created.on("click", (event) => send(event.latlng));
      marker.on("dragend", () => send(marker.getLatLng()));
      map.current = { map: created, marker };
    });
    return () => {
      isGone = true;
      map.current?.map.remove();
      map.current = null;
    };
  }, []);

  useEffect(() => {
    if (!map.current) return;
    map.current.marker.setLatLng([point.latitude, point.longitude]);
    map.current.map.panTo([point.latitude, point.longitude]);
  }, [point.latitude, point.longitude]);

  return (
    <div
      ref={box}
      role="application"
      aria-label={text.branches.map}
      className="z-0 h-64 w-full rounded-lg border border-line-strong"
    />
  );
}
