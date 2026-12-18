"use client";
import L from "leaflet";
import { useRef, useEffect, useState } from "react";
import { Farm, colors, stale } from "./types";
export default function FarmMap({ farms }: { farms: Farm[] }) {
  const box = useRef<HTMLDivElement>(null);
  const [offline, setOffline] = useState(false);
  useEffect(() => {
    const map = L.map(box.current!, {
      scrollWheelZoom: false,
      fadeAnimation: false,
      zoomAnimation: false,
      trackResize: false,
      zoomControl: false,
      attributionControl: false,
    });
    L.control.zoom({ position: "bottomright" }).addTo(map);
    let loaded = false;
    const tiles = L.tileLayer(
      "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      { maxZoom: 18 },
    );
    tiles
      .on("tileload", () => {
        loaded = true;
        setOffline(false);
      })
      .on("load", () => setOffline(!loaded))
      .addTo(map);
    const markers = farms.map((f) => {
      const c =
        f.last_risk?.usable && !stale(f)
          ? colors[f.last_risk.level]
          : "#5f6d77";
      const marker = L.marker([f.lat, f.lon], {
        title: f.name,
        alt: f.name,
        icon: L.divIcon({
          className: "farm-dot",
          iconSize: [24, 24],
          html: '<i style="background:' + c + '"></i>',
        }),
      }).addTo(map);
      const label = document.createElement("span");
      label.textContent =
        f.name + "  " + (f.last_risk ? f.last_risk.minimum + "°" : "");
      marker
        .bindTooltip(label, {
          permanent: true,
          direction: "top",
          offset: [0, -12],
          className: "m-label",
        })
        .on("click", () => {
          location.hash = "farm/" + f.id;
        });
      return marker;
    });
    const fit = () => {
      if (!box.current?.isConnected) return;
      map.invalidateSize();
      map.fitBounds(L.featureGroup(markers).getBounds(), {
        animate: false,
        paddingTopLeft: [65, 63],
        paddingBottomRight: [70, 47],
        maxZoom: 12,
      });
    };
    const resize = new ResizeObserver(fit);
    resize.observe(box.current!);
    fit();
    return () => {
      resize.disconnect();
      tiles.off("tileload").off("load");
      map.stop();
      map.remove();
    };
  }, [farms]);
  return (
    <div className="mapwrap">
      <div
        role="region"
        aria-label="Farm locations"
        ref={box}
        className="map"
      />
      <a className="attrib" href="https://www.openstreetmap.org/copyright">
        © OpenStreetMap contributors
      </a>
      {offline && (
        <span className="offline">Base map offline · farm positions only</span>
      )}
    </div>
  );
}
